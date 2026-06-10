"""锦标赛单场比赛结束状态 — 显示比分 + 晋级提示"""
import pygame
from states.base import GameState
from ui import draw_tournament_match_end
from sound_manager import SoundManager


class TournamentMatchEndState(GameState):
    def __init__(self, game):
        super().__init__(game)
        self._btn_next = None
        self._btn_menu = None

    def handle_event(self, event):
        g = self.game
        sm = SoundManager.get_instance()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                g.in_tournament = False
                g.tournament = None
                return "MENU"
            elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                if g.tournament and g.tournament.is_finished():
                    return "TOURNAMENT_AWARD"
                return "TOURNAMENT"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            if self._btn_next and self._btn_next.collidepoint(mp):
                sm.play("menu_click")
                if g.tournament and g.tournament.is_finished():
                    return "TOURNAMENT_AWARD"
                return "TOURNAMENT"
            elif self._btn_menu and self._btn_menu.collidepoint(mp):
                sm.play("menu_click")
                g.in_tournament = False
                g.tournament = None
                return "MENU"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        tm = g.tournament
        if tm is None:
            return
        self._btn_next, self._btn_menu = draw_tournament_match_end(
            screen, g.font_large, g.font_medium, g.font_small,
            g.score_left, g.score_right,
            g.team_name_left, g.team_name_right,
            g.color_left, g.color_right,
            tm.get_match_status_text(),
            tm.is_finished())
