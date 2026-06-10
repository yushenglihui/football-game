"""
辅助函数模块
包含各种绘图和辅助函数
"""

import pygame
import os
import sys
from constants import *


# ============================================================
#  安全字体加载器 — 跨平台字体回退链
#
#  重要：不使用 pygame.font.SysFont()！
#  因为 pygame 的 SysFont 在某些 Windows 系统上会触发
#  initsysfonts_win32 → ntpath.splitext 的 TypeError 崩溃。
#  改用 pygame.font.Font(path) 直接从字体文件加载。
# ============================================================

# 测试渲染的中文字符串 — 用于验证字体是否真正支持 CJK
_CJK_TEST_STRING = "绿茵豪门超级联赛Pro开始比赛模式选择训练操作说明返回"

# === 各平台字体文件路径 ===

_platform = sys.platform
_windir = os.environ.get('SystemRoot', 'C:\\Windows') if _platform == 'win32' else ''

if _platform == 'win32':
    # --- Windows 中文 ---
    _CJK_FONT_PATHS = [
        os.path.join(_windir, 'Fonts', 'msyh.ttc'),
        os.path.join(_windir, 'Fonts', 'msyhbd.ttc'),
        os.path.join(_windir, 'Fonts', 'simhei.ttf'),
        os.path.join(_windir, 'Fonts', 'simsun.ttc'),
    ]
    # --- Windows 英文 ---
    _EN_FONT_PATHS = [
        os.path.join(_windir, 'Fonts', 'impact.ttf'),
        os.path.join(_windir, 'Fonts', 'arial.ttf'),
        os.path.join(_windir, 'Fonts', 'arialbd.ttf'),
        os.path.join(_windir, 'Fonts', 'segoeui.ttf'),
        os.path.join(_windir, 'Fonts', 'tahoma.ttf'),
        os.path.join(_windir, 'Fonts', 'verdana.ttf'),
    ]
elif _platform == 'darwin':
    # --- macOS 中文 ---
    _CJK_FONT_PATHS = [
        '/System/Library/Fonts/PingFang.ttc',
        '/System/Library/Fonts/STHeiti Light.ttc',
        '/System/Library/Fonts/STHeiti Medium.ttc',
        '/Library/Fonts/Arial Unicode.ttf',
        '/System/Library/Fonts/Supplemental/Songti.ttc',
    ]
    # --- macOS 英文 ---
    _EN_FONT_PATHS = [
        '/System/Library/Fonts/Helvetica.ttc',
        '/System/Library/Fonts/Arial.ttf',
        '/Library/Fonts/Arial.ttf',
        '/System/Library/Fonts/SFNSDisplay.ttf',
    ]
else:
    # --- Linux 中文 ---
    _CJK_FONT_PATHS = [
        '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
        '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
        '/usr/share/fonts/opentype/noto/NotoSansSC-Regular.otf',
    ]
    # --- Linux 英文 ---
    _EN_FONT_PATHS = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
        '/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf',
        '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf',
    ]


def _font_supports_cjk(font):
    """测试字体是否能正确渲染中文字符"""
    try:
        test_surf = font.render(_CJK_TEST_STRING, True, (255, 255, 255))
        w, h = test_surf.get_size()
        expected_min_w = len(_CJK_TEST_STRING) * font.get_height() * 0.25
        return w > expected_min_w and h > 0
    except Exception:
        return False


def _try_load_font_file(path, size):
    """从文件路径加载字体 — 失败返回 None（不会崩溃）"""
    if not path or not os.path.exists(path):
        return None
    try:
        return pygame.font.Font(path, size)
    except Exception:
        return None


