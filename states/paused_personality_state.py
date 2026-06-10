"""暂停中切换AI战术人格状态"""
import pygame
from states.base import GameState
from ui import draw_pause_menu
from sound_manager import SoundManager
from config_manager import ConfigManager
from player import AI_PERSONALITY
from constants import SCREEN_WIDTH, SCREEN_HEIGHT, CENTER_X


class PausedPersonalityState(GameState):
    """暂停中的AI战术人格选择子界面"""

    # 人格键 → 按钮属性名映射
    PERSONALITY_BUTTONS = [
        ('aggressive', 'btn_pause_pers_aggressive'),
        ('balanced', 'btn_pause_pers_balanced'),
        ('defensive', 'btn_pause_pers_defensive'),
        ('long_ball', 'btn_pause_pers_long_ball'),
        ('wing_play', 'btn_pause_pers_wing_play'),
        ('tiki_taka', 'btn_pause_pers_tiki_taka'),
    ]

    def handle_event(self, event):
        g = self.game
        sm = SoundManager.get_instance()

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "PAUSED"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos

            for pers_key, btn_attr in self.PERSONALITY_BUTTONS:
                btn = getattr(g, btn_attr, None)
                if btn and btn.collidepoint(mp):
                    sm.play("menu_click")
                    g.ai_personality = pers_key
                    # 即时应用到当前AI球员
                    if g.player2 and hasattr(g.player2, 'personality_params'):
                        g.player2.personality = pers_key
                        g.player2.personality_params = AI_PERSONALITY[pers_key]
                        # 更新滑铲冷却（不同人格冷却不同）
                        g.player2.tackle_cooldown_max = g.player2.get_effective_tackle_cooldown()
                    # 持久化到配置
                    ConfigManager.get_instance().set("player_preferences.personality", pers_key)
                    return "PAUSED"

            if g.btn_pause_pers_back and g.btn_pause_pers_back.collidepoint(mp):
                sm.play("menu_click")
                return "PAUSED"

        return None

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        draw_pause_menu(screen, g.font_large, g.font_medium, g.font_small,
            g.btn_resume, g.btn_restart, g.btn_change_diff,
            g.btn_change_personality, g.btn_save_game,
            g.btn_controls, g.btn_quit_to_menu,
            g.ai_difficulty, g.ai_personality,
            g.two_player, show_difficulty=False, show_personality=True,
            btn_easy=None, btn_normal=None, btn_hard=None, btn_back=None,
            btn_pers_aggressive=g.btn_pause_pers_aggressive,
            btn_pers_balanced=g.btn_pause_pers_balanced,
            btn_pers_defensive=g.btn_pause_pers_defensive,
            btn_pers_long_ball=g.btn_pause_pers_long_ball,
            btn_pers_wing_play=g.btn_pause_pers_wing_play,
            btn_pers_tiki_taka=g.btn_pause_pers_tiki_taka,
            btn_pers_back=g.btn_pause_pers_back,
        )
