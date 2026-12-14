# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['K:/WorkBuddy/2026-12-05-20-47-30/SkillDock/server.py'],
    pathex=[],
    binaries=[],
    datas=[('K:/WorkBuddy/2026-12-05-20-47-30/SkillDock/static', 'static'), ('K:/WorkBuddy/2026-12-05-20-47-30/SkillDock/agents.json', '.'), ('K:/WorkBuddy/2026-12-05-20-47-30/SkillDock/logo.png', '.'), ('K:/WorkBuddy/2026-12-05-20-47-30/SkillDock/logo.ico', '.'), ('K:/WorkBuddy/2026-12-05-20-47-30/SkillDock/VERSION.json', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='SkillDock',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version='K:/WorkBuddy/2026-12-05-20-47-30/SkillDock/_build/version_info_SkillDock.exe.txt',
    icon=['K:/WorkBuddy/2026-12-05-20-47-30/SkillDock/assets/SkillDock.ico'],
)
