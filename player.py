"""
球员类模块
包含 Player 和 AIPlayer 类的定义
"""

import pygame
import math
import random
from constants import *


class Player:
    """球员类"""
    def __init__(self, x, y, color, team, controls, attributes=None):
        self.start_x = x
        self.start_y = y
        self.x = float(x)
        self.y = float(y)
        self.color = color
        self.team = team
        self.controls = controls
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 0.0 if team == 'left' else math.pi

        # 球员属性（默认值）
        self.attributes = attributes or {
            'speed': 80,      # 速度 0-100
            'shoot': 70,      # 射门 0-100
            'pass': 70,       # 传球 0-100
            'dribble': 70,    # 盘带 0-100
            'stamina': 80,    # 体力 0-100
            'defense': 60,    # 防守 0-100
        }

        self.stamina = 100.0
        self.charge_power = 0.0
        self.is_charging = False
        self.is_charging_pass = False
        self.pass_power = 0.0
        self.pass_type = 'short'  # 'short', 'long', 'through'

        self.stun_timer = 0
        self.tackle_timer = 0
        self.tackle_vx = 0.0
        self.tackle_vy = 0.0
        self.tackle_cooldown = 0

        self.render_offset_y = 0.0

        # 道具效果修饰符（由 Game 每帧设置）
        self.speed_multiplier = 1.0   # 加速/冰冻效果
        self.magnet_active = False    # 磁铁脚：扩大吸球范围
        self.frozen = False           # 冰冻：无法行动

        # 回调：超级射门被消耗时调用（用于清理 EffectManager 中的指示器）
        self.on_super_shot_used = None
        # 回调：射门/铲球/传球时触发音效
        self.on_shot_fired = None
        self.on_tackle_triggered = None
        self.on_pass_executed = None

        # 统计数据
        self.stats = {
            'shots_total': 0,      # 总射门次数
            'shots_on_goal': 0,    # 射正次数
            'tackles_attempted': 0,  # 尝试铲球次数
            'tackles_successful': 0,   # 成功铲球次数
            'goals': 0,            # 进球数
            'possession_time': 0.0, # 控球时间（秒）
            'passes_made': 0,      # 传球成功次数
            'passes_attempted': 0, # 传球尝试次数
            'assists': 0,          # 助攻次数
        }

    def reset(self):
        """重置球员状态"""
        self.x = float(self.start_x)
        self.y = float(self.start_y)
        self.vx = 0.0
        self.vy = 0.0
        self.stamina = 100.0
        self.charge_power = 0.0
        self.is_charging = False
        self.stun_timer = 0
        self.tackle_timer = 0
        self.tackle_cooldown = 0
        self.render_offset_y = 0.0
        self.facing = 0.0 if self.team == 'left' else math.pi
    
    def reset_stats(self):
        """重置统计数据"""
        self.stats = {
            'shots_total': 0,
            'shots_on_goal': 0,
            'tackles_attempted': 0,
            'tackles_successful': 0,
            'goals': 0,
            'possession_time': 0.0,
            'passes_made': 0,
            'passes_attempted': 0,
            'assists': 0,
        }

    def update(self, keys, ball):
        """更新球员状态"""
        # 冰冻效果：完全无法行动
        if self.frozen:
            self.is_charging = False
            self.charge_power = 0.0
            if ball.owner == self:
                ball.owner = None
            return

        if self.stun_timer > 0:
            self.stun_timer -= 1
            self.is_charging = False
            self.charge_power = 0.0
            if ball.owner == self: ball.owner = None
            self.facing += 0.25
            return

        if self.tackle_cooldown > 0:
            self.tackle_cooldown -= 1

        if self.tackle_timer > 0:
            self.tackle_timer -= 1
            self.x += self.tackle_vx
            self.y += self.tackle_vy
            self.x = max(FIELD_LEFT + PLAYER_SIZE, min(FIELD_RIGHT - PLAYER_SIZE, self.x))
            self.y = max(FIELD_TOP + PLAYER_SIZE, min(FIELD_BOTTOM - PLAYER_SIZE, self.y))

            if ball.owner and ball.owner != self:
                dist_to_enemy = math.hypot(self.x - ball.owner.x, self.y - ball.owner.y)
                if dist_to_enemy < (PLAYER_SIZE * 2 + 8):
                    enemy = ball.owner
                    ball.owner = None
                    enemy.stun_timer = 48
                    ball.x = self.x + math.cos(self.facing) * DRIBBLE_DIST
                    ball.y = self.y + math.sin(self.facing) * DRIBBLE_DIST
                    ball.vx = math.cos(self.facing) * 7.5
                    ball.vy = math.sin(self.facing) * 7.5
                    # 统计成功铲球
                    self.stats['tackles_successful'] += 1
            return

        dx, dy = 0, 0
        if keys[self.controls['up']]: dy = -1
        if keys[self.controls['down']]: dy = 1
        if keys[self.controls['left']]: dx = -1
        if keys[self.controls['right']]: dx = 1

        # 长按蓄力射门期间解除方向键锁定，允许一边蓄力一边实时转弯瞄准
        if dx != 0 or dy != 0:
            length = math.hypot(dx, dy)
            dx /= length
            dy /= length
            self.facing = math.atan2(dy, dx)

        # 应用道具速度修饰符
        current_speed = BASE_PLAYER_SPEED * self.speed_multiplier
        if keys[self.controls['sprint']] and (dx != 0 or dy != 0) and self.stamina > 5:
            current_speed *= SPRINT_MULTIPLIER
            self.stamina = max(0.0, self.stamina - 0.5)
        else:
            self.stamina = min(100.0, self.stamina + 0.3)

        self.vx = dx * current_speed
        self.vy = dy * current_speed
        self.x += self.vx
        self.y += self.vy

        self.x = max(FIELD_LEFT + PLAYER_SIZE, min(FIELD_RIGHT - PLAYER_SIZE, self.x))
        self.y = max(FIELD_TOP + PLAYER_SIZE, min(FIELD_BOTTOM - PLAYER_SIZE, self.y))

        # 磁力带球检测（deflect_timer 激活时跳过，防止门前乒乓）
        # 磁铁道具效果：吸球范围翻倍
        pickup_range = (PLAYER_SIZE + BALL_SIZE + 2) * (2.5 if self.magnet_active else 1.0)
        if ball.owner is None and ball.deflect_timer <= 0:
            dist_to_ball = math.hypot(self.x - ball.x, self.y - ball.y)
            if dist_to_ball < pickup_range:
                if ball.last_shot_power > 0.25:
                    bounce_prob = ball.last_shot_power * 1.2
                    if random.random() < bounce_prob:
                        bx = ball.x - self.x
                        by = ball.y - self.y
                        blen = math.hypot(bx, by)
                        if blen > 0:
                            nx, ny = bx / blen, by / blen
                            dot = ball.vx * nx + ball.vy * ny
                            ball.vx = (ball.vx - 2 * dot * nx) * 0.8
                            ball.vy = (ball.vy - 2 * dot * ny) * 0.8
                            ball.x = self.x + nx * (PLAYER_SIZE + BALL_SIZE + 4)
                            ball.y = self.y + ny * (PLAYER_SIZE + BALL_SIZE + 4)
                            ball.last_shot_power *= 0.4
                    else:
                        ball.owner = self
                        ball.shot_origin_x = None
                        ball.shot_origin_y = None
                else:
                    ball.owner = self
                    ball.shot_origin_x = None
                    ball.shot_origin_y = None

        if keys[self.controls['tackle']] and self.tackle_cooldown == 0 and self.stamina >= 45:
            self.stamina -= 45
            self.tackle_timer = 13
            self.tackle_cooldown = 210
            self.tackle_vx = math.cos(self.facing) * (BASE_PLAYER_SPEED * 2.7)
            self.tackle_vy = math.sin(self.facing) * (BASE_PLAYER_SPEED * 2.7)
            if ball.owner == self: ball.owner = None
            # 统计尝试铲球
            self.stats['tackles_attempted'] += 1
            # 音效回调
            if self.on_tackle_triggered:
                self.on_tackle_triggered()
            return

        if ball.owner == self:
            # 射门蓄力
            if keys[self.controls['kick']]:
                self.is_charging = True
                self.charge_power = min(1.0, self.charge_power + 0.035)
                self.is_charging_pass = False
            else:
                if self.is_charging:
                    self.fire_shot(ball, keys)
            
            # 短传 (X键)
            if 'pass_short' in self.controls:
                try:
                    if keys[self.controls['pass_short']]:
                        self.execute_pass(ball, 'short')
                except (KeyError, IndexError):
                    pass

            # 长传 (C键)
            if 'pass_long' in self.controls:
                try:
                    if keys[self.controls['pass_long']]:
                        self.execute_pass(ball, 'long')
                except (KeyError, IndexError):
                    pass

            # 直塞 (V键)
            if 'pass_through' in self.controls:
                try:
                    if keys[self.controls['pass_through']]:
                        self.execute_pass(ball, 'through')
                except (KeyError, IndexError):
                    pass
        else:
            self.is_charging = False
            self.charge_power = 0.0
            self.is_charging_pass = False

    def fire_shot(self, ball, keys=None):
        """射门，支持香蕉球：方向键给球加旋转（马格努斯效应）"""
        ball.owner = None
        shot_angle = self.facing

        # 根据射门属性调整力量
        shoot_attr = self.attributes['shoot'] / 100.0
        actual_power = MIN_SHOOT_POWER + (MAX_SHOOT_POWER - MIN_SHOOT_POWER) * self.charge_power * shoot_attr

        # 超级射门效果：力量翻倍
        if ball.super_shot_active:
            actual_power *= 2.0
            ball.super_shot_active = False  # 一次性消耗
            if self.on_super_shot_used:
                self.on_super_shot_used()

        ball.vx = math.cos(shot_angle) * actual_power
        ball.vy = math.sin(shot_angle) * actual_power
        ball.last_shot_power = self.charge_power if self.charge_power > 0 else 0.15
        ball.shot_origin_x = ball.x  # 距离衰减起点
        ball.shot_origin_y = ball.y

        # 香蕉球旋转：方向键垂直于射门方向的分量决定旋转
        ball.spin = 0.0
        if keys is not None:
            dx, dy = 0.0, 0.0
            if keys[self.controls['up']]: dy = -1.0
            if keys[self.controls['down']]: dy = 1.0
            if keys[self.controls['left']]: dx = -1.0
            if keys[self.controls['right']]: dx = 1.0

            if dx != 0.0 or dy != 0.0:
                length = math.hypot(dx, dy)
                dx /= length
                dy /= length
                # 垂直于射门方向的分量 → 旋转值（正=右弧/顺时针，负=左弧/逆时针）
                perp = -math.sin(shot_angle) * dx + math.cos(shot_angle) * dy
                ball.spin = perp * SPIN_MAX

        self.is_charging = False
        self.charge_power = 0.0

        # 音效回调
        if self.on_shot_fired:
            self.on_shot_fired()

        # 统计射门
        self.stats['shots_total'] += 1
        # 判断是否射正（朝向对方球门方向）
        # 左侧球队攻击右侧球门（cos>0），右侧球队攻击左侧球门（cos<0）
        if self.team == 'left':
            if math.cos(shot_angle) > 0.3:
                self.stats['shots_on_goal'] += 1
        else:
            if math.cos(shot_angle) < -0.3:
                self.stats['shots_on_goal'] += 1
    
    def execute_pass(self, ball, pass_type):
        """执行传球"""
        ball.owner = None
        
        # 根据传球类型设置力量和精度
        pass_attr = self.attributes['pass'] / 100.0
        
        if pass_type == 'short':
            power = 4 + pass_attr * 3
            accuracy = 0.9 + pass_attr * 0.1
        elif pass_type == 'long':
            power = 10 + pass_attr * 5
            accuracy = 0.7 + pass_attr * 0.2
        else:  # through ball
            power = 8 + pass_attr * 4
            accuracy = 0.75 + pass_attr * 0.15
        
        # 添加随机误差
        angle_error = (1 - accuracy) * random.uniform(-0.3, 0.3)
        shot_angle = self.facing + angle_error
        
        ball.vx = math.cos(shot_angle) * power
        ball.vy = math.sin(shot_angle) * power
        ball.last_shot_power = 0.3
        ball.shot_origin_x = ball.x
        ball.shot_origin_y = ball.y

        # 统计传球
        self.stats['passes_attempted'] += 1
        # 音效回调
        if self.on_pass_executed:
            self.on_pass_executed()

    def draw(self, screen):
        """绘制球员"""
        display_y = int(self.y + self.render_offset_y)
        display_x = int(self.x)

        # 绘制球员阴影（椭圆形）
        shadow_y = display_y + PLAYER_SIZE + 2
        shadow_width = PLAYER_SIZE * 1.5
        shadow_height = PLAYER_SIZE * 0.4
        shadow_alpha = 30 if self.stun_timer == 0 else 15
        pygame.draw.ellipse(screen, (0, 0, 0, shadow_alpha), 
                          (display_x - shadow_width//2, shadow_y - shadow_height//2, 
                           shadow_width, shadow_height))
        
        draw_color = SILVER_TEAM if self.stun_timer > 0 else self.color

        if self.tackle_timer > 0:
            s_rect = pygame.Surface((PLAYER_SIZE*2, PLAYER_SIZE*2), pygame.SRCALPHA)
            pygame.draw.circle(s_rect, (draw_color[0], draw_color[1], draw_color[2], 80), (PLAYER_SIZE, PLAYER_SIZE), PLAYER_SIZE)
            screen.blit(s_rect, (display_x - int(self.tackle_vx*1.5) - PLAYER_SIZE, display_y - int(self.tackle_vy*1.5) - PLAYER_SIZE))

        pygame.draw.circle(screen, draw_color, (display_x, display_y), PLAYER_SIZE)
        border_color = BLACK if self.stun_timer > 0 else tuple(max(0, c - 50) for c in self.color)
        pygame.draw.circle(screen, border_color, (display_x, display_y), PLAYER_SIZE, 3)

        fx = int(self.x + math.cos(self.facing) * PLAYER_SIZE * 0.7)
        fy = int(display_y + math.sin(self.facing) * PLAYER_SIZE * 0.7)
        pygame.draw.circle(screen, WHITE if self.stun_timer == 0 else RED_TEAM, (fx, fy), 5)

        stamina_ratio = self.stamina / 100.0
        pygame.draw.arc(screen, (46, 204, 113) if stamina_ratio > 0.45 else (231, 76, 60),
                        (display_x - PLAYER_SIZE - 4, display_y - PLAYER_SIZE - 4, (PLAYER_SIZE + 4)*2, (PLAYER_SIZE + 4)*2),
                        -math.pi/2, -math.pi/2 + (2 * math.pi * stamina_ratio), 2)

        if self.charge_power > 0:
            pygame.draw.arc(screen, YELLOW_NEON,
                            (display_x - PLAYER_SIZE - 8, display_y - PLAYER_SIZE - 8, (PLAYER_SIZE + 8)*2, (PLAYER_SIZE + 8)*2),
                            -math.pi/2, -math.pi/2 + (2 * math.pi * self.charge_power), 3)


