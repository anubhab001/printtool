# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['scripts/run_gui.py'],
    pathex=['.'],
    binaries=[],
    datas=[('printtool/gui/assets', 'printtool/gui/assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["numpy", "cryptography"],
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
    name='printtool-gui-windows',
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
    icon=['printtool/gui/assets/printer-icon.ico'],
)
