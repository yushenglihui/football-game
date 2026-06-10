"""暂停 - 更改 AI 难度状态"""
import pygame
from constants import AI_DIFFICULTY
from states.base import GameState
from ui import draw_pause_menu, draw_hud


class PausedDifficultyState(GameState):
    def handle_event(self, event):
        g = self.game
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "PAUSED"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            if g.btn_pause_easy.collidepoint(mp):
                g.ai_difficulty = 'easy'
                if g.player2 and hasattr(g.player2, 'difficulty_params'):
                    g.player2.difficulty_params = AI_DIFFICULTY['easy']
                return "PAUSED"
            elif g.btn_pause_normal.collidepoint(mp):
                g.ai_difficulty = 'normal'
                if g.player2 and hasattr(g.player2, 'difficulty_params'):
                    g.player2.difficulty_params = AI_DIFFICULTY['normal']
                return "PAUSED"
            elif g.btn_pause_hard.collidepoint(mp):
                g.ai_difficulty = 'hard'
                if g.player2 and hasattr(g.player2, 'difficulty_params'):
                    g.player2.difficulty_params = AI_DIFFICULTY['hard']
                return "PAUSED"
            elif g.btn_pause_diff_back.collidepoint(mp):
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
        draw_pause_menu(screen, g.font_large, g.font_medium, g.font_small,
                        btn_resume=g.btn_resume, btn_restart=g.btn_restart,
                        btn_change_diff=g.btn_change_diff,
                        btn_change_personality=g.btn_change_personality,
                        btn_save_game=g.btn_save_game,
                        btn_controls=g.btn_controls,
                        btn_quit_to_menu=g.btn_quit_to_menu,
                        ai_difficulty=g.ai_difficulty,
                        ai_personality=g.ai_personality,
                        two_player=g.two_player, show_difficulty=True,
                        btn_easy=g.btn_pause_easy, btn_normal=g.btn_pause_normal,
                        btn_hard=g.btn_pause_hard, btn_back=g.btn_pause_diff_back)
