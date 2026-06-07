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
        self.speed = 3.0  # 门线上移动速度
        self.reach = 35   # 扑救范围
        self.agility = 0.8  # 灵活性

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
    
    def update(self, ball):
        """更新守门员AI"""
        # 重置扑球状态
        if self.dive_timer > 0:
            self.dive_timer -= 1
            if self.dive_timer == 0:
                self.is_diving = False
                self.dive_direction = 0
            return
        
        # 门线上移动跟随球
        target_y = ball.y

        # 添加随机性
        if random.random() < 0.1:
            target_y += random.uniform(-20, 20)
        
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
        threat_zone = (100 + int(self.agility * 40)) * self.reach_multiplier
        speed_threshold = (1.5 - self.agility * 0.5) / self.reach_multiplier  # 巨大化时更容易触发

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
            # 绘制扑球姿态
            dive_x = display_x + self.dive_direction * 15
            dive_y = display_y
            pygame.draw.circle(screen, (200, 200, 200, 100), (dive_x, dive_y), PLAYER_SIZE)
        
        # 门将标识
        pygame.draw.circle(screen, YELLOW_NEON, (display_x, display_y - 8), 6)
