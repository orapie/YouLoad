# -*- mode: python ; coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path
from shutil import which

project_root = Path.cwd()
ffmpeg_path = which("ffmpeg")
aria2c_path = which("aria2c")

missing = [name for name, path in (("ffmpeg", ffmpeg_path), ("aria2c", aria2c_path)) if path is None]
if missing:
    missing_list = ", ".join(missing)
    raise SystemExit(f"Missing required build-time tools for macOS bundle: {missing_list}")

binaries = [
    (ffmpeg_path, "bin"),
    (aria2c_path, "bin"),
]

block_cipher = None

a = Analysis(
    [str(project_root / "main.py")],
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
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
