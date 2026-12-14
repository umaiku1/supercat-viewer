#!/usr/bin/env python3
"""mkidx.py - build a SuperCat-style .idx catalog of a folder or drive (macOS/Linux/Windows).

Usage:
  python3 mkidx.py /Volumes/MyDisk                 -> MyDisk.idx in the current folder
  python3 mkidx.py ~/Documents -o ~/Catalogs/Docs.idx --zip
Options:
  -o FILE      output file (default: <folder name>.idx)
  --label TXT  disk label stored in the catalog (default: folder name)
  --zip        also list the contents of .zip/.jar files
  --hidden     include system clutter skipped by default:
               macOS  .DS_Store, ._* files, .Spotlight-V100, .Trashes, .fseventsd, ...
               Synology  @eaDir, #recycle, #snapshot, @tmp, .SynologyWorkingDirectory
               Windows  $RECYCLE.BIN, System Volume Information, Thumbs.db, desktop.ini
  --exclude P  skip folders or files whose name matches P (wildcards allowed, case-insensitive);
               repeat as needed:  --exclude node_modules --exclude "*.tmp" --exclude "@*"

Format (plain text, UTF-8, CRLF):  <Key value header lines, then  <full path>/<bytes>/<DD.MM.YYYY>
Empty folders are written as  <full path>/ /0/<DD.MM.YYYY>  (trailing slash = folder), so they show up in the viewer.
"""
import argparse, fnmatch, os, sys, time, shutil, unicodedata, zipfile

SKIP_DIRS = {".Spotlight-V100", ".Trashes", ".fseventsd", ".TemporaryItems", ".DocumentRevisions-V100", ".MobileBackups",
             "@eaDir", "#recycle", "#snapshot", "@tmp", "@sharebin", ".SynologyWorkingDirectory",   # Synology
             "$RECYCLE.BIN", "System Volume Information"}                                          # Windows
SKIP_FILES = {".DS_Store", ".localized", "Icon\r", "Thumbs.db", "desktop.ini"}

BADNAMES = [0]

def nfc(s):  # macOS stores names decomposed (e + accent); normalise so accents display and search correctly
    try:
        s.encode("utf-8")
    except UnicodeEncodeError:
        # name is not valid UTF-8 on disk (old Windows/Samba copies, recovery tools): Python hands it over with
        # "surrogate" placeholders that can't be written. Re-read the raw bytes as Windows-1252 instead.
        BADNAMES[0] += 1
        try:
            s = s.encode("utf-8", "surrogateescape").decode("cp1252", "replace")
        except UnicodeError:
            s = s.encode("utf-8", "replace").decode("utf-8")
    return unicodedata.normalize("NFC", s)

def ddmmyyyy(ts):
    return time.strftime("%d.%m.%Y", time.localtime(ts))

def main():
    ap = argparse.ArgumentParser(description="Create a SuperCat-style .idx catalog of a folder.")
    ap.add_argument("folder")
    ap.add_argument("-o", "--output")
    ap.add_argument("--label")
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--hidden", action="store_true")
    ap.add_argument("--exclude", action="append", default=[], metavar="PATTERN")
    a = ap.parse_args()

    root = os.path.abspath(os.path.expanduser(a.folder)).rstrip(os.sep) or os.sep
    if not os.path.isdir(root):
        sys.exit(f"Not a folder: {root}")
    name = os.path.basename(root) or "root"
    out = os.path.abspath(os.path.expanduser(a.output or name + ".idx"))
    if os.path.isdir(out):                      # -o pointed at a folder: put <name>.idx inside it
        out = os.path.join(out, name + ".idx")
    elif not out.lower().endswith(".idx"):
        out += ".idx"
    try:
        du = shutil.disk_usage(root); free, total = du.free, du.total
    except OSError:
        free = total = 0

    header = [
        "<Disktype " + ("Volume" if root.startswith("/Volumes/") else "Folder"),
        "<Serial 0000-0000",
        f"<Freespace {free}",
        f"<Totalspace {total}",
        "<Version 4.2",
        "<Startdir " + nfc(root),
        "<Subdir True",
        "<Filetypes *.*",
        "<Comments False",
        f"<IncludeZipInfo {a.zip}",
        "<CalculateCRC False",
        "<DiskLabel " + nfc(a.label or name),
        "<Created " + time.strftime("%d.%m.%Y %H:%M"),
    ]
    pats = [p.lower() for p in a.exclude]
    def excluded(n):
        n = n.lower()
        return any(fnmatch.fnmatchcase(n, p) for p in pats)
    nfiles = nbytes = errors = nempty = 0
    tmp = out + ".part"
    with open(tmp, "w", encoding="utf-8", errors="replace", newline="\r\n") as fh:
        fh.write("\n".join(header) + "\n")

        def onerror(e):
            nonlocal errors
            errors += 1

        for dirpath, dirnames, filenames in os.walk(root, onerror=onerror):
            if not a.hidden:
                dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            if pats:
                dirnames[:] = [d for d in dirnames if not excluded(d)]
            dirnames.sort(key=str.lower)
            written = 0
            for fn in sorted(filenames, key=str.lower):
                if not a.hidden and (fn in SKIP_FILES or fn.startswith("._")):
                    continue
                if pats and excluded(fn):
                    continue
                p = os.path.join(dirpath, fn)
                if p in (out, tmp):
                    continue
                try:
                    st = os.lstat(p)
                except OSError:
                    errors += 1; continue
                if not os.path.isfile(p) or os.path.islink(p):
                    continue
                line_path = nfc(p)
                if a.zip and fn.lower().endswith((".zip", ".jar")):
                    try:
                        with zipfile.ZipFile(p) as z:
                            for zi in z.infolist():
                                if zi.is_dir():
                                    continue
                                y, m, d = zi.date_time[:3]
                                inner = nfc(zi.filename).replace("\\", "/")
                                fh.write(f"{line_path}/{inner}/{zi.file_size}/{d:02d}.{m:02d}.{y:04d}>Found in zipfile: {nfc(fn)}\n")
                    except Exception:
                        errors += 1
                fh.write(f"{line_path}/{st.st_size}/{ddmmyyyy(st.st_mtime)}\n")
                nfiles += 1; nbytes += st.st_size; written += 1
                if nfiles % 5000 == 0:
                    print(f"  {nfiles:,} files…", file=sys.stderr)
            if not written and not dirnames and dirpath != root:   # empty folder: record it so it isn't lost
                try:
                    fh.write(f"{nfc(dirpath)}//0/{ddmmyyyy(os.stat(dirpath).st_mtime)}\n"); nempty += 1
                except OSError:
                    errors += 1
    os.replace(tmp, out)
    print(f"Wrote {out}\n  {nfiles:,} files, {nempty:,} empty folders, {nbytes/1e9:.2f} GB" + (f", {errors} unreadable items skipped" if errors else "")
          + (f"\n  {BADNAMES[0]:,} names were not valid UTF-8 and were converted (shown as Windows-1252)" if BADNAMES[0] else ""))

if __name__ == "__main__":
    main()
