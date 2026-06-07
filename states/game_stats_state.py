"""比赛统计/结算状态"""
import pygame
from states.base import GameState
from ui import draw_stats_screen


class GameStatsState(GameState):
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "MENU"
            elif event.key == pygame.K_r:
                self.game.reset_game()
                return "PLAYING"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # 按钮在 render 中内联创建，这里用硬编码位置匹配
            mp = event.pos
            btn_w, btn_h = 180, 45
            from constants import CENTER_X, CENTER_Y
            btn_y = CENTER_Y + 520 // 2 - 70
            btn_spacing = 20
            btn_menu = pygame.Rect(CENTER_X - btn_w - btn_spacing // 2, btn_y, btn_w, btn_h)
            btn_restart = pygame.Rect(CENTER_X + btn_spacing // 2, btn_y, btn_w, btn_h)
            if btn_menu.collidepoint(mp):
                return "MENU"
            elif btn_restart.collidepoint(mp):
                self.game.reset_game()
                return "PLAYING"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        g.draw_game_screen()
        draw_stats_screen(screen, g.font_large, g.font_medium, g.font_small,
                          g.player1, g.player2, g.score_left, g.score_right,
                          g.team_name_left, g.team_name_right,
                          g.color_left, g.color_right,
                          g.team_left_idx, g.team_right_idx, g.team_logos,
                          g.possession_time, g.btn_back_h, g.two_player)
