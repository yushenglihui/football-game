"""
道具系统模块
包含道具类型定义、场上道具实体、活跃效果管理
"""

import pygame
import math
import random
from constants import *


# ============================================================
#  道具类型定义
# ============================================================

class PowerUpType:
    """道具类型枚举 + 属性（优先从 config.json 加载，缺失时使用硬编码回退）"""
    SUPER_SHOT = 'super_shot'
    FREEZE = 'freeze'
    GIANT_KEEPER = 'giant_keeper'
    MAGNET = 'magnet'
    SPEED_BOOST = 'speed_boost'
    INVISIBLE_BALL = 'invisible'

    # 硬编码回退默认值（config.json 缺失或加载失败时使用）
    _FALLBACK_PROPERTIES = {
        SUPER_SHOT: {
            'name': '超级射门', 'icon': '🔥',
            'color': (255, 100, 0), 'glow_color': (255, 150, 50),
            'duration': 480, 'description': '下一次射门力量翻倍！',
        },
        FREEZE: {
            'name': '冰冻', 'icon': '❄️',
            'color': (100, 200, 255), 'glow_color': (180, 230, 255),
            'duration': 180, 'description': '冻结对手3秒！',
        },
        GIANT_KEEPER: {
            'name': '巨大化', 'icon': '🧤',
            'color': (255, 215, 0), 'glow_color': (255, 240, 150),
            'duration': 360, 'description': '你的守门员扑救范围翻倍！',
        },
        MAGNET: {
            'name': '磁铁脚', 'icon': '🧲',
            'color': (200, 50, 255), 'glow_color': (220, 120, 255),
            'duration': 300, 'description': '球自动吸附到你脚下！',
        },
        SPEED_BOOST: {
            'name': '加速', 'icon': '⚡',
            'color': (50, 255, 100), 'glow_color': (130, 255, 160),
            'duration': 300, 'description': '移动速度提升60%！',
        },
        INVISIBLE_BALL: {
            'name': '隐身球', 'icon': '👻',
            'color': (180, 180, 200), 'glow_color': (210, 210, 230),
            'duration': 240, 'description': '球变为半透明，对手难以判断！',
        },
    }

    # 运行时属性缓存（惰性加载）
    _properties_cache = None

    @classmethod
    def _load_properties(cls):
        """惰性加载道具属性：优先从 config.json，缺失时使用硬编码回退"""
        if cls._properties_cache is not None:
            return
        cls._properties_cache = {}  # 防止未捕获异常导致 PROPERTIES 为 None
        try:
            from config_manager import ConfigManager
            cfg = ConfigManager.get_instance()
            config_props = cfg.get_powerup_properties()
        except Exception:
            config_props = {}

        cls._properties_cache = {}
        for key, fallback in cls._FALLBACK_PROPERTIES.items():
            if key in config_props:
                merged = dict(fallback)
                merged.update(config_props[key])
                cls._properties_cache[key] = merged
            else:
                cls._properties_cache[key] = dict(fallback)


    ALL_TYPES = list(_FALLBACK_PROPERTIES.keys())

    @classmethod
    def get_random(cls, exclude=None):
        """随机获取一个道具类型"""
        types = cls.ALL_TYPES.copy()
        if exclude and exclude in types:
            types.remove(exclude)
        return random.choice(types)


# 惰性加载道具属性：优先 config.json → 硬编码回退
# 模块加载后替换 PROPERTIES 为实际值，所有现有代码无缝兼容
PowerUpType._load_properties()
PowerUpType.PROPERTIES = PowerUpType._properties_cache


# ============================================================
#  场上道具实体
# ============================================================

class PowerUp:
    """场上可拾取的道具"""

    SIZE = POWERUP_SIZE          # 道具图标半径
    GLOW_RADIUS = POWERUP_GLOW   # 发光半径
    LIFETIME = POWERUP_LIFETIME  # 10秒后消失（@60fps）
    BLINK_START = 120            # 消失前120帧开始闪烁

    def __init__(self, x, y, pu_type=None):
        self.x = float(x)
        self.y = float(y)
        self.pu_type = pu_type or PowerUpType.get_random()
        self.timer = self.LIFETIME
        self.bob_offset = random.uniform(0, math.pi * 2)  # 浮动动画相位

    def update(self, dt=1/60):
        """更新道具状态"""
        self.timer -= dt * 60

    @property
    def is_expired(self):
        return self.timer <= 0

    @property
    def is_blinking(self):
        return self.timer < self.BLINK_START

    @property
    def alpha(self):
        """当前透明度"""
        if not self.is_blinking:
            return 255
        # 闪烁效果：最后3秒闪烁
        if int(self.timer / 15) % 2 == 0:
            return 255
        return 80

    def get_bob_y(self):
        """浮动Y偏移"""
        return math.sin((self.LIFETIME - self.timer) * 0.05 + self.bob_offset) * 4.0

    def draw(self, screen):
        """绘制道具"""
        props = PowerUpType.PROPERTIES[self.pu_type]
        alpha = self.alpha
        draw_x = int(self.x)
        draw_y = int(self.y + self.get_bob_y())

        # 外层发光
        glow_surf = pygame.Surface((self.GLOW_RADIUS * 2, self.GLOW_RADIUS * 2), pygame.SRCALPHA)
        for r in range(self.GLOW_RADIUS, 0, -2):
            a = int(alpha * 0.25 * (r / self.GLOW_RADIUS))
            pygame.draw.circle(glow_surf, (*props['glow_color'], a),
                             (self.GLOW_RADIUS, self.GLOW_RADIUS), r)
        screen.blit(glow_surf, (draw_x - self.GLOW_RADIUS, draw_y - self.GLOW_RADIUS))

        # 主体圆形
        body_surf = pygame.Surface((self.SIZE * 2, self.SIZE * 2), pygame.SRCALPHA)
        pygame.draw.circle(body_surf, (*props['color'], alpha),
                          (self.SIZE, self.SIZE), self.SIZE)
        # 高光
        pygame.draw.circle(body_surf, (255, 255, 255, int(alpha * 0.5)),
                          (self.SIZE - 3, self.SIZE - 3), self.SIZE // 3)
        screen.blit(body_surf, (draw_x - self.SIZE, draw_y - self.SIZE))

    def get_rect(self):
        """获取碰撞检测矩形"""
        return pygame.Rect(self.x - self.SIZE, self.y - self.SIZE,
                          self.SIZE * 2, self.SIZE * 2)


# ============================================================
#  活跃效果管理
# ============================================================

class ActiveEffect:
    """玩家/球队身上的活跃道具效果"""

    def __init__(self, pu_type, duration, target_player=None, target_goalkeeper=None,
                 owner_player=None):
        self.pu_type = pu_type
        self.remaining = duration
        self.duration = duration
        self.target_player = target_player      # 被效果影响的球员
        self.target_goalkeeper = target_goalkeeper  # 被效果影响的守门员
        self.owner_player = owner_player        # 拾取道具的球员（用于 UI 显示）

    @property
    def progress(self):
        """剩余时间比例 (0~1)"""
        return self.remaining / max(1, self.duration)

    @property
    def is_expired(self):
        return self.remaining <= 0

    def update(self, dt=1/60):
        self.remaining -= dt * 60


class EffectManager:
    """管理所有活跃效果"""

    def __init__(self):
        self.effects = []  # List[ActiveEffect]

    def add_effect(self, pu_type, duration, target_player=None, target_goalkeeper=None,
                   owner_player=None):
        """添加一个效果"""
        # 检查是否已有同类型效果（叠加刷新时间，不叠加效果）
        for e in self.effects:
            if e.pu_type == pu_type:
                if target_player and e.target_player == target_player:
                    e.remaining = max(e.remaining, duration)
                    return
                if target_goalkeeper and e.target_goalkeeper == target_goalkeeper:
                    e.remaining = max(e.remaining, duration)
                    return
        self.effects.append(ActiveEffect(pu_type, duration, target_player, target_goalkeeper,
                                        owner_player))

    def update(self, dt=1/60):
        """更新所有效果，移除已过期的"""
        for e in self.effects:
            e.update(dt)
        self.effects = [e for e in self.effects if not e.is_expired]

    def has_effect(self, pu_type, target_player=None, target_goalkeeper=None):
        """检查目标是否有某效果"""
        for e in self.effects:
            if e.pu_type != pu_type:
                continue
            if target_player and e.target_player == target_player:
                return True
            if target_goalkeeper and e.target_goalkeeper == target_goalkeeper:
                return True
        return False

    def get_effect(self, pu_type, target_player=None, target_goalkeeper=None):
        """获取指定效果（用于读取剩余时间等）"""
        for e in self.effects:
            if e.pu_type != pu_type:
                continue
            if target_player and e.target_player == target_player:
                return e
            if target_goalkeeper and e.target_goalkeeper == target_goalkeeper:
                return e
        return None

    def get_effects_for(self, target_player=None, target_goalkeeper=None):
        """获取目标身上所有效果"""
        result = []
        for e in self.effects:
            if target_player and e.target_player == target_player:
                result.append(e)
            if target_goalkeeper and e.target_goalkeeper == target_goalkeeper:
                result.append(e)
        return result

    def get_effects_for_owner(self, owner_player=None):
        """获取指定拾取者拥有的所有效果（用于 UI 指示器）"""
        result = []
        for e in self.effects:
            if owner_player and e.owner_player == owner_player:
                result.append(e)
        return result

    def remove_effect(self, pu_type, target_player=None):
        """移除指定效果（如超级射门使用后移除）"""
        self.effects = [e for e in self.effects
                       if not (e.pu_type == pu_type
                               and (target_player is None or e.target_player == target_player))]

    def clear_all(self):
        self.effects.clear()


# ============================================================
#  道具生成器
# ============================================================

class PowerUpSpawner:
    """道具生成管理器 — 参数从 constants.py 读取"""

    SPAWN_INTERVAL = POWERUP_SPAWN_INTERVAL   # 每7秒尝试生成（@60fps）
    MAX_ON_FIELD = POWERUP_MAX_ON_FIELD       # 场上最多道具数
    MIN_SPAWN_DIST = 80    # 距离球员/球门的最小生成距离

    def __init__(self):
        self.timer = random.randint(180, self.SPAWN_INTERVAL)  # 首次生成稍快

    def update(self, dt=1/60):
        self.timer -= dt * 60

    @property
    def should_spawn(self):
        return self.timer <= 0

    def reset_timer(self):
        self.timer = self.SPAWN_INTERVAL + random.randint(-60, 120)

    @staticmethod
    def spawn(powerups, player1, player2):
        """尝试在场上生成一个道具"""
        if len(powerups) >= PowerUpSpawner.MAX_ON_FIELD:
            return None

        # 随机位置（避开球员和球门区）
        for _ in range(20):  # 最多尝试20次
            x = random.uniform(FIELD_LEFT + 60, FIELD_RIGHT - 60)
            y = random.uniform(FIELD_TOP + 40, FIELD_BOTTOM - 40)

            # 不要生成在球员身上
            if math.hypot(x - player1.x, y - player1.y) < PowerUpSpawner.MIN_SPAWN_DIST:
                continue
            if math.hypot(x - player2.x, y - player2.y) < PowerUpSpawner.MIN_SPAWN_DIST:
                continue

            # 不要生成在球门正前方太近
            if y > GOAL_TOP - 20 and y < GOAL_BOTTOM + 20:
                if x < FIELD_LEFT + 80 or x > FIELD_RIGHT - 80:
                    continue

            pu = PowerUp(x, y)
            powerups.append(pu)
            return pu

        return None
