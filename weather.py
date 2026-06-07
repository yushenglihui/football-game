"""
天气系统模块
支持晴天、雨天、雪天三种天气，雨天减速 15%，雪天减速 10%
"""

import pygame
import math
import random
from constants import *


class WeatherType:
    """天气类型"""
    SUNNY = 'sunny'
    RAINY = 'rainy'
    SNOWY = 'snowy'

    ALL = [SUNNY, RAINY, SNOWY]

    NAMES = {
        SUNNY: '☀️ 晴天',
        RAINY: '🌧️ 雨天',
        SNOWY: '❄️ 雪天',
    }

    @classmethod
    def get_random(cls):
        """随机天气（晴天概率 50%）"""
        r = random.random()
        if r < 0.5:
            return cls.SUNNY
        elif r < 0.8:
            return cls.RAINY
        else:
            return cls.SNOWY


class WeatherParticle:
    """天气粒子 — 雨滴或雪花"""

    def __init__(self, x, y, weather_type):
        self.x = float(x)
        self.y = float(y)
        self.weather_type = weather_type
        self.life = 1.0  # 0~1 用于淡入淡出

        if weather_type == WeatherType.RAINY:
            self.speed_y = random.uniform(400, 700)  # px/s
            self.speed_x = random.uniform(0.3, 1.5)
            self.size = random.uniform(1.0, 2.5)
            self.color = (180, 200, 230)
        else:  # snow
            self.speed_y = random.uniform(40, 100)
            self.speed_x = random.uniform(0.2, 0.8)
            self.size = random.uniform(2.5, 5.5)
            self.color = (230, 235, 245)
            self.drift_phase = random.uniform(0, math.pi * 2)
            self.drift_amplitude = random.uniform(10, 30)

        self.alpha = int(random.uniform(80, 180))

    def update(self, dt):
        """更新粒子位置"""
        self.y += self.speed_y * dt

        if self.weather_type == WeatherType.SNOWY:
            # 雪花正弦漂移
            self.drift_phase += dt * 2.0
            self.x += math.sin(self.drift_phase) * self.drift_amplitude * dt
        else:
            self.x += self.speed_x * 30 * dt  # 雨滴带风

    def is_dead(self):
        """是否已离开屏幕"""
        return self.y > SCREEN_HEIGHT + 20 or self.x < -50 or self.x > SCREEN_WIDTH + 50

    def draw(self, screen):
        """绘制粒子"""
        if self.weather_type == WeatherType.RAINY:
            # 雨滴：细长线段
            end_y = self.y + 8
            s = pygame.Surface((2, 10), pygame.SRCALPHA)
            pygame.draw.line(s, (*self.color, self.alpha),
                           (1, 0), (1, 8), max(1, int(self.size)))
            screen.blit(s, (int(self.x) - 1, int(self.y)))
        else:
            # 雪花：带发光的小圆
            s = pygame.Surface((int(self.size * 4), int(self.size * 4)), pygame.SRCALPHA)
            c = int(self.size * 2)
            pygame.draw.circle(s, (*self.color, self.alpha // 2), (c, c), int(self.size * 1.5))
            pygame.draw.circle(s, (*self.color, self.alpha), (c, c), int(self.size))
            pygame.draw.circle(s, (255, 255, 255, self.alpha // 3), (c - 1, c - 1), int(self.size * 0.4))
            screen.blit(s, (int(self.x - self.size * 2), int(self.y - self.size * 2)))


class WeatherSystem:
    """天气系统管理器"""

    # 粒子限制
    MAX_RAIN_PARTICLES = 150
    MAX_SNOW_PARTICLES = 100

    # 雨天生成率
    RAIN_SPAWN_RATE = 300   # 每秒生成数
    SNOW_SPAWN_RATE = 80

    def __init__(self):
        self._weather_type = WeatherType.SUNNY
        self.particles = []
        self._overlay = None       # 亮度覆盖层 (缓存)
        self._overlay_type = None
        self.friction_modifier = 1.0  # 球的摩擦系数
        self._spawn_accum = 0.0

    @property
    def weather_type(self):
        return self._weather_type

    def set_weather(self, weather_type):
        """设置天气类型"""
        if weather_type not in WeatherType.ALL:
            weather_type = WeatherType.SUNNY

        self._weather_type = weather_type
        self.particles.clear()
        self._spawn_accum = 0.0
        self._overlay = None  # 清除覆盖层缓存

        if weather_type == WeatherType.RAINY:
            self.friction_modifier = 0.85    # 减速 15%
        elif weather_type == WeatherType.SNOWY:
            self.friction_modifier = 0.90    # 减速 10%
        else:
            self.friction_modifier = 1.0

    def set_random(self):
        """随机天气"""
        self.set_weather(WeatherType.get_random())

    def update(self, dt):
        """更新天气系统"""
        if self._weather_type == WeatherType.SUNNY:
            return

        # 生成新粒子
        spawn_rate = (self.RAIN_SPAWN_RATE if self._weather_type == WeatherType.RAINY
                      else self.SNOW_SPAWN_RATE)
        max_particles = (self.MAX_RAIN_PARTICLES if self._weather_type == WeatherType.RAINY
                        else self.MAX_SNOW_PARTICLES)

        self._spawn_accum += spawn_rate * dt
        while self._spawn_accum >= 1.0 and len(self.particles) < max_particles:
            self._spawn_accum -= 1.0
            x = random.uniform(FIELD_LEFT - 40, FIELD_RIGHT + 40)
            y = random.uniform(-20, 10)  # 从屏幕上方生成
            self.particles.append(WeatherParticle(x, y, self._weather_type))

        # 更新现有粒子
        for p in self.particles:
            p.update(dt)

        # 移除死亡粒子
        self.particles = [p for p in self.particles if not p.is_dead()]

    def render(self, screen):
        """绘制天气效果"""
        if self._weather_type == WeatherType.SUNNY:
            return

        # 绘制所有粒子
        for p in self.particles:
            p.draw(screen)

        # 绘制亮度覆盖层
        self._draw_overlay(screen)

    def _draw_overlay(self, screen):
        """绘制天气亮度覆盖层"""
        if self._overlay is not None and self._overlay_type == self._weather_type:
            screen.blit(self._overlay, (0, 0))
            return

        # 创建覆盖层
        self._overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self._overlay_type = self._weather_type

        if self._weather_type == WeatherType.RAINY:
            # 雨天：暗蓝色调
            self._overlay.fill((20, 25, 60, 35))
        elif self._weather_type == WeatherType.SNOWY:
            # 雪天：亮白色调
            self._overlay.fill((200, 210, 230, 15))

        screen.blit(self._overlay, (0, 0))

    def get_ball_friction(self):
        """获取球的摩擦修正系数"""
        return self.friction_modifier
