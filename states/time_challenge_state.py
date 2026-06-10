"""限时挑战模式状态"""
import pygame
from states.base import GameState
from time_challenge import TimeChallengeManager
from sound_manager import SoundManager


class TimeChallengeState(GameState):
    def enter(self):
        self.challenge = TimeChallengeManager(self.game)
        self.fonts = {
            'font_large': self.game.font_large,
            'font_medium': self.game.font_medium,
            'font_small': self.game.font_small,
        }

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            SoundManager.get_instance().play("menu_click")
            return "MENU"

        if self.challenge.game_over and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos
            if self.challenge._retry_btn and self.challenge._retry_btn.collidepoint(mp):
                SoundManager.get_instance().play("menu_click")
                return "TIME_CHALLENGE"
            if self.challenge._menu_btn and self.challenge._menu_btn.collidepoint(mp):
                SoundManager.get_instance().play("menu_click")
                return "MENU"

        if self.challenge.game_over and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                return "TIME_CHALLENGE"

        return None

    def update(self, dt):
        self.challenge.update(dt)
        return None

    def render(self, screen):
        self.challenge.draw(screen, self.fonts)
