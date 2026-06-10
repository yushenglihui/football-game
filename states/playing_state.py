"""比赛进行中状态 — 核心玩法"""
import pygame
from states.base import GameState
from ui import draw_hud, draw_goal_effect, draw_player_bars, draw_field
from constants import GOLD_TEAM, SCREEN_WIDTH, SCREEN_HEIGHT


class PlayingState(GameState):
    def __init__(self, game):
        super().__init__(game)
        self.game_over = False
        self._restart_pending = False    # R 键确认标志
        self._restart_pending_timer = 0  # 确认倒计时（秒）

    def enter(self):
        self.game_over = False
        self._restart_pending = False

    def handle_event(self, event):
        g = self.game
        # 回放中：任意键跳过
        if g.replay_system and g.replay_system.is_replaying:
            g.replay_system.handle_event(event)
            return None

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._restart_pending = False
                if g.in_tournament:
                    return "TOURNAMENT"
                return "PAUSED"
            elif event.key == pygame.K_r:
                if self._restart_pending:
                    g.reset_game()
                    self.game_over = False
                    self._restart_pending = False
                else:
                    self._restart_pending = True
                    self._restart_pending_timer = 1.5  # 1.5秒内再次按R确认
        return None

    def update(self, dt):
        g = self.game

        # 回放中：暂停游戏逻辑
        if g.replay_system and (g.replay_system.is_replaying or g.replay_system._pending_start):
            result = g.replay_system.update(dt)
            if result == "DONE":
                g.reset_round()
            return None

        # 重启确认计时器
        if self._restart_pending:
            self._restart_pending_timer -= dt
            if self._restart_pending_timer <= 0:
                self._restart_pending = False

        if not self.game_over:
            g.update_game(dt)
            # 检查比赛时间是否结束
            if g.game_time >= g.max_time and g.goal_timer == 0:
                self.game_over = True
                # 自动存档
                from save_manager import SaveManager
                SaveManager.get_instance().autosave(g, g.training_manager, g.tournament)
                if g.in_tournament and g.tournament:
                    g.tournament.record_player_result(g.score_left, g.score_right)
                    return "TOURNAMENT_MATCH_END"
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
                             g.team_name_left, g.team_name_right,
                             ai_personality=g.ai_personality if not g.two_player else None)
        if g._powerup_enabled:
            g._draw_powerup_indicators()

        # 重启确认提示
        if self._restart_pending:
            hint = g.font_small.render("再次按 [R] 确认重新开始  |  [ESC] 取消", True, (255, 200, 50))
            hint_bg = pygame.Surface((hint.get_width() + 20, hint.get_height() + 10), pygame.SRCALPHA)
            hint_bg.fill((0, 0, 0, 160))
            hx = (SCREEN_WIDTH - hint_bg.get_width()) // 2
            hy = SCREEN_HEIGHT - 50
            screen.blit(hint_bg, (hx, hy))
            screen.blit(hint, (hx + 10, hy + 5))
