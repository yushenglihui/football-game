"""主菜单状态 — 背景动画 + 菜单 UI"""
import pygame
from states.base import GameState
from ui import draw_menu
from constants import BLUE_TEAM, RED_TEAM, YELLOW_NEON, WHITE, CENTER_X, SCREEN_WIDTH, SCREEN_HEIGHT
from sound_manager import SoundManager
from config_manager import ConfigManager


class MenuState(GameState):
    def enter(self):
        self.game.menu_animation.reset_scene()
        self._drag_slider = None  # 正在拖动的滑块

    def _slider_volume_from_pos(self, slider_name, mx):
        """根据鼠标 x 位置计算滑块音量 (0.0-1.0)"""
        g = self.game
        slider_map = {'bgm': g.slider_bgm, 'sfx': g.slider_sfx, 'master': g.slider_master}
        rect = slider_map.get(slider_name)
        if rect is None:
            return None
        ratio = (mx - rect.x) / rect.width
        return max(0.0, min(1.0, ratio))

    def handle_event(self, event):
        sm = SoundManager.get_instance()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            g = self.game

            # 检查是否点击了滑块轨道
            for name in ('bgm', 'sfx', 'master'):
                r = getattr(g, f'slider_{name}')
                # 扩大点击区域（滑块周围 10px）
                hit_rect = pygame.Rect(r.x - 10, r.y - 10, r.width + 20, r.height + 20)
                if hit_rect.collidepoint(mp):
                    self._drag_slider = name
                    vol = self._slider_volume_from_pos(name, mp[0])
                    if vol is not None:
                        self._apply_slider_volume(name, vol, sm)
                    return None

            # 菜单按钮点击
            if g.btn_start.collidepoint(mp):
                sm.play("menu_click")
                return "SETUP"
            elif g.btn_mode.collidepoint(mp):
                sm.play("menu_click")
                return "MODE_SELECT"
            elif g.btn_training.collidepoint(mp):
                sm.play("menu_click")
                return "TRAINING_MENU"
            elif g.btn_help.collidepoint(mp):
                sm.play("menu_click")
                return "HELP"
            elif g.btn_settings.collidepoint(mp):
                sm.play("menu_click")
                return "SETTINGS"

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._drag_slider = None

        elif event.type == pygame.MOUSEMOTION and self._drag_slider:
            mp = event.pos
            vol = self._slider_volume_from_pos(self._drag_slider, mp[0])
            if vol is not None:
                self._apply_slider_volume(self._drag_slider, vol, sm)

        return None

    def _apply_slider_volume(self, name, volume, sm):
        """应用滑块音量并持久化"""
        if name == 'bgm':
            sm.set_bgm_volume(volume)
            ConfigManager.get_instance().set('sound.bgm_volume', volume)
        elif name == 'sfx':
            sm.set_sfx_volume(volume)
            ConfigManager.get_instance().set('sound.sfx_volume', volume)
        elif name == 'master':
            sm.set_master_volume(volume)
            ConfigManager.get_instance().set('sound.master_volume', volume)

    def update(self, dt):
        g = self.game
        g.menu_animation.update(dt)
        # 粒子漂移（帧率无关）
        speed = 60.0  # 基准速度
        for p in g.menu_particles:
            p['x'] += p['vx'] * speed * dt
            p['y'] += p['vy'] * speed * dt
            if p['x'] < 0 or p['x'] > SCREEN_WIDTH:
                p['vx'] *= -1
            if p['y'] < 0 or p['y'] > SCREEN_HEIGHT:
                p['vy'] *= -1
        return None

    def render(self, screen):
        g = self.game
        g.menu_animation.render(screen)
        screen.blit(g.menu_animation.get_dark_overlay(), (0, 0))
        sm = SoundManager.get_instance()
        draw_menu(screen, g.font_title, g.font_medium, g.font_small,
                  g.btn_start, g.btn_mode, g.btn_training, g.btn_help,
                  g.btn_settings,
                  g.menu_particles, skip_background=True,
                  slider_rects=(g.slider_bgm, g.slider_sfx, g.slider_master),
                  slider_volumes=(sm._bgm_volume, sm._sfx_volume, sm._master_volume))
