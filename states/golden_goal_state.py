"""金球制胜模式状态 — 1v1 突然死亡"""
import pygame
from states.base import GameState
from ui import draw_hud, draw_goal_effect, draw_field, draw_player_bars
from constants import GOLDEN_GOAL_TIME, GOLD_TEAM


class GoldenGoalState(GameState):
    def __init__(self, game):
        super().__init__(game)
        self.game_over = False

    def enter(self):
        g = self.game
        g.start_golden_goal()
        self.game_over = False

    def handle_event(self, event):
        g = self.game
        # 回放中：任意键跳过
        if g.replay_system and g.replay_system.is_replaying:
            g.replay_system.handle_event(event)
            return None

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "MENU"

        if self.game_over and g.goal_timer <= 0:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "MENU"
                elif event.key == pygame.K_r:
                    return "GOLDEN_GOAL"
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mp = event.pos
                if hasattr(g, '_gg_menu_btn') and g._gg_menu_btn.collidepoint(mp):
                    return "MENU"
                if hasattr(g, '_gg_retry_btn') and g._gg_retry_btn.collidepoint(mp):
                    return "GOLDEN_GOAL"
        return None

    def update(self, dt):
        g = self.game

        # 回放中
        if g.replay_system and (g.replay_system.is_replaying or g.replay_system._pending_start):
            result = g.replay_system.update(dt)
            if result == "DONE":
                g.reset_round()
            return None

        if not self.game_over:
            g.update_game(dt)
            g.golden_goal_time_left -= dt
            if g.goal_timer > 0:
                self.game_over = True
            elif g.golden_goal_time_left <= 0:
                self.game_over = True
        else:
            # 比赛结束后继续倒计时 goal_timer，确保结算画面能正常显示
            if g.goal_timer > 0:
                g.goal_timer -= dt
                if g.goal_timer <= 0:
                    g.goal_timer = 0
                    g.reset_round()
        return None

    def render(self, screen):
        g = self.game

        # 回放中
        if g.replay_system and g.replay_system.is_replaying:
            draw_field(screen, goal_net_shake=0, theme=g._get_theme())
            g.goalkeeper_left.draw(screen)
            g.goalkeeper_right.draw(screen)
            g.replay_system.render(screen, g.font_large, g.font_small)
            return

        g.draw_game_screen()
        # 金球模式：draw_hud 使用 elapsed_time 计算剩余时间，因此需传入已过时间
        elapsed = max(0, GOLDEN_GOAL_TIME - g.golden_goal_time_left)
        draw_hud(screen, g.font_medium, g.font_large,
                 g.score_left, g.score_right,
                 g.team_name_left, g.team_name_right,
                 g.color_left, g.color_right,
                 g.team_left_idx, g.team_right_idx, g.team_logos,
                 elapsed, GOLDEN_GOAL_TIME)
        draw_goal_effect(screen, g.font_large, g.goal_timer, g.goal_text,
                         g.goal_pulse_scale, g.celebration_team, g.particles)
        g._draw_golden_goal_overlay()
        if g.player1 and g.player2:
            draw_player_bars(screen, g.font_small, g.player1, g.player2,
                             g.team_name_left, g.team_name_right)
        if g._powerup_enabled:
            g._draw_powerup_indicators()

        # 比赛结束 → 显示结果面板
        if self.game_over and g.goal_timer <= 0:
            g._draw_golden_goal_result()
