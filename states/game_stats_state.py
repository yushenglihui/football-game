"""比赛统计/结算状态"""
import pygame
from states.base import GameState
from ui import draw_stats_screen


class GameStatsState(GameState):
    def __init__(self, game):
        super().__init__(game)
        self._btn_menu = None
        self._btn_restart = None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "MENU"
            elif event.key == pygame.K_r:
                self.game.reset_game()
                return "PLAYING"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            if self._btn_menu and self._btn_menu.collidepoint(mp):
                return "MENU"
            elif self._btn_restart and self._btn_restart.collidepoint(mp):
                self.game.reset_game()
                return "PLAYING"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        g.draw_game_screen()
        self._btn_menu, self._btn_restart = draw_stats_screen(
            screen, g.font_large, g.font_medium, g.font_small,
            g.player1, g.player2, g.score_left, g.score_right,
            g.team_name_left, g.team_name_right,
            g.color_left, g.color_right,
            g.team_left_idx, g.team_right_idx, g.team_logos,
            g.possession_time, g.btn_back_h, g.two_player)
