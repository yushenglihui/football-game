"""模式选择状态"""
import pygame
from states.base import GameState
from ui import draw_mode_select
from sound_manager import SoundManager


class ModeSelectState(GameState):
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "MENU"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            sm = SoundManager.get_instance()
            if self.game.btn_single.collidepoint(mp):
                sm.play("menu_click")
                self.game.two_player = False
                return "DIFFICULTY_SELECT"
            elif self.game.btn_multi.collidepoint(mp):
                sm.play("menu_click")
                self.game.two_player = True
                return "SETUP"
            elif self.game.btn_golden_goal.collidepoint(mp):
                sm.play("menu_click")
                return "GOLDEN_GOAL"
            elif self.game.btn_time_challenge.collidepoint(mp):
                sm.play("menu_click")
                return "TIME_CHALLENGE"
            elif self.game.btn_tournament.collidepoint(mp):
                sm.play("menu_click")
                return "TOURNAMENT"
            elif self.game.btn_back.collidepoint(mp):
                sm.play("menu_click")
                return "MENU"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        draw_mode_select(screen, self.game.font_large, self.game.font_medium,
                         self.game.font_small,
                         self.game.btn_single, self.game.btn_multi,
                         self.game.btn_back, self.game.two_player,
                         self.game.btn_golden_goal, self.game.btn_time_challenge,
                         self.game.btn_tournament)