def _get_bundled_cjk_font_path():
    """获取捆绑的中文字体文件路径（simhei.ttf）"""
    base = get_base_path()
    candidates = [
        os.path.join(base, 'simhei.ttf'),
        os.path.join(base, 'assets', 'fonts', 'simhei.ttf'),
        os.path.join(base, 'assets', 'simhei.ttf'),
    ]
    if getattr(sys, 'frozen', False):
        candidates.insert(0, os.path.join(sys._MEIPASS, 'simhei.ttf'))
        candidates.insert(1, os.path.join(sys._MEIPASS, 'assets', 'fonts', 'simhei.ttf'))
        candidates.insert(2, os.path.join(sys._MEIPASS, 'assets', 'simhei.ttf'))
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def _find_cjk_font(size, bold=False):
    """查找支持中文的字体 — 仅用文件路径加载（绕过 SysFont bug）"""
    # === 回合 1: 尝试系统 CJK 字体文件 ===
    for path in _CJK_FONT_PATHS:
        font = _try_load_font_file(path, size)
        if font and _font_supports_cjk(font):
            font.set_bold(bold)
            return font, f"system:{os.path.basename(path)}"

    # === 回合 2: 尝试捆绑的 simhei.ttf ===
    bundled = _get_bundled_cjk_font_path()
    if bundled:
        font = _try_load_font_file(bundled, size)
        if font and _font_supports_cjk(font):
            font.set_bold(bold)
            return font, "bundled:simhei"

    # === 回合 3: 别无选择，回退到 pygame 默认字体 ===
    try:
        return pygame.font.Font(None, size), "default"
    except Exception:
        # 极端情况：返回一个匿名类实例，提供 render 方法的占位实现
        # 避免调用方因 font 为 None 而崩溃
        class _DummyFont:
            def render(self, text, antialias, color, background=None):
                # 返回一个 1x1 的透明 Surface，避免绘制崩溃
                s = pygame.Surface((1, 1), pygame.SRCALPHA)
                s.fill((0, 0, 0, 0))
                return s
            def get_height(self):
                return size
            def get_rect(self):
                return pygame.Rect(0, 0, 1, 1)
            def set_bold(self, val):
                pass
            def set_underline(self, val):
                pass
        return _DummyFont(), "dummy"


def _find_en_font(family, size, bold=False):
    """查找西文字体 — 优先文件路径加载，回退到 SysFont（带保护）"""
    # --- 回合 1: 尝试直接加载 Impact 字体文件 ---
    if _platform == 'win32':
        impact_paths = [
            os.path.join(_windir, 'Fonts', 'impact.ttf'),
            os.path.join(_windir, 'Fonts', 'arial.ttf'),
            os.path.join(_windir, 'Fonts', 'segoeui.ttf'),
        ]
        for path in impact_paths:
            font = _try_load_font_file(path, size)
            if font:
                font.set_bold(bold)
                return font, f"file:{os.path.basename(path)}"

    # --- 回合 2: 通用英文字体文件搜索 ---
    for path in _EN_FONT_PATHS:
        font = _try_load_font_file(path, size)
        if font:
            test_surf = font.render("ABCabc012", True, (255, 255, 255))
            if test_surf.get_width() > 0:
                font.set_bold(bold)
                return font, f"file:{os.path.basename(path)}"

    # --- 回合 3: SysFont 作为最后手段（带崩溃保护） ---
    try:
        font = pygame.font.SysFont(family, size, bold=bold)
        test_surf = font.render("ABCabc012", True, (255, 255, 255))
        if test_surf.get_width() > 0:
            return font, family
    except Exception:
        pass

    # --- 回合 4: pygame 默认字体 ---
    try:
        return pygame.font.Font(None, size), "default"
    except Exception:
        return None, "none"


# 全局字体缓存
_FONT_CACHE = {}
# CJK 字体查找结果缓存（一次查找，永久复用）
_CJK_FONT_BASE = None
_CJK_FONT_BASE_NAME = None


def get_safe_font(family, size, bold=False):
    """安全获取字体 — 绕过 pygame SysFont bug，直接加载字体文件

    对中文字体：系统 CJK 路径 → 捆绑字体 → 默认回退
    对西文字体：字体文件 → SysFont（保护模式） → 默认回退
    """
    cache_key = (family, size, bold)
    if cache_key in _FONT_CACHE:
        return _FONT_CACHE[cache_key]

    family_lower = family.lower()

    # 判断是否是中文字体请求
    is_cjk = any(kw in family_lower for kw in (
        'microsoftyahei', 'simhei', 'simsun', 'noto', 'wqy',
        'sourcehan', 'pingfang', 'heiti', 'stheiti', 'applegothic',
    ))

    if is_cjk:
        global _CJK_FONT_BASE, _CJK_FONT_BASE_NAME
        # 复用第一次成功找到的 CJK 字体来源
        if _CJK_FONT_BASE_NAME is not None:
            if _CJK_FONT_BASE_NAME.startswith("system:"):
                # 从系统路径重建
                filename = _CJK_FONT_BASE_NAME.split(":", 1)[1]
                for path in _CJK_FONT_PATHS:
                    if os.path.basename(path) == filename:
                        font = _try_load_font_file(path, size)
                        if font:
                            font.set_bold(bold)
                            _FONT_CACHE[cache_key] = (font, family)
                            return font, family
            elif _CJK_FONT_BASE_NAME == "bundled:simhei":
                bundled = _get_bundled_cjk_font_path()
                if bundled:
                    font = _try_load_font_file(bundled, size)
                    if font:
                        font.set_bold(bold)
                        _FONT_CACHE[cache_key] = (font, family)
                        return font, family

        # 首次查找
        font, source_name = _find_cjk_font(size, bold)
        if font is not None:
            _CJK_FONT_BASE = font
            _CJK_FONT_BASE_NAME = source_name
    else:
        font, _ = _find_en_font(family, size, bold)
        if font is None:
            try:
                font = pygame.font.Font(None, size)
            except Exception:
                font = None

    _FONT_CACHE[cache_key] = (font, family)
    return font, family


def get_base_path():
    """获取资源根目录 — 兼容 PyInstaller 打包（sys._MEIPASS）"""
    if getattr(sys, 'frozen', False):
        # PyInstaller: 优先 _MEIPASS，回退到 exe 目录
        meipass = getattr(sys, '_MEIPASS', None)
        if meipass and os.path.isdir(meipass):
            return meipass
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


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
    font, _ = get_safe_font("Arial", size // 4, bold=True)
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
_gradient_cache = {}

def create_gradient_surface(width, height, color1, color2, vertical=True):
    """创建渐变表面（带缓存，避免每帧重复生成相同渐变）"""
    # 将可变参数转为可哈希键
    c1 = tuple(color1) if not isinstance(color1, tuple) else color1
    c2 = tuple(color2) if not isinstance(color2, tuple) else color2
    key = (width, height, c1, c2, vertical)
    if key in _gradient_cache:
        return _gradient_cache[key]

    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    a1 = c1[3] if len(c1) > 3 else 255
    a2 = c2[3] if len(c2) > 3 else 255
    for i in range(height if vertical else width):
        ratio = i / (height if vertical else width)
        r = int(c1[0] + (c2[0] - c1[0]) * ratio)
        g = int(c1[1] + (c2[1] - c1[1]) * ratio)
        b = int(c1[2] + (c2[2] - c1[2]) * ratio)
        a = int(a1 + (a2 - a1) * ratio)
        if vertical:
            pygame.draw.line(surface, (r, g, b, a), (0, i), (width, i))
        else:
            pygame.draw.line(surface, (r, g, b, a), (i, 0), (i, height))
    _gradient_cache[key] = surface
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


# ============================================================
#  响应式布局工具
#  UI 设计基准分辨率：1000×620
#  其他分辨率下使用缩放因子调整面板尺寸
# ============================================================

_DESIGN_W = 1000
_DESIGN_H = 620


def get_layout_scale():
    """获取当前分辨率相对设计分辨率的缩放因子（限制在 0.8~1.2）"""
    from constants import SCREEN_WIDTH, SCREEN_HEIGHT
    sx = SCREEN_WIDTH / _DESIGN_W
    sy = SCREEN_HEIGHT / _DESIGN_H
    scale = min(sx, sy)
    return max(0.8, min(1.2, scale))


def scale_x(val):
    """X 轴缩放（基于宽度比例）"""
    from constants import SCREEN_WIDTH
    return int(val * SCREEN_WIDTH / _DESIGN_W)


def scale_y(val):
    """Y 轴缩放（基于高度比例）"""
    from constants import SCREEN_HEIGHT
    return int(val * SCREEN_HEIGHT / _DESIGN_H)


def fit_panel(design_w, design_h, min_margin=40):
    """返回适合当前屏幕的面板尺寸 (w, h)，保证至少 min_margin 的边距"""
    from constants import SCREEN_WIDTH, SCREEN_HEIGHT
    w = min(design_w, SCREEN_WIDTH - min_margin * 2)
    h = min(design_h, SCREEN_HEIGHT - min_margin * 2)
    return w, h