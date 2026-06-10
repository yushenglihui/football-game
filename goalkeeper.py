"""
守门员类模块
"""

import pygame
import math
import random
from constants import *


class Goalkeeper:
    """守门员类"""
    def __init__(self, x, y, color, team):
        self.start_x = x
        self.start_y = y
        self.x = float(x)
        self.y = float(y)
        self.color = color
        self.team = team
        self.facing = math.pi if team == 'left' else 0.0
        self.vy = 0.0
        
        # 守门员属性
        self.speed = 2.2        # 门线上移动速度（降低：2.8→2.2，封堵角度变慢）
        self.reach = 20         # 扑救范围（降低：25→20，打角度射门更有威胁）
        self.agility = 0.45     # 灵活性（降低：0.6→0.45，影响威胁区/有效扑救距离/成功率）

        # 道具效果修饰符
        self.reach_multiplier = 1.0  # 巨大化效果时设为 2.0

        # 回调：扑救成功时触发音效
        self.on_save_made = None
        
        # 状态
        self.is_diving = False
        self.dive_direction = 0  # -1=左, 0=中, 1=右
        self.dive_timer = 0
        
        # 统计
        self.stats = {
            'saves': 0,
            'goals_conceded': 0,
            'shots_faced': 0,
        }
    
    def reset(self):
        """重置守门员"""
        self.x = float(self.start_x)
        self.y = float(self.start_y)
        self.vy = 0.0
        self.is_diving = False
        self.dive_direction = 0
        self.dive_timer = 0
        self.reach_multiplier = 1.0  # 重置道具效果修饰符
        self.stats = {'saves': 0, 'goals_conceded': 0, 'shots_faced': 0}  # 重置统计
    
    def update(self, ball, dt=1/60):
        """更新守门员AI"""
        # 重置扑球状态
        if self.dive_timer > 0:
            self.dive_timer -= dt * 60
            if self.dive_timer <= 0:
                self.is_diving = False
                self.dive_direction = 0
            return
        
        # 门线上移动跟随球
        target_y = ball.y

        # 平滑随机偏移（使用冷却机制避免每帧抖动）
        if not hasattr(self, '_jitter_timer'):
            self._jitter_timer = 0
            self._jitter_offset = 0.0
        self._jitter_timer -= dt * 60
        if self._jitter_timer <= 0:
            self._jitter_timer = random.randint(20, 40)  # 每 0.3-0.7s 更新一次
            self._jitter_offset = random.uniform(-15, 15)
        target_y += self._jitter_offset
        
        # 限制在球门范围内
        target_y = max(GOAL_TOP + 20, min(GOAL_BOTTOM - 20, target_y))
        
        # 平滑移动
        dy = target_y - self.y
        if abs(dy) > 2:
            self.vy = dy * 0.15
            self.vy = max(-self.speed, min(self.speed, self.vy))
            self.y += self.vy
    
    def attempt_save(self, ball):
        """尝试扑救 — 球靠近球门且有威胁时触发"""
        if self.is_diving:
            return False

        # 使用敏捷度影响反应阈值：更敏捷的 GK 对更远/更慢的球也会扑救
        # 巨大化道具：威胁区翻倍
        threat_zone = (80 + int(self.agility * 35)) * self.reach_multiplier
        speed_threshold = (2.5 - self.agility * 0.8) / self.reach_multiplier  # 只有较快的射门才触发扑救

        if self.team == 'left':
            # 左侧球门，球从右向左射来
            if ball.x < FIELD_LEFT + threat_zone and ball.vx < -speed_threshold:
                self._execute_dive(ball)
                return True
        else:
            # 右侧球门，球从左向右射来
            if ball.x > FIELD_RIGHT - threat_zone and ball.vx > speed_threshold:
                self._execute_dive(ball)
                return True

        return False
    
    def _execute_dive(self, ball):
        """执行扑救动作"""
        # 判断球的落点方向
        dy = ball.y - self.y
        
        if dy < -20:
            self.dive_direction = -1
        elif dy > 20:
            self.dive_direction = 1
        else:
            self.dive_direction = 0
        
        self.is_diving = True
        self.dive_timer = 25
        
        # 统计面对的射门
        self.stats['shots_faced'] += 1
    
    def check_save(self, ball):
        """检查是否扑救成功"""
        if not self.is_diving:
            return False

        # 计算扑救位置
        dive_offset = self.dive_direction * self.reach
        save_y = self.y + dive_offset

        # 检查球是否在扑救范围内
        dist = math.hypot(ball.x - self.x, ball.y - save_y)

        # 使用 agility 影响扑救成功率：范围越大/敏捷越低越容易漏球
        # 巨大化道具：有效范围翻倍
        effective_reach = self.reach * self.agility * self.reach_multiplier

        if dist < effective_reach + BALL_SIZE:
            # 即使球在范围内，也有概率脱手（敏捷度越低概率越高）
            if random.random() > self.agility * 0.3 + 0.6:  # agility=0.6→78%, agility=0.8→84%
                return False  # 脱手，球继续飞行
            # 扑救成功
            self.stats['saves'] += 1
            # 音效回调
            if self.on_save_made:
                self.on_save_made()

            # 反弹球：向场内方向反弹（远离球门）
            # 基础方向：背对球门（GK facing 的反方向 + pi，指向场内）
            away_angle = self.facing + math.pi
            # 根据击中 GK 的高度添加偏移
            hit_offset = (ball.y - save_y) / (self.reach + 1)
            reflect_angle = away_angle + hit_offset * 0.6
            reflect_speed = 11.0  # 提高球速，确保球飞出危险区
            ball.vx = math.cos(reflect_angle) * reflect_speed
            ball.vy = math.sin(reflect_angle) * reflect_speed
            ball.x = self.x + math.cos(reflect_angle) * (self.reach + BALL_SIZE + 5)
            ball.y = save_y
            ball.last_shot_power = 0.85  # 高弹跳概率，防止附近球员立即接球
            ball.deflect_timer = 15  # 短暂无敌帧，彻底防止门前乒乓反弹
            ball.owner = None
            ball.shot_origin_x = ball.x  # 重置距离衰减起点，从扑救点重新计算
            ball.shot_origin_y = ball.y

            # 缩短扑救动画，防止同一动作内多次扑救
            self.dive_timer = min(self.dive_timer, 5)

            return True

        return False
    
    def draw(self, screen):
        """绘制守门员"""
        display_x = int(self.x)
        display_y = int(self.y)
        
        # 守门员身体
        pygame.draw.circle(screen, self.color, (display_x, display_y), PLAYER_SIZE + 3)
        pygame.draw.circle(screen, tuple(max(0, c - 50) for c in self.color), 
                          (display_x, display_y), PLAYER_SIZE + 3, 3)
        
        # 扑球动画
        if self.is_diving:
            # 绘制扑球姿态（使用 SRCALPHA Surface 避免 RGBA 直接绘制到普通屏幕）
            dive_x = display_x + self.dive_direction * 15
            dive_y = display_y
            dive_surf = pygame.Surface((PLAYER_SIZE * 2, PLAYER_SIZE * 2), pygame.SRCALPHA)
            pygame.draw.circle(dive_surf, (200, 200, 200, 100), (PLAYER_SIZE, PLAYER_SIZE), PLAYER_SIZE)
            screen.blit(dive_surf, (dive_x - PLAYER_SIZE, dive_y - PLAYER_SIZE))

        # 门将标识
        pygame.draw.circle(screen, YELLOW_NEON, (display_x, display_y - 8), 6)
