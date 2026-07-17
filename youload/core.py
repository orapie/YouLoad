from __future__ import annotations

from dataclasses import dataclass

from .config import AppConfig
from .dependencies import ExternalTools
from .downloader import fetch_video_info
from .formats import QualityOption, VideoProbeResult, build_quality_options


class NoDownloadableFormatsError(RuntimeError):
    pass


@dataclass(frozen=True)
class DownloadSession:
    url: str
    title: str
    options: list[QualityOption]
    hidden_video_only: bool


def prepare_download_session(
    url: str,
    config: AppConfig,
    tools: ExternalTools,
) -> DownloadSession:
    info = fetch_video_info(url, config)
    options, hidden_video_only = build_quality_options(
        info, has_ffmpeg=tools.has_ffmpeg
    )
    if not options:
        raise NoDownloadableFormatsError("No downloadable video qualities were found.")

    return DownloadSession(
        url=url,
        title=info.get("title") or "Unknown title",
        options=options,
        hidden_video_only=hidden_video_only,
    )
