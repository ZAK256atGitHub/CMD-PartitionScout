![CMD PartitionScout – Brings light into the dark.](docs/images/banner-en.png)

# CMD PartitionScout

**English** | [Deutsch](README.de.md)

CMD PartitionScout is a desktop application that shows what is inside a disk image of a CMD HD, the hard disk drive for the Commodore 64 and 128 made by Creative Micro Designs (CMD) from 1990. It reads the configuration block and the partition table of the image and shows each partition in a table and as a graphic. A step-by-step log explains how the file was evaluated.

The user interface is in German.

![Main window with an image of three drives: partition table, drives as a graphic, legend](docs/images/main-window.png)

## Features

- **Open images:** CMD HD images (`.dhd`) together with the files of further SCSI drives (`.S<ID><LUN>`) in the same folder, as the emulator VICE stores them. While a file is open, it is locked against other programs.
- **Partitions tab:** All partitions with number, name, type, start, size and the drive they are on, including partitions that span two drives. Remnants of deleted partitions are listed below as „gelöscht“ (deleted).
- **Graphic:** One row per drive, partitions coloured by type, with a legend. It marks unassigned areas, areas that lie beyond the end of a file, and areas that HD-DOS cannot reach. Table and graphic share one selection.
- **DevBlock tab:** The fields of the configuration block of the CMD HD with offset, raw bytes and meaning, and its drive table (SCSI ID and LUN of each drive, start and size).
- **Analysis tab:** A log of every step of the evaluation: finding the CMD HD signature, reading the configuration block and the partition table, laying out partitions on the drives. Each entry has a level (info, notice, error) and can jump to the place it describes. The log can be copied or saved as Markdown.

### Limits

- Read only for now: no creating, deleting or editing of partitions, no editing of the image.
- The contents of partitions (directories, files) are not shown yet.
- Runs on Linux, Windows and macOS; developed on Linux, the automatic tests run on all three. The macOS packages have not been tested by hand yet.

## Background

The CMD HD (HD Series) connects to the C64/C128 by the serial bus and stores its data on SCSI drives. Its operating system HD-DOS is stored on the disk itself. The disk starts with a configuration block, which holds the drive table and a signature, followed by a partition table with up to 254 partitions of the types Native, 1541, 1571, 1581, 1581 CP/M, print buffer and foreign.

A DHD file is a copy of a whole CMD HD, block for block. With several SCSI drives, VICE stores each further drive in its own file next to the DHD file, for example `disk.S10` for SCSI ID 1, LUN 0.

- [VICE manual, section 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440)
- [VICE manual, section 1.4 „The disk drive emulation“](https://vice-emu.sourceforge.io/vice_1.html#SEC42) (CMD HD and LUN files)
- [C64-Wiki: Disk-Image](https://www.c64-wiki.de/wiki/Disk-Image) (German)

## Installation and start

### Windows: ZIP

For Windows there are ready-made ZIP files on the [releases page](https://github.com/ZAK256atGitHub/CMD-PartitionScout/releases/latest), starting with the first release after 0.1.0. They bring Python and Qt along, nothing to install. „Settings“ → „System“ → „About“ → „System type“ shows which one you need:

| File | System type | Requires |
|---|---|---|
| `CMD-PartitionScout-<version>-windows-x64.zip` | x64-based processor (most PCs with Intel or AMD) | Windows 10 version 1809 or later, Windows 11 |
| `CMD-PartitionScout-<version>-windows-arm64.zip` | ARM-based processor | Windows 11 |

1. Download the ZIP file and extract all of it (right-click → „Extract All“). The program does not start from inside the ZIP file.
2. Run `cmd-partitionscout.exe` in the extracted folder.

**Warning on the first start:** Windows may show „Windows protected your PC“. The program is not digitally signed, so Windows does not know the publisher. Choose „More info“ → „Run anyway“ to start it.

**Check the download:** This command in the download folder shows the checksum of the file. It must match the one in the file `SHA256SUMS` on the releases page:

```bat
certutil -hashfile CMD-PartitionScout-<version>-windows-x64.zip SHA256
```

- If a virus scanner reports the program: unsigned programs packed with Python are sometimes reported by mistake. Compare the checksum, and do not switch the protection off. The source code is in this repository, and you can also run the program [from it](#from-the-source-code).
- If CMD PartitionScout reports that an image is already locked by another process, another program (e.g. VICE) has it open for writing. Close the image there first.
- To remove the program, delete the folder.
- The Qt libraries are separate DLL files in `_internal\PySide6` and can be replaced there (LGPL).

### Linux: AppImage or tar.gz

For Linux there are ready-made packages on the [releases page](https://github.com/ZAK256atGitHub/CMD-PartitionScout/releases/latest). They bring Python and Qt along, nothing to install. `uname -m` shows which architecture you need:

| File | Architecture | Format |
|---|---|---|
| `CMD-PartitionScout-<version>-x86_64.AppImage` | x86_64 (PCs and notebooks with Intel or AMD) | AppImage |
| `CMD-PartitionScout-<version>-x86_64.tar.gz` | x86_64 | tar.gz |
| `CMD-PartitionScout-<version>-aarch64.AppImage` | aarch64 (64-bit ARM, e.g. Raspberry Pi 4/5) | AppImage |
| `CMD-PartitionScout-<version>-aarch64.tar.gz` | aarch64 | tar.gz |

The tar.gz files and the aarch64 packages come with the first release after 0.1.0; 0.1.0 has only the x86_64 AppImage.

Requirements, plus a graphical session (X11 or Wayland):

- x86_64: glibc 2.35 or newer (Ubuntu 22.04, Debian 12, Fedora 36 and later)
- aarch64: glibc 2.39 or newer (Ubuntu 24.04, Debian 13 or Raspberry Pi OS based on it, Fedora 40 and later). Older ARM systems such as Raspberry Pi OS „bookworm“ are not supported, because Qt for Python for ARM needs glibc 2.39. 32-bit systems are not supported either.

Check the download with `sha256sum -c SHA256SUMS --ignore-missing` (the file `SHA256SUMS` is on the releases page, too).

**AppImage** – one file:

```bash
chmod +x CMD-PartitionScout-*.AppImage
./CMD-PartitionScout-*.AppImage
```

- Without FUSE (message „Cannot mount AppImage“) it starts with `./CMD-PartitionScout-*.AppImage --appimage-extract-and-run`.
- For a menu entry with icon, use a tool such as [Gear Lever](https://github.com/mijorus/gearlever) or AppImageLauncher.
- The Qt libraries are separate files in the package (LGPL): `--appimage-extract` unpacks it to `squashfs-root/`, where they can be replaced; `squashfs-root/AppRun` starts the result.

**tar.gz** – a normal program folder, no FUSE needed:

```bash
tar -xzf CMD-PartitionScout-*.tar.gz
./CMD-PartitionScout-*/cmd-partitionscout
```

- `./CMD-PartitionScout-*/install-menu-entry.sh` adds the program to the application menu for your own user (below `~/.local/share`, no root needed); `--remove` takes the entry away again. After moving the folder, run the script again in the new place.
- If the AppImage is already in the menu through Gear Lever or a similar tool, there may be two entries; remove one of them.
- The Qt libraries are separate files in `_internal/` and can be replaced there (LGPL).

### macOS: DMG

For macOS there are ready-made DMG files on the [releases page](https://github.com/ZAK256atGitHub/CMD-PartitionScout/releases/latest), starting with the first release after 0.2.0. They bring Python and Qt along, nothing to install. Apple menu → „About This Mac“ shows which one you need:

| File | About This Mac | Requires |
|---|---|---|
| `CMD-PartitionScout-<version>-macos-arm64.dmg` | „Chip“: Apple M1 or later (Apple silicon) | macOS 14.4 or later |
| `CMD-PartitionScout-<version>-macos-x64.dmg` | „Processor“: Intel | macOS 14.4 or later |

1. Download and open the DMG file, then drag „CMD PartitionScout“ onto „Applications“.
2. Open the app there. macOS blocks the first start, because the app is not notarized by Apple. Close the message without moving the app to the Trash.
3. Open „System Settings“ → „Privacy & Security“ and scroll down. Next to the note about „CMD PartitionScout“ click „Open Anyway“ and confirm. This is needed only once. The entry appears only after the first attempt to start the app and stays for about an hour.

**Check the download:** This command in the download folder shows the checksum of the file. It must match the one in the file `SHA256SUMS` on the releases page:

```bash
shasum -a 256 CMD-PartitionScout-<version>-macos-arm64.dmg
```

The macOS packages are checked automatically, but have not been tested by hand on a Mac yet. Please report your experience as an [issue](https://github.com/ZAK256atGitHub/CMD-PartitionScout/issues).

- To remove the program, move the app to the Trash.
- The Qt libraries are separate files in the app below `Contents/Frameworks/PySide6/Qt/lib` and can be replaced there (LGPL). The file `README.txt` in the DMG names the command to sign the app again afterwards.

„Hilfe“ → „Über CMD PartitionScout“ → „Lizenzen“ lists every component the packages ship, with its license. On macOS „Über CMD PartitionScout“ is in the application menu.

### From the source code

On every system the application also runs from the source code. It needs Python 3.10 or newer and installs PySide6 (Qt 6).

```bash
git clone https://github.com/ZAK256atGitHub/CMD-PartitionScout.git
cd CMD-PartitionScout
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -e . -c requirements-lock.txt
cmd-partitionscout                 # or: python -m cmd_partitionscout
```

Then choose „Datei“ → „Öffnen“ (File → Open) and pick a `.dhd` file. Test images to try are under `test_data/real/`, packed with xz (for example `xz -dk test_data/real/alle_typen.dhd.xz`).

On Linux in an X11 session (for example via remote desktop with xrdp), Qt needs a few X libraries that are not always installed. If the start fails with „Could not load the Qt platform plugin "xcb"“, install them (Debian/Ubuntu):

```bash
sudo apt install libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1
```

`QT_DEBUG_PLUGINS=1 cmd-partitionscout` shows which library is actually missing.

## Development

For development, install the extra packages as well:

```bash
python -m pip install -e ".[dev]" -c requirements-lock.txt
python -m tools.check              # ruff, mypy and pytest; 0 only if all three pass
```

`requirements-lock.txt` pins the exact versions of all packages; `pyproject.toml` only names the allowed ranges.

After every push to `master`, [GitHub Actions](https://github.com/ZAK256atGitHub/CMD-PartitionScout/actions) runs the same two commands on Linux with Python 3.14, and the tests on Windows and on macOS, both Apple silicon and Intel (workflow `.github/workflows/check.yml`).

- **Tests and test images:** [docs/TESTS.md](docs/TESTS.md) (German) describes the test suite and every test image: what it contains, what it tests and how it was made with VICE.
- **Mutation tests:** `python -m tools.mutation` (about 10 minutes), see [docs/MUTATIONSTESTS.md](docs/MUTATIONSTESTS.md) (German).
- **Test data generator:** [tools/vice_testdata/README.md](tools/vice_testdata/README.md) (German) creates the test images with real HD-DOS in VICE.
- **Publishing:** `python -m tools.publish check` scans the checked-in state for private data; `build` created the public repository with a single commit; later states go from the local `develop` branch to `master` with `an_GitHub_senden`, see [docs/VEROEFFENTLICHEN.md](docs/VEROEFFENTLICHEN.md) (German).
- **Specifications:** Every feature was built from a specification under `specs/` (German), made with [GitHub Spec Kit](https://github.com/github/spec-kit).

## Reporting bugs and wishes

Please report bugs and wishes as an issue. Pull requests are not accepted. If possible, attach the saved analysis log („Analyse“ tab → „Speichern …“). Please do not attach whole images if they hold private data.

## License

MIT license, see [LICENSE](LICENSE). Excepted are the remains of HD-DOS in the test images, whose rights belong to CMD (see LICENSE).

The app icon (`src/cmd_partitionscout/icons/`), the banners and the social preview (`docs/images/banner-*.png`, `docs/images/social-preview.png`) were designed with Claude, an AI by Anthropic, and are MIT licensed like the rest of the project.
