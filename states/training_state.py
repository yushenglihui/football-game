"""训练模式进行中状态 — 包装 TrainingManager"""
import pygame
from states.base import GameState


class TrainingState(GameState):
    def handle_event(self, event):
        # TrainingManager 通过 pygame.key.get_pressed() 处理输入，
        # 但 ESC 在 update_training 内部处理并设置 self.game.state="TRAINING_MENU"
        # 这通过 Game.state property setter → _pending_transition 工作
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "TRAINING_MENU"
        return None

    def update(self, dt):
        tm = self.game.training_manager
        tm.update_training(dt)
        # TrainingManager.end_training() 设置 self.game.state = "TRAINING_MENU"
        # 这通过属性设置器触发 pending transition，下一帧生效
        return None

    def render(self, screen):
        self.game.training_manager.draw_training(
            screen, self.game.font_medium, self.game.font_small)
