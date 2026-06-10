"""
主菜单背景高光动画
独立运行 AI vs AI 模拟比赛，3倍速，自动检测精彩瞬间并触发慢动作特效
"""

import pygame
import math
import random
from constants import *
from ball import Ball
from player import AIPlayer
from goalkeeper import Goalkeeper
from ui import draw_field
from utils import Particle
from resources import ResourceManager


class MenuAnimation:
    """主菜单背景动画 — 独立的 AI vs AI 高光模拟"""

    def __init__(self):
        # === 独立的游戏对象（不干扰主游戏） ===
        self.ball = Ball()

        # 蓝队 AI — 左侧出发，攻击右门（attack_to_right=True）
        self.ai_blue = AIPlayer(
            CENTER_X - 220, CENTER_Y, BLUE_TEAM, 'left', None,
            difficulty='normal', attack_to_right=True
        )

        # 红队 AI — 右侧出发，攻击左门（默认行为）
        self.ai_red = AIPlayer(
            CENTER_X + 220, CENTER_Y, RED_TEAM, 'right', None,
            difficulty='normal', attack_to_right=False
        )

        # 守门员
        self.gk_blue = Goalkeeper(
            FIELD_LEFT + GOAL_WIDTH // 2, CENTER_Y, BLUE_TEAM, 'left'
        )
        self.gk_red = Goalkeeper(
            FIELD_RIGHT - GOAL_WIDTH // 2, CENTER_Y, RED_TEAM, 'right'
        )

        # === 渲染缓存 ===
        self.field_surface = None  # 场地只画一次，之后复用

        # === 粒子 ===
        self.particles = []

        # === 高光状态 ===
        self.highlight_timer = 0       # >0 表示高光慢动作进行中
        self._highlight_max_timer = 90 # 初始高光时长（用于动画进度计算）
        self.highlight_text = ""       # 高光文字（"GOAL!!!" 等）
        self.highlight_scale = 1.0     # 文字缩放动画

        # === 速度控制 ===
        self.base_speed = 3.0          # 3倍速模拟
        self.current_speed = 3.0

        # === 场景计时 ===
        self.scene_timer = 600         # ~10秒自动重置（60fps * 10s / 3x ≈ 200帧 → 用600便于调整）

        # === 高光检测追踪 ===
        self._prev_gk_saves_blue = 0
        self._prev_gk_saves_red = 0
        self._prev_ball_owner = None

        # === 暗色遮罩（缓存，只创建一次） ===
        self._dark_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self._dark_overlay.fill((0, 0, 0, 130))

    # ============================================================
    #  场地缓存
    # ============================================================

    def _cache_field(self):
        """预渲染场地到 Surface，只执行一次"""
        if self.field_surface is not None:
            return
        self.field_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        draw_field(self.field_surface, goal_net_shake=0)

    # ============================================================
    #  主更新循环
    # ============================================================

    def update(self, dt):
        """每帧更新 — 由 game.py 的 MENU 状态调用"""
        # 确保场地已缓存
        self._cache_field()

        # 高光慢动作期间减速
        if self.highlight_timer > 0:
            self.highlight_timer -= dt * 60
            self.highlight_scale = 1.0 + (self.highlight_timer / max(1, self._highlight_max_timer)) * 0.6
            if self.highlight_timer <= 0:
                self.highlight_timer = 0
                self._reset_scene()
                return
            sim_dt = dt * 0.3  # 30% 速度 = 慢动作
        else:
            sim_dt = dt * self.current_speed

        # === 更新 AI 球员 ===
        self.ai_blue.update_ai(self.ball, self.ai_red, sim_dt)
        self.ai_red.update_ai(self.ball, self.ai_blue, sim_dt)

        # === 两 AI 碰撞分离 ===
        dist = math.hypot(self.ai_blue.x - self.ai_red.x, self.ai_blue.y - self.ai_red.y)
        if dist < PLAYER_SIZE * 2:
            nx = (self.ai_red.x - self.ai_blue.x) / dist if dist > 0 else 1
            ny = (self.ai_red.y - self.ai_blue.y) / dist if dist > 0 else 0
            overlap = PLAYER_SIZE * 2 - dist
            if self.ai_blue.tackle_timer <= 0 and self.ai_red.tackle_timer <= 0:
                self.ai_blue.x -= nx * overlap * 0.5
                self.ai_blue.y -= ny * overlap * 0.5
                self.ai_red.x += nx * overlap * 0.5
                self.ai_red.y += ny * overlap * 0.5

        # === 更新守门员 ===
        self.gk_blue.update(self.ball, sim_dt)
        self.gk_red.update(self.ball, sim_dt)
        self.gk_blue.attempt_save(self.ball)
        self.gk_red.attempt_save(self.ball)

        # === 更新球 ===
        self.ball.update(sim_dt)

        # === 检查扑救 ===
        self.gk_blue.check_save(self.ball)
        self.gk_red.check_save(self.ball)

        # === 边界限制 AI 球员 ===
        self.ai_blue.x = max(FIELD_LEFT + PLAYER_SIZE, min(FIELD_RIGHT - PLAYER_SIZE, self.ai_blue.x))
        self.ai_blue.y = max(FIELD_TOP + PLAYER_SIZE, min(FIELD_BOTTOM - PLAYER_SIZE, self.ai_blue.y))
        self.ai_red.x = max(FIELD_LEFT + PLAYER_SIZE, min(FIELD_RIGHT - PLAYER_SIZE, self.ai_red.x))
        self.ai_red.y = max(FIELD_TOP + PLAYER_SIZE, min(FIELD_BOTTOM - PLAYER_SIZE, self.ai_red.y))

        # === 检测高光事件 ===
        self._check_highlights()

        # === 更新粒子 ===
        self.particles = [p for p in self.particles if p.life > 0]
        for p in self.particles:
            p.update()

        # === 场景计时器 ===
        self.scene_timer -= dt * 60
        if self.scene_timer <= 0 and self.highlight_timer == 0:
            self._reset_scene()

    # ============================================================
    #  高光检测
    # ============================================================

    def _check_highlights(self):
        """检测精彩瞬间"""
        # 高光进行中时不重复触发
        if self.highlight_timer > 0:
            return

        # --- 进球检测 ---
        goal = self.ball.check_goal()
        if goal == 'right':
            self._trigger_highlight(
                'goal', 'GOAL!!!  BLUE SCORES!',
                particle_count=30, timer=90
            )
            return
        elif goal == 'left':
            self._trigger_highlight(
                'goal', 'GOAL!!!  RED SCORES!',
                particle_count=30, timer=90
            )
            return

        # --- 扑救检测 ---
        saves_blue = self.gk_blue.stats.get('saves', 0)
        if saves_blue > self._prev_gk_saves_blue:
            self._prev_gk_saves_blue = saves_blue
            self._trigger_highlight(
                'save', 'GREAT SAVE!',
                particle_count=15, timer=60
            )
            return

        saves_red = self.gk_red.stats.get('saves', 0)
        if saves_red > self._prev_gk_saves_red:
            self._prev_gk_saves_red = saves_red
            self._trigger_highlight(
                'save', 'GREAT SAVE!',
                particle_count=15, timer=60
            )
            return

        # --- 抢断检测（球权在两名 AI 之间转移） ---
        current_owner = self.ball.owner
        if (current_owner is not None and self._prev_ball_owner is not None
                and current_owner != self._prev_ball_owner):
            self._trigger_highlight(
                'tackle', 'TACKLE!',
                particle_count=8, timer=30
            )
        self._prev_ball_owner = current_owner

    # ============================================================
    #  高光触发
    # ============================================================

    def _trigger_highlight(self, event_type, text, particle_count=20, timer=90):
        """触发高光慢动作 + 粒子爆发"""
        self.highlight_timer = timer
        self._highlight_max_timer = timer
        self.highlight_text = text
        self.highlight_scale = 1.6

        # 粒子爆发
        if event_type == 'goal':
            color = GOLD_TEAM
        elif event_type == 'save':
            color = WHITE
        else:
            color = YELLOW_NEON

        for _ in range(particle_count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(3, 10)
            self.particles.append(Particle(
                CENTER_X, CENTER_Y, color,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                random.randint(25, 55),
                random.randint(2, 7)
            ))

    # ============================================================
    #  场景重置
    # ============================================================

    def reset_scene(self):
        """公开接口：重置场景 — 所有对象回到开球位置"""
        self._reset_scene()

    def _reset_scene(self):
        """内部：重置场景"""
        self.ball.reset()

        self.ai_blue.x = CENTER_X - 220
        self.ai_blue.y = CENTER_Y
        self.ai_blue.vx = 0.0
        self.ai_blue.vy = 0.0
        self.ai_blue.facing = 0.0  # 面向右
        self.ai_blue.stamina = 100
        self.ai_blue.stun_timer = 0
        self.ai_blue.tackle_timer = 0
        self.ai_blue.tackle_cooldown = 0
        self.ai_blue.is_charging = False
        self.ai_blue.charge_power = 0.0
        self.ai_blue.render_offset_y = 0.0

        self.ai_red.x = CENTER_X + 220
        self.ai_red.y = CENTER_Y
        self.ai_red.vx = 0.0
        self.ai_red.vy = 0.0
        self.ai_red.facing = math.pi  # 面向左
        self.ai_red.stamina = 100
        self.ai_red.stun_timer = 0
        self.ai_red.tackle_timer = 0
        self.ai_red.tackle_cooldown = 0
        self.ai_red.is_charging = False
        self.ai_red.charge_power = 0.0
        self.ai_red.render_offset_y = 0.0

        # 保存旧场景的扑救数（在 reset 之前），避免重置后第一次扑救误判高光
        self._prev_gk_saves_blue = self.gk_blue.stats.get('saves', 0)
        self._prev_gk_saves_red = self.gk_red.stats.get('saves', 0)
        self.gk_blue.reset()
        self.gk_red.reset()

        self.highlight_timer = 0
        self.highlight_text = ""
        self.highlight_scale = 1.0
        self.current_speed = self.base_speed
        self.scene_timer = 600 + random.randint(-120, 120)

        self.particles.clear()
        self._prev_ball_owner = None

    # ============================================================
    #  渲染
    # ============================================================

    def render(self, screen):
        """绘制完整动画到 screen"""
        # Layer 0: 场地（缓存）
        if self.field_surface is None:
            self._cache_field()
        screen.blit(self.field_surface, (0, 0))

        # Layer 1: 守门员
        self.gk_blue.draw(screen)
        self.gk_red.draw(screen)

        # Layer 2: 球
        self.ball.draw(screen)

        # Layer 3: 球员
        self.ai_blue.draw(screen)
        self.ai_red.draw(screen)

        # Layer 4: 粒子
        for p in self.particles:
            p.draw(screen)

        # Layer 5: 高光文字
        if self.highlight_timer > 0 and self.highlight_text:
            self._draw_highlight_text(screen)

    def _draw_highlight_text(self, screen):
        """绘制高光文字（带缩放和透明度）"""
        res = ResourceManager.get_instance()
        font = res.get_font("impact", 100)

        progress = 1.0 - (self.highlight_timer / max(1, self._highlight_max_timer))
        alpha = int(255 * max(0.2, 1.0 - progress * 0.6))

        # 发光层
        glow_surf = font.render(self.highlight_text, True, (255, 100, 0))
        glow_surf.set_alpha(alpha // 2)
        glow_rect = glow_surf.get_rect(center=(CENTER_X, CENTER_Y - 60))
        for offset in range(3):
            screen.blit(glow_surf, (glow_rect.x - offset, glow_rect.y - offset))
            screen.blit(glow_surf, (glow_rect.x + offset, glow_rect.y + offset))

        # 主文字
        text_surf = font.render(self.highlight_text, True, GOLD_TEAM)
        text_surf.set_alpha(alpha)

        # 缩放
        scaled_w = int(text_surf.get_width() * self.highlight_scale)
        scaled_h = int(text_surf.get_height() * self.highlight_scale)
        scaled = pygame.transform.scale(text_surf, (scaled_w, scaled_h))
        scaled_rect = scaled.get_rect(center=(CENTER_X, CENTER_Y - 60))
        screen.blit(scaled, scaled_rect)

    def get_dark_overlay(self):
        """返回暗色遮罩 Surface — 保证菜单文字在动画上可读"""
        return self._dark_overlay
