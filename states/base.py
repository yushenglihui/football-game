"""
GameState 抽象基类
定义所有游戏状态的接口契约
"""

from abc import ABC, abstractmethod
from typing import Optional


class GameState(ABC):
    """所有游戏状态的抽象基类"""

    def __init__(self, game):
        self.game = game  # 反向引用 Game 实例（共享数据上下文）

    def enter(self) -> None:
        """进入此状态时调用一次（替代 _was_in_menu 模式）"""
        pass

    def exit(self) -> None:
        """离开此状态时调用一次（清理资源）"""
        pass

    @abstractmethod
    def handle_event(self, event) -> Optional[str]:
        """处理 pygame 事件。返回要转换到的状态名，或 None"""
        pass

    @abstractmethod
    def update(self, dt: float) -> Optional[str]:
        """更新逻辑。返回要转换到的状态名，或 None"""
        pass

    @abstractmethod
    def render(self, screen) -> None:
        """绘制此状态的所有内容"""
        pass
