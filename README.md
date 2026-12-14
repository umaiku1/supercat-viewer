# SuperCat Viewer

Browse and search old **SuperCat** `.idx` disk catalogs in any modern browser, and create new catalogs of folders and drives on macOS, Linux or Windows.

SuperCat was a Windows freeware disk cataloguer, unmaintained since around 2014. Its `.idx` files list every file on a CD, DVD, hard disk or network share, so you can find a file without mounting the disk. This project keeps those catalogs usable:

- **`index.html`**: a single-file viewer. Open it in a browser; nothing to install, no server, and no data leaves your computer.
- **`mkidx.py`**: a Python 3 script that scans a folder and writes a catalog in the same format, so old and new catalogs live side by side.

## Viewer

Open `index.html` (double-click it, or serve the repository with GitHub Pages), then **Open .idx files**, **Open folder**, or drag catalogs onto the page.

- Folder tree per catalog with recursive sizes, file counts and date range
- Search across all catalogs, one catalog or one folder: several words must all match, `*` and `?` wildcards, optional full-path matching
- Contents of `.zip` files recorded by SuperCat are shown as browsable folders
- Click a file to see and copy its full original path
- **Mark files or folders as deleted** (strikethrough, or hidden with *Show deleted* off), with undo and *Restore all*
- **Export / Import library**: one compressed `.scvlib` file holding all catalogs and delete marks, to move your work to another computer or keep a backup
- Catalogs and delete marks are also kept in the browser's site data (IndexedDB) between visits. That storage can be cleared by the browser, so use Export for anything you want to keep.
- Reads every date order SuperCat wrote, depending on the regional settings of the PC (`17.05.2002`, `2002/05/17`, `05/17/2002`), UTF-8 and Windows-1252 file names, and Windows (`\`) and Mac/Linux (`/`) paths
- Light and dark theme, works on phones

`examples/Example-Photos-CD-2003.idx` is a small made-up catalog to try it with.

## Creating catalogs with `mkidx.py`

Requires Python 3.8+ and nothing else.

```sh
python3 mkidx.py "/Volumes/My Disk"                    # writes "My Disk.idx" in the current folder
python3 mkidx.py ~/Documents -o ~/Catalogs --zip       # -o may be a file or a folder
python3 mkidx.py /volume1/photo --exclude "@*" --exclude "*.tmp"
```

| Option | Effect |
|---|---|
| `-o PATH` | Output file, or folder to put `<name>.idx` in |
| `--label TEXT` | Disk label stored in the catalog (default: the folder name) |
| `--zip` | Also list the contents of `.zip` / `.jar` files |
| `--exclude PATTERN` | Skip folders or files whose name matches (wildcards, case-insensitive). Repeatable |
| `--hidden` | Include system clutter that is skipped by default: macOS (`.DS_Store`, `._*`, `.Spotlight-V100`, `.Trashes`…), Synology (`@eaDir`, `#recycle`, `#snapshot`…), Windows (`$RECYCLE.BIN`, `System Volume Information`, `Thumbs.db`) |

Empty folders are recorded. File names are normalised to Unicode NFC (macOS stores accents decomposed), and names that are not valid UTF-8 on disk (old Samba copies, recovery tools) are converted from Windows-1252 instead of stopping the scan. On macOS, give Terminal *Full Disk Access* if some folders are reported as unreadable.

## The `.idx` format

Reverse-engineered from SuperCat 4.x catalogs. Plain text, CRLF line endings.

```
<Disktype CD-ROM            header lines: "<Key value"
<Serial 3A1F-0C22
<Version 4.2
<Startdir E:\
<IncludeZipInfo True
<IndexComments free text note about the disk
<DiskLabel PHOTOS_2003
E:\Photos\DSC00012.JPG/1245184/04.01.2003                          full path / size in bytes / date
E:\Site.zip\index.htm/4210/22.02.2003>Found in zipfile: Site.zip   entry inside an archive
E:\Site.zip/88211/23.02.2003                                       the archive itself
```

- Only files are listed by SuperCat; folders are implied by the paths, so empty folders were never recorded.
- The date follows the Windows regional format of the PC that made the catalog.
- The `Freespace` / `Totalspace` header values are often wrong in SuperCat's own files.
- `mkidx.py` adds one extension: an empty folder is written as its path with a trailing separator, `/data/Empty//0/01.11.2026`.

## Privacy

The viewer runs entirely in your browser. Catalog files are read locally and are never uploaded. The page loads only web fonts from Google Fonts.

`.gitignore` excludes `*.idx` (except the example), `*.part` and `*.scvlib`, so your own catalogs are not committed by accident.

## License

MIT, see [LICENSE](LICENSE). Not affiliated with the authors of SuperCat.
