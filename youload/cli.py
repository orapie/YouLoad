from __future__ import annotations

from pathlib import Path

from .config import AppConfig
from .core import DownloadSession, NoDownloadableFormatsError, prepare_download_session
from .dependencies import detect_external_tools
from .downloader import MissingRuntimeDependencyError, download_video, load_yt_dlp
from .formats import QualityOption, format_size


def print_formats(formats: list[QualityOption]) -> None:
    print("\nAvailable quality options:")
    for index, fmt in enumerate(formats, start=1):
        fps = f", {fmt.fps}fps" if fmt.fps else ""
        print(
            f"{index}. {fmt.height}p{fps}, {fmt.ext}, "
            f"{fmt.label}, Size: {format_size(fmt.filesize)}"
        )


def ask_choice(max_index: int) -> int:
    while True:
        choice = input(f"\nEnter the number to download (1-{max_index}): ").strip()
        if not choice.isdigit():
            print("Invalid input. Please enter a number.")
            continue

        selected = int(choice)
        if 1 <= selected <= max_index:
            return selected - 1

        print("Out of range. Please try again.")


def print_cookie_help(config: AppConfig) -> None:
    if config.cookies.enabled:
        return

    print("Tip: some YouTube videos require browser cookies.")
    print("Set YOULOAD_COOKIES_BROWSER to enable cookies-from-browser support.")
    print(
        "Optional env vars: YOULOAD_COOKIES_PROFILE, "
        "YOULOAD_COOKIES_KEYRING, YOULOAD_COOKIES_CONTAINER, YOULOAD_COOKIE_FILE."
    )


def print_downloader_mode(session: DownloadSession, has_aria2c: bool) -> None:
    if not has_aria2c:
        return

    if any(option.requires_merge for option in session.options):
        print(
            "Downloader: aria2c for direct streams, "
            "native yt-dlp for merged audio/video streams."
        )
    else:
        print("Downloader: aria2c (multi-connection mode).")


def build_config() -> AppConfig:
    root_dir = Path(__file__).resolve().parent.parent
    return AppConfig.from_root(root_dir)


def ask_output_dir(config: AppConfig) -> AppConfig:
    prompt = (
        "\nOutput directory "
        f"[default: {config.download_dir}]"
        "\nPress Enter to keep the default, or input a new path: "
    )
    raw_value = input(prompt).strip()
    if not raw_value:
        return config

    candidate = Path(raw_value).expanduser()
    resolved_dir = candidate if candidate.is_absolute() else config.root_dir / candidate
    return config.with_download_dir(resolved_dir)


def main() -> int:
    config = build_config()
    tools = detect_external_tools()

    try:
        url = input("Enter the YouTube video URL: ").strip()
    except EOFError:
        print("No interactive input detected. Run this script in a terminal.")
        return 1

    if not url:
        print("No URL was entered.")
        return 1

    try:
        config = ask_output_dir(config)
    except EOFError:
        print("No interactive input detected for the output directory.")
        return 1

    try:
        _, download_error_type = load_yt_dlp()
        session = prepare_download_session(url, config, tools)
    except MissingRuntimeDependencyError as exc:
        print(exc)
        return 1
    except NoDownloadableFormatsError as exc:
        print(exc)
        return 1
    except Exception as exc:
        if isinstance(exc, download_error_type):
            print(f"Failed to read video information: {exc}")
            print_cookie_help(config)
            return 1
        raise

    print(f"\nVideo title: {session.title}")
    if session.hidden_video_only and not tools.has_ffmpeg:
        print(
            "Note: some higher-quality formats are video-only. "
            "Because ffmpeg is not installed, those options are hidden."
        )
    print_downloader_mode(session, tools.has_aria2c)
    print_formats(session.options)
    selected = session.options[ask_choice(len(session.options))]

    try:
        download_video(url, selected, config, tools)
    except MissingRuntimeDependencyError as exc:
        print(exc)
        return 1
    except Exception as exc:
        if isinstance(exc, download_error_type):
            print(f"Download failed: {exc}")
            print(
                "If the error mentions SSL EOF or a dropped connection, the server "
                "or network likely interrupted the transfer temporarily."
            )
            print(
                "Resume, chunk limits, and automatic retries are already enabled; "
                "retrying once is often enough to recover."
            )
            print_cookie_help(config)
            return 1
        raise

    print(f"\nDownload complete. File saved to: {config.download_dir}")
    return 0


run = main
