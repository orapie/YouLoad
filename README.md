# YouLoad

`YouLoad` is a YouTube downloader built with Python and `yt-dlp`, with both CLI and simple macOS-style GUI entrypoints.

It fetches the available formats for a video, shows user-friendly quality options, and downloads the selected result into a configurable output directory. By default, files are saved to `~/Downloads/YouLoad`.

## Features

- Prompts for a YouTube video URL in the terminal
- Includes a simple dark GUI for desktop usage on macOS
- Lets the user choose the output folder in both CLI and GUI
- Reads available formats with `yt-dlp`
- Filters out obviously invalid formats with mismatched duration
- Prefers compatible containers such as `mp4` when possible
- Resumes interrupted downloads and retries transient network failures
- Hides video-only formats unless `ffmpeg` is installed
- Automatically uses `aria2c` for faster downloads when it is available
- Supports browser-cookie configuration for YouTube videos that require authentication
- Saves files to `~/Downloads/YouLoad` by default

## Project Structure

```text
.
|-- main.py
|-- gui_main.py
|-- pyproject.toml
|-- packaging/
|   `-- pyinstaller/
|-- run.sh
|-- requirements.txt
`-- youload/
    |-- __init__.py
    |-- __main__.py
    |-- cli.py
    |-- config.py
    |-- core.py
    |-- dependencies.py
    |-- downloader.py
    |-- formats.py
    `-- gui.py
```

## Requirements

### Python Dependencies

- Python 3.10 or newer
- `pip`
- Python packages from `requirements.txt`

### System Dependencies

- `ffmpeg` for merging separate video and audio streams
- `aria2c` for faster multi-connection downloads (optional)

`ffmpeg` is optional for basic downloads, but it is required if you want to download higher-quality formats that are delivered as separate video-only and audio-only streams.

`aria2c` is optional, but recommended when you want faster HTTP downloads through multiple connections.

On macOS, install the system dependencies with:

```bash
brew install ffmpeg
brew install aria2
```

## Installation

Create a virtual environment and install the Python dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

To install the local package entrypoints for development:

```bash
python -m pip install -e .
```

## Cookie Configuration

Some YouTube videos require browser cookies or an authenticated session.

YouLoad supports the following optional environment variables:

- `YOULOAD_COOKIES_BROWSER`
- `YOULOAD_COOKIES_PROFILE`
- `YOULOAD_COOKIES_KEYRING`
- `YOULOAD_COOKIES_CONTAINER`
- `YOULOAD_COOKIE_FILE`

Example:

```bash
export YOULOAD_COOKIES_BROWSER=safari
python main.py
```

## Run

### CLI Launcher

```bash
./run.sh
```

### CLI Entrypoint

```bash
source .venv/bin/activate
python main.py
```

The CLI will ask for an output directory after you enter the video URL. Press `Enter` to keep the default path, or type a custom directory.

### Installed CLI Command

```bash
youload
```

### Python Module

```bash
python -m youload
```

### GUI Entrypoint

```bash
python gui_main.py
```

In the GUI, click `Choose Output Folder` to select a different download destination before starting the download.

### Installed GUI Command

```bash
youload-gui
```

## Packaging

macOS CLI build output path:

```text
packaging/dist/macos/YouLoad
```

macOS GUI app output path:

```text
packaging/dist/macos-app/YouLoad.app
```

See:

- `packaging/pyinstaller/README.md`

### Install Build Dependencies

```bash
python -m pip install -e .[build]
```

### Build macOS CLI Artifact

```bash
./packaging/pyinstaller/build_macos.sh
```

### Build macOS GUI App

```bash
./packaging/pyinstaller/build_macos_app.sh
```

### Manual PyInstaller Commands

If you want to run PyInstaller yourself instead of using the helper scripts:

```bash
./.venv/bin/python -m PyInstaller --noconfirm --clean --distpath packaging/dist/macos --workpath packaging/build/macos packaging/pyinstaller/YouLoad-macos.spec
```

```bash
./.venv/bin/python -m PyInstaller --noconfirm --clean --distpath packaging/dist/macos-app --workpath packaging/build/macos-app packaging/pyinstaller/YouLoad-macos-app.spec
```

## Notes

- If `ffmpeg` is not installed, the program hides video-only formats that would otherwise require post-processing.
- If `aria2c` is installed, the downloader uses it automatically for faster multi-connection HTTP downloads.
- The macOS packaged CLI binary bundles both `ffmpeg` and `aria2c`.
- The macOS `.app` bundle also ships with bundled `ffmpeg` and `aria2c`.
- You can still override the default output location with `YOULOAD_DOWNLOAD_DIR` before launch.
- If a download fails because of a temporary connection issue, re-running the same download usually works because resumable downloading is enabled.
- If YouTube changes its extraction behavior, updating `yt-dlp` is usually the first fix to try:

```bash
python -m pip install --upgrade yt-dlp
```
