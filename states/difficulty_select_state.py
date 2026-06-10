"""AI 难度选择状态"""
import pygame
from states.base import GameState
from ui import draw_difficulty_select
from sound_manager import SoundManager


class DifficultySelectState(GameState):
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "MODE_SELECT"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            sm = SoundManager.get_instance()
            if self.game.btn_easy.collidepoint(mp):
                sm.play("menu_click")
                self.game.ai_difficulty = 'easy'
                return "SETUP"
            elif self.game.btn_normal.collidepoint(mp):
                sm.play("menu_click")
                self.game.ai_difficulty = 'normal'
                return "SETUP"
            elif self.game.btn_hard.collidepoint(mp):
                sm.play("menu_click")
                self.game.ai_difficulty = 'hard'
                return "SETUP"
            elif self.game.btn_back_diff.collidepoint(mp):
                sm.play("menu_click")
                return "MODE_SELECT"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        draw_difficulty_select(screen, self.game.font_large, self.game.font_medium,
                               self.game.font_small, self.game.btn_easy, self.game.btn_normal,
                               self.game.btn_hard, self.game.btn_back_diff)
