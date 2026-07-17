# -*- mode: python ; coding: utf-8 -*-
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from shutil import which
import tomllib

project_root = Path.cwd()
ffmpeg_path = which("ffmpeg")
aria2c_path = which("aria2c")
icon_path = project_root / "icon" / "macos.icns"
pyproject_path = project_root / "pyproject.toml"

missing = [
    name
    for name, path in (("ffmpeg", ffmpeg_path), ("aria2c", aria2c_path))
    if path is None
]
if missing:
    missing_list = ", ".join(missing)
    raise SystemExit(f"Missing required build-time tools for macOS app bundle: {missing_list}")

if not icon_path.is_file():
    raise SystemExit(f"Missing macOS app icon: {icon_path}")

if not pyproject_path.is_file():
    raise SystemExit(f"Missing project metadata file: {pyproject_path}")

with pyproject_path.open("rb") as pyproject_file:
    pyproject_data = tomllib.load(pyproject_file)

app_version = pyproject_data["project"]["version"]
build_version = datetime.now().strftime("%Y.%m.%d.%H%M%S")

binaries = [
    (ffmpeg_path, "bin"),
    (aria2c_path, "bin"),
]

block_cipher = None

a = Analysis(
    [str(project_root / "gui_main.py")],
    pathex=[str(project_root)],
    binaries=binaries,
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="YouLoad",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
app = BUNDLE(
    exe,
    name="YouLoad.app",
    icon=str(icon_path),
    bundle_identifier="com.alexander.youload",
    info_plist={
        "CFBundleDisplayName": "YouLoad",
        "CFBundleName": "YouLoad",
        "CFBundleShortVersionString": app_version,
        "CFBundleVersion": build_version,
        "LSApplicationCategoryType": "public.app-category.utilities",
        "NSHighResolutionCapable": True,
    },
)
