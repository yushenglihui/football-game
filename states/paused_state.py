"""暂停菜单状态"""
import pygame
from states.base import GameState
from ui import draw_pause_menu, draw_hud


class PausedState(GameState):
    def handle_event(self, event):
        g = self.game
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "PLAYING"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            if g.btn_resume.collidepoint(mp):
                return "PLAYING"
            elif g.btn_restart.collidepoint(mp):
                g.reset_game()
                return "PLAYING"
            elif g.btn_change_diff.collidepoint(mp):
                if not g.two_player:
                    return "PAUSED_DIFFICULTY"
            elif g.btn_change_personality.collidepoint(mp):
                if not g.two_player:
                    return "PAUSED_PERSONALITY"
            elif g.btn_save_game.collidepoint(mp):
                g.save_load_mode = 'save'
                g._previous_state = "PAUSED"
                return "SAVE_LOAD"
            elif g.btn_controls.collidepoint(mp):
                return "PAUSED_CONTROLS"
            elif g.btn_quit_to_menu.collidepoint(mp):
                return "MENU"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        g.draw_game_screen()
        if g._powerup_enabled:
            g._draw_powerup_indicators()
        draw_hud(screen, g.font_medium, g.font_large,
                 g.score_left, g.score_right,
                 g.team_name_left, g.team_name_right,
                 g.color_left, g.color_right,
                 g.team_left_idx, g.team_right_idx, g.team_logos,
                 g.game_time, g.max_time)
        draw_pause_menu(screen, g.font_large, g.font_medium, g.font_small,
                        g.btn_resume, g.btn_restart, g.btn_change_diff,
                        g.btn_change_personality, g.btn_save_game,
                        g.btn_controls, g.btn_quit_to_menu,
                        g.ai_difficulty, g.ai_personality, g.two_player)
