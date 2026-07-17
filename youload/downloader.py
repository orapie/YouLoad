from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import AppConfig
from .dependencies import ExternalTools
from .formats import QualityOption


class MissingRuntimeDependencyError(RuntimeError):
    pass


def load_yt_dlp() -> tuple[Any, type[Exception]]:
    try:
        from yt_dlp import YoutubeDL
        from yt_dlp.utils import DownloadError
    except ModuleNotFoundError as exc:
        if exc.name == "yt_dlp":
            python_path = Path(__import__("sys").executable).resolve()
            raise MissingRuntimeDependencyError(
                "yt-dlp is not installed in the current Python environment.\n"
                f"Current interpreter: {python_path}\n"
                "Activate the project virtual environment before running:\n"
                "source .venv/bin/activate\n"
                "python -m pip install -r requirements.txt"
            ) from exc
        raise
    return YoutubeDL, DownloadError


def retry_sleep(attempt: int, *, base: int, cap: int) -> int:
    return min(base * attempt, cap)


def build_ydl_common_opts(config: AppConfig) -> dict[str, Any]:
    return {
        "continuedl": True,
        "retries": config.retries,
        "fragment_retries": config.fragment_retries,
        "file_access_retries": config.file_access_retries,
        "extractor_retries": config.extractor_retries,
        "socket_timeout": config.socket_timeout,
        "http_chunk_size": config.http_chunk_size,
        "concurrent_fragment_downloads": config.concurrent_fragment_downloads,
        "retry_sleep_functions": {
            "http": lambda attempt: retry_sleep(attempt, base=2, cap=12),
            "fragment": lambda attempt: retry_sleep(attempt, base=2, cap=12),
            "extractor": lambda attempt: retry_sleep(attempt, base=1, cap=4),
            "file_access": lambda attempt: retry_sleep(attempt, base=1, cap=3),
        },
    }


def apply_cookie_opts(ydl_opts: dict[str, Any], config: AppConfig) -> None:
    cookies = config.cookies
    if cookies.cookie_file is not None:
        ydl_opts["cookiefile"] = str(cookies.cookie_file)

    if cookies.browser is not None:
        ydl_opts["cookiesfrombrowser"] = (
            cookies.browser,
            cookies.profile,
            cookies.keyring,
            cookies.container,
        )


def apply_external_downloader_opts(
    ydl_opts: dict[str, Any], tools: ExternalTools, *, requires_merge: bool
) -> None:
    if not tools.has_aria2c or requires_merge:
        return

    ydl_opts["external_downloader"] = tools.aria2c_path or "aria2c"


def fetch_video_info(url: str, config: AppConfig) -> dict[str, Any]:
    YoutubeDL, _ = load_yt_dlp()
    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }
    ydl_opts.update(build_ydl_common_opts(config))
    apply_cookie_opts(ydl_opts, config)
    with YoutubeDL(ydl_opts) as ydl:
        return ydl.extract_info(url, download=False)


def download_video(
    url: str,
    selected: QualityOption,
    config: AppConfig,
    tools: ExternalTools,
) -> None:
    YoutubeDL, _ = load_yt_dlp()
    config.download_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(config.download_dir / "%(title)s.%(ext)s")
    ydl_opts: dict[str, Any] = build_ydl_common_opts(config)
    ydl_opts.update(
        {
            "outtmpl": output_template,
            "format": selected.format_selector,
        }
    )

    if selected.merge_output_format:
        ydl_opts["merge_output_format"] = selected.merge_output_format

    if tools.ffmpeg_path:
        ydl_opts["ffmpeg_location"] = tools.ffmpeg_path

    apply_cookie_opts(ydl_opts, config)
    apply_external_downloader_opts(
        ydl_opts, tools, requires_merge=selected.requires_merge
    )

    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
