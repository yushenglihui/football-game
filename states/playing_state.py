"""比赛进行中状态 — 核心玩法"""
import pygame
from states.base import GameState
from ui import draw_hud, draw_goal_effect, draw_player_bars, draw_field
from constants import GOLD_TEAM


class PlayingState(GameState):
    def __init__(self, game):
        super().__init__(game)
        self.game_over = False

    def enter(self):
        self.game_over = False

    def handle_event(self, event):
        g = self.game
        # 回放中：任意键跳过
        if g.replay_system and g.replay_system.is_replaying:
            g.replay_system.handle_event(event)
            return None

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "PAUSED"
            elif event.key == pygame.K_r:
                self.game.reset_game()
                self.game_over = False
        return None

    def update(self, dt):
        g = self.game

        # 回放中：暂停游戏逻辑
        if g.replay_system and (g.replay_system.is_replaying or g.replay_system._pending_start):
            result = g.replay_system.update(dt)
            if result == "DONE":
                g.reset_round()
            return None

        if not self.game_over:
            g.update_game(dt)
            # 检查比赛时间是否结束
            if g.game_time >= g.max_time and g.goal_timer == 0:
                self.game_over = True
                return "GAME_STATS"
        return None

    def render(self, screen):
        g = self.game

        # 回放中：绘制冻结的场地 + 回放覆盖
        if g.replay_system and g.replay_system.is_replaying:
            draw_field(screen, goal_net_shake=0, theme=g._get_theme())
            g.goalkeeper_left.draw(screen)
            g.goalkeeper_right.draw(screen)
            g.replay_system.render(screen, g.font_large, g.font_small)
            return

        g.draw_game_screen()
        draw_hud(screen, g.font_medium, g.font_large,
                 g.score_left, g.score_right,
                 g.team_name_left, g.team_name_right,
                 g.color_left, g.color_right,
                 g.team_left_idx, g.team_right_idx, g.team_logos,
                 g.game_time, g.max_time)
        draw_goal_effect(screen, g.font_large, g.goal_timer, g.goal_text,
                         g.goal_pulse_scale, g.celebration_team, g.particles)
        if g.player1 and g.player2:
            draw_player_bars(screen, g.font_small, g.player1, g.player2,
                             g.team_name_left, g.team_name_right)
        if g._powerup_enabled:
            g._draw_powerup_indicators()
