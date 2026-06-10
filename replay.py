"""
进球回放系统模块
记录最近 120 帧比赛状态，进球后触发 3 秒慢动作回放
"""

import pygame
import math
from collections import deque, namedtuple
from constants import *

# 回放帧数据结构
ReplayFrame = namedtuple('ReplayFrame', [
    'ball_x', 'ball_y', 'ball_vx', 'ball_vy',
    'p1_x', 'p1_y', 'p1_facing',
    'p2_x', 'p2_y', 'p2_facing',
    'gk_left_y', 'gk_right_y',
])


class ReplaySystem:
    """进球回放系统"""

    BUFFER_SIZE = 120            # 录制 120 帧（@60fps = 2 秒）
    REPLAY_FRAMES = 180          # 回放 180 帧（@20fps ≈ 3 秒慢动作）
    PLAYBACK_FPS = 20            # 回放帧率

    def __init__(self, game):
        self.game = game
        self.buffer = deque(maxlen=self.BUFFER_SIZE)
        self.is_replaying = False
        self.replay_index = 0
        self.replay_timer = 0
        self.skip_requested = False
        self._pending_start = False  # 进球后等待慢镜+庆祝结束再开始回放
        self._wait_frames = 0
        self._frame_since_playback = 0.0

    def record_frame(self):
        """每帧录制当前比赛状态"""
        g = self.game
        if g.player1 is None or g.player2 is None:
            return
        frame = ReplayFrame(
            ball_x=g.ball.x, ball_y=g.ball.y,
            ball_vx=g.ball.vx, ball_vy=g.ball.vy,
            p1_x=g.player1.x, p1_y=g.player1.y,
            p1_facing=g.player1.facing,
            p2_x=g.player2.x, p2_y=g.player2.y,
            p2_facing=g.player2.facing,
            gk_left_y=g.goalkeeper_left.y,
            gk_right_y=g.goalkeeper_right.y,
        )
        self.buffer.append(frame)

    def trigger_replay(self):
        """进球时调用 — 标记待回放"""
        if len(self.buffer) < 10:
            return  # 缓冲太少，不触发回放
        self._pending_start = True
        self._wait_frames = 0

    def start_replay(self):
        """实际开始回放"""
        self.is_replaying = True
        self.replay_index = 0
        self.replay_timer = self.REPLAY_FRAMES
        self.skip_requested = False
        self._pending_start = False
        self._frame_since_playback = 0.0

    def update(self, dt):
        """更新回放状态 — 返回 "DONE" 或 None"""
        if self._pending_start:
            self._wait_frames += dt * 60
            # 等慢动作 (~1s) + 庆祝 (~1.7s) ≈ 2.7s 后开始回放
            if self._wait_frames >= 160:
                self.start_replay()
            return None

        if not self.is_replaying:
            return None

        self.replay_timer -= dt * 60
        self._frame_since_playback += dt

        # 每 1/PLAYBACK_FPS 秒前进一帧
        frame_interval = 1.0 / self.PLAYBACK_FPS
        while self._frame_since_playback >= frame_interval:
            self._frame_since_playback -= frame_interval
            self.replay_index += 1

        if self.replay_timer <= 0 or self.skip_requested:
            self.is_replaying = False
            self._pending_start = False
            return "DONE"

        return None

    def handle_event(self, event):
        """处理回放中的输入事件"""
        if not self.is_replaying:
            return
        if event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
            self.skip_requested = True

    def get_current_frame(self):
        """获取当前回放帧"""
        buf_len = len(self.buffer)
        if self.replay_index >= buf_len:
            self.replay_index = buf_len - 1
        if self.replay_index < 0:
            self.replay_index = 0
        # deque 支持直接索引，无需转 list
        try:
            return self.buffer[self.replay_index]
        except IndexError:
            return None

    def render(self, screen, font_large, font_small):
        """绘制回放画面"""
        if not self.is_replaying:
            return

        buf_len = len(self.buffer)
        if self.replay_index >= buf_len:
            return

        frame = self.get_current_frame()
        if frame is None:
            return

        # 绘制幽灵球员（半透明圆圈在回放位置）
        player_alpha = 120

        # 左侧球员幽灵
        p1_surf = pygame.Surface((PLAYER_SIZE * 2, PLAYER_SIZE * 2), pygame.SRCALPHA)
        pygame.draw.circle(p1_surf, (*self.game.color_left, player_alpha),
                          (PLAYER_SIZE, PLAYER_SIZE), PLAYER_SIZE)
        screen.blit(p1_surf, (int(frame.p1_x) - PLAYER_SIZE, int(frame.p1_y) - PLAYER_SIZE))

        # 右侧球员幽灵
        p2_surf = pygame.Surface((PLAYER_SIZE * 2, PLAYER_SIZE * 2), pygame.SRCALPHA)
        col_r = self.game.color_right
        pygame.draw.circle(p2_surf, (*col_r, player_alpha),
                          (PLAYER_SIZE, PLAYER_SIZE), PLAYER_SIZE)
        screen.blit(p2_surf, (int(frame.p2_x) - PLAYER_SIZE, int(frame.p2_y) - PLAYER_SIZE))

        # 球幽灵（带拖尾）
        ball_surf = pygame.Surface((BALL_SIZE * 2, BALL_SIZE * 2), pygame.SRCALPHA)
        pygame.draw.circle(ball_surf, (255, 255, 255, 180),
                          (BALL_SIZE, BALL_SIZE), BALL_SIZE)
        screen.blit(ball_surf, (int(frame.ball_x) - BALL_SIZE, int(frame.ball_y) - BALL_SIZE))

        # 球轨迹（显示前几帧的球位置）— 直接使用 deque 的 O(1) 索引
        for offset in range(1, min(6, self.replay_index)):
            past_idx = max(0, self.replay_index - offset * 3)
            if past_idx < buf_len:
                past_frame = self.buffer[past_idx]  # deque 支持索引访问
                alpha = int(60 * (1 - offset / 6))
                s = pygame.Surface((BALL_SIZE * 2, BALL_SIZE * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (255, 255, 255, alpha),
                                  (BALL_SIZE, BALL_SIZE), int(BALL_SIZE * 0.8))
                screen.blit(s, (int(past_frame.ball_x) - BALL_SIZE,
                               int(past_frame.ball_y) - BALL_SIZE))

        # "REPLAY" 文字覆盖
        replay_text = font_large.render("◀ REPLAY ▶", True, GOLD_TEAM)
        replay_rect = replay_text.get_rect(center=(CENTER_X, 40))
        # 发光背景
        bg_w = replay_rect.width + 40
        bg_h = replay_rect.height + 20
        bg = pygame.Surface((bg_w, bg_h), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 140))
        screen.blit(bg, (replay_rect.x - 20, replay_rect.y - 10))
        screen.blit(replay_text, replay_rect)

        # 跳过提示
        skip_text = font_small.render("按任意键跳过", True, SILVER_TEAM)
        skip_rect = skip_text.get_rect(center=(CENTER_X, SCREEN_HEIGHT - 25))
        screen.blit(skip_text, skip_rect)
