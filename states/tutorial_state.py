"""新手教程状态 — 交互式逐步教学"""
import pygame
from states.base import GameState
from tutorial import TutorialManager
from sound_manager import SoundManager


class TutorialState(GameState):
    """教程状态：管理教程流程的事件分发和渲染"""

    def enter(self):
        """初始化教程管理器"""
        self.tutorial = TutorialManager(self.game)
        self.fonts = {
            'font_large': self.game.font_large,
            'font_medium': self.game.font_medium,
            'font_small': self.game.font_small,
        }

    def exit(self):
        """清理教程资源"""
        self.tutorial = None

    def handle_event(self, event):
        sm = SoundManager.get_instance()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                sm.play("menu_click")
                return "MENU"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos

            # 跳过按钮
            if hasattr(self.tutorial, '_skip_btn_rect'):
                if self.tutorial._skip_btn_rect.collidepoint(mp):
                    sm.play("menu_click")
                    if self.tutorial.current_step < self.tutorial.num_steps - 1:
                        self.tutorial._advance_step()
                    else:
                        return "MENU"
                    return None

            # 总结页按钮
            if self.tutorial.current_step == 6:
                if hasattr(self.tutorial, '_play_btn_rect'):
                    if self.tutorial._play_btn_rect.collidepoint(mp):
                        sm.play("menu_click")
                        return "SETUP"
                if hasattr(self.tutorial, '_menu_btn_rect'):
                    if self.tutorial._menu_btn_rect.collidepoint(mp):
                        sm.play("menu_click")
                        return "MENU"

        return None

    def update(self, dt):
        self.tutorial.update(dt)
        return None

    def render(self, screen):
        self.tutorial.draw(screen, self.fonts)
