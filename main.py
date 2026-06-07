"""
足球大作战 - 主入口
模块化版本

运行此文件启动游戏
"""

import sys
import traceback
import datetime
import os
from config_manager import ConfigManager
from resources import ResourceManager
from game import Game


if __name__ == "__main__":
    # Crash logger: captures any unhandled exception
    def _crash_handler(exc_type, exc_value, exc_tb):
        # 在 PyInstaller 打包后写入 exe 所在目录，而非临时解压目录
        base = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(__file__)
        crash_log = os.path.join(base, "_crash_log.txt")
        with open(crash_log, "w", encoding="utf-8") as f:
            f.write(f"CRASH TIME: {datetime.datetime.now()}\n")
            f.write(f"ERROR: {exc_type.__name__}: {exc_value}\n")
            traceback.print_exception(exc_type, exc_value, exc_tb, file=f)
        print(f"\n!!! GAME CRASHED !!! See: {crash_log}")
        traceback.print_exception(exc_type, exc_value, exc_tb)
    sys.excepthook = _crash_handler

    # 初始化配置与资源管理器
    ConfigManager.get_instance()
    ResourceManager.get_instance().preload_all()

    game = Game()
    game.run()