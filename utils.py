"""
辅助函数模块
包含各种绘图和辅助函数
"""

import pygame
import os
import sys
from constants import *


def get_base_path():
    """获取资源根目录 — 兼容 PyInstaller 打包（sys._MEIPASS）"""
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(__file__)


# === 队徽资源路径 ===
ASSETS_DIR = os.path.join(get_base_path(), "assets")
LOGOS_DIR = os.path.join(ASSETS_DIR, "logos")


def load_team_logo(team, size=80):
    """加载队徽图片，如果不存在则返回None"""
    logo_path = os.path.join(LOGOS_DIR, f"{team['logo']}.png")
    if os.path.exists(logo_path):
        try:
            logo = pygame.image.load(logo_path).convert_alpha()
            return pygame.transform.smoothscale(logo, (size, size))
        except (pygame.error, OSError):
            return None
    return None


def create_team_logo_surface(team, size=80):
    """生成简单风格的球队队徽"""
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (size // 2, size // 2)
    radius = size // 2 - 4
    
    # 外圈
    pygame.draw.circle(surface, (50, 50, 60), center, radius)
    pygame.draw.circle(surface, (255, 255, 255), center, radius - 3, 2)
    
    # 中间颜色填充
    pygame.draw.circle(surface, team["color"], center, radius - 8)
    
    # 球队缩写
    font = pygame.font.SysFont("Arial", size // 4, bold=True)
    text_surf = font.render(team["short"], True, (255, 255, 255))
    text_rect = text_surf.get_rect(center=center)
    surface.blit(text_surf, text_rect)
    
    return surface


# === 粒子系统 ===
class Particle:
    def __init__(self, x, y, color, speed_x, speed_y, life, size):
        self.x, self.y = x, y
        self.color = color
        self.speed_x, self.speed_y = speed_x, speed_y
        self.life = life
        self.max_life = life
        self.size = size

    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.life -= 1
        self.speed_x *= 0.98
        self.speed_y *= 0.98

    def draw(self, screen):
        alpha = int(255 * (self.life / self.max_life))
        s = pygame.Surface((int(self.size * 2), int(self.size * 2)), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, alpha), (int(self.size), int(self.size)), int(self.size))
        screen.blit(s, (int(self.x - self.size), int(self.y - self.size)))


# === 渐变辅助函数 ===
def create_gradient_surface(width, height, color1, color2, vertical=True):
    """创建渐变表面"""
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    # 提取 alpha（如果有）
    a1 = color1[3] if len(color1) > 3 else 255
    a2 = color2[3] if len(color2) > 3 else 255
    for i in range(height if vertical else width):
        ratio = i / (height if vertical else width)
        r = int(color1[0] + (color2[0] - color1[0]) * ratio)
        g = int(color1[1] + (color2[1] - color1[1]) * ratio)
        b = int(color1[2] + (color2[2] - color1[2]) * ratio)
        a = int(a1 + (a2 - a1) * ratio)
        if vertical:
            pygame.draw.line(surface, (r, g, b, a), (0, i), (width, i))
        else:
            pygame.draw.line(surface, (r, g, b, a), (i, 0), (i, height))
    return surface


def draw_glow_circle(screen, x, y, radius, color, glow_radius=20):
    """绘制发光圆形"""
    for i in range(glow_radius, 0, -2):
        alpha = int(30 * (1 - i / glow_radius))
        s = pygame.Surface((i * 2, i * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*color, alpha), (i, i), i)
        screen.blit(s, (int(x) - i, int(y) - i))
    pygame.draw.circle(screen, color, (int(x), int(y)), radius)


def draw_glass_panel(screen, rect, bg_color, border_color, border_width=2):
    """绘制玻璃面板"""
    panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*bg_color, 220), panel.get_rect(), border_radius=16)
    pygame.draw.rect(panel, (*border_color, 150), panel.get_rect(), border_width, border_radius=16)
    screen.blit(panel, (rect.x, rect.y))


def draw_shimmer_text(screen, font, text, pos, color, shimmer_color=WHITE):
    """绘制闪烁文字"""
    base_surf = font.render(text, True, color)
    shimmer_surf = font.render(text, True, shimmer_color)
    screen.blit(base_surf, pos)
    screen.blit(shimmer_surf, (pos[0] + 1, pos[1] + 1), special_flags=pygame.BLEND_RGBA_ADD)