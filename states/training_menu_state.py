"""训练模式菜单状态"""
import pygame
from states.base import GameState
from ui import draw_training_menu
from sound_manager import SoundManager


class TrainingMenuState(GameState):
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "MENU"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            tm = self.game.training_manager
            sm = SoundManager.get_instance()
            if self.game.btn_shooting.collidepoint(mp):
                sm.play("menu_click")
                tm.start_training('shooting')
                return "TRAINING"
            elif self.game.btn_dribbling.collidepoint(mp):
                sm.play("menu_click")
                tm.start_training('dribbling')
                return "TRAINING"
            elif self.game.btn_defense.collidepoint(mp):
                sm.play("menu_click")
                tm.start_training('defense')
                return "TRAINING"
            elif self.game.btn_penalty.collidepoint(mp):
                sm.play("menu_click")
                tm.start_training('penalty')
                return "TRAINING"
            elif self.game.btn_back_training.collidepoint(mp):
                sm.play("menu_click")
                return "MENU"
        return None

    def update(self, dt):
        return None

    def render(self, screen):
        draw_training_menu(screen, self.game.font_large, self.game.font_medium,
                           self.game.font_small,
                           self.game.btn_shooting, self.game.btn_dribbling,
                           self.game.btn_defense, self.game.btn_penalty,
                           self.game.btn_back_training,
                           self.game.training_manager.training_best,
                           self.game.training_manager.training_unlocks)
