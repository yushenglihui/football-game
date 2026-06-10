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
        self.tackle_cooldown_max = 210   # 滑铲冷却最大帧数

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
        }

    def _handle_disabled_states(self, ball, dt):
        """处理冰冻、眩晕、铲球等无法操作的状态。返回 True 表示被状态锁定。"""
        if self.frozen:
            self.is_charging = False
            self.charge_power = 0.0
            if ball.owner == self:
                ball.owner = None
            return True

        if self.stun_timer > 0:
            self.stun_timer -= dt * 60
            self.is_charging = False
            self.charge_power = 0.0
            if ball.owner == self: ball.owner = None
            self.facing += STUN_ROTATION_SPEED * dt
            return True

        if self.tackle_cooldown > 0:
            self.tackle_cooldown = max(0, self.tackle_cooldown - dt * 60)

        if self.tackle_timer > 0:
            self.tackle_timer -= dt * 60
            self.x += self.tackle_vx
            self.y += self.tackle_vy
            self.x = max(FIELD_LEFT + PLAYER_SIZE, min(FIELD_RIGHT - PLAYER_SIZE, self.x))
            self.y = max(FIELD_TOP + PLAYER_SIZE, min(FIELD_BOTTOM - PLAYER_SIZE, self.y))
            if ball.owner and ball.owner != self:
                dist_to_enemy = math.hypot(self.x - ball.owner.x, self.y - ball.owner.y)
                if dist_to_enemy < (PLAYER_SIZE * 2 + 8):
                    enemy = ball.owner
                    ball.owner = None
                    enemy.stun_timer = TACKLE_STUN_DURATION
                    ball.x = self.x + math.cos(self.facing) * DRIBBLE_DIST
                    ball.y = self.y + math.sin(self.facing) * DRIBBLE_DIST
                    ball.vx = math.cos(self.facing) * 7.5
                    ball.vy = math.sin(self.facing) * 7.5
                    self.stats['tackles_successful'] += 1
            return True
        return False

    def update(self, keys, ball, dt=1/60):
        """更新球员状态"""
        if self._handle_disabled_states(ball, dt):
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
            self.stamina = max(0.0, self.stamina - 30.0 * dt)
        else:
            self.stamina = min(100.0, self.stamina + 18.0 * dt)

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

        if keys[self.controls['tackle']] and self.tackle_cooldown <= 0 and self.stamina >= 45:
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
                self.charge_power = min(1.0, self.charge_power + 2.1 * dt)
                self.is_charging_pass = False
            else:
                if self.is_charging:
                    self.fire_shot(ball, keys)
            
            # 短传 (X键)
            if 'pass_short' in self.controls and keys[self.controls['pass_short']]:
                self.execute_pass(ball, 'short')

            # 长传 (C键)
            if 'pass_long' in self.controls and keys[self.controls['pass_long']]:
                self.execute_pass(ball, 'long')

            # 直塞 (V键)
            if 'pass_through' in self.controls and keys[self.controls['pass_through']]:
                self.execute_pass(ball, 'through')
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
        self.stats['passes_made'] += 1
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


# ============================================================
#  AI 战术人格参数
# ============================================================
AI_PERSONALITY = {
    'aggressive': {
        'name': '高位压迫',
        'icon': '🔥',
        'defensive_line': 0.75,       # 防线上压比例 (0=自家球门, 1=对方球门)
        'press_distance': 160,        # 开始逼抢的距离
        'tackle_eagerness': 1.4,      # 铲球倾向倍率
        'shoot_range': 480,           # 起脚射门距离
        'counter_speed': 1.05,        # 反击速度倍率
        'hold_position': False,       # 是否保持防守位置
        'dribble_directness': 0.9,    # 带球直冲倾向 (越高越直接)
    },
    'balanced': {
        'name': '控球传导',
        'icon': '⚖️',
        'defensive_line': 0.50,
        'press_distance': 110,
        'tackle_eagerness': 1.0,
        'shoot_range': 400,
        'counter_speed': 1.1,
        'hold_position': False,
        'dribble_directness': 0.6,
    },
    'defensive': {
        'name': '退守反击',
        'icon': '🛡️',
        'defensive_line': 0.30,
        'press_distance': 65,
        'tackle_eagerness': 0.65,
        'shoot_range': 330,
        'counter_speed': 1.35,
        'hold_position': True,
        'dribble_directness': 0.75,
    },
    'long_ball': {
        'name': '长传冲吊',
        'icon': '🚀',
        'defensive_line': 0.55,
        'press_distance': 90,
        'tackle_eagerness': 0.9,
        'shoot_range': 520,           # 极远射程，见缝就射
        'counter_speed': 1.40,        # 快速奔袭反击
        'hold_position': False,
        'dribble_directness': 1.0,   # 极致直线冲刺
    },
    'wing_play': {
        'name': '边路突袭',
        'icon': '🏃',
        'defensive_line': 0.55,
        'press_distance': 120,
        'tackle_eagerness': 1.0,
        'shoot_range': 380,
        'counter_speed': 1.2,
        'hold_position': False,
        'dribble_directness': 0.4,   # 频繁横向拉边
    },
    'tiki_taka': {
        'name': '传控渗透',
        'icon': '🔄',
        'defensive_line': 0.65,      # 高位控球，防线压上
        'press_distance': 140,
        'tackle_eagerness': 0.7,     # 谨慎铲球
        'shoot_range': 250,          # 短距渗透射门
        'counter_speed': 0.90,       # 不依赖速度
        'hold_position': False,
        'dribble_directness': 0.3,   # 频繁变向，耐心传导
    },
}

