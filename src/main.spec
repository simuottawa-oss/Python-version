# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
import sys
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_dynamic_libs

# Include the engine library, plugins, and dynamically imported native bindings.
mujoco_datas, mujoco_binaries, mujoco_hiddenimports = collect_all("mujoco")
# MuJoCo imports GLFW on Windows. GLFW loads its wheel's DLL by path via ctypes,
# which PyInstaller cannot discover automatically.
glfw_binaries = collect_dynamic_libs("glfw") if sys.platform == "win32" else []
if sys.platform == "win32" and not any(Path(source).name == "glfw3.dll" for source, _ in glfw_binaries):
    raise SystemExit("The Windows GLFW wheel is missing glfw3.dll")

project_root = Path(SPECPATH).resolve().parent

a = Analysis(
    [str(project_root / 'src' / 'main.py')],
    pathex=[str(project_root / 'src')],
    binaries=mujoco_binaries + glfw_binaries,
    datas=[(str(project_root / 'Images'), 'Images'),
           (str(project_root / 'Assets'), 'Assets'),
           (str(project_root / 'src/simuo/resources/styles'), 'simuo/resources/styles')] + collect_data_files('customtkinter') + mujoco_datas,
    # Pillow's compiled Tk bridge imports its locator dynamically.
    hiddenimports=['PIL._imagingtk', 'PIL._tkinter_finder'] + mujoco_hiddenimports,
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
    name='SimuO',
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
)
