"""主菜单状态 — 背景动画 + 菜单 UI"""
import pygame
from states.base import GameState
from ui import draw_menu
from constants import BLUE_TEAM, RED_TEAM, YELLOW_NEON, WHITE, CENTER_X, SCREEN_WIDTH, SCREEN_HEIGHT
from sound_manager import SoundManager
from slider_utils import slider_volume_from_pos, apply_slider_volume


class MenuState(GameState):
    def enter(self):
        self.game.menu_animation.reset_scene()
        self._drag_slider = None  # 正在拖动的滑块

    def _get_slider_map(self):
        """构建滑块名称→rect的映射"""
        g = self.game
        return {'bgm': g.slider_bgm, 'sfx': g.slider_sfx, 'master': g.slider_master}

    def handle_event(self, event):
        sm = SoundManager.get_instance()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            g = self.game

            # 音量面板展开时，检查是否点击了面板区域
            if g.volume_panel_expanded:
                # 音量按钮 — 切换面板（先检查，不受面板区域影响）
                if g.btn_volume.collidepoint(mp):
                    sm.play("menu_click")
                    g.volume_panel_expanded = False
                    return None

                # 检查是否点击滑块
                slider_map = self._get_slider_map()
                for name in ('bgm', 'sfx', 'master'):
                    r = slider_map[name]
                    hit_rect = pygame.Rect(r.x - 10, r.y - 10, r.width + 20, r.height + 20)
                    if hit_rect.collidepoint(mp):
                        self._drag_slider = name
                        vol = slider_volume_from_pos(slider_map, name, mp[0])
                        if vol is not None:
                            apply_slider_volume(name, vol, sm)
                        return None

                # 检查是否点击了音量面板区域
                panel_rect = pygame.Rect(SCREEN_WIDTH - 320, 72, 300, 140)
                if panel_rect.collidepoint(mp):
                    return None  # 点在面板内但不在滑块上 → 不处理

                # 点击了面板外 → 关闭面板
                g.volume_panel_expanded = False
                # 继续检查菜单按钮点击

            # 音量按钮（面板未展开时）
            if g.btn_volume.collidepoint(mp):
                sm.play("menu_click")
                g.volume_panel_expanded = True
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
            elif g.btn_tutorial.collidepoint(mp):
                sm.play("menu_click")
                return "TUTORIAL"
            elif g.btn_help.collidepoint(mp):
                sm.play("menu_click")
                return "HELP"
            elif g.btn_save_load.collidepoint(mp):
                sm.play("menu_click")
                g.save_load_mode = 'load'
                g._previous_state = "MENU"
                return "SAVE_LOAD"
            elif g.btn_settings.collidepoint(mp):
                sm.play("menu_click")
                return "SETTINGS"

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._drag_slider = None

        elif event.type == pygame.MOUSEMOTION and self._drag_slider:
            mp = event.pos
            vol = slider_volume_from_pos(self._get_slider_map(), self._drag_slider, mp[0])
            if vol is not None:
                apply_slider_volume(self._drag_slider, vol, sm)

        return None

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
                  g.btn_start, g.btn_mode, g.btn_training, g.btn_tutorial, g.btn_help,
                  g.btn_save_load, g.btn_settings, g.btn_volume,
                  g.menu_particles, skip_background=True,
                  volume_expanded=g.volume_panel_expanded,
                  slider_rects=(g.slider_bgm, g.slider_sfx, g.slider_master),
                  slider_volumes=(sm.bgm_volume, sm.sfx_volume, sm.master_volume))
