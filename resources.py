"""
资源管理器模块
单例模式，缓存字体和渐变曲面，避免每帧重复创建
"""

import pygame
from utils import create_gradient_surface, get_safe_font


class ResourceManager:
    """单例资源缓存 — 字体、渐变曲面、可重用 Surface"""

    _instance = None

    def __init__(self):
        self._fonts = {}       # (family, size, bold) → pygame.font.Font
        self._gradients = {}   # (w, h, c1_r, c1_g, c1_b, c1_a, c2_r, c2_g, c2_b, c2_a, vertical) → Surface
        self._surfaces = {}    # str key → Surface (通用命名缓存)

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ============================================================
    #  字体缓存
    # ============================================================

    def get_font(self, family, size, bold=False):
        """获取或创建字体，结果无限期缓存"""
        key = (family, size, bold)
        if key not in self._fonts:
            font, _ = get_safe_font(family, size, bold)
            self._fonts[key] = font
        return self._fonts[key]

    # ============================================================
    #  渐变曲面缓存
    # ============================================================

    def get_gradient(self, width, height, color1, color2, vertical=True):
        """获取或创建渐变曲面。颜色参数支持 RGB 或 RGBA"""
        # 展平颜色为可哈希的元组
        c1_flat = (color1[0], color1[1], color1[2],
                   color1[3] if len(color1) > 3 else 255)
        c2_flat = (color2[0], color2[1], color2[2],
                   color2[3] if len(color2) > 3 else 255)
        key = (width, height, c1_flat, c2_flat, vertical)

        if key not in self._gradients:
            self._gradients[key] = create_gradient_surface(
                width, height, color1, color2, vertical
            )
        return self._gradients[key]

    # ============================================================
    #  通用 Surface 缓存
    # ============================================================

    def get_surface(self, key, constructor_fn):
        """获取或创建指定名称的 Surface。constructor_fn 仅在缓存未命中时调用"""
        if key not in self._surfaces:
            self._surfaces[key] = constructor_fn()
        return self._surfaces[key]

    # ============================================================
    #  预热
    # ============================================================

    def preload_all(self):
        """预热所有常用字体，避免首帧卡顿"""
        common_fonts = [
            # 核心 UI 字体
            ("microsoftyahei", 45, True),    # title
            ("microsoftyahei", 36, True),    # large
            ("microsoftyahei", 24, True),    # medium
            ("microsoftyahei", 18, True),    # small
            ("microsoftyahei", 22, True),    # HUD team name
            ("microsoftyahei", 16, False),   # HUD timer
            ("microsoftyahei", 11, True),    # bar labels
            # Impact 系列（比分和特效）
            ("Impact", 32, False),        # score
            ("Impact", 48, False),        # game over score
            ("Impact", 52, False),        # stats score
            ("Impact", 90, False),        # goal glow
            ("Impact", 60, False),        # goal flash
            ("Impact", 100, False),       # highlight text
            # Arial (队徽文字)
            ("Arial", 20, True),          # logo short name
        ]
        for family, size, bold in common_fonts:
            self.get_font(family, size, bold)

    # ============================================================
    #  清理
    # ============================================================

    def clear_all(self):
        """清空所有缓存（测试或配置变更时使用）"""
        self._fonts.clear()
        self._gradients.clear()
        self._surfaces.clear()

    # ============================================================
    #  字段背景缓存模式（来源：menu_animation.py 的 _cache_field 模式）
    # ============================================================

    def get_or_create_field(self, constructor_fn):
        """获取或创建缓存的场地图。constructor_fn 仅在首次调用时执行"""
        return self.get_surface("_cached_field", constructor_fn)

    # ============================================================
    #  队徽缩放缓存（避免每帧 pygame.transform.scale）
    # ============================================================

    def get_logo_scaled(self, logo_surface, target_w, target_h):
        """获取预缩放的队徽，结果无限期缓存。
        使用 id(logo_surface) 作为原始图标识，同一原图同尺寸只缩放一次。
        """
        logo_id = id(logo_surface)
        key = f"_logo_{logo_id}_{target_w}x{target_h}"
        def _scale():
            return pygame.transform.scale(logo_surface, (target_w, target_h))
        return self.get_surface(key, _scale)
