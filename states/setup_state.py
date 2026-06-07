"""球队配置状态 — 队名输入、队徽选择、颜色选择"""
import pygame
import random
from states.base import GameState
from ui import draw_setup_screen
from constants import TEAMS_DATA


class SetupState(GameState):
    def enter(self):
        self.game.active_input_box = 1

    def handle_event(self, event):
        g = self.game

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if g.two_player:
                    return "MODE_SELECT"
                else:
                    return "DIFFICULTY_SELECT"
            if g.active_input_box == 1:
                if event.key == pygame.K_BACKSPACE:
                    g.team_name_left = g.team_name_left[:-1]
                elif len(g.team_name_left) < 11:
                    g.team_name_left += event.unicode
            elif g.active_input_box == 2:
                if event.key == pygame.K_BACKSPACE:
                    g.team_name_right = g.team_name_right[:-1]
                elif len(g.team_name_right) < 11:
                    g.team_name_right += event.unicode

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            if g.rect_input_l.collidepoint(mp):
                g.active_input_box = 1
            elif g.rect_input_r.collidepoint(mp):
                g.active_input_box = 2
            else:
                return self._handle_setup_click(mp)
        return None

    def _handle_setup_click(self, mp):
        g = self.game

        if g.show_team_picker is not None:
            if g.close_picker_btn.collidepoint(mp):
                g.show_team_picker = None
            elif g.clear_pick_btn.collidepoint(mp):
                if g.show_team_picker == "left":
                    g.team_left_idx = None
                else:
                    g.team_right_idx = None
                g.show_team_picker = None
            else:
                for rect, idx in g.team_pick_rects:
                    if rect.collidepoint(mp):
                        if g.show_team_picker == "left":
                            g.team_left_idx = idx
                            g.team_name_left = TEAMS_DATA[idx]['name']
                            g.color_left = TEAMS_DATA[idx]['color']
                        else:
                            g.team_right_idx = idx
                            g.team_name_right = TEAMS_DATA[idx]['name']
                            g.color_right = TEAMS_DATA[idx]['color']
                        g.show_team_picker = None
        else:
            if g.logo_btn_l.collidepoint(mp):
                g.show_team_picker = "left"
            elif g.logo_btn_r.collidepoint(mp):
                g.show_team_picker = "right"
            elif g.random_btn_l.collidepoint(mp):
                idx = random.randint(0, len(TEAMS_DATA) - 1)
                g.team_left_idx = idx
                g.team_name_left = TEAMS_DATA[idx]['name']
                g.color_left = TEAMS_DATA[idx]['color']
            elif g.random_btn_r.collidepoint(mp):
                idx = random.randint(0, len(TEAMS_DATA) - 1)
                g.team_right_idx = idx
                g.team_name_right = TEAMS_DATA[idx]['name']
                g.color_right = TEAMS_DATA[idx]['color']
            for rect, col in g.color_rects_l:
                if rect.collidepoint(mp):
                    g.color_left = col
                    g.team_left_idx = None
            for rect, col in g.color_rects_r:
                if rect.collidepoint(mp):
                    g.color_right = col
                    g.team_right_idx = None
            # 导航
            if g.btn_back_setup.collidepoint(mp):
                if g.two_player:
                    return "MODE_SELECT"
                else:
                    return "DIFFICULTY_SELECT"
            elif g.btn_enter_game.collidepoint(mp):
                return "THEME_SELECT"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        draw_setup_screen(screen, g.font_large, g.font_medium, g.font_small,
                          g.team_name_left, g.team_name_right,
                          g.color_left, g.color_right,
                          g.team_left_idx, g.team_right_idx,
                          g.team_logos, g.team_logos_real,
                          g.two_player, g.ai_difficulty,
                          g.box_l, g.box_r, g.logo_btn_l, g.logo_btn_r,
                          g.rect_input_l, g.rect_input_r,
                          g.color_rects_l, g.color_rects_r,
                          g.random_btn_l, g.random_btn_r,
                          g.btn_back_setup, g.btn_enter_game,
                          g.active_input_box,
                          g.show_team_picker, g.team_pick_rects,
                          g.close_picker_btn, g.clear_pick_btn, g.custom_logo_btn)
