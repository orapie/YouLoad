from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
import os


@dataclass(frozen=True)
class CookieConfig:
    browser: str | None = None
    profile: str | None = None
    keyring: str | None = None
    container: str | None = None
    cookie_file: Path | None = None

    @property
    def enabled(self) -> bool:
        return self.cookie_file is not None or self.browser is not None

    @classmethod
    def from_env(cls, env: dict[str, str], *, root_dir: Path) -> "CookieConfig":
        cookie_file_value = env.get("YOULOAD_COOKIE_FILE", "").strip()
        cookie_file = None
        if cookie_file_value:
            candidate = Path(cookie_file_value).expanduser()
            cookie_file = candidate if candidate.is_absolute() else root_dir / candidate

        browser = env.get("YOULOAD_COOKIES_BROWSER", "").strip() or None
        profile = env.get("YOULOAD_COOKIES_PROFILE", "").strip() or None
        keyring = env.get("YOULOAD_COOKIES_KEYRING", "").strip() or None
        container = env.get("YOULOAD_COOKIES_CONTAINER", "").strip() or None
        return cls(
            browser=browser,
            profile=profile,
            keyring=keyring,
            container=container,
            cookie_file=cookie_file,
        )


@dataclass(frozen=True)
class AppConfig:
    root_dir: Path
    download_dir: Path
    http_chunk_size: int = 10 << 20
    concurrent_fragment_downloads: int = 4
    retries: int = 20
    fragment_retries: int = 20
    file_access_retries: int = 3
    extractor_retries: int = 3
    socket_timeout: int = 30
    cookies: CookieConfig = field(default_factory=CookieConfig)

    def with_download_dir(self, download_dir: Path) -> "AppConfig":
        return replace(self, download_dir=download_dir)

    @classmethod
    def from_root(cls, root_dir: Path, env: dict[str, str] | None = None) -> "AppConfig":
        env = env or dict(os.environ)
        output_dir_value = env.get("YOULOAD_DOWNLOAD_DIR", "").strip()
        if output_dir_value:
            candidate = Path(output_dir_value).expanduser()
            download_dir = candidate if candidate.is_absolute() else root_dir / candidate
        else:
            download_dir = Path.home() / "Downloads" / "YouLoad"

        cookies = CookieConfig.from_env(env, root_dir=root_dir)
        return cls(root_dir=root_dir, download_dir=download_dir, cookies=cookies)
