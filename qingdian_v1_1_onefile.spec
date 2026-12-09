# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

project_dir = Path(SPECPATH).resolve()
datas = []
binaries = []
hiddenimports = []

a = Analysis(
    [str(project_dir / "run_app.py")],
    pathex=[str(project_dir)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # openpyxl can integrate with these large packages when installed, but
    # ordinary roster reading does not require them.
    excludes=["pandas", "numpy", "pytest", "PIL", "lxml", "matplotlib"],
    noarchive=False,
    optimize=0,
)

# Qt 6.11 uses the Windows ICU compatibility DLL. The build host also exposes
# Poppler ICU 78 under the same filename; bundling it shadows System32 and makes
# PySide6.QtGui fail with Windows loader error 127 (procedure not found).
bad_icu_names = {"icuuc.dll", "icudt78.dll"}
a.binaries = [entry for entry in a.binaries if Path(entry[0]).name.lower() not in bad_icu_names]
a.datas = [entry for entry in a.datas if Path(entry[0]).name.lower() not in bad_icu_names]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="清点教师点名助手-v1.1.2",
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
    version=str(project_dir / "version_info.txt"),
    icon=[str(project_dir / "app_icon.ico")],
)
