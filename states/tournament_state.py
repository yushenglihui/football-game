"""锦标赛对阵表状态 — 显示 bracket 和开始比赛入口"""
import pygame
from states.base import GameState
from ui import draw_tournament_bracket
from tournament import TournamentManager
from sound_manager import SoundManager
from config_manager import ConfigManager


class TournamentState(GameState):
    def __init__(self, game):
        super().__init__(game)
        self._btn_start = None
        self._btn_menu = None
        self._btn_quit = None

    def enter(self):
        g = self.game
        if g.tournament is None:
            # 新建锦标赛
            player_idx = g.team_left_idx if g.team_left_idx is not None else None
            player_name = g.team_name_left if g.team_name_left else "玩家"
            g.tournament = TournamentManager(g, player_idx, player_name)
        g.in_tournament = True

    def handle_event(self, event):
        g = self.game
        sm = SoundManager.get_instance()

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            g.in_tournament = False
            g.tournament = None
            return "MENU"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            if self._btn_start and self._btn_start.collidepoint(mp):
                sm.play("menu_click")
                match = g.tournament.get_player_match()
                if match:
                    # 有比赛 — 正常开局
                    my_idx, opp_idx, opp_team = match
                    g.team_name_right = opp_team['name']
                    g.color_right = opp_team['color']
                    g.team_right_idx = g.tournament.get_team_logo_idx(opp_idx)
                    g.two_player = False
                    g.ai_difficulty = 'normal'
                    g.ai_personality = ConfigManager.get_instance().get("player_preferences.personality", "balanced")
                    g.reset_game()
                    return "PLAYING"
                elif g.tournament.is_finished():
                    # 比赛全部结束 → 颁奖
                    return "TOURNAMENT_AWARD"
                else:
                    # 玩家被淘汰但还有比赛 — 自动模拟剩余轮次
                    g.tournament._simulate_remaining()
                    return "TOURNAMENT_AWARD"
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
        self._btn_start, self._btn_menu = draw_tournament_bracket(
            screen, g.font_large, g.font_medium, g.font_small,
            g.tournament, g.team_logos, g.team_name_left, g.color_left)
