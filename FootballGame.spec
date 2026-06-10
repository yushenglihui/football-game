# -*- mode: python ; coding: utf-8 -*-

import os
import glob as _glob

# ============================================================
#  收集需要捆绑的 DLL — 让游戏无需安装 VC++ Redist 也能运行
# ============================================================

_binaries = []

# --- VC++ 2015-2022 Runtime DLLs (来自 System32) ---
_vcredist_dlls = [
    'msvcp140.dll',
    'vcruntime140.dll',
    'vcruntime140_1.dll',
    'concrt140.dll',
]
for _dll in _vcredist_dlls:
    _path = os.path.join(os.environ.get('SystemRoot', 'C:\\Windows'), 'System32', _dll)
    if os.path.exists(_path):
        _binaries.append((_path, '.'))
        print(f"[spec] 捆绑 VC++ DLL: {_path}")

# --- Pygame / SDL2 DLLs (来自 pygame 安装目录) ---
_pygame_dir = None
try:
    import pygame
    _pygame_dir = os.path.dirname(pygame.__file__)
except Exception:
    pass

if _pygame_dir and os.path.isdir(_pygame_dir):
    for _dll in _glob.glob(os.path.join(_pygame_dir, '*.dll')):
        _dll_name = os.path.basename(_dll)
        _binaries.append((_dll, '.'))
        print(f"[spec] 捆绑 pygame DLL: {_dll_name}")

# --- VC++ UCRT (Universal CRT) — 仅在 Windows 10+ 以下系统需要 ---
# ucrtbase.dll 是 Windows 10+ 自带的，不应捆绑（版本冲突风险）
# 对于 Windows 7/8，用户需要安装 UCRT 更新

print(f"[spec] 共捆绑 {len(_binaries)} 个 DLL 文件")


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=_binaries,
    datas=[
        ('assets', 'assets'),          # 队徽图片 + BGM + 备选中文字体
        ('素材', '素材'),               # 欧冠主题曲等素材
        ('config.json', '.'),           # 配置文件（必需！）
        ('states', 'states'),           # 状态模块包
        ('docs', 'docs'),               # 文档（可选）
        ('assets/simhei.ttf', '.'),     # 备选中文黑体字体（跨平台 CJK 回退）
    ],
    hiddenimports=[
        'states',
        'states.base',
        'states.menu_state',
        'states.mode_select_state',
        'states.difficulty_select_state',
        'states.setup_state',
        'states.playing_state',
        'states.golden_goal_state',
        'states.game_stats_state',
        'states.paused_state',
        'states.paused_difficulty_state',
        'states.paused_controls_state',
        'states.training_menu_state',
        'states.training_state',
        'states.help_state',
        'states.theme_select_state',
        'states.settings_state',
        'field_themes',
        'weather',
        'replay',
        'sound_manager',
        'menu_animation',
        'powerup',
        'training',
        'config_manager',
        'resources',
        'utils',                  # get_safe_font / create_gradient_surface 等
        'slider_utils',
        'collections',            # deque 等
        'array',                  # sound_manager 波形合成
        'json',                   # config_manager
        'os',
        'math',
        'random',
        'pygame.font',
        'pygame.mixer',
        'pygame.image',
        'pygame.display',
        'pygame.draw',
        'pygame.event',
        'pygame.key',
        'pygame.time',
        'pygame.transform',
        'pygame.surface',
        'pygame.rect',
        'pygame.mask',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter', 'tcl', 'tk', 'turtle', 'turtledemo',
        'unittest', 'test', 'pdb', 'doctest',
        'lib2to3', 'multiprocessing', 'concurrent',
        'asyncio', 'distutils', 'setuptools', 'pip',
        'email', 'html', 'http', 'xml', 'xmlrpc',
        'csv', 'sqlite3', 'dbm',
        'logging', 'wsgiref', 'socketserver',
        'curses', 'idlelib', 'ensurepip', 'venv',
        'webbrowser', 'antigravity',
        'pydoc', 'py_compile', 'compileall',
        'ctypes.test', 'distutils.tests',
        'numpy', 'scipy', 'pandas', 'matplotlib',
    ],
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
    name='FootballGame',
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
