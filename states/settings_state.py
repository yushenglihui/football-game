"""游戏设置状态 — 声音/显示/控制三个标签页"""
import pygame
from states.base import GameState
from constants import CENTER_X, SCREEN_WIDTH, SCREEN_HEIGHT, GOLD_TEAM, WHITE, SILVER_TEAM
from sound_manager import SoundManager
from config_manager import ConfigManager
from ui import draw_settings_screen


class SettingsState(GameState):
    def __init__(self, game):
        super().__init__(game)
        self._tab = "sound"          # "sound" / "display" / "controls"
        self._drag_slider = None     # "master" / "bgm" / "sfx" / None

    def enter(self):
        self._tab = "sound"
        self._drag_slider = None
        self._init_layout()

    def _init_layout(self):
        """初始化设置页面的按钮和滑块布局"""
        # 标签按钮
        tab_w, tab_h = 180, 42
        tab_gap = 10
        tab_total_w = tab_w * 3 + tab_gap * 2
        tab_start_x = CENTER_X - tab_total_w // 2
        tab_y = 85
        self._tab_rects = {
            "sound": pygame.Rect(tab_start_x, tab_y, tab_w, tab_h),
            "display": pygame.Rect(tab_start_x + tab_w + tab_gap, tab_y, tab_w, tab_h),
            "controls": pygame.Rect(tab_start_x + (tab_w + tab_gap) * 2, tab_y, tab_w, tab_h),
        }

        # 返回按钮
        self._btn_back = pygame.Rect(CENTER_X - 100, 530, 200, 50)

        # === 声音标签 ===
        # 音效开关按钮
        self._btn_sound_toggle = pygame.Rect(CENTER_X - 140, 200, 280, 50)

        # 音量滑块轨道 rect（设置页面内的位置）
        slider_w, slider_h = 260, 6
        slider_x = CENTER_X - slider_w // 2
        self._slider_master = pygame.Rect(slider_x, 280, slider_w, slider_h)
        self._slider_bgm = pygame.Rect(slider_x, 340, slider_w, slider_h)
        self._slider_sfx = pygame.Rect(slider_x, 400, slider_w, slider_h)

        # === 显示标签 ===
        self._resolution_rects = []
        resolutions = [
            (800, 500),
            (1000, 620),
            (1200, 744),
        ]
        card_w, card_h = 240, 120
        card_gap = 30
        card_total = card_w * 3 + card_gap * 2
        card_start_x = CENTER_X - card_total // 2
        card_y = 210
        for i, (w, h) in enumerate(resolutions):
            rx = card_start_x + i * (card_w + card_gap)
            self._resolution_rects.append((pygame.Rect(rx, card_y, card_w, card_h), w, h))

    # ============================================================
    #  事件处理
    # ============================================================

    def handle_event(self, event):
        sm = SoundManager.get_instance()

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "MENU"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos

            # 标签切换
            for tab_name, rect in self._tab_rects.items():
                if rect.collidepoint(mp):
                    self._tab = tab_name
                    self._drag_slider = None
                    return None

            # 返回按钮
            if self._btn_back.collidepoint(mp):
                return "MENU"

            # === 声音标签 ===
            if self._tab == "sound":
                # 音效开关
                if self._btn_sound_toggle.collidepoint(mp):
                    self._toggle_sound(sm)
                    return None

                # 滑块拖拽
                slider_map = {
                    "master": self._slider_master,
                    "bgm": self._slider_bgm,
                    "sfx": self._slider_sfx,
                }
                for name, rect in slider_map.items():
                    hit_rect = pygame.Rect(rect.x - 10, rect.y - 10,
                                          rect.width + 20, rect.height + 20)
                    if hit_rect.collidepoint(mp):
                        self._drag_slider = name
                        vol = self._slider_volume_from_pos(name, mp[0])
                        if vol is not None:
                            self._apply_slider_volume(name, vol, sm)
                        return None

            # === 显示标签 ===
            elif self._tab == "display":
                for rect, w, h in self._resolution_rects:
                    if rect.collidepoint(mp):
                        cfg = ConfigManager.get_instance()
                        cfg.set("display.screen_width", w)
                        cfg.set("display.screen_height", h)
                        return None

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._drag_slider = None

        elif event.type == pygame.MOUSEMOTION and self._drag_slider:
            vol = self._slider_volume_from_pos(self._drag_slider, event.pos[0])
            if vol is not None:
                self._apply_slider_volume(self._drag_slider, vol, sm)

        return None

    # ============================================================
    #  滑块辅助方法
    # ============================================================

    def _slider_volume_from_pos(self, slider_name, mx):
        """根据鼠标 x 位置计算滑块音量 (0.0-1.0)"""
        slider_map = {
            "master": self._slider_master,
            "bgm": self._slider_bgm,
            "sfx": self._slider_sfx,
        }
        rect = slider_map.get(slider_name)
        if rect is None:
            return None
        ratio = (mx - rect.x) / rect.width
        return max(0.0, min(1.0, ratio))

    def _apply_slider_volume(self, name, volume, sm):
        """应用滑块音量并持久化"""
        if name == "bgm":
            sm.set_bgm_volume(volume)
            ConfigManager.get_instance().set("sound.bgm_volume", volume)
        elif name == "sfx":
            sm.set_sfx_volume(volume)
            ConfigManager.get_instance().set("sound.sfx_volume", volume)
        elif name == "master":
            sm.set_master_volume(volume)
            ConfigManager.get_instance().set("sound.master_volume", volume)

    def _toggle_sound(self, sm):
        """切换音效开关"""
        cfg = ConfigManager.get_instance()
        enabled = cfg.get("sound.enabled", True)
        new_state = not enabled
        cfg.set("sound.enabled", new_state)
        sm.enabled = new_state

    # ============================================================
    #  更新与渲染
    # ============================================================

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        sm = SoundManager.get_instance()
        cfg = ConfigManager.get_instance()

        # 收集当前音量
        slider_volumes = (sm._master_volume, sm._bgm_volume, sm._sfx_volume)
        sound_enabled = cfg.get("sound.enabled", True)

        # 收集当前分辨率
        current_w = cfg.get("display.screen_width", 1000)
        current_h = cfg.get("display.screen_height", 620)

        # 收集按键绑定
        p1_controls = cfg.get_controls_dict("player1")
        p2_controls = cfg.get_controls_dict("player2")

        draw_settings_screen(
            screen, g.font_large, g.font_medium, g.font_small,
            self._tab, self._tab_rects,
            self._btn_back,
            # 声音
            self._btn_sound_toggle, sound_enabled,
            self._slider_master, self._slider_bgm, self._slider_sfx,
            slider_volumes,
            # 显示
            self._resolution_rects, current_w, current_h,
            # 控制
            p1_controls, p2_controls,
        )
