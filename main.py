"""
足球大作战 - 主入口
模块化版本

运行此文件启动游戏
"""

import sys
import traceback
import datetime
import os


def _show_error(title, message):
    """显示错误对话框 — 优先用 tkinter，失败则用控制台"""
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(title, message)
        root.destroy()
        return
    except Exception:
        pass
    # Windows MessageBox fallback
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
        return
    except Exception:
        pass
    print(f"\n{'='*60}")
    print(f"ERROR: {title}")
    print(message)
    print(f"{'='*60}\n")


# 在导入其他模块之前初始化 Pygame，避免 constants.py 中的模块级副作用
import pygame

_init_ok = False
_init_errors = []

# --- 阶段 1: pygame.init() ---
try:
    pygame.init()
except Exception as e:
    _init_errors.append(f"pygame.init() 失败: {e}")
    _show_error("游戏启动失败 - 初始化错误",
        f"Pygame 初始化失败！\n\n"
        f"错误信息: {e}\n\n"
        f"可能的原因:\n"
        f"1. 缺少 Visual C++ Redistributable (vc_redist.x64.exe)\n"
        f"2. DirectX 组件缺失\n"
        f"3. 显卡驱动异常\n\n"
        f"请安装上述组件后重试。")
    sys.exit(1)

# --- 阶段 2: display.set_mode() ---
# 延迟导入 constants 以获取屏幕尺寸（constants 内部也会调用 pygame.init()，但已安全）
try:
    from config_manager import ConfigManager
    cfg = ConfigManager.get_instance()
    screen_w = cfg.get("display.screen_width", 1000)
    screen_h = cfg.get("display.screen_height", 620)
    test_surface = pygame.display.set_mode((screen_w, screen_h))
except Exception as e:
    _init_errors.append(f"显示初始化失败: {e}")
    _show_error("游戏启动失败 - 显示错误",
        f"无法创建游戏窗口！\n\n"
        f"错误信息: {e}\n\n"
        f"可能的原因:\n"
        f"1. 显卡驱动不兼容或未安装\n"
        f"2. 屏幕分辨率不支持 {screen_w}x{screen_h}\n"
        f"3. 缺少 SDL2 运行库\n\n"
        f"请更新显卡驱动后重试。")
    sys.exit(1)

_init_ok = True

from resources import ResourceManager
from game import Game


if __name__ == "__main__":
    # Crash logger: captures any unhandled exception
    def _crash_handler(exc_type, exc_value, exc_tb):
        # 写入用户目录而非 exe 目录（避免权限问题）
        try:
            if sys.platform == 'win32':
                log_dir = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), 'FootballGame')
            else:
                log_dir = os.path.join(os.path.expanduser('~'), '.config', 'FootballGame')
            os.makedirs(log_dir, exist_ok=True)
            crash_log = os.path.join(log_dir, "_crash_log.txt")
        except Exception:
            crash_log = os.path.join(os.path.dirname(__file__), "_crash_log.txt")

        with open(crash_log, "w", encoding="utf-8") as f:
            f.write(f"CRASH TIME: {datetime.datetime.now()}\n")
            f.write(f"ERROR: {exc_type.__name__}: {exc_value}\n")
            traceback.print_exception(exc_type, exc_value, exc_tb, file=f)

        print(f"\n!!! GAME CRASHED !!! See: {crash_log}")
        traceback.print_exception(exc_type, exc_value, exc_tb)

        # 对于严重错误，显示对话框
        _show_error("游戏崩溃",
            f"游戏发生未预期的错误！\n\n"
            f"错误类型: {exc_type.__name__}\n"
            f"错误信息: {exc_value}\n\n"
            f"详细日志已保存到:\n{crash_log}\n\n"
            f"请将此日志发送给开发者以协助排查问题。")
    sys.excepthook = _crash_handler

    # 初始化资源管理器
    try:
        ResourceManager.get_instance().preload_all()
    except Exception as e:
        print(f"[警告] 资源预加载失败: {e}")
        # 非致命错误，继续启动

    try:
        game = Game()
        game.run()
    except Exception as e:
        _crash_handler(type(e), e, e.__traceback__)