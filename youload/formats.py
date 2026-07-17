from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class QualityOption:
    height: int
    fps: int
    filesize: int | float | None
    ext: str | None
    label: str
    format_selector: str
    merge_output_format: str | None
    requires_merge: bool


@dataclass(frozen=True)
class VideoProbeResult:
    title: str
    options: list[QualityOption]
    hidden_video_only: bool


def format_size(size: Any) -> str:
    if not isinstance(size, (int, float)) or size <= 0:
        return "Unknown"

    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.1f} {unit}"
        value /= 1024
    return "Unknown"


def codec_rank(codec: str | None) -> int:
    if not codec or codec == "none":
        return 0
    codec = codec.lower()
    if codec.startswith(("avc1", "h264")):
        return 4
    if codec.startswith(("vp9", "vp09")):
        return 3
    if codec.startswith(("av01", "av1")):
        return 2
    return 1


def audio_codec_rank(codec: str | None) -> int:
    if not codec or codec == "none":
        return 0
    codec = codec.lower()
    if codec.startswith(("mp4a", "aac")):
        return 4
    if codec.startswith(("opus", "vorbis")):
        return 3
    return 1


def container_rank(ext: str | None) -> int:
    if ext == "mp4":
        return 4
    if ext == "m4a":
        return 3
    if ext == "webm":
        return 2
    return 1


def protocol_allowed(protocol: str | None) -> bool:
    if not protocol:
        return False
    return protocol in {"http", "https"}


def duration_matches(item: dict[str, Any], expected_duration: Any) -> bool:
    if not isinstance(expected_duration, (int, float)) or expected_duration <= 0:
        return True

    item_duration = item.get("duration")
    if not isinstance(item_duration, (int, float)) or item_duration <= 0:
        return True

    return abs(item_duration - expected_duration) <= 2.0


def is_progressive_video(item: dict[str, Any]) -> bool:
    return item.get("vcodec") not in (None, "none") and item.get("acodec") not in (
        None,
        "none",
    )


def is_video_only(item: dict[str, Any]) -> bool:
    return item.get("vcodec") not in (None, "none") and item.get("acodec") in (
        None,
        "none",
    )


def is_audio_only(item: dict[str, Any]) -> bool:
    return item.get("vcodec") in (None, "none") and item.get("acodec") not in (
        None,
        "none",
    )


def video_sort_key(item: dict[str, Any]) -> tuple[Any, ...]:
    return (
        container_rank(item.get("ext")),
        codec_rank(item.get("vcodec")),
        audio_codec_rank(item.get("acodec")),
        item.get("tbr") or 0,
        item.get("filesize") or item.get("filesize_approx") or 0,
    )


def audio_merge_rank(video_ext: str | None, audio_ext: str | None) -> int:
    if video_ext == "mp4":
        if audio_ext == "m4a":
            return 4
        if audio_ext == "mp4":
            return 3
        if audio_ext == "webm":
            return 1
    if video_ext == "webm":
        if audio_ext == "webm":
            return 4
        if audio_ext in {"m4a", "mp4"}:
            return 2
    return container_rank(audio_ext)


def compatible_audio_sort_key(
    video_only: dict[str, Any], audio_item: dict[str, Any]
) -> tuple[Any, ...]:
    return (
        audio_merge_rank(video_only.get("ext"), audio_item.get("ext")),
        audio_codec_rank(audio_item.get("acodec")),
        audio_item.get("abr") or 0,
        audio_item.get("filesize") or audio_item.get("filesize_approx") or 0,
    )


def select_best_audio_for_video(
    video_only: dict[str, Any], audio_candidates: list[dict[str, Any]]
) -> dict[str, Any] | None:
    return max(
        audio_candidates,
        key=lambda item: compatible_audio_sort_key(video_only, item),
        default=None,
    )


def build_quality_options(
    info: dict[str, Any], *, has_ffmpeg: bool
) -> tuple[list[QualityOption], bool]:
    expected_duration = info.get("duration")
    progressive_by_quality: dict[tuple[int, int], dict[str, Any]] = {}
    video_only_by_quality: dict[tuple[int, int], dict[str, Any]] = {}
    audio_candidates: list[dict[str, Any]] = []
    hidden_video_only = False

    for item in info.get("formats", []):
        if not protocol_allowed(item.get("protocol")):
            continue
        if not duration_matches(item, expected_duration):
            continue

        if is_audio_only(item):
            audio_candidates.append(item)
            continue

        height = item.get("height")
        if not isinstance(height, int) or height <= 0:
            continue

        fps = item.get("fps") or 0
        quality_key = (height, fps)

        if is_progressive_video(item):
            current = progressive_by_quality.get(quality_key)
            if current is None or video_sort_key(item) > video_sort_key(current):
                progressive_by_quality[quality_key] = item
        elif is_video_only(item):
            current = video_only_by_quality.get(quality_key)
            if current is None or video_sort_key(item) > video_sort_key(current):
                video_only_by_quality[quality_key] = item

    quality_keys = sorted(
        set(progressive_by_quality) | set(video_only_by_quality),
        key=lambda item: (item[0], item[1]),
        reverse=True,
    )

    options: list[QualityOption] = []
    for height, fps in quality_keys:
        progressive = progressive_by_quality.get((height, fps))
        video_only = video_only_by_quality.get((height, fps))

        if progressive is not None:
            options.append(
                QualityOption(
                    height=height,
                    fps=fps,
                    filesize=progressive.get("filesize")
                    or progressive.get("filesize_approx"),
                    ext=progressive.get("ext"),
                    label="Includes audio, compatibility first",
                    format_selector=progressive["format_id"],
                    merge_output_format=None,
                    requires_merge=False,
                )
            )
            continue

        if has_ffmpeg and video_only is not None:
            best_audio = select_best_audio_for_video(video_only, audio_candidates)
            if best_audio is not None:
                merge_output_format = None
                if video_only.get("ext") == "mp4" and best_audio.get("ext") in {
                    "m4a",
                    "mp4",
                }:
                    merge_output_format = "mp4"

                merged_size = (
                    (video_only.get("filesize") or video_only.get("filesize_approx") or 0)
                    + (best_audio.get("filesize") or best_audio.get("filesize_approx") or 0)
                )

                options.append(
                    QualityOption(
                        height=height,
                        fps=fps,
                        filesize=merged_size or None,
                        ext=video_only.get("ext"),
                        label="Audio will be merged automatically",
                        format_selector=f"{video_only['format_id']}+{best_audio['format_id']}",
                        merge_output_format=merge_output_format,
                        requires_merge=True,
                    )
                )
                continue

        if video_only is not None:
            hidden_video_only = True

    return options, hidden_video_only
