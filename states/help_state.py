"""帮助界面状态"""
import pygame
from states.base import GameState
from ui import draw_help
from sound_manager import SoundManager


class HelpState(GameState):
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "MENU"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.game.btn_back_h.collidepoint(event.pos):
                SoundManager.get_instance().play("menu_click")
                return "MENU"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        draw_help(screen, self.game.font_large, self.game.font_medium,
                  self.game.font_small, self.game.btn_back_h)
