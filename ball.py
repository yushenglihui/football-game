"""
球类模块
包含 Ball 类的定义
"""

import pygame
import math
from collections import deque
from constants import *

# 球出界后允许飞出的最大距离（防止球无限飞出屏幕）
_OUT_OF_BOUNDS_MARGIN = 50


class Ball:
    """足球类"""
    def __init__(self):
        self.reset()

    def reset(self):
        """重置球的位置"""
        self.x = float(CENTER_X)
        self.y = float(CENTER_Y)
        self.vx = 0.0
        self.vy = 0.0
        self.trail = deque(maxlen=15)
        self.owner = None
        self.last_shot_power = 0.0
        self.deflect_timer = 0  # GK扑救后短暂无敌帧，防止球在门前乒乓反弹
        # 道具效果标记
        self.super_shot_active = False   # 超级射门激活
        self.invisible_active = False    # 隐身球激活
        # 场地/天气物理修饰符
        self.bounce_mult = 1.0           # 反弹系数（场地主题修改）
        self.friction_mult = 1.0         # 摩擦系数（天气/场地修改）
        self.shot_origin_x = None        # 射门起始位置 X（距离衰减原点）
        self.shot_origin_y = None        # 射门起始位置 Y
        self._spin_visual_angle = 0.0  # 旋转视觉角度
        self.spin = 0.0                 # 旋转值（-1~1），正=顺时针/右下弧，负=逆时针/左上弧

    def update(self, dt=1/60):
        """更新球的位置"""
        if self.deflect_timer > 0:
            self.deflect_timer -= dt * 60

        if self.owner is not None:
            self.vx = 0
            self.vy = 0
            self.x = self.owner.x + math.cos(self.owner.facing) * DRIBBLE_DIST
            self.y = self.owner.y + math.sin(self.owner.facing) * DRIBBLE_DIST
        else:
            self.x += self.vx
            self.y += self.vy

            # 摩擦在移动后施加（更符合物理直觉），带安全上限防止球加速
            effective_friction = min(0.999, BALL_FRICTION * self.friction_mult)
            # 帧率无关：pow(friction, dt*60) 确保 60fps 时行为不变
            friction_per_frame = pow(effective_friction, dt * 60)
            self.vx *= friction_per_frame
            self.vy *= friction_per_frame

            # 距离衰减：球飞行越远，减速越明显（帧率无关）
            if self.shot_origin_x is not None:
                dx = self.x - self.shot_origin_x
                dy = self.y - self.shot_origin_y
                dist = math.hypot(dx, dy)
                decay = 1.0 / (1.0 + dist * 0.00035)
                # 帧率无关：pow(decay, dt*60) 确保不同帧率下行为一致
                decay_per_frame = pow(decay, dt * 60)
                self.vx *= decay_per_frame
                self.vy *= decay_per_frame

            # 马格努斯效应：旋转产生垂直于速度方向的力
            if self.spin != 0.0:
                speed_before_magnus = math.hypot(self.vx, self.vy)
                if speed_before_magnus > 0.5:
                    # 垂直于速度方向的单位向量
                    perp_x = -self.vy / speed_before_magnus
                    perp_y = self.vx / speed_before_magnus
                    magnus_force = self.spin * SPIN_FACTOR * speed_before_magnus
                    self.vx += perp_x * magnus_force
                    self.vy += perp_y * magnus_force
                self.spin *= SPIN_DECAY
                if abs(self.spin) < 0.001:
                    self.spin = 0.0

            speed = math.hypot(self.vx, self.vy)
            if speed > BALL_MAX_SPEED:
                ratio = BALL_MAX_SPEED / speed
                self.vx *= ratio
                self.vy *= ratio

            # 碰撞边界反弹（球门区域除外）
            # 左右边界：如果在球门Y范围内，允许球穿过（进球检测会处理）
            if self.y < GOAL_TOP or self.y > GOAL_BOTTOM:
                # 不在球门Y范围内，正常反弹
                if self.x < FIELD_LEFT + BALL_SIZE:
                    self.x = FIELD_LEFT + BALL_SIZE
                    self.vx = -self.vx * 0.55 * self.bounce_mult
                if self.x > FIELD_RIGHT - BALL_SIZE:
                    self.x = FIELD_RIGHT - BALL_SIZE
                    self.vx = -self.vx * 0.55 * self.bounce_mult
            else:
                # 在球门Y范围内，允许球穿过左右边界进入球门
                # 但限制球不会无限飞出去
                if self.x < FIELD_LEFT - GOAL_WIDTH - _OUT_OF_BOUNDS_MARGIN:
                    self.x = FIELD_LEFT - GOAL_WIDTH - _OUT_OF_BOUNDS_MARGIN
                    self.vx = -self.vx * 0.55 * self.bounce_mult
                if self.x > FIELD_RIGHT + GOAL_WIDTH + _OUT_OF_BOUNDS_MARGIN:
                    self.x = FIELD_RIGHT + GOAL_WIDTH + _OUT_OF_BOUNDS_MARGIN
                    self.vx = -self.vx * 0.55 * self.bounce_mult

            # 上下边界始终反弹
            if self.y < FIELD_TOP + BALL_SIZE:
                self.y = FIELD_TOP + BALL_SIZE
                self.vy = -self.vy * 0.55 * self.bounce_mult
            if self.y > FIELD_BOTTOM - BALL_SIZE:
                self.y = FIELD_BOTTOM - BALL_SIZE
                self.vy = -self.vy * 0.55 * self.bounce_mult

            # 记录轨迹（deque 自动保持最大15个点）
            self.trail.append((self.x, self.y))

    def check_goal(self):
        """检查是否进球，返回 'left', 'right' 或 None

        注意：仅当球未被任何球员控球时才检测进球，
        避免球员带球走入自家球门时意外触发进球。
        """
        if self.owner is not None:
            return None
        # 球门区域：左右球门在场地外侧
        # 左球门：x 从 FIELD_LEFT-GOAL_WIDTH 到 FIELD_LEFT，y 从 GOAL_TOP 到 GOAL_BOTTOM
        # 右球门：x 从 FIELD_RIGHT 到 FIELD_RIGHT+GOAL_WIDTH，y 从 GOAL_TOP 到 GOAL_BOTTOM
        if GOAL_TOP <= self.y <= GOAL_BOTTOM:
            if FIELD_LEFT - GOAL_WIDTH <= self.x <= FIELD_LEFT:
                return 'left'  # 球进入左球门 -> 右侧球队得分
            elif FIELD_RIGHT <= self.x <= FIELD_RIGHT + GOAL_WIDTH:
                return 'right'  # 球进入右球门 -> 左侧球队得分
        return None

    def draw(self, screen):
        """绘制球"""
        # 隐身球效果：降低整体透明度
        ball_alpha = 60 if self.invisible_active else 255
        flame_on = self.super_shot_active and self.owner is None

        # 超级射门火焰拖尾
        if flame_on and len(self.trail) > 1:
            for i, (tx, ty) in enumerate(self.trail):
                alpha = int(100 * (i / len(self.trail)))
                # 火焰颜色：从橙到黄
                r = 255
                g = int(150 * (i / len(self.trail)))
                b = 0
                s = pygame.Surface((BALL_SIZE * 3, BALL_SIZE * 3), pygame.SRCALPHA)
                pygame.draw.circle(s, (r, g, b, alpha), (int(BALL_SIZE * 1.5), int(BALL_SIZE * 1.5)),
                                 int(BALL_SIZE * (0.6 + 0.4 * i / len(self.trail))))
                screen.blit(s, (int(tx) - int(BALL_SIZE * 1.5), int(ty) - int(BALL_SIZE * 1.5)))

        # 绘制普通轨迹
        if len(self.trail) > 1:
            for i, (tx, ty) in enumerate(self.trail):
                alpha = int(80 * (i / len(self.trail)) * (ball_alpha / 255))
                s = pygame.Surface((BALL_SIZE * 2, BALL_SIZE * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (255, 255, 255, alpha), (BALL_SIZE, BALL_SIZE), int(BALL_SIZE * 0.6))
                screen.blit(s, (int(tx) - BALL_SIZE, int(ty) - BALL_SIZE))

        # 绘制球本身
        if ball_alpha > 0:
            ball_color = (*WHITE, ball_alpha)
            outline_color = (*(200, 200, 200), ball_alpha)
            ball_surf = pygame.Surface((BALL_SIZE * 2, BALL_SIZE * 2), pygame.SRCALPHA)
            pygame.draw.circle(ball_surf, ball_color, (BALL_SIZE, BALL_SIZE), BALL_SIZE)
            pygame.draw.circle(ball_surf, outline_color, (BALL_SIZE, BALL_SIZE), BALL_SIZE, 2)

            # 旋转指示器：球面上的弧线显示旋转方向和强度
            if abs(self.spin) > 0.05 and self.owner is None:
                # 旋转视觉角度随时间累积
                self._spin_visual_angle += self.spin * 0.5
                # 绘制2条短弧线表示旋转
                for i in range(2):
                    angle = self._spin_visual_angle + i * math.pi
                    start_angle = angle - 0.4
                    end_angle = angle + 0.4
                    # 使用小线段模拟弧线
                    steps = 5
                    spin_intensity = min(1.0, abs(self.spin))
                    for j in range(steps):
                        a = start_angle + (end_angle - start_angle) * j / steps
                        a_next = start_angle + (end_angle - start_angle) * (j + 1) / steps
                        r = BALL_SIZE * 0.55
                        x1 = BALL_SIZE + math.cos(a) * r
                        y1 = BALL_SIZE + math.sin(a) * r
                        x2 = BALL_SIZE + math.cos(a_next) * r
                        y2 = BALL_SIZE + math.sin(a_next) * r
                        alpha_spin = int(180 * spin_intensity * ball_alpha / 255)
                        pygame.draw.line(ball_surf, (255, 220, 50, alpha_spin),
                                       (int(x1), int(y1)), (int(x2), int(y2)), 2)

            screen.blit(ball_surf, (int(self.x) - BALL_SIZE, int(self.y) - BALL_SIZE))