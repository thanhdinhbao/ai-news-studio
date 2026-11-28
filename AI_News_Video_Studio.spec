# -*- mode: python ; coding: utf-8 -*-
import os
import sys
from pathlib import Path

block_cipher = None
base_dir = Path(os.path.abspath('.'))

datas = [
    (str(base_dir / 'frontend'), 'frontend'),
]

# Add assets or default configs
binaries = []

hiddenimports = [
    'engineio.async_drivers.threading',
    'sqlalchemy.sql.default_comparator',
    'pydantic',
    'edge_tts',
    'trafilatura',
    'feedparser',
    'bs4',
    'PIL',
    'PIL.Image',
    'soundfile',
    'webview',
    'pywebview',
]

a = Analysis(
    ['main.py'],
    pathex=[str(base_dir)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'scipy', 'torch', 'torchaudio'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AI_News_Video_Studio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False, # Windowed app
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AI_News_Video_Studio',
)
