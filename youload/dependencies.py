from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from shutil import which
import sys


@dataclass(frozen=True)
class ExternalTools:
    ffmpeg_path: str | None
    aria2c_path: str | None

    @property
    def has_ffmpeg(self) -> bool:
        return self.ffmpeg_path is not None

    @property
    def has_aria2c(self) -> bool:
        return self.aria2c_path is not None


def _runtime_search_roots() -> list[Path]:
    roots: list[Path] = []

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        roots.append(Path(meipass))

    executable = Path(sys.executable).resolve()
    roots.append(executable.parent)

    macos_contents = executable.parent.parent
    if macos_contents.name == "Contents":
        roots.append(macos_contents / "Resources")
        roots.append(macos_contents)

    return roots


def _find_bundled_binary(binary_name: str) -> str | None:
    candidates = []
    for root in _runtime_search_roots():
        candidates.extend(
            [
                root / "bin" / binary_name,
                root / binary_name,
                root / "Resources" / "bin" / binary_name,
            ]
        )

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return str(candidate)
    return None


def _resolve_binary(binary_name: str) -> str | None:
    bundled = _find_bundled_binary(binary_name)
    if bundled is not None:
        return bundled
    return which(binary_name)


def detect_external_tools() -> ExternalTools:
    return ExternalTools(
        ffmpeg_path=_resolve_binary("ffmpeg"),
        aria2c_path=_resolve_binary("aria2c"),
    )
