"""
训练模式模块
包含训练模式的所有逻辑和绘制
"""

import pygame
import math
import random
from constants import *
from utils import create_gradient_surface
from resources import ResourceManager

class TrainingPlayer:
    """训练模式球员包装 — 继承核心 Player 类以复用绘制和基础属性"""
    def __init__(self, x, y, color, controls):
        from player import Player as CorePlayer
        # 使用核心 Player 的完整功能，但传递训练所需的简化属性
        self._player = CorePlayer(x, y, color, 'left', controls, {
            'speed': 80, 'shoot': 70, 'pass': 70, 'dribble': 70, 'stamina': 80, 'defense': 60,
        })
        self._player.stamina = 100
        self.shoot_charge = 0       # 训练专用：射门蓄力 (0-100)
        self.max_shoot_charge = 100
        self.is_charging = False
        self.controls = controls

    # 代理核心属性到内部 Player
    @property
    def x(self): return self._player.x
    @x.setter
    def x(self, v): self._player.x = float(v)
    @property
    def y(self): return self._player.y
    @y.setter
    def y(self, v): self._player.y = float(v)
    @property
    def color(self): return self._player.color
    @color.setter
    def color(self, v): self._player.color = v
    @property
    def facing(self): return self._player.facing
    @facing.setter
    def facing(self, v): self._player.facing = float(v)
    @property
    def size(self): return PLAYER_SIZE

    def draw(self, screen):
        """绘制球员（使用核心 Player 的完整绘制逻辑）"""
        self._player.draw(screen)


class TrainingBall:
    """训练模式球包装 — 使用核心 Ball 类，仅覆盖训练所需的简化行为"""
    def __init__(self):
        from ball import Ball as CoreBall
        self._ball = CoreBall()

    # 代理属性
    @property
    def x(self): return self._ball.x
    @x.setter
    def x(self, v): self._ball.x = float(v)
    @property
    def y(self): return self._ball.y
    @y.setter
    def y(self, v): self._ball.y = float(v)
    @property
    def vx(self): return self._ball.vx
    @vx.setter
    def vx(self, v): self._ball.vx = float(v)
    @property
    def vy(self): return self._ball.vy
    @vy.setter
    def vy(self, v): self._ball.vy = float(v)
    @property
    def owner(self): return self._ball.owner
    @owner.setter
    def owner(self, v): self._ball.owner = v

    def update(self):
        """更新球的物理状态（训练简化版：无边界反弹、无旋转）"""
        self._ball.owner = self._ball.owner  # 保持 owner 引用
        if self._ball.owner is None:
            self._ball.x += self._ball.vx
            self._ball.y += self._ball.vy
            self._ball.vx *= 0.98
            self._ball.vy *= 0.98
            speed = math.hypot(self._ball.vx, self._ball.vy)
            if speed < 0.5:
                self._ball.vx = 0
                self._ball.vy = 0

    def draw(self, screen):
        """绘制球（使用核心 Ball 绘制逻辑，禁用训练不需要的特性）"""
        # 临时禁用训练不相关的效果
        saved_invisible = self._ball.invisible_active
        saved_super = self._ball.super_shot_active
        self._ball.invisible_active = False
        self._ball.super_shot_active = False
        self._ball.draw(screen)
        self._ball.invisible_active = saved_invisible
        self._ball.super_shot_active = saved_super


class TrainingManager:
    """训练模式管理器"""
    def __init__(self, game):
        self.game = game
        self.training_mode = None
        self.training_time = 0
        self.training_score = 0
        self.training_best = {'shooting': 0, 'dribbling': 0, 'defense': 0, 'penalty': 0}
        self.training_unlocks = {'shooting': False, 'dribbling': False, 'defense': False, 'penalty': False}
        self.player = None
        self.ball = None
        self.goal_pos = None
        self.obstacles = []
        self.path_checkpoints = []
        self.current_checkpoint = 0
        self.ai_shooter = None
        self.shoot_delay = 0
        # 点球大战相关
        self.penalty_round = 0
        self.penalty_max_rounds = 5
        self.penalty_player_score = 0
        self.penalty_ai_score = 0
        self.penalty_phase = 'shoot'  # 'shoot' or 'defend'
        self.penalty_is_sudden_death = False
        self.penalty_kick_direction = 0
        self.penalty_kick_power = 0
        self.penalty_is_charging = False
        self.penalty_keeper_jump = None  # None, 'left', 'center', 'right'
        self.penalty_animation_frame = 0
        self.penalty_shoot_delay = 0      # AI 射门延迟
        self.penalty_ai_jump = None       # AI 守门员扑救方向

    @property
    def bests(self):
        return self.training_best

    @property
    def unlocks(self):
        return self.training_unlocks

    def load_progress(self, bests, unlocks):
        """从存档恢复训练进度"""
        if bests:
            for mode, score in bests.items():
                if score > self.training_best.get(mode, 0):
                    self.training_best[mode] = score
        if unlocks:
            for mode, unlocked in unlocks.items():
                if unlocked:
                    self.training_unlocks[mode] = True

    def start_training(self, mode):
        """开始训练"""
        self.training_mode = mode
        self.training_time = 0
        self.training_score = 0
        self.current_checkpoint = 0
        self.shoot_delay = 0
        
        controls = {
            'up': pygame.K_UP,
            'down': pygame.K_DOWN,
            'left': pygame.K_LEFT,
            'right': pygame.K_RIGHT,
            'kick': pygame.K_SPACE,
            'sprint': pygame.K_LSHIFT,
            'tackle': pygame.K_f
        }
        
        if mode == 'shooting':
            self.player = TrainingPlayer(CENTER_X, CENTER_Y + 150, BLUE_TEAM, controls)
            self.ball = TrainingBall()
            self.ball.x = self.player.x + math.cos(self.player.facing) * DRIBBLE_DIST
            self.ball.y = self.player.y + math.sin(self.player.facing) * DRIBBLE_DIST
            self.ball.owner = self.player
            self.goal_pos = {'x': CENTER_X - 60, 'y': FIELD_TOP + 60, 'width': 120, 'height': 60}

        elif mode == 'dribbling':
            self.player = TrainingPlayer(FIELD_LEFT + 60, CENTER_Y, BLUE_TEAM, controls)
            self.ball = TrainingBall()
            self.ball.x = self.player.x + math.cos(self.player.facing) * DRIBBLE_DIST
            self.ball.y = self.player.y + math.sin(self.player.facing) * DRIBBLE_DIST
            self.ball.owner = self.player
            self.init_dribbling_course()
            
        elif mode == 'defense':
            self.player = TrainingPlayer(CENTER_X, CENTER_Y - 50, BLUE_TEAM, controls)
            self.ball = TrainingBall()
            self.reset_defense_ball()
            
        elif mode == 'penalty':
            self.start_penalty_shootout()
    
    def init_dribbling_course(self):
        """初始化盘带训练路线 - 设计合理可通过的路线"""
        paths = [
            # 路线1: 简单直线（最容易）
            [
                (FIELD_LEFT + 60, CENTER_Y),
                (FIELD_LEFT + 200, CENTER_Y),
                (FIELD_LEFT + 350, CENTER_Y),
                (FIELD_LEFT + 500, CENTER_Y),
                (FIELD_RIGHT - 100, CENTER_Y)
            ],
            # 路线2: 轻微S形（中等难度）
            [
                (FIELD_LEFT + 60, CENTER_Y),
                (FIELD_LEFT + 220, CENTER_Y - 40),
                (FIELD_LEFT + 380, CENTER_Y + 30),
                (FIELD_LEFT + 520, CENTER_Y - 20),
                (FIELD_RIGHT - 100, CENTER_Y)
            ],
            # 路线3: 缓坡形
            [
                (FIELD_LEFT + 60, CENTER_Y + 50),
                (FIELD_LEFT + 220, CENTER_Y + 20),
                (FIELD_LEFT + 380, CENTER_Y),
                (FIELD_LEFT + 520, CENTER_Y - 20),
                (FIELD_RIGHT - 100, CENTER_Y - 40)
            ],
            # 路线4: 大曲线
            [
                (FIELD_LEFT + 60, CENTER_Y),
                (FIELD_LEFT + 250, CENTER_Y - 50),
                (FIELD_LEFT + 450, CENTER_Y - 50),
                (FIELD_LEFT + 600, CENTER_Y),
                (FIELD_RIGHT - 100, CENTER_Y)
            ]
        ]
        
        self.path_checkpoints = random.choice(paths)
        self.current_checkpoint = 0
        
        # 根据路线生成锥桶障碍物（更少的障碍物，更大的间距）
        self.obstacles = []
        for i in range(len(self.path_checkpoints) - 1):
            x1, y1 = self.path_checkpoints[i]
            x2, y2 = self.path_checkpoints[i + 1]
            
            angle = math.atan2(y2 - y1, x2 - x1)
            perp_angle = angle + math.pi / 2
            
            # 只在部分路段放置障碍物，且间距更大
            if i % 2 == 0:  # 每隔一个路段放置
                for side in [-1, 1]:
                    obs_x = (x1 + x2) / 2 + math.cos(perp_angle) * 100 * side
                    obs_y = (y1 + y2) / 2 + math.sin(perp_angle) * 100 * side
                    self.obstacles.append((obs_x, obs_y))
    
    def update_training(self, dt):
        """更新训练逻辑"""
        keys = pygame.key.get_pressed()
        
        if self.training_mode == 'shooting':
            self.update_shooting(keys, dt)
        elif self.training_mode == 'dribbling':
            self.update_dribbling(keys, dt)
        elif self.training_mode == 'defense':
            self.update_defense(keys, dt)
        elif self.training_mode == 'penalty':
            self.update_penalty_shootout(keys, dt)
        
        if keys[pygame.K_ESCAPE]:
            self.game.state = "TRAINING_MENU"
    
    def update_shooting(self, keys, dt):
        """更新射门训练"""
        self.training_time += dt
        
        speed = BASE_PLAYER_SPEED * (1.5 if keys[self.player.controls['sprint']] else 1)
        dx, dy = 0, 0
        if keys[self.player.controls['left']]:
            dx -= speed
        if keys[self.player.controls['right']]:
            dx += speed
        if keys[self.player.controls['up']]:
            dy -= speed
        if keys[self.player.controls['down']]:
            dy += speed
        # 使用 atan2 正确处理斜向移动朝向
        if dx != 0 or dy != 0:
            self.player.facing = math.atan2(dy, dx)

        self.player.x = max(FIELD_LEFT + 30, min(FIELD_RIGHT - 30, self.player.x + dx))
        self.player.y = max(FIELD_TOP + 150, min(FIELD_BOTTOM - 30, self.player.y + dy))
        
        if self.ball.owner == self.player:
            self.ball.x = self.player.x + math.cos(self.player.facing) * DRIBBLE_DIST
            self.ball.y = self.player.y + math.sin(self.player.facing) * DRIBBLE_DIST
        
        # 蓄力射门
        if keys[self.player.controls['kick']] and self.ball.owner == self.player:
            self.player.is_charging = True
            self.player.shoot_charge = min(self.player.max_shoot_charge, self.player.shoot_charge + SHOOT_CHARGE_RATE * dt)
        elif self.player.is_charging and self.ball.owner == self.player:
            self.player.is_charging = False
            power = 6 + (self.player.shoot_charge / self.player.max_shoot_charge) * 12
            self.ball.owner = None
            self.ball.vx = math.cos(self.player.facing) * power
            self.ball.vy = math.sin(self.player.facing) * power
            self.player.shoot_charge = 0
        
        # 球反弹逻辑
        if self.ball.owner is None:
            # 左右边界反弹
            if self.ball.x <= FIELD_LEFT + BALL_SIZE:
                self.ball.x = FIELD_LEFT + BALL_SIZE
                self.ball.vx = -self.ball.vx * 0.8
            elif self.ball.x >= FIELD_RIGHT - BALL_SIZE:
                self.ball.x = FIELD_RIGHT - BALL_SIZE
                self.ball.vx = -self.ball.vx * 0.8
            
            # 上下边界反弹（但球门区域允许通过）
            if self.ball.y <= FIELD_TOP + BALL_SIZE + 80:  # 球门区域下方
                # 检查是否进球
                goal = self.goal_pos
                if (goal['x'] < self.ball.x < goal['x'] + goal['width'] and
                    goal['y'] < self.ball.y < goal['y'] + goal['height']):
                    self.training_score += 1
                    self.reset_shooting()
                else:
                    self.ball.y = FIELD_TOP + BALL_SIZE + 80
                    self.ball.vy = -self.ball.vy * 0.8
            elif self.ball.y >= FIELD_BOTTOM - BALL_SIZE:
                self.ball.y = FIELD_BOTTOM - BALL_SIZE
                self.ball.vy = -self.ball.vy * 0.8
        
        # 球员捡球
        if self.ball.owner is None:
            dist = math.hypot(self.player.x - self.ball.x, self.player.y - self.ball.y)
            if dist < PLAYER_SIZE + BALL_SIZE + 10 and math.hypot(self.ball.vx, self.ball.vy) < 1:
                self.ball.owner = self.player
        
        self.ball.update()
        
        if self.training_time >= 60:
            self.end_training()
    
    def reset_shooting(self):
        """重置射门训练状态"""
        self.player.x, self.player.y = CENTER_X, CENTER_Y + 150
        self.player.shoot_charge = 0
        self.player.is_charging = False
        self.ball.x = self.player.x + math.cos(self.player.facing) * DRIBBLE_DIST
        self.ball.y = self.player.y + math.sin(self.player.facing) * DRIBBLE_DIST
        self.ball.owner = self.player
        self.ball.vx, self.ball.vy = 0, 0
    
    def update_dribbling(self, keys, dt):
        """更新盘带训练"""
        self.training_time += dt
        
        speed = BASE_PLAYER_SPEED * (1.5 if keys[self.player.controls['sprint']] else 1)
        dx, dy = 0, 0
        if keys[self.player.controls['left']]:
            dx -= speed
        if keys[self.player.controls['right']]:
            dx += speed
        if keys[self.player.controls['up']]:
            dy -= speed
        if keys[self.player.controls['down']]:
            dy += speed
        # 使用 atan2 正确处理斜向移动朝向
        if dx != 0 or dy != 0:
            self.player.facing = math.atan2(dy, dx)

        self.player.x = max(FIELD_LEFT + 30, min(FIELD_RIGHT - 30, self.player.x + dx))
        self.player.y = max(FIELD_TOP + 30, min(FIELD_BOTTOM - 30, self.player.y + dy))
        
        self.ball.x = self.player.x + math.cos(self.player.facing) * DRIBBLE_DIST
        self.ball.y = self.player.y + math.sin(self.player.facing) * DRIBBLE_DIST
        
        # 检查碰撞锥桶（非常宽松的碰撞判定）
        cone_radius = 15
        collision_found = False
        for obs_x, obs_y in self.obstacles:
            dist = math.hypot(self.player.x - obs_x, self.player.y - obs_y)
            if dist < PLAYER_SIZE + cone_radius - 10:  # 非常宽松的碰撞判定
                collision_found = True
                break
        
        if collision_found:
            if self.current_checkpoint > 0:
                self.player.x, self.player.y = self.path_checkpoints[self.current_checkpoint - 1]
            else:
                self.player.x, self.player.y = self.path_checkpoints[0]
        
        # 检查检查点（非常宽松的判定范围）
        if self.current_checkpoint < len(self.path_checkpoints):
            target_x, target_y = self.path_checkpoints[self.current_checkpoint]
            dist = math.hypot(self.player.x - target_x, self.player.y - target_y)
            if dist < 80:  # 非常大的判定范围
                self.current_checkpoint += 1
        
        # 到达终点
        if self.current_checkpoint >= len(self.path_checkpoints):
            self.training_score += 1
            self.init_dribbling_course()
            self.player.x, self.player.y = self.path_checkpoints[0]
        
        if self.training_time >= 60:
            self.end_training()
    
    def update_defense(self, keys, dt):
        """更新防守训练"""
        self.training_time += dt
        
        speed = BASE_PLAYER_SPEED * (1.2 if keys[self.player.controls['sprint']] else 1)
        dx, dy = 0, 0
        if keys[self.player.controls['left']]:
            dx -= speed
        if keys[self.player.controls['right']]:
            dx += speed
        if keys[self.player.controls['up']]:
            dy -= speed
        if keys[self.player.controls['down']]:
            dy += speed
        
        self.player.x = max(FIELD_LEFT + 50, min(FIELD_RIGHT - 50, self.player.x + dx))
        self.player.y = max(FIELD_TOP + 80, min(FIELD_BOTTOM - 100, self.player.y + dy))
        
        self.ball.update()
        
        # 球停下后立即进行下一次射门
        if math.hypot(self.ball.vx, self.ball.vy) < 1 and self.shoot_delay <= 0:
            self.reset_defense_ball()
            self.shoot_delay = random.randint(30, 60)  # 短延迟
        
        if self.shoot_delay > 0:
            self.shoot_delay -= dt * 60
        
        # 检查扑救/封堵
        dist = math.hypot(self.player.x - self.ball.x, self.player.y - self.ball.y)
        if dist < PLAYER_SIZE + BALL_SIZE + 35:
            self.training_score += 1
            self.ball.vx, self.ball.vy = 0, 0
            self.shoot_delay = random.randint(20, 40)
        
        # 球进入球门（120px宽，与视觉球门一致）
        if self.ball.y < FIELD_TOP + 70 and CENTER_X - 60 < self.ball.x < CENTER_X + 60:
            self.ball.vx, self.ball.vy = 0, 0
            self.shoot_delay = random.randint(20, 40)
        
        # 球出界
        if (self.ball.y > FIELD_BOTTOM + 50 or 
            self.ball.x < FIELD_LEFT - 50 or self.ball.x > FIELD_RIGHT + 50):
            self.ball.vx, self.ball.vy = 0, 0
            self.shoot_delay = random.randint(20, 40)
        
        if self.training_time >= 60:
            self.end_training()
    
    def reset_defense_ball(self):
        """重置防守训练的球"""
        self.ai_shooter = {
            'x': random.randint(FIELD_LEFT + 150, FIELD_RIGHT - 150),
            'y': random.randint(FIELD_BOTTOM - 200, FIELD_BOTTOM - 80)
        }
        
        self.ball.x = self.ai_shooter['x']
        self.ball.y = self.ai_shooter['y']
        
        target_x = CENTER_X + random.randint(-50, 50)
        target_y = FIELD_TOP + 65
        dx = target_x - self.ball.x
        dy = target_y - self.ball.y
        angle = math.atan2(dy, dx) + random.uniform(-0.15, 0.15)
        
        speed = random.uniform(9, 13)
        self.ball.vx = math.cos(angle) * speed
        self.ball.vy = math.sin(angle) * speed
    
    def end_training(self):
        """结束训练"""
        if self.training_score > self.training_best.get(self.training_mode, 0):
            self.training_best[self.training_mode] = self.training_score
        
        if self.training_mode == 'shooting' and self.training_score >= 10:
            self.training_unlocks['shooting'] = True
        elif self.training_mode == 'dribbling' and self.training_score >= 5:
            self.training_unlocks['dribbling'] = True
        elif self.training_mode == 'defense' and self.training_score >= 10:
            self.training_unlocks['defense'] = True
        elif self.training_mode == 'penalty' and self.training_score >= 3:
            self.training_unlocks['penalty'] = True
        
        self.game.state = "TRAINING_MENU"
    
    def start_penalty_shootout(self):
        """开始点球大战"""
        self.penalty_round = 0
        self.penalty_player_score = 0
        self.penalty_ai_score = 0
        self.penalty_phase = 'shoot'
        self.penalty_is_sudden_death = False
        self.penalty_kick_direction = 0
        self.penalty_kick_power = 0
        self.penalty_is_charging = False
        self.penalty_keeper_jump = None
        self.penalty_animation_frame = 0
        self.penalty_shoot_delay = 0
        self.penalty_ai_jump = None
        self.training_score = 0
        
        controls = {
            'up': pygame.K_UP,
            'down': pygame.K_DOWN,
            'left': pygame.K_LEFT,
            'right': pygame.K_RIGHT,
            'kick': pygame.K_SPACE,
            'sprint': pygame.K_LSHIFT,
            'tackle': pygame.K_f
        }
        
        self.player = TrainingPlayer(CENTER_X, CENTER_Y + 120, BLUE_TEAM, controls)
        self.ball = TrainingBall()
        self.reset_penalty_ball()
    
    def reset_penalty_ball(self):
        """重置点球"""
        self.ball.x = CENTER_X
        self.ball.y = CENTER_Y + 80
        self.ball.vx = 0
        self.ball.vy = 0
        self.ball.owner = None
        self.penalty_kick_direction = 0
        self.penalty_kick_power = 0
        self.penalty_is_charging = False
        self.penalty_keeper_jump = None
        self.penalty_animation_frame = 0
    
    def update_penalty_shootout(self, keys, dt):
        """更新点球大战"""
        self.training_time += dt
        
        if self.penalty_animation_frame > 0:
            self.penalty_animation_frame -= dt * 60
            if self.penalty_animation_frame <= 0:
                self.penalty_animation_frame = 0
                # 一轮 = 玩家射门 + AI射门。只有 AI 射门动画结束后才算完整一轮。
                if self.penalty_phase == 'shoot':
                    # AI 刚射完门（phase 已切回 shoot），这一轮完整结束
                    self.penalty_round += 1

                if self.penalty_round >= self.penalty_max_rounds and not self.penalty_is_sudden_death:
                    if self.penalty_player_score > self.penalty_ai_score:
                        self.training_score = self.penalty_player_score
                        self.end_training()
                        return
                    elif self.penalty_player_score < self.penalty_ai_score:
                        self.training_score = self.penalty_player_score
                        self.end_training()
                        return
                    else:
                        self.penalty_is_sudden_death = True
                elif self.penalty_is_sudden_death:
                    # 突然死亡：双方各踢一次后比分仍不等才结束
                    if self.penalty_phase == 'shoot' and self.penalty_player_score != self.penalty_ai_score:
                        self.training_score = self.penalty_player_score
                        self.end_training()
                        return
                self.reset_penalty_ball()
            return
        
        if self.penalty_phase == 'shoot':
            self.update_penalty_shoot(keys, dt)
        else:
            self.update_penalty_defend(keys, dt)
    
    def update_penalty_shoot(self, keys, dt=1/60):
        """更新点球射门阶段"""
        # 固定玩家在点球点位置
        self.player.y = CENTER_Y + 120

        # 玩家可以左右移动选择位置
        move_speed = 5
        if keys[self.player.controls['left']]:
            self.player.x = max(FIELD_LEFT + 50, self.player.x - move_speed)
        if keys[self.player.controls['right']]:
            self.player.x = min(FIELD_RIGHT - 50, self.player.x + move_speed)
        
        # 更新方向指示（根据玩家位置）
        dx = CENTER_X - self.player.x
        self.penalty_kick_direction = -dx / 200  # 转换为-1到1的范围
        
        # 蓄力射门
        if keys[self.player.controls['kick']]:
            self.penalty_is_charging = True
            self.penalty_kick_power = min(100, self.penalty_kick_power + SHOOT_CHARGE_RATE * dt)
        elif self.penalty_is_charging and self.penalty_kick_power > 10:
            self.execute_penalty_kick()
    
    def update_penalty_defend(self, keys, dt=1/60):
        """更新点球防守阶段"""
        # 固定玩家在球门线位置
        self.player.y = FIELD_TOP + 55 + 25  # goal_top + 25

        # 玩家作为守门员左右移动
        move_speed = 6
        if keys[self.player.controls['left']]:
            self.player.x = max(CENTER_X - 80, self.player.x - move_speed)
        if keys[self.player.controls['right']]:
            self.player.x = min(CENTER_X + 80, self.player.x + move_speed)
        
        # AI自动射门
        if self.penalty_shoot_delay <= 0:
            self.execute_ai_penalty()
        else:
            self.penalty_shoot_delay -= dt * 60
    
    def execute_penalty_kick(self):
        """执行玩家点球射门"""
        self.penalty_is_charging = False
        
        # 计算射门方向（基于玩家位置）
        dx = CENTER_X - self.player.x
        angle = -math.pi / 2 + (dx / 300) * 0.8  # 角度范围 -pi/2-0.8 到 -pi/2+0.8
        
        power = 8 + (self.penalty_kick_power / 100) * 6
        self.ball.vx = math.cos(angle) * power
        self.ball.vy = math.sin(angle) * power
        
        # AI守门员随机扑救
        self.penalty_ai_jump = random.choice(['left', 'center', 'right'])
        self.penalty_animation_frame = 30
        
        # 预测球的落点
        goal_left = CENTER_X - 55
        goal_right = CENTER_X + 55
        goal_top = FIELD_TOP + 55
        
        ball_end_x = self.ball.x + self.ball.vx * 10
        ball_end_y = self.ball.y + self.ball.vy * 10
        
        is_goal = True
        
        if goal_top - 20 < ball_end_y < goal_top + 60 and goal_left < ball_end_x < goal_right:
            # AI扑救判定
            if self.penalty_ai_jump == 'left' and ball_end_x < CENTER_X - 15:
                is_goal = False
            elif self.penalty_ai_jump == 'right' and ball_end_x > CENTER_X + 15:
                is_goal = False
            elif self.penalty_ai_jump == 'center' and abs(ball_end_x - CENTER_X) < 20:
                is_goal = False
        
        if is_goal:
            self.penalty_player_score += 1
        
        # 切换到防守阶段 — 为AI生成稳定站位
        self.penalty_phase = 'defend'
        self.penalty_shoot_delay = 60  # 延迟1秒后AI射门
        self.ai_shooter_x = CENTER_X + random.randint(-100, 100)
        self.ai_shooter_y = CENTER_Y + 120
    
    def execute_ai_penalty(self):
        """执行AI点球"""
        # AI随机选择方向
        ai_direction = random.choice([-1, 0, 1])
        power = random.uniform(9, 13)
        angle = -math.pi / 2 + ai_direction * random.uniform(0.3, 0.6)
        
        self.ball.vx = math.cos(angle) * power
        self.ball.vy = math.sin(angle) * power
        
        self.penalty_animation_frame = 30
        
        # 预测球的落点
        goal_left = CENTER_X - 55
        goal_right = CENTER_X + 55
        goal_top = FIELD_TOP + 55
        
        ball_end_x = self.ball.x + self.ball.vx * 10
        ball_end_y = self.ball.y + self.ball.vy * 10
        
        is_goal = True
        
        if goal_top - 20 < ball_end_y < goal_top + 60 and goal_left < ball_end_x < goal_right:
            # 玩家扑救判定（基于玩家位置）
            player_pos = self.player.x
            if player_pos < CENTER_X - 20 and ball_end_x < CENTER_X - 15:
                is_goal = False  # 玩家在左边扑救成功
            elif player_pos > CENTER_X + 20 and ball_end_x > CENTER_X + 15:
                is_goal = False  # 玩家在右边扑救成功
            elif abs(player_pos - CENTER_X) < 25 and abs(ball_end_x - CENTER_X) < 20:
                is_goal = False  # 玩家在中间扑救成功
        
        if is_goal:
            self.penalty_ai_score += 1
        
        # 切换到射门阶段
        self.penalty_phase = 'shoot'
    
    def draw_training(self, screen, font_medium, font_small):
        """绘制训练界面"""
        res = ResourceManager.get_instance()
        bg = res.get_gradient(SCREEN_WIDTH, SCREEN_HEIGHT, (10, 20, 35), (20, 35, 55), vertical=True)
        screen.blit(bg, (0, 0))
        
        # 绘制足球场（所有训练模式共用）
        draw_football_field(screen)
        
        self.draw_training_elements(screen, font_medium, font_small)
        
        if self.ball:
            self.ball.draw(screen)
        if self.player:
            self.player.draw(screen)
        
        self.draw_training_hud(screen, font_medium, font_small)
        
        if self.training_mode == 'shooting' and self.player:
            self.draw_shoot_charge(screen, font_small)
    
    def draw_shoot_charge(self, screen, font_small):
        """绘制射门蓄力条"""
        bar_w, bar_h = 150, 15
        bar_x = self.player.x - bar_w // 2
        bar_y = self.player.y + PLAYER_SIZE + 15
        
        pygame.draw.rect(screen, (40, 50, 70), (bar_x, bar_y, bar_w, bar_h), border_radius=8)
        
        charge_color = GREEN_NEON if self.player.shoot_charge < 50 else YELLOW_NEON if self.player.shoot_charge < 80 else RED_TEAM
        fill_w = int(bar_w * (self.player.shoot_charge / self.player.max_shoot_charge))
        pygame.draw.rect(screen, charge_color, (bar_x, bar_y, fill_w, bar_h), border_radius=8)
        
        pygame.draw.rect(screen, WHITE, (bar_x, bar_y, bar_w, bar_h), 2, border_radius=8)
        
        if self.player.is_charging:
            charge_text = font_small.render(f"{self.player.shoot_charge}%", True, charge_color)
            screen.blit(charge_text, (bar_x + bar_w // 2 - charge_text.get_width() // 2, bar_y - 20))
    
    def draw_training_elements(self, screen, font_medium, font_small):
        """绘制各训练模式的特有元素"""
        if self.training_mode == 'shooting':
            # 绘制球门
            goal = self.goal_pos
            
            for i in range(3):
                pygame.draw.rect(screen, (255, 255, 255, 50 - i * 15), 
                               (goal['x'] - i, goal['y'] - i, goal['width'] + i * 2, goal['height'] + i * 2), border_radius=3)
            
            pygame.draw.rect(screen, WHITE, (goal['x'], goal['y'], goal['width'], 6))
            pygame.draw.rect(screen, WHITE, (goal['x'], goal['y'], 6, goal['height']))
            pygame.draw.rect(screen, WHITE, (goal['x'] + goal['width'] - 6, goal['y'], 6, goal['height']))
            
            for i in range(0, goal['height'], 12):
                pygame.draw.line(screen, (200, 200, 200), 
                                (goal['x'], goal['y'] + i), 
                                (goal['x'] + goal['width'], goal['y'] + i), 1)
            for i in range(0, goal['width'], 15):
                pygame.draw.line(screen, (200, 200, 200), 
                                (goal['x'] + i, goal['y']), 
                                (goal['x'] + i, goal['y'] + goal['height']), 1)
            
            goal_label = font_small.render("⚽ 球门", True, GOLD_TEAM)
            screen.blit(goal_label, (goal['x'] + goal['width'] // 2 - goal_label.get_width() // 2, goal['y'] - 35))
            
            power_hint_rect = pygame.Rect(CENTER_X - 100, FIELD_BOTTOM + 20, 200, 50)
            hint_surf = pygame.Surface((power_hint_rect.width, power_hint_rect.height), pygame.SRCALPHA)
            hint_surf.fill((30, 40, 60, 200))
            screen.blit(hint_surf, power_hint_rect.topleft)
            pygame.draw.rect(screen, BLUE_TEAM, power_hint_rect, 2)
            power_text = font_small.render("按住空格蓄力射门", True, WHITE)
            screen.blit(power_text, power_text.get_rect(center=(CENTER_X, FIELD_BOTTOM + 45)))
        
        elif self.training_mode == 'dribbling':
            # 绘制路径线条
            if len(self.path_checkpoints) > 1:
                for i in range(len(self.path_checkpoints) - 1):
                    x1, y1 = self.path_checkpoints[i]
                    x2, y2 = self.path_checkpoints[i + 1]
                    pygame.draw.line(screen, (100, 180, 100), (x1, y1), (x2, y2), 3)
            
            # 绘制检查点
            for i, (x, y) in enumerate(self.path_checkpoints):
                color = GREEN_NEON if i < self.current_checkpoint else BLUE_TEAM if i == self.current_checkpoint else (100, 100, 120)
                pygame.draw.circle(screen, color, (x, y), 12, 3)
                inner_s = pygame.Surface((16, 16), pygame.SRCALPHA)
                pygame.draw.circle(inner_s, (*color, 50), (8, 8), 8)
                screen.blit(inner_s, (x - 8, y - 8))
                num_text = font_small.render(str(i + 1), True, WHITE)
                screen.blit(num_text, (x - 5, y - 7))
            
            # 绘制锥桶障碍物
            for obs_x, obs_y in self.obstacles:
                self.draw_cone(screen, obs_x, obs_y)
            
            # 起点和终点标记
            start_x, start_y = self.path_checkpoints[0]
            end_x, end_y = self.path_checkpoints[-1]
            
            pygame.draw.circle(screen, BLUE_TEAM, (start_x, start_y), 20, 3)
            start_s = pygame.Surface((30, 30), pygame.SRCALPHA)
            pygame.draw.circle(start_s, (*BLUE_TEAM, 30), (15, 15), 15)
            screen.blit(start_s, (start_x - 15, start_y - 15))
            start_text = font_medium.render("起点", True, BLUE_TEAM)
            screen.blit(start_text, (start_x - 30, start_y - 40))
            
            pygame.draw.polygon(screen, GREEN_NEON, [(end_x, end_y - 20), (end_x + 15, end_y + 10), (end_x - 15, end_y + 10)])
            finish_text = font_medium.render("终点", True, GREEN_NEON)
            screen.blit(finish_text, (end_x - 30, end_y - 40))
        
        elif self.training_mode == 'defense':
            # 禁区标记（使用 SRCALPHA Surface 避免 RGBA 直接绘制到普通屏幕）
            zone_s = pygame.Surface((300, 150), pygame.SRCALPHA)
            zone_s.fill((50, 100, 50, 40))
            screen.blit(zone_s, (CENTER_X - 150, FIELD_TOP + 50))
            pygame.draw.rect(screen, GREEN_NEON, (CENTER_X - 150, FIELD_TOP + 50, 300, 150), 2, border_radius=5)
            
            # 球门
            pygame.draw.rect(screen, WHITE, (CENTER_X - 60, FIELD_TOP + 55, 120, 6))
            pygame.draw.rect(screen, WHITE, (CENTER_X - 60, FIELD_TOP + 55, 6, 60))
            pygame.draw.rect(screen, WHITE, (CENTER_X + 54, FIELD_TOP + 55, 6, 60))
            
            # 球门网纹
            for i in range(0, 60, 10):
                pygame.draw.line(screen, (200, 200, 200), 
                                (CENTER_X - 60, FIELD_TOP + 55 + i), 
                                (CENTER_X + 60, FIELD_TOP + 55 + i), 1)
            for i in range(0, 120, 15):
                pygame.draw.line(screen, (200, 200, 200), 
                                (CENTER_X - 60 + i, FIELD_TOP + 55), 
                                (CENTER_X - 60 + i, FIELD_TOP + 115), 1)
            
            # AI射手位置标记
            if self.ai_shooter:
                pygame.draw.circle(screen, RED_TEAM, (int(self.ai_shooter['x']), int(self.ai_shooter['y'])), 8)
                pygame.draw.circle(screen, RED_TEAM, (int(self.ai_shooter['x']), int(self.ai_shooter['y'])), 12, 2)
                ai_label = font_small.render("AI", True, RED_TEAM)
                screen.blit(ai_label, (self.ai_shooter['x'] - 10, self.ai_shooter['y'] - 25))
        
        elif self.training_mode == 'penalty':
            # 点球大战专用球门
            goal_top = FIELD_TOP + 55
            goal_left = CENTER_X - 60
            goal_right = CENTER_X + 60
            
            pygame.draw.rect(screen, WHITE, (goal_left, goal_top, 120, 6))
            pygame.draw.rect(screen, WHITE, (goal_left, goal_top, 6, 65))
            pygame.draw.rect(screen, WHITE, (goal_right - 6, goal_top, 6, 65))
            
            for i in range(0, 65, 10):
                pygame.draw.line(screen, (200, 200, 200), 
                                (goal_left, goal_top + i), 
                                (goal_right, goal_top + i), 1)
            for i in range(0, 120, 15):
                pygame.draw.line(screen, (200, 200, 200), 
                                (goal_left + i, goal_top), 
                                (goal_left + i, goal_top + 65), 1)
            
            # 点球点
            pygame.draw.circle(screen, WHITE, (CENTER_X, CENTER_Y + 80), 10)
            pygame.draw.circle(screen, WHITE, (CENTER_X, CENTER_Y + 80), 15, 2)
            
            if self.penalty_phase == 'shoot':
                # 射门阶段：AI守门员在球门
                keeper_x = CENTER_X
                keeper_y = goal_top + 25
                pygame.draw.circle(screen, RED_TEAM, (keeper_x, keeper_y), 18)
                pygame.draw.circle(screen, WHITE, (keeper_x, keeper_y), 18, 2)
                
                # 射门方向指示（从玩家位置指向球门）
                if self.player and not self.penalty_is_charging:
                    dx = CENTER_X - self.player.x
                    angle = -math.pi / 2 + (dx / 300) * 0.8
                    indicator_len = 70
                    indicator_x = self.player.x + math.cos(angle) * indicator_len
                    indicator_y = self.player.y + math.sin(angle) * indicator_len
                    pygame.draw.line(screen, BLUE_TEAM, (self.player.x, self.player.y), (indicator_x, indicator_y), 3)
                    pygame.draw.circle(screen, BLUE_TEAM, (int(indicator_x), int(indicator_y)), 8)
            
            else:
                # 防守阶段：玩家作为守门员在球门

                # AI射手显示（位置在进入防守阶段时生成，不会每帧跳动）
                ax = getattr(self, 'ai_shooter_x', CENTER_X)
                ay = getattr(self, 'ai_shooter_y', CENTER_Y + 120)
                pygame.draw.circle(screen, RED_TEAM, (ax, ay), 12)
                pygame.draw.circle(screen, WHITE, (ax, ay), 12, 2)
                ai_label = font_small.render("AI", True, RED_TEAM)
                screen.blit(ai_label, (ax - 12, ay - 28))
            
            # 蓄力条
            if self.penalty_is_charging:
                bar_w, bar_h = 200, 15
                bar_x = CENTER_X - bar_w // 2
                bar_y = CENTER_Y + 180
                
                pygame.draw.rect(screen, (40, 50, 70), (bar_x, bar_y, bar_w, bar_h), border_radius=8)
                charge_color = GREEN_NEON if self.penalty_kick_power < 50 else YELLOW_NEON if self.penalty_kick_power < 80 else RED_TEAM
                fill_w = int(bar_w * (self.penalty_kick_power / 100))
                pygame.draw.rect(screen, charge_color, (bar_x, bar_y, fill_w, bar_h), border_radius=8)
                pygame.draw.rect(screen, WHITE, (bar_x, bar_y, bar_w, bar_h), 2, border_radius=8)
                
                power_text = font_small.render(f"{self.penalty_kick_power}%", True, charge_color)
                screen.blit(power_text, (bar_x + bar_w // 2 - power_text.get_width() // 2, bar_y - 22))
    
    def draw_cone(self, screen, x, y):
        """绘制锥桶"""
        cone_height = 18
        cone_radius = 15  # 与碰撞检测半径一致
        
        pygame.draw.polygon(screen, ORANGE_NEON, [
            (x - cone_radius, y + 5),
            (x + cone_radius, y + 5),
            (x, y - cone_height)
        ])
        
        stripe_y = y - cone_height // 2
        pygame.draw.polygon(screen, WHITE, [
            (x - cone_radius * 0.7, stripe_y + 2),
            (x + cone_radius * 0.7, stripe_y + 2),
            (x, stripe_y - 4)
        ])
        
        shade_s = pygame.Surface((int(cone_radius * 0.6) + 4, cone_height + 4), pygame.SRCALPHA)
        sx = int(cone_radius * 0.3) + 2
        sy = cone_height // 2 + 2
        pygame.draw.polygon(shade_s, (255, 255, 255, 50), [
            (sx, sy - cone_height // 2),
            (sx + int(cone_radius * 0.3), sy + 2),
            (sx, sy + 2)
        ])
        screen.blit(shade_s, (x - sx, y - sy))
    
    def draw_training_hud(self, screen, font_medium, font_small):
        """绘制训练HUD"""
        res = ResourceManager.get_instance()
        panel_w, panel_h = 650, 80
        panel_x = CENTER_X - panel_w // 2
        panel_y = 15
        
        panel_bg = res.get_gradient(panel_w, panel_h, (20, 30, 50, 240), (40, 50, 70, 240), vertical=True)
        screen.blit(panel_bg, (panel_x, panel_y))
        
        for i in range(3):
            glow_s = pygame.Surface((panel_w + i * 2, panel_h + i * 2), pygame.SRCALPHA)
            pygame.draw.rect(glow_s, (0, 200, 100, 30 - i * 10), glow_s.get_rect(), 2, border_radius=15)
            screen.blit(glow_s, (panel_x - i, panel_y - i))
        pygame.draw.rect(screen, GREEN_NEON, (panel_x, panel_y, panel_w, panel_h), 2, border_radius=15)
        
        # 非点球模式显示模式名（点球模式由 round text 替代）
        if self.training_mode != 'penalty':
            mode_cfg = TRAINING_MODES.get(self.training_mode, {})
            mode_name = mode_cfg.get('name', self.training_mode) if mode_cfg else self.training_mode
            name_surf = font_medium.render(mode_name, True, WHITE)
            screen.blit(name_surf, (panel_x + 25, panel_y + 22))
        
        max_time = 60
        remaining_time = max(0, int(max_time - self.training_time))
        time_percent = (remaining_time / max_time) * 100
        
        bar_w, bar_h = 200, 12
        bar_x = panel_x + 380
        bar_y = panel_y + 22
        
        pygame.draw.rect(screen, (50, 60, 80), (bar_x, bar_y, bar_w, bar_h), border_radius=6)
        fill_w = int(bar_w * (remaining_time / max_time))
        fill_color = GREEN_NEON if time_percent > 30 else YELLOW_NEON if time_percent > 10 else RED_TEAM
        pygame.draw.rect(screen, fill_color, (bar_x, bar_y, fill_w, bar_h), border_radius=6)
        
        time_surf = font_small.render(f"{remaining_time}s", True, WHITE)
        screen.blit(time_surf, (bar_x + bar_w + 10, bar_y + 1))
        
        if self.training_mode == 'penalty':
            # 点球大战特殊显示
            round_text = f"第 {self.penalty_round + 1}/{self.penalty_max_rounds} 轮"
            if self.penalty_is_sudden_death:
                round_text = "⚡ 突然死亡"
            
            round_surf = font_medium.render(round_text, True, YELLOW_NEON)
            screen.blit(round_surf, (panel_x + 25, panel_y + 22))
            
            # 比分显示
            player_score_surf = font_medium.render(f"你: {self.penalty_player_score}", True, BLUE_TEAM)
            ai_score_surf = font_medium.render(f"AI: {self.penalty_ai_score}", True, RED_TEAM)
            vs_surf = font_medium.render("VS", True, WHITE)
            
            score_panel_x = panel_x + 350
            screen.blit(player_score_surf, (score_panel_x, panel_y + 22))
            screen.blit(vs_surf, (score_panel_x + 65, panel_y + 22))
            screen.blit(ai_score_surf, (score_panel_x + 105, panel_y + 22))
            
            # 阶段指示
            phase_text = "射门" if self.penalty_phase == 'shoot' else "防守"
            phase_color = GREEN_NEON if self.penalty_phase == 'shoot' else ORANGE_NEON
            phase_surf = font_small.render(f"当前阶段: {phase_text}", True, phase_color)
            screen.blit(phase_surf, (panel_x + 25, panel_y + 52))
            
            best_surf = font_small.render(f"最佳得分: {self.training_best['penalty']}", True, (180, 180, 200))
            screen.blit(best_surf, (panel_x + 160, panel_y + 52))
        else:
            score_surf = font_medium.render(f"🏆 得分: {self.training_score}", True, YELLOW_NEON)
            best_surf = font_small.render(f"最佳: {self.training_best.get(self.training_mode, 0)}", True, (180, 180, 200))
            
            screen.blit(score_surf, (panel_x + 25, panel_y + 52))
            screen.blit(best_surf, (panel_x + 160, panel_y + 56))
            
            target_score = 10 if self.training_mode in ['shooting', 'defense'] else 5
            progress = min(self.training_score / target_score, 1)
            progress_bar_w = 150
            progress_bar_x = panel_x + 380
            progress_bar_y = panel_y + 50
            
            pygame.draw.rect(screen, (50, 60, 80), (progress_bar_x, progress_bar_y, progress_bar_w, 12), border_radius=6)
            pygame.draw.rect(screen, GOLD_TEAM, (progress_bar_x, progress_bar_y, int(progress_bar_w * progress), 12), border_radius=6)
            
            target_surf = font_small.render(f"目标: {self.training_score}/{target_score}", True, WHITE)
            screen.blit(target_surf, (progress_bar_x + progress_bar_w + 10, progress_bar_y + 1))
        
        hint = "🎮 方向键移动 | ⚽ 使用操作键进行训练"  # 默认提示
        if self.training_mode == 'shooting':
            hint = "🎮 方向键移动 | ⚽ 按住空格蓄力射门 | 🔥 靠近球自动捡起"
        elif self.training_mode == 'dribbling':
            hint = "🎮 方向键移动 | 🔷 按检查点顺序前进 | ⚠️ 避开锥桶"
        elif self.training_mode == 'defense':
            hint = "🎮 方向键移动 | 🧤 拦截飞来的球 | 防守禁区"
        elif self.training_mode == 'penalty':
            if self.penalty_phase == 'shoot':
                hint = "🎮 ←→ 选择方向 | ⚽ 按住空格蓄力 | 松开射门"
            else:
                hint = "🎮 ←→ 选择扑救方向 | ⬆️⬇️ 中间扑救 | 按方向键扑救"

        hint_surf = font_small.render(hint, True, (180, 180, 200))
        screen.blit(hint_surf, hint_surf.get_rect(center=(CENTER_X, SCREEN_HEIGHT - 35)))
        
        esc_surf = font_small.render("按 [ESC] 退出训练", True, (150, 150, 170))
        screen.blit(esc_surf, esc_surf.get_rect(center=(CENTER_X, SCREEN_HEIGHT - 60)))


def draw_football_field(screen):
    """绘制足球场"""
    res = ResourceManager.get_instance()
    field_rect = pygame.Rect(FIELD_LEFT, FIELD_TOP, FIELD_WIDTH, FIELD_HEIGHT)
    field_surface = res.get_gradient(FIELD_WIDTH, FIELD_HEIGHT, (35, 90, 35), (25, 70, 25), vertical=True)
    screen.blit(field_surface, (field_rect.x, field_rect.y))
    
    pygame.draw.rect(screen, WHITE, field_rect, 3)
    
    pygame.draw.line(screen, WHITE, (CENTER_X, FIELD_TOP), (CENTER_X, FIELD_BOTTOM), 2)
    
    pygame.draw.circle(screen, WHITE, (CENTER_X, CENTER_Y), 50, 2)
    
    pygame.draw.rect(screen, WHITE, (FIELD_LEFT, CENTER_Y - 80, 140, 160), 2)
    pygame.draw.rect(screen, WHITE, (FIELD_RIGHT - 140, CENTER_Y - 80, 140, 160), 2)
    
    pygame.draw.rect(screen, WHITE, (FIELD_LEFT, CENTER_Y - 40, 50, 80), 2)
    pygame.draw.rect(screen, WHITE, (FIELD_RIGHT - 50, CENTER_Y - 40, 50, 80), 2)
    
    for x in [FIELD_LEFT, FIELD_RIGHT]:
        for y in [FIELD_TOP, FIELD_BOTTOM]:
            pygame.draw.circle(screen, WHITE, (x, y), 8, 2)
            pygame.draw.line(screen, WHITE, (x, y), (x + 20 if x == FIELD_LEFT else x - 20, y + 20 if y == FIELD_TOP else y - 20), 2)
