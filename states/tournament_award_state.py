"""锦标赛冠军颁奖状态 — 粒子特效 + 冠军展示"""
import pygame
import random
import math
from states.base import GameState
from ui import draw_tournament_award
from utils import Particle
from sound_manager import SoundManager


class TournamentAwardState(GameState):
    def __init__(self, game):
        super().__init__(game)
        self._particles = []
        self._timer = 0.0
        self._init_particles()

    def _init_particles(self):
        self._particles = []
        for _ in range(80):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 5)
            self._particles.append(Particle(
                500, 300, (255, 215, 0),
                math.cos(angle) * speed, math.sin(angle) * speed,
                random.randint(40, 100), random.randint(2, 6)
            ))

    def enter(self):
        self._timer = 0.0
        self._init_particles()
        SoundManager.get_instance().play("goal")
        SoundManager.get_instance().play("crowd_cheer")

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
            g = self.game
            g.in_tournament = False
            g.tournament = None
            return "MENU"
        return None

    def update(self, dt):
        self._timer += dt
        for p in self._particles:
            p.update()
        self._particles = [p for p in self._particles if p.life > 0]
        # 持续补充粒子
        if len(self._particles) < 60:
            for _ in range(3):
                angle = random.uniform(0, math.pi * 2)
                speed = random.uniform(1, 4)
                self._particles.append(Particle(
                    500, 300, random.choice([(255, 215, 0), (255, 180, 0), (255, 100, 0)]),
                    math.cos(angle) * speed, math.sin(angle) * speed,
                    random.randint(30, 80), random.randint(2, 5)
                ))
        return None

    def render(self, screen):
        g = self.game
        tm = g.tournament
        if tm is None or tm.champion_team is None:
            return
        champion_logo_idx = tm.get_team_logo_idx(tm.winner)
        champion_logo = None
        if champion_logo_idx is not None and 0 <= champion_logo_idx < len(g.team_logos):
            champion_logo = g.team_logos[champion_logo_idx]
        draw_tournament_award(
            screen, g.font_large, g.font_medium, g.font_small,
            tm.champion_team, champion_logo,
            tm.champion_team.get('color', (255, 215, 0)),
            self._particles, self._timer)
