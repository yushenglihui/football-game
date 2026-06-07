"""暂停 - 键位说明状态"""
import pygame
from states.base import GameState
from ui import draw_help, draw_hud


class PausedControlsState(GameState):
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "PAUSED"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.game.btn_back_h.collidepoint(event.pos):
                return "PAUSED"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        g.draw_game_screen()
        draw_hud(screen, g.font_medium, g.font_large,
                 g.score_left, g.score_right,
                 g.team_name_left, g.team_name_right,
                 g.color_left, g.color_right,
                 g.team_left_idx, g.team_right_idx, g.team_logos,
                 g.game_time, g.max_time)
        draw_help(screen, g.font_large, g.font_medium, g.font_small, g.btn_back_h)
