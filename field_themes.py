"""
场地主题模块
定义 4 种比赛场地主题：经典绿茵、室内球馆、街头水泥、沙滩足球
"""

import pygame
import math
from constants import *


class FieldTheme:
    """场地主题定义"""

    def __init__(self, key, name, description,
                 field_dark, field_light, line_color, boundary_color,
                 goal_color, goal_inner1, goal_inner2,
                 markings_color=None, center_circle_color=None,
                 ball_bounce_mult=1.0, ball_friction_mod=1.0,
                 smaller_field=False, chain_link_goals=False,
                 palm_trees=False, graffiti=False, wall_visuals=False):
        self.key = key
        self.name = name
        self.description = description
        self.field_dark = field_dark
        self.field_light = field_light
        self.line_color = line_color
        self.boundary_color = boundary_color
        self.goal_color = goal_color
        self.goal_inner1 = goal_inner1
        self.goal_inner2 = goal_inner2
        self.markings_color = markings_color or line_color
        self.center_circle_color = center_circle_color or line_color
        self.ball_bounce_mult = ball_bounce_mult
        self.ball_friction_mod = ball_friction_mod
        self.smaller_field = smaller_field
        self.chain_link_goals = chain_link_goals
        self.palm_trees = palm_trees
        self.graffiti = graffiti
        self.wall_visuals = wall_visuals


# ============================================================
#  4 个场地主题定义
# ============================================================

THEMES = {
    'classic': FieldTheme(
        key='classic',
        name='经典绿茵',
        description='传统草地足球场',
        field_dark=(28, 115, 57),        # #1C7339
        field_light=(35, 130, 66),       # #238242
        line_color=(255, 255, 255),
        boundary_color=(255, 255, 255),
        goal_color=(255, 255, 255),
        goal_inner1=(50, 55, 75),
        goal_inner2=(35, 40, 60),
        ball_bounce_mult=1.0,
        ball_friction_mod=1.0,
    ),
    'indoor': FieldTheme(
        key='indoor',
        name='室内球馆',
        description='室内木地板场馆',
        field_dark=(140, 100, 60),       # 深木色
        field_light=(180, 140, 100),     # 浅木色
        line_color=(255, 220, 80),       # 暖色灯光线
        boundary_color=(255, 200, 50),
        goal_color=(200, 200, 220),
        goal_inner1=(50, 50, 70),
        goal_inner2=(30, 30, 50),
        markings_color=(240, 200, 80),
        center_circle_color=(255, 220, 100),
        ball_bounce_mult=1.15,           # 木地板球弹更高
        ball_friction_mod=1.01,          # 木地板球速保持好（轻微减速）
        wall_visuals=True,               # 边界墙装饰
    ),
    'street': FieldTheme(
        key='street',
        name='街头水泥',
        description='街头水泥地足球',
        field_dark=(85, 85, 95),         # 深灰水泥
        field_light=(120, 120, 130),     # 浅灰水泥
        line_color=(200, 190, 60),       # 喷漆黄
        boundary_color=(220, 210, 80),
        goal_color=(160, 160, 170),
        goal_inner1=(70, 70, 80),
        goal_inner2=(50, 50, 60),
        markings_color=(200, 190, 70),
        center_circle_color=(210, 200, 80),
        ball_bounce_mult=1.25,           # 水泥地高反弹
        ball_friction_mod=1.005,         # 水泥地球速略快
        chain_link_goals=True,           # 铁丝网球门
        graffiti=True,                   # 涂鸦装饰
    ),
    'beach': FieldTheme(
        key='beach',
        name='沙滩足球',
        description='热带沙滩足球场',
        field_dark=(200, 170, 120),      # 湿沙色
        field_light=(230, 200, 155),     # 干沙色
        line_color=(160, 140, 100),      # 沙线
        boundary_color=(180, 155, 110),
        goal_color=(190, 170, 140),
        goal_inner1=(130, 110, 70),
        goal_inner2=(150, 130, 90),
        markings_color=(170, 150, 110),
        center_circle_color=(165, 145, 105),
        ball_bounce_mult=0.7,            # 沙子吸震
        ball_friction_mod=0.95,          # 沙子明显减速
        smaller_field=True,              # 沙滩场小 80%
        palm_trees=True,                 # 棕榈树装饰
    ),
}


def get_theme(key='classic'):
    """获取指定主题，不存在则返回经典"""
    return THEMES.get(key, THEMES['classic'])


def get_theme_list():
    """获取所有可用主题"""
    return list(THEMES.keys())


# ============================================================
#  主题装饰绘制函数
# ============================================================

def draw_palm_trees(screen, theme):
    """绘制沙滩主题棕榈树"""
    tree_positions = [
        (FIELD_LEFT - 80, FIELD_TOP + 60),
        (FIELD_LEFT - 90, FIELD_BOTTOM - 60),
        (FIELD_RIGHT + 80, FIELD_TOP + 60),
        (FIELD_RIGHT + 90, FIELD_BOTTOM - 60),
    ]
    for tx, ty in tree_positions:
        # 树干
        trunk_h = 80
        trunk_w = 8
        pygame.draw.rect(screen, (120, 80, 50),
                        (tx - trunk_w // 2, ty, trunk_w, trunk_h))
        # 树冠 (几片扇形叶子)
        for leaf_angle in [-0.6, -0.2, 0.2, 0.6]:
            leaf_x = tx + math.cos(leaf_angle - math.pi / 2) * 35
            leaf_y = ty + math.sin(leaf_angle - math.pi / 2) * 20
            for r in range(25, 5, -5):
                alpha = 40 if r > 15 else 60
                s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (40, 120, 40, alpha), (r, r), r)
                screen.blit(s, (leaf_x - r, leaf_y - r))


def draw_graffiti(screen, theme):
    """绘制街头主题涂鸦 — 随机彩色斑点（颜色基于位置哈希，避免每帧闪烁）"""
    graffiti_positions = [
        (FIELD_LEFT + 80, CENTER_Y + 40),
        (CENTER_X - 100, FIELD_TOP + 20),
        (FIELD_RIGHT - 120, CENTER_Y - 60),
        (CENTER_X + 60, FIELD_BOTTOM - 30),
        (FIELD_LEFT + 200, FIELD_TOP + 25),
    ]
    all_colors = [(255, 100, 100), (100, 255, 100), (100, 100, 255),
                  (255, 255, 100), (255, 100, 255), (100, 255, 255)]
    for i, (gx, gy) in enumerate(graffiti_positions):
        # 基于位置哈希选择颜色和大小，确保每帧一致
        seed = gx * 31 + gy * 17
        color = all_colors[seed % len(all_colors)]
        size = 12 + (seed % 11)
        s = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*color, 50), (size, size), size)
        pygame.draw.circle(s, (*color, 100), (size, size), size - 4)
        screen.blit(s, (gx - size, gy - size))


def draw_wall_visuals(screen, theme):
    """绘制室内主题边界墙"""
    wall_color = (100, 80, 60, 80)
    wall_thickness = 8

    # 顶部和底部墙
    top_wall = pygame.Surface((FIELD_WIDTH, wall_thickness), pygame.SRCALPHA)
    top_wall.fill(wall_color)
    screen.blit(top_wall, (FIELD_LEFT, FIELD_TOP - wall_thickness))

    bottom_wall = pygame.Surface((FIELD_WIDTH, wall_thickness), pygame.SRCALPHA)
    bottom_wall.fill(wall_color)
    screen.blit(bottom_wall, (FIELD_LEFT, FIELD_BOTTOM))

    # 墙面纹理线（使用不带 alpha 的颜色避免 RGBA 直接绘制到普通屏幕）
    for i in range(0, FIELD_WIDTH, 40):
        pygame.draw.line(screen, (140, 120, 80),
                        (FIELD_LEFT + i, FIELD_TOP - wall_thickness),
                        (FIELD_LEFT + i, FIELD_TOP + 5), 1)
        pygame.draw.line(screen, (140, 120, 80),
                        (FIELD_LEFT + i, FIELD_BOTTOM),
                        (FIELD_LEFT + i, FIELD_BOTTOM + wall_thickness), 1)


def draw_chain_link_goal(screen, side, theme, goal_net_shake=0):
    """绘制街头主题铁丝网球门"""
    if side == 'left':
        start_x = FIELD_LEFT - GOAL_WIDTH + 5
        end_x = FIELD_LEFT - 5
    else:
        start_x = FIELD_RIGHT + 5
        end_x = FIELD_RIGHT + GOAL_WIDTH - 5

    y_start = GOAL_TOP + 5
    y_end = GOAL_BOTTOM - 5
    metal_color = (140, 145, 155, 180)

    # 使用临时 SRCALPHA Surface 避免 RGBA 直接绘制到普通屏幕
    net_w = int(abs(end_x - start_x)) + 20
    net_h = int(y_end - y_start) + 20
    net_surf = pygame.Surface((net_w, net_h), pygame.SRCALPHA)
    offset_x = int(min(start_x, end_x)) - 10
    offset_y = int(y_start) - 10

    # 铁丝网交叉图案
    spacing = 10
    for x in range(int(start_x), int(end_x), spacing):
        shake = goal_net_shake * math.sin(x * 0.5) * 2 if goal_net_shake else 0
        for y in range(int(y_start), int(y_end), spacing):
            # X 形交叉线
            pygame.draw.line(net_surf, metal_color,
                           (x - offset_x - spacing // 2 + shake, y - offset_y - spacing // 2),
                           (x - offset_x + spacing // 2 + shake, y - offset_y + spacing // 2), 1)
            pygame.draw.line(net_surf, metal_color,
                           (x - offset_x - spacing // 2 + shake, y - offset_y + spacing // 2),
                           (x - offset_x + spacing // 2 + shake, y - offset_y - spacing // 2), 1)

    screen.blit(net_surf, (offset_x, offset_y))