class AIPlayer(Player):
    """AI 球员类，支持难度调整"""
    def __init__(self, x, y, color, team, controls, difficulty='normal', attack_to_right=False):
        super().__init__(x, y, color, team, {'up':0,'down':0,'left':0,'right':0,'kick':0,'sprint':0,'tackle':0})
        self.ai_target_x = x
        self.ai_target_y = y
        self.decision_timer = 0
        self.zigzag_dir = 1
        self.difficulty = difficulty
        self.difficulty_params = AI_DIFFICULTY[difficulty]
        self.base_tackle_cooldown = 210
        self.attack_to_right = attack_to_right  # True=攻击右门, False=攻击左门（默认）

    def update(self, keys, ball):
        """留空，防止意外调用父类手操逻辑"""
        pass

    def get_effective_tackle_cooldown(self):
        """获取有效的滑铲冷却时间"""
        return int(self.base_tackle_cooldown * self.difficulty_params['tackle_cooldown_mult'])

    def update_ai(self, ball, human_player):
        """AI 决策逻辑，支持难度调整"""
        params = self.difficulty_params
        tackle_cooldown_effective = self.get_effective_tackle_cooldown()

        # 冰冻效果：完全无法行动
        if self.frozen:
            self.is_charging = False
            self.charge_power = 0.0
            if ball.owner == self:
                ball.owner = None
            return

        if self.stun_timer > 0:
            self.stun_timer -= 1
            if ball.owner == self: ball.owner = None
            self.facing += 0.25
            return

        if self.tackle_timer > 0:
            self.tackle_timer -= 1
            self.x += self.tackle_vx
            self.y += self.tackle_vy
            self.x = max(FIELD_LEFT + PLAYER_SIZE, min(FIELD_RIGHT - PLAYER_SIZE, self.x))
            self.y = max(FIELD_TOP + PLAYER_SIZE, min(FIELD_BOTTOM - PLAYER_SIZE, self.y))
            if ball.owner and ball.owner != self:
                if math.hypot(self.x - ball.owner.x, self.y - ball.owner.y) < (PLAYER_SIZE * 2 + 8):
                    ball.owner = None
                    human_player.stun_timer = 48
                    ball.x = self.x + math.cos(self.facing) * DRIBBLE_DIST
                    ball.y = self.y + math.sin(self.facing) * DRIBBLE_DIST
                    ball.vx = math.cos(self.facing) * 8
                    # 统计成功铲球
                    self.stats['tackles_successful'] += 1
            return

        if self.tackle_cooldown > 0:
            self.tackle_cooldown -= 1

        # 核心决策轮询 - 根据难度调整决策频率
        self.decision_timer += 1
        if self.decision_timer >= params['reaction_time']:
            self.decision_timer = 0

            # 根据难度添加随机位置误差
            err_x = random.uniform(-params['position_error'], params['position_error'])
            err_y = random.uniform(-params['position_error'], params['position_error'])

            if ball.owner == self:
                # AI 拿球状态：朝着对方球门突破
                goal_y_offset = random.randint(-60, 60) if self.difficulty == 'easy' else random.randint(-30, 30)
                if self.difficulty == 'hard':
                    goal_y_offset = random.choice([-70, -35, 0, 35, 70])
                if self.attack_to_right:
                    self.ai_target_x = FIELD_RIGHT - 40 - random.randint(0, 30)
                else:
                    self.ai_target_x = FIELD_LEFT + 40 + random.randint(0, 30)
                self.ai_target_y = CENTER_Y + goal_y_offset + err_y
            elif ball.owner == human_player:
                # 预判拦截玩家
                predict_frames = int(12 * params['prediction_factor'])
                self.ai_target_x = human_player.x + human_player.vx * predict_frames + err_x
                self.ai_target_y = human_player.y + human_player.vy * predict_frames + err_y
            else:
                # 自由球/开球无主球
                if self.difficulty == 'easy':
                    self.ai_target_x = ball.x + err_x
                    self.ai_target_y = ball.y + err_y
                else:
                    self.ai_target_x = ball.x + ball.vx * (2.0 if self.difficulty == 'normal' else 3.0) + err_x
                    self.ai_target_y = ball.y + ball.vy * (2.0 if self.difficulty == 'normal' else 3.0) + err_y

        # 位移轴执行驱动
        dx = self.ai_target_x - self.x
        dy = self.ai_target_y - self.y
        dist = math.hypot(dx, dy)

        if dist > 2:
            dx /= dist
            dy /= dist
            self.facing = math.atan2(dy, dx)

            # 根据难度调整冲刺逻辑
            is_sprint = self.stamina > 25 and dist > params['sprint_threshold']
            if self.difficulty == 'easy':
                is_sprint = is_sprint and random.random() > 0.3
            elif self.difficulty == 'hard':
                is_sprint = self.stamina > 15 and dist > params['sprint_threshold'] * 0.7

            speed = BASE_PLAYER_SPEED * params['speed_mult'] * (SPRINT_MULTIPLIER if is_sprint else 1.0) * self.speed_multiplier
            if is_sprint:
                self.stamina -= 0.4
            else:
                self.stamina = min(100.0, self.stamina + 0.3)

            self.vx = dx * speed
            self.vy = dy * speed
            self.x += self.vx
            self.y += self.vy

        # AI自动拿球（deflect_timer 激活时跳过）
        # 磁铁道具效果
        pickup_range_ai = (PLAYER_SIZE + BALL_SIZE + (8 if self.difficulty == 'hard' else 2 if self.difficulty == 'normal' else 0)) * (2.5 if self.magnet_active else 1.0)
        if ball.owner is None and ball.deflect_timer <= 0:
            dist_to_ball = math.hypot(self.x - ball.x, self.y - ball.y)
            if dist_to_ball < pickup_range_ai:
                ball.owner = self

        # 智能滑铲
        tackle_trigger_range = params['tackle_range']
        if self.difficulty == 'easy':
            if ball.owner == human_player and self.tackle_cooldown == 0 and self.stamina >= 60:
                if math.hypot(self.x - human_player.x, self.y - human_player.y) < tackle_trigger_range * 0.7:
                    if random.random() > 0.4:
                        self.stamina -= 45
                        self.tackle_timer = 13
                        self.tackle_cooldown = tackle_cooldown_effective
                        self.facing = math.atan2(human_player.y - self.y, human_player.x - self.x)
                        self.tackle_vx = math.cos(self.facing) * (BASE_PLAYER_SPEED * 2.2)
                        self.tackle_vy = math.sin(self.facing) * (BASE_PLAYER_SPEED * 2.2)
                        # 统计尝试铲球
                        self.stats['tackles_attempted'] += 1
        elif self.difficulty == 'hard':
            if ball.owner == human_player and self.tackle_cooldown == 0 and self.stamina >= 40:
                dist_to_player = math.hypot(self.x - human_player.x, self.y - human_player.y)
                if dist_to_player < tackle_trigger_range:
                    predict_x = human_player.x + human_player.vx * 8
                    predict_y = human_player.y + human_player.vy * 8
                    intercept_dist = math.hypot(self.x - predict_x, self.y - predict_y)
                    if intercept_dist < tackle_trigger_range * 1.2:
                        self.stamina -= 45
                        self.tackle_timer = 13
                        self.tackle_cooldown = tackle_cooldown_effective
                        self.facing = math.atan2(predict_y - self.y, predict_x - self.x)
                        self.tackle_vx = math.cos(self.facing) * (BASE_PLAYER_SPEED * 3.0)
                        self.tackle_vy = math.sin(self.facing) * (BASE_PLAYER_SPEED * 3.0)
                        # 统计尝试铲球
                        self.stats['tackles_attempted'] += 1
        else:
            if ball.owner == human_player and self.tackle_cooldown == 0 and self.stamina >= 50:
                if math.hypot(self.x - human_player.x, self.y - human_player.y) < tackle_trigger_range:
                    self.stamina -= 45
                    self.tackle_timer = 13
                    self.tackle_cooldown = tackle_cooldown_effective
                    self.facing = math.atan2(human_player.y - self.y, human_player.x - self.x)
                    self.tackle_vx = math.cos(self.facing) * (BASE_PLAYER_SPEED * 2.7)
                    self.tackle_vy = math.sin(self.facing) * (BASE_PLAYER_SPEED * 2.7)
                    # 统计尝试铲球
                    self.stats['tackles_attempted'] += 1

        # 禁区起脚射门（根据 attack_to_right 选择攻击方向）
        if self.attack_to_right:
            in_shooting_range = self.x > FIELD_RIGHT - 400
            goal_x = FIELD_RIGHT + GOAL_WIDTH / 2
        else:
            in_shooting_range = self.x < FIELD_LEFT + 400
            goal_x = FIELD_LEFT - GOAL_WIDTH / 2

        if ball.owner == self and in_shooting_range:
            goal_y = CENTER_Y

            if self.difficulty == 'easy':
                aim_offset_y = random.uniform(-40, 40)
                power_factor = params['shoot_power'] + random.uniform(-0.2, 0.2)
            elif self.difficulty == 'hard':
                aim_offset_y = random.choice([-65, -40, 0, 40, 65])
                power_factor = params['shoot_power']
            else:
                aim_offset_y = random.uniform(-50, 50)
                power_factor = params['shoot_power']

            goal_y += aim_offset_y
            self.facing = math.atan2(goal_y - self.y, goal_x - self.x)
            shot_power = MIN_SHOOT_POWER + (MAX_SHOOT_POWER - MIN_SHOOT_POWER) * power_factor
            ball.owner = None
            ball.vx = math.cos(self.facing) * shot_power
            ball.vy = math.sin(self.facing) * shot_power
            ball.last_shot_power = power_factor
            ball.shot_origin_x = ball.x
            ball.shot_origin_y = ball.y
            # AI 随机旋转（难度越高旋转越大，守门更难预判）
            if self.difficulty == 'hard':
                ball.spin = random.uniform(-0.7, 0.7)
            elif self.difficulty == 'normal':
                ball.spin = random.uniform(-0.45, 0.45)
            else:
                ball.spin = random.uniform(-0.25, 0.25)
            # 统计射门
            self.stats['shots_total'] += 1
            if abs(aim_offset_y) < 60:
                self.stats['shots_on_goal'] += 1

        self.x = max(FIELD_LEFT + PLAYER_SIZE, min(FIELD_RIGHT - PLAYER_SIZE, self.x))
        self.y = max(FIELD_TOP + PLAYER_SIZE, min(FIELD_BOTTOM - PLAYER_SIZE, self.y))