# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets', 'assets'),          # 队徽图片 + BGM
        ('素材', '素材'),               # 欧冠主题曲等素材
        ('config.json', '.'),           # 配置文件（必需！）
        ('states', 'states'),           # 状态模块包
        ('docs', 'docs'),               # 文档（可选）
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
