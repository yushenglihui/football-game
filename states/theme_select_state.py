"""场地与天气选择状态 — 独立页面，带实时预览"""
import pygame
from states.base import GameState
from constants import GOLD_TEAM, WHITE, SILVER_TEAM, CENTER_X, SCREEN_WIDTH, SCREEN_HEIGHT
from ui import create_gradient_surface
from field_themes import get_theme, THEMES
from weather import WeatherType
from sound_manager import SoundManager


class ThemeSelectState(GameState):
    def enter(self):
        g = self.game
        self._init_layout()

    def _init_layout(self):
        """初始化按钮布局"""
        # 主题卡片
        card_w, card_h = 130, 130
        gap = 20
        total_w = card_w * 4 + gap * 3
        start_x = (SCREEN_WIDTH - total_w) // 2
        card_y = 100
        self._theme_rects = []
        for i, tkey in enumerate(THEMES.keys()):
            rx = start_x + i * (card_w + gap)
            self._theme_rects.append((pygame.Rect(rx, card_y, card_w, card_h), tkey))

        # 小场地预览 + 物理信息面板
        self._preview_rect = pygame.Rect(100, 275, 320, 190)
        self._info_rect = pygame.Rect(580, 275, 320, 190)

        # 天气按钮
        weather_btn_w, weather_btn_h = 130, 50
        weather_gap = 15
        weather_total = weather_btn_w * 4 + weather_gap * 3
        weather_start_x = (SCREEN_WIDTH - weather_total) // 2
        weather_y = 490
        self._weather_rects = []
        weather_types = [
            (WeatherType.SUNNY, WeatherType.NAMES.get(WeatherType.SUNNY, '☀️ 晴天')),
            (WeatherType.RAINY, WeatherType.NAMES.get(WeatherType.RAINY, '🌧️ 雨天')),
            (WeatherType.SNOWY, WeatherType.NAMES.get(WeatherType.SNOWY, '❄️ 雪天')),
            ('random', '🎲 随机'),
        ]
        for i, (wtype, wname) in enumerate(weather_types):
            rx = weather_start_x + i * (weather_btn_w + weather_gap)
            self._weather_rects.append((pygame.Rect(rx, weather_y, weather_btn_w, weather_btn_h), wtype, wname))

        # 底部按钮
        self._btn_back = pygame.Rect(230, 560, 200, 48)
        self._btn_start = pygame.Rect(570, 560, 240, 48)

    def handle_event(self, event):
        g = self.game
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            sm = SoundManager.get_instance()

            # 主题选择
            for rect, tkey in self._theme_rects:
                if rect.collidepoint(mp):
                    sm.play("menu_click")
                    g.field_theme_key = tkey
                    g.field_theme = None  # 强制重载
                    return None

            # 天气选择
            for rect, wtype, _ in self._weather_rects:
                if rect.collidepoint(mp):
                    sm.play("menu_click")
                    g.weather_selection = wtype
                    return None

            # 导航
            if self._btn_back.collidepoint(mp):
                sm.play("menu_click")
                if g.two_player:
                    return "MODE_SELECT"
                else:
                    return "DIFFICULTY_SELECT"
            elif self._btn_start.collidepoint(mp):
                sm.play("menu_click")
                g.reset_game()
                return "PLAYING"

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "SETUP"

        return None

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        font_m = g.font_medium
        font_s = g.font_small

        # 背景
        bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (5, 8, 20), (20, 30, 55), vertical=True)
        screen.blit(bg, (0, 0))

        # 标题
        title = font_m.render("⚽ 选择场地与天气", True, GOLD_TEAM)
        screen.blit(title, title.get_rect(center=(CENTER_X, 45)))

        mp = pygame.mouse.get_pos()

        # 绘制主题卡片
        self._draw_theme_cards(screen, font_s, mp)

        # 绘制预览 + 信息
        self._draw_preview(screen, font_s, font_m)
        self._draw_physics_info(screen, font_s, font_m)

        # 绘制天气按钮
        self._draw_weather_buttons(screen, font_s, mp)

        # 底部按钮
        self._draw_button(screen, self._btn_back, "← 返回", (80, 90, 110), font_m, mp)
        self._draw_button(screen, self._btn_start, "⚽ 开始比赛!", GOLD_TEAM, font_m, mp)

        # 提示文字
        tip = font_s.render("点击主题卡片或天气按钮即可预览效果 ↓", True, (120, 130, 150))
        screen.blit(tip, tip.get_rect(center=(CENTER_X, 80)))

    def _draw_theme_cards(self, screen, font_s, mp):
        """绘制4个主题预览卡片"""
        g = self.game
        for rect, tkey in self._theme_rects:
            theme = get_theme(tkey)
            is_selected = (g.field_theme_key == tkey)
            is_hover = rect.collidepoint(mp)

            # 预览渐变
            preview = create_gradient_surface(rect.width - 8, rect.height - 40,
                theme.field_dark, theme.field_light, vertical=True)
            screen.blit(preview, (rect.x + 4, rect.y + 4))

            # 边框
            bc = GOLD_TEAM if is_selected else (WHITE if is_hover else theme.line_color)
            bw = 4 if is_selected else (2 if is_hover else 1)
            pygame.draw.rect(screen, bc, rect, bw, border_radius=12)

            # 名称
            name = font_s.render(theme.name, True, WHITE)
            screen.blit(name, name.get_rect(center=(rect.centerx, rect.bottom - 16)))

            # 选中标记
            if is_selected:
                check = font_s.render("✓", True, GOLD_TEAM)
                screen.blit(check, (rect.right - 20, rect.top + 2))

    def _draw_preview(self, screen, font_s, font_m):
        """小场地预览"""
        g = self.game
        rect = self._preview_rect
        theme = g._get_theme()

        # 背景面板
        panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 100))
        screen.blit(panel, (rect.x, rect.y))
        pygame.draw.rect(screen, (60, 70, 90), rect, 2, border_radius=10)

        # 标题
        lbl = font_s.render("🏟️ 场地预览", True, WHITE)
        screen.blit(lbl, (rect.x + 10, rect.y + 6))

        # 简化场地
        field_margin = 30
        fx = rect.x + field_margin
        fy = rect.y + 35
        fw = rect.width - field_margin * 2
        fh = rect.height - 45
        ball_radius = 5

        # 场地背景
        field_bg = create_gradient_surface(fw, fh, theme.field_dark, theme.field_light, vertical=True)
        screen.blit(field_bg, (fx, fy))

        # 边界
        pygame.draw.rect(screen, theme.line_color, (fx, fy, fw, fh), 1)

        # 中线
        mid_x = fx + fw // 2
        pygame.draw.line(screen, theme.line_color, (mid_x, fy), (mid_x, fy + fh), 1)

        # 中圈
        circle_r = min(35, fw // 6)
        pygame.draw.circle(screen, theme.center_circle_color, (mid_x, fy + fh // 2), circle_r, 1)

        # 球门
        goal_w, goal_h = 10, int(fh * 0.35)
        goal_y = fy + (fh - goal_h) // 2
        pygame.draw.rect(screen, theme.goal_color, (fx - 2, goal_y, goal_w + 2, goal_h), 2)
        pygame.draw.rect(screen, theme.goal_color, (fx + fw - goal_w, goal_y, goal_w + 2, goal_h), 2)

        # 球员 + 球
        player_r = 8
        # 左球员
        pygame.draw.circle(screen, g.color_left, (fx + fw // 4, fy + fh // 2), player_r)
        pygame.draw.circle(screen, WHITE, (fx + fw // 4, fy + fh // 2), player_r, 1)
        # 右球员
        pygame.draw.circle(screen, g.color_right, (fx + fw * 3 // 4, fy + fh // 2), player_r)
        pygame.draw.circle(screen, WHITE, (fx + fw * 3 // 4, fy + fh // 2), player_r, 1)
        # 球
        pygame.draw.circle(screen, WHITE, (fx + fw // 2, fy + fh // 2 + 10), ball_radius)

        # 天气叠加（位置基于哈希，避免每帧闪烁）
        wt = g.weather_selection if g.weather_selection != 'random' else WeatherType.SUNNY
        if wt == WeatherType.RAINY:
            overlay = pygame.Surface((fw, fh), pygame.SRCALPHA)
            overlay.fill((20, 25, 60, 50))
            # 雨线 — 位置基于索引哈希，每帧一致，绘制到 SRCALPHA Surface 上
            for i in range(8):
                rx = 10 + ((i * 47 + 13) % (fw - 20))
                ry = 5 + ((i * 31 + 7) % (fh - 25))
                pygame.draw.line(overlay, (120, 160, 220, 100), (rx, ry), (rx - 1, ry + 12), 2)
            screen.blit(overlay, (fx, fy))
        elif wt == WeatherType.SNOWY:
            overlay = pygame.Surface((fw, fh), pygame.SRCALPHA)
            overlay.fill((200, 210, 230, 25))
            # 雪花 — 位置基于索引哈希，每帧一致，绘制到 SRCALPHA Surface 上
            for i in range(10):
                sx = 8 + ((i * 53 + 19) % (fw - 16))
                sy = 8 + ((i * 37 + 11) % (fh - 16))
                pygame.draw.circle(overlay, (255, 255, 255, 120), (sx, sy), 3)
            screen.blit(overlay, (fx, fy))

    def _draw_physics_info(self, screen, font_s, font_m):
        """物理属性信息面板"""
        g = self.game
        rect = self._info_rect
        theme = g._get_theme()
        wt = g.weather_selection if g.weather_selection != 'random' else WeatherType.SUNNY

        # 背景
        panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 100))
        screen.blit(panel, (rect.x, rect.y))
        pygame.draw.rect(screen, (60, 70, 90), rect, 2, border_radius=10)

        lbl = font_s.render("📊 物理属性", True, WHITE)
        screen.blit(lbl, (rect.x + 10, rect.y + 6))

        # 计算复合效果（直接根据天气类型获得摩擦系数）
        if wt == WeatherType.RAINY:
            weather_fric = 0.85
        elif wt == WeatherType.SNOWY:
            weather_fric = 0.90
        else:
            weather_fric = 1.0

        bounce = theme.ball_bounce_mult
        friction = theme.ball_friction_mod * weather_fric
        effective_bounce = int(0.55 * bounce * 100)

        def speed_label(f):
            if f >= 1.02: return "快速 ⚡"
            elif f >= 0.96: return "正常 🏃"
            else: return "缓慢 🐌"

        lines = [
            f"🎯 弹跳: {bounce:.2f}x (反弹 {effective_bounce}%)",
            f"🛞 摩擦: {theme.ball_friction_mod:.2f} x {weather_fric:.2f} = {friction:.3f}",
            f"⚡ 球速: {speed_label(friction)}",
            f"🌤️ 天气: {WeatherType.NAMES.get(wt, '晴天')}",
            f"📐 描述: {theme.name}",
        ]

        y = rect.y + 36
        for line in lines:
            color = WHITE if '摩擦' in line or '弹跳' in line else SILVER_TEAM
            if '快速' in line:
                color = (100, 220, 100)
            elif '缓慢' in line:
                color = (220, 160, 80)
            txt = font_s.render(line, True, color)
            screen.blit(txt, (rect.x + 14, y))
            y += 28

    def _draw_weather_buttons(self, screen, font_s, mp):
        """绘制天气选择按钮"""
        g = self.game
        for rect, wtype, wname in self._weather_rects:
            is_selected = (g.weather_selection == wtype)
            is_hover = rect.collidepoint(mp)

            bg_c = (60, 80, 120) if is_hover else (40, 55, 80)
            btn_bg = create_gradient_surface(rect.width, rect.height, bg_c, (25, 35, 55), vertical=True)
            screen.blit(btn_bg, (rect.x, rect.y))

            bc = GOLD_TEAM if is_selected else (WHITE if is_hover else (80, 90, 110))
            bw = 3 if is_selected else 2
            pygame.draw.rect(screen, bc, rect, bw, border_radius=10)

            txt = font_s.render(wname, True, WHITE if is_selected else SILVER_TEAM)
            screen.blit(txt, txt.get_rect(center=rect.center))

            if is_selected:
                check = font_s.render("✓", True, GOLD_TEAM)
                screen.blit(check, (rect.right - 18, rect.top + 2))

    def _draw_button(self, screen, rect, text, color, font, mp):
        is_hover = rect.collidepoint(mp)
        bg_c = (min(255, color[0] + 40), min(255, color[1] + 40),
                min(255, color[2] + 40)) if is_hover else (30, 40, 55)
        btn_bg = create_gradient_surface(rect.width, rect.height, bg_c, (20, 30, 45), vertical=True)
        screen.blit(btn_bg, (rect.x, rect.y))
        bc = WHITE if is_hover else color
        pygame.draw.rect(screen, bc, rect, 3 if is_hover else 2, border_radius=12)
        txt = font.render(text, True, WHITE)
        screen.blit(txt, txt.get_rect(center=rect.center))
