# PyInstaller Packaging Notes

This directory contains both macOS CLI and macOS GUI packaging entrypoints for YouLoad.

## CLI Output Location

```text
packaging/dist/macos/YouLoad
```

## GUI App Output Location

```text
packaging/dist/macos-app/YouLoad.app
```

## Install Build Dependencies

```bash
python -m pip install -e .[build]
```

## Build macOS CLI Artifact

```bash
./packaging/pyinstaller/build_macos.sh
```

## Build macOS GUI App

```bash
./packaging/pyinstaller/build_macos_app.sh
```

## What Gets Bundled

Both macOS build targets bundle:

- `ffmpeg`
- `aria2c`

At runtime, YouLoad prefers bundled copies before falling back to system-installed binaries.

The macOS GUI app bundle uses `icon/macos.icns` as its application icon.

## Manual Build Commands

```bash
python -m PyInstaller --noconfirm --clean --distpath packaging/dist/macos --workpath packaging/build/macos packaging/pyinstaller/YouLoad-macos.spec
```

```bash
python -m PyInstaller --noconfirm --clean --distpath packaging/dist/macos-app --workpath packaging/build/macos-app packaging/pyinstaller/YouLoad-macos-app.spec
```

## Notes

- Build on the same operating system you want to ship.
- Browser cookies are configured through environment variables documented in the main README.
- The CLI binary and the GUI app bundle are separate build targets.