# 人格名称快速查找
PERSONALITY_NAMES = {k: v['name'] for k, v in AI_PERSONALITY.items()}


class AIPlayer(Player):
    """AI 球员类，支持难度调整 + 战术人格"""
    def __init__(self, x, y, color, team, controls, difficulty='normal',
                 attack_to_right=False, personality='balanced', attributes=None):
        super().__init__(x, y, color, team, {'up':0,'down':0,'left':0,'right':0,'kick':0,'sprint':0,'tackle':0},
                         attributes=attributes)
        self.ai_target_x = x
        self.ai_target_y = y
        self.decision_timer = 0
        self.zigzag_dir = 1
        self.difficulty = difficulty
        self.difficulty_params = AI_DIFFICULTY[difficulty]
        self.personality = personality
        self.personality_params = AI_PERSONALITY.get(personality, AI_PERSONALITY['balanced'])
        # 预提取常用参数为实例属性，避免 update_ai 中反复字典查找
        self._reaction_time = self.difficulty_params['reaction_time']
        self._position_error = self.difficulty_params['position_error']
        self._speed_mult = self.difficulty_params['speed_mult']
        self._sprint_threshold = self.difficulty_params['sprint_threshold']
        self._prediction_factor = self.difficulty_params['prediction_factor']
        self._tackle_range = self.difficulty_params['tackle_range']
        self._shoot_power = self.difficulty_params['shoot_power']
        self._dribble_directness = self.personality_params.get('dribble_directness', 0.6)
        self._tackle_eagerness = self.personality_params.get('tackle_eagerness', 1.0)
        self._shoot_range = self.personality_params.get('shoot_range', 400)
        self._defensive_line = self.personality_params.get('defensive_line', 0.3)
        self._hold_position = self.personality_params.get('hold_position', False)
        self._counter_speed = self.personality_params.get('counter_speed', 1.0)
        self.base_tackle_cooldown = 210
        self.tackle_cooldown_max = self.get_effective_tackle_cooldown()
        self.attack_to_right = attack_to_right  # True=攻击右门, False=攻击左门（默认）
        self._ai_shoot_charge = 0       # 射门蓄力计数
        self._ai_shoot_cooldown = 0     # 射门冷却计数

    def update(self, keys, ball):
        """留空，防止意外调用父类手操逻辑"""
        pass

    def get_effective_tackle_cooldown(self):
        """获取有效的滑铲冷却时间"""
        return int(self.base_tackle_cooldown * self.difficulty_params['tackle_cooldown_mult'])

    def _execute_tackle(self, target_player, cooldown, speed, miss_chance=0.1):
        """执行铲球动作 — 朝目标球员方向"""
        self.stamina -= 45
        self.tackle_timer = 13
        self.tackle_cooldown = cooldown
        # 人格影响：aggressive 可能铲空（方向偏移）
        base_angle = math.atan2(target_player.y - self.y, target_player.x - self.x)
        if random.random() < miss_chance:
            base_angle += random.uniform(-0.5, 0.5)
        self.facing = base_angle
        self.tackle_vx = math.cos(self.facing) * speed
        self.tackle_vy = math.sin(self.facing) * speed
        self.stats['tackles_attempted'] += 1
        if self.on_tackle_triggered:
            self.on_tackle_triggered()

    def _execute_tackle_target(self, target_x, target_y, cooldown, speed, miss_chance=0.1):
        """执行铲球动作 — 朝预判位置"""
        self.stamina -= 45
        self.tackle_timer = 13
        self.tackle_cooldown = cooldown
        base_angle = math.atan2(target_y - self.y, target_x - self.x)
        if random.random() < miss_chance:
            base_angle += random.uniform(-0.4, 0.4)
        self.facing = base_angle
        self.tackle_vx = math.cos(self.facing) * speed
        self.tackle_vy = math.sin(self.facing) * speed
        self.stats['tackles_attempted'] += 1
        if self.on_tackle_triggered:
            self.on_tackle_triggered()

    def update_ai(self, ball, human_player, dt=1/60):
        """AI 决策逻辑，支持难度调整 + 战术人格（使用预提取实例属性，避免字典查找）"""
        tackle_cooldown_effective = self.get_effective_tackle_cooldown()

        # 冰冻效果：完全无法行动
        if self.frozen:
            self.is_charging = False
            self.charge_power = 0.0
            if ball.owner == self:
                ball.owner = None
            return

        if self.stun_timer > 0:
            self.stun_timer -= dt * 60
            if ball.owner == self: ball.owner = None
            self.facing += 15.0 * dt  # 与人类玩家一致的帧率无关旋转
            return

        if self.tackle_timer > 0:
            self.tackle_timer -= dt * 60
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
                    ball.vy = math.sin(self.facing) * 8
                    # 统计成功铲球
                    self.stats['tackles_successful'] += 1
            return

        if self.tackle_cooldown > 0:
            self.tackle_cooldown = max(0, self.tackle_cooldown - dt * 60)

        # 核心决策轮询 - 帧率无关（reaction_time 单位为逻辑帧≈60fps）
        self.decision_timer += dt * 60
        if self.decision_timer >= self._reaction_time:
            self.decision_timer = 0

            # 根据难度添加随机位置误差
            err_x = random.uniform(-self._position_error, self._position_error)
            err_y = random.uniform(-self._position_error, self._position_error)

            if ball.owner == self:
                # AI 拿球状态：根据人格调整突破路线
                goal_y_offset = random.randint(-60, 60) if self.difficulty == 'easy' else random.randint(-30, 30)
                if self.difficulty == 'hard':
                    goal_y_offset = random.choice([-70, -35, 0, 35, 70])
                if self.attack_to_right:
                    base_target_x = FIELD_RIGHT - 40
                else:
                    base_target_x = FIELD_LEFT + 40
                # 人格影响：dribble_directness 控制直冲 vs 横向拉开
                if random.random() > self._dribble_directness:
                    # 低直接性 → 频繁横向拉边
                    lateral = random.choice([-70, 70]) if self.difficulty != 'easy' else random.choice([-40, 40])
                    goal_y_offset += lateral
                if self._dribble_directness < 0.5:
                    # 耐心传导风格：不急于前插
                    base_target_x += (-25 if self.attack_to_right else 25)
                # 避让逻辑：如果人类球员挡在前进路线上，横向绕开
                dx_to_human = human_player.x - self.x
                dy_to_human = human_player.y - self.y
                dist_to_human = math.hypot(dx_to_human, dy_to_human)
                if dist_to_human < self._tackle_range * 1.5 and dist_to_human > 0:
                    # 人类太近，避开他
                    evade_dir = -1 if dy_to_human > 0 else 1
                    goal_y_offset += evade_dir * random.randint(40, 80)

                self.ai_target_x = base_target_x - random.randint(0, 30) if self.attack_to_right else base_target_x + random.randint(0, 30)
                self.ai_target_y = CENTER_Y + goal_y_offset + err_y
            elif ball.owner == human_player:
                # 防守站位：根据人格决定防线位置
                if self.attack_to_right:
                    # AI 攻右边 → 守左边，防线在左侧
                    def_line_x = FIELD_LEFT + FIELD_WIDTH * self._defensive_line
                else:
                    # AI 攻左边 → 守右边，防线在右侧
                    def_line_x = FIELD_RIGHT - FIELD_WIDTH * self._defensive_line
                # 预判拦截点
                predict_frames = int(12 * self._prediction_factor)
                intercept_x = human_player.x + human_player.vx * predict_frames
                intercept_y = human_player.y + human_player.vy * predict_frames
                # 防守人格：退守到防线位置；侵略人格：直接逼抢
                if self._hold_position:
                    # 退守：站在防线 + 球的水平线之间
                    self.ai_target_x = max(def_line_x - 30, min(def_line_x + 30, intercept_x)) + err_x
                    self.ai_target_y = intercept_y * 0.5 + CENTER_Y * 0.5 + err_y  # 向中间收
                else:
                    # 逼抢/均衡：贴近预判拦截点
                    press_factors = {
                        'aggressive': 0.8, 'balanced': 0.5, 'defensive': 0.3,
                        'long_ball': 0.45, 'wing_play': 0.6, 'tiki_taka': 0.7,
                    }
                    press_factor = press_factors.get(self.personality, 0.5)
                    self.ai_target_x = intercept_x * press_factor + def_line_x * (1 - press_factor) + err_x
                    self.ai_target_y = intercept_y + err_y
            else:
                # 自由球/开球无主球：人格影响追球积极性
                _base_chase = {'aggressive': 3.5, 'balanced': 2.5, 'defensive': 1.8,
                              'long_ball': 3.0, 'wing_play': 2.8, 'tiki_taka': 2.2}
                chase_factor = _base_chase.get(self.personality, 2.5) * self._counter_speed
                if self.difficulty == 'easy':
                    self.ai_target_x = ball.x + err_x
                    self.ai_target_y = ball.y + err_y
                else:
                    self.ai_target_x = ball.x + ball.vx * chase_factor + err_x
                    self.ai_target_y = ball.y + ball.vy * chase_factor + err_y

        # 位移轴执行驱动
        dx = self.ai_target_x - self.x
        dy = self.ai_target_y - self.y
        dist = math.hypot(dx, dy)

        if dist > 2:
            dx /= dist
            dy /= dist
            self.facing = math.atan2(dy, dx)

            # 根据难度调整冲刺逻辑
            is_sprint = self.stamina > 25 and dist > self._sprint_threshold
            if self.difficulty == 'easy':
                is_sprint = is_sprint and random.random() > 0.3
            elif self.difficulty == 'hard':
                is_sprint = self.stamina > 15 and dist > self._sprint_threshold * 0.7

            speed = BASE_PLAYER_SPEED * self._speed_mult * self._counter_speed * (SPRINT_MULTIPLIER if is_sprint else 1.0) * self.speed_multiplier
            if is_sprint:
                self.stamina -= 24.0 * dt
            else:
                self.stamina = min(100.0, self.stamina + 18.0 * dt)

            self.vx = dx * speed
            self.vy = dy * speed
            self.x += self.vx
            self.y += self.vy

        # 边界限制（紧接移动后，确保后续逻辑使用合法位置）
        self.x = max(FIELD_LEFT + PLAYER_SIZE, min(FIELD_RIGHT - PLAYER_SIZE, self.x))
        self.y = max(FIELD_TOP + PLAYER_SIZE, min(FIELD_BOTTOM - PLAYER_SIZE, self.y))

        # AI自动拿球（deflect_timer 激活时跳过）
        # 磁铁道具效果
        pickup_range_ai = (PLAYER_SIZE + BALL_SIZE + (8 if self.difficulty == 'hard' else 2 if self.difficulty == 'normal' else 0)) * (2.5 if self.magnet_active else 1.0)
        if ball.owner is None and ball.deflect_timer <= 0:
            dist_to_ball = math.hypot(self.x - ball.x, self.y - ball.y)
            if dist_to_ball < pickup_range_ai:
                # 与人类玩家一致的球反弹判定（难度越高反弹概率越低）
                if ball.last_shot_power > 0.25:
                    difficulty_bounce_mod = {'easy': 1.0, 'normal': 0.7, 'hard': 0.4}.get(self.difficulty, 1.0)
                    bounce_prob = ball.last_shot_power * 1.2 * difficulty_bounce_mod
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
                else:
                    ball.owner = self

        # 智能滑铲 — 人格影响铲球倾向和范围
        tackle_trigger_range = self._tackle_range * self._tackle_eagerness
        # 防守人格需要更低体力阈值(更谨慎)，侵略人格更高阈值(更激进)
        stam_thresholds = {'aggressive': 35, 'balanced': 50, 'defensive': 60,
                          'long_ball': 45, 'wing_play': 50, 'tiki_taka': 55}
        stamina_threshold = stam_thresholds.get(self.personality, 50)
        # 铲空概率：aggressive 更容易铲空
        tackle_miss_chance = {'aggressive': 0.25, 'balanced': 0.10, 'defensive': 0.05,
                             'long_ball': 0.20, 'wing_play': 0.12, 'tiki_taka': 0.08}.get(self.personality, 0.10)

        if self.difficulty == 'easy':
            if ball.owner == human_player and self.tackle_cooldown <= 0 and self.stamina >= stamina_threshold:
                if math.hypot(self.x - human_player.x, self.y - human_player.y) < tackle_trigger_range * 0.7:
                    if random.random() > 0.4:
                        self._execute_tackle(human_player, tackle_cooldown_effective, BASE_PLAYER_SPEED * 2.2, tackle_miss_chance)
        elif self.difficulty == 'hard':
            if ball.owner == human_player and self.tackle_cooldown <= 0 and self.stamina >= stamina_threshold - 10:
                dist_to_player = math.hypot(self.x - human_player.x, self.y - human_player.y)
                if dist_to_player < tackle_trigger_range:
                    predict_x = human_player.x + human_player.vx * 8
                    predict_y = human_player.y + human_player.vy * 8
                    intercept_dist = math.hypot(self.x - predict_x, self.y - predict_y)
                    if intercept_dist < tackle_trigger_range * 1.2:
                        self._execute_tackle_target(predict_x, predict_y, tackle_cooldown_effective, BASE_PLAYER_SPEED * 3.0, tackle_miss_chance)
        else:
            if ball.owner == human_player and self.tackle_cooldown <= 0 and self.stamina >= stamina_threshold:
                if math.hypot(self.x - human_player.x, self.y - human_player.y) < tackle_trigger_range:
                    self._execute_tackle(human_player, tackle_cooldown_effective, BASE_PLAYER_SPEED * 2.7, tackle_miss_chance)

        # 禁区起脚射门（根据 attack_to_right 选择攻击方向）+ 人格影响射门距离
        shoot_range = self._shoot_range
        if self.attack_to_right:
            in_shooting_range = self.x > FIELD_RIGHT - shoot_range
            goal_x = FIELD_RIGHT + GOAL_WIDTH / 2
        else:
            in_shooting_range = self.x < FIELD_LEFT + shoot_range
            goal_x = FIELD_LEFT - GOAL_WIDTH / 2

        # 射门冷却计时器（防止连续射门被扑出后立即再射的死循环）
        if self._ai_shoot_cooldown > 0:
            self._ai_shoot_cooldown -= dt * 60

        if ball.owner == self and in_shooting_range and self._ai_shoot_cooldown <= 0:
            # 难度越低，越倾向于继续盘带深入而非远射
            dribble_closer_chance = {
                'easy': 0.55, 'normal': 0.30, 'hard': 0.10
            }.get(self.difficulty, 0.30)

            # 离球门还比较远时，可能选择继续盘带
            dist_to_goal = abs(self.x - goal_x)
            if dist_to_goal > shoot_range * 0.5 and random.random() < dribble_closer_chance:
                # 不射门，继续盘带深入
                pass
            else:
                if not hasattr(self, '_ai_shoot_charge'):
                    self._ai_shoot_charge = 0
                charge_frames_needed = {  # 需要蓄力的帧数（约0.3-0.6秒）
                    'easy': 35, 'normal': 25, 'hard': 18
                }.get(self.difficulty, 25)

                if self._ai_shoot_charge < charge_frames_needed:
                    self._ai_shoot_charge += dt * 60
                    # 蓄力时减速瞄准（模拟瞄准）
                    self.vx *= 0.85
                    self.vy *= 0.85
                    self.facing = math.atan2(CENTER_Y - self.y, goal_x - self.x)
                else:
                    self._ai_shoot_charge = 0
                    # 设置射门冷却（防止连续射门循环）
                    self._ai_shoot_cooldown = {'easy': 120, 'normal': 80, 'hard': 50}.get(self.difficulty, 80)

                    goal_y = CENTER_Y

                    if self.difficulty == 'easy':
                        aim_offset_y = random.uniform(-80, 80)
                        power_factor = self._shoot_power + random.uniform(-0.25, 0.15)
                    elif self.difficulty == 'hard':
                        # 困难难度瞄准球门角落，守门员更难扑救
                        aim_offset_y = random.choice([-80, -60, -30, 30, 60, 80])
                        power_factor = self._shoot_power + random.uniform(-0.05, 0.1)
                    else:
                        aim_offset_y = random.uniform(-60, 60)
                        power_factor = self._shoot_power + random.uniform(-0.1, 0.1)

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
                        ball.spin = random.uniform(-0.9, 0.9)
                    elif self.difficulty == 'normal':
                        ball.spin = random.uniform(-0.5, 0.5)
                    else:
                        ball.spin = random.uniform(-0.25, 0.25)
                    # 统计射门
                    self.stats['shots_total'] += 1
                    if abs(aim_offset_y) < 60:
                        self.stats['shots_on_goal'] += 1
                    # 音效回调
                    if self.on_shot_fired:
                        self.on_shot_fired()
        elif ball.owner != self:
            # 不控球时重置蓄力
            self._ai_shoot_charge = 0

        # 边界限制已移至位移代码后（见上方），此处不再重复