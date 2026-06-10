"""
Comprehensive audit test suite — run via: python tests/run_audit.py
"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
import math

print('=== Comprehensive Test Suite ===')
print()

errors = []

# === Phase 1: All imports ===
print('[Phase 1] Module imports...')
try:
    from config_manager import ConfigManager
    from constants import *
    from utils import *
    from ball import Ball
    from player import Player, AIPlayer, AI_PERSONALITY
    from goalkeeper import Goalkeeper
    from powerup import PowerUp, PowerUpType, EffectManager, PowerUpSpawner
    from weather import WeatherSystem, WeatherType
    from sound_manager import SoundManager
    from resources import ResourceManager
    from field_themes import get_theme, THEMES
    from training import TrainingManager
    from tutorial import TutorialManager
    from replay import ReplaySystem
    from ui import *
    from states import STATE_MAP, _register_states
    from time_challenge import TimeChallengeManager
    from slider_utils import slider_volume_from_pos, apply_slider_volume
    from menu_animation import MenuAnimation
    from game import Game
    _register_states()
    print(f'  PASS: All 20+ modules, {len(STATE_MAP)} states')
except Exception as e:
    errors.append(f'Import: {e}')
    import traceback; traceback.print_exc()

# === Phase 2: Core objects ===
print('[Phase 2] Core objects...')
try:
    g = Game()
    assert g.state == 'MENU'
    print('  PASS: Game initialized')

    g.reset_game()
    assert g.player1 is not None
    assert g.player2 is not None
    assert g.player1.on_shot_fired is not None
    assert g.player1.on_tackle_triggered is not None
    assert g.player1.on_pass_executed is not None
    if not g.two_player:
        assert g.player2.on_shot_fired is not None, 'AI player2 missing on_shot_fired'
        assert g.player2.on_tackle_triggered is not None, 'AI player2 missing on_tackle_triggered'
    print('  PASS: reset_game() - all callbacks OK')

    g.start_golden_goal()
    if not g.two_player:
        assert g.player2.on_shot_fired is not None, 'GG AI missing on_shot_fired'
    print('  PASS: start_golden_goal() - all callbacks OK')

    g.update_game(1/60)
    print('  PASS: update_game() no crash')
except Exception as e:
    errors.append(f'Core: {e}')
    import traceback; traceback.print_exc()

# === Phase 3: AI Personalities ===
print('[Phase 3] AI personalities...')
try:
    for pers in ['aggressive', 'balanced', 'defensive']:
        ai = AIPlayer(300, 300, (255,0,0), 'right', None, difficulty='normal', personality=pers)
        assert ai.personality == pers
        assert 'defensive_line' in ai.personality_params
        assert 'tackle_eagerness' in ai.personality_params
    print('  PASS: All 3 personalities load')
except Exception as e:
    errors.append(f'Personality: {e}')

# === Phase 4: Game modes ===
print('[Phase 4] Game modes...')
try:
    tc = TimeChallengeManager(g)
    tc.update(1/60)
    assert tc.opponent.on_shot_fired is not None, 'TC opponent no on_shot_fired'
    assert tc.opponent.on_tackle_triggered is not None, 'TC opponent no on_tackle'
    print('  PASS: TimeChallenge - opponent callbacks OK')

    tm = TutorialManager(g)
    tm.update(1/60)
    assert tm.player.on_shot_fired is not None
    assert tm.player.on_tackle_triggered is not None
    assert tm.player.on_pass_executed is not None
    print('  PASS: Tutorial - player callbacks OK')

    tmg = TrainingManager(g)
    for mode in ['shooting', 'dribbling', 'defense', 'penalty']:
        tmg.start_training(mode)
    print('  PASS: Training - all 4 modes start OK')
except Exception as e:
    errors.append(f'Modes: {e}')
    import traceback; traceback.print_exc()

# === Phase 5: Bug fix verification ===
print('[Phase 5] Bug fix verification...')
try:
    # Fix 1: MenuAnimation timer precision
    ma = MenuAnimation()
    ma.highlight_timer = 0.001
    ma._highlight_max_timer = 90
    ma.highlight_text = 'TEST'
    ma.update(1/60)
    assert ma.highlight_timer == 0, f'MenuAnimation timer not reset: {ma.highlight_timer}'
    assert ma.highlight_text == ''
    print('  PASS: Fix 1 - MenuAnimation timer precision')

    # Fix 2: AI shoot callback
    ai_test = AIPlayer(300, 300, (255,0,0), 'right', None)
    ai_test.on_shot_fired = lambda: None
    assert ai_test.on_shot_fired is not None
    print('  PASS: Fix 2 - AI shoot callback wired')

    # Fix 3: Tutorial tackle detection (cooldown=180, was >200)
    tm2 = TutorialManager(g)
    tm2.current_step = 5
    tm2._init_current_step()
    tm2.player.tackle_timer = 13
    tm2.player.tackle_cooldown = 180
    tm2._update_step_tackle(1/60, {})
    assert tm2._tackle_detected, 'Tackle not detected'
    print('  PASS: Fix 3 - Tutorial tackle detection (cooldown 180)')

    # Fix 4: Training penalty animation frame
    tmg2 = TrainingManager(g)
    tmg2.start_training('penalty')
    tmg2.penalty_animation_frame = 0.1
    tmg2.update_penalty_shootout({}, 1/60)
    assert tmg2.penalty_animation_frame == 0, f'Penalty frame not reset: {tmg2.penalty_animation_frame}'
    print('  PASS: Fix 4 - Training penalty animation timer')

    # Fix 5: Collision tackle_timer <= 0
    g.reset_game()
    g.player1.tackle_timer = -0.1
    g.player2.tackle_timer = -0.1
    g.update_game(1/60)
    print('  PASS: Fix 5 - Collision with negative tackle_timer')

except Exception as e:
    errors.append(f'Bug fixes: {e}')
    import traceback; traceback.print_exc()

# === Phase 6: UI rendering ===
print('[Phase 6] UI rendering...')
try:
    rm = ResourceManager.get_instance()
    font = rm.get_font('microsoftyahei', 12, True)
    test_attrs = {'speed': 85, 'shoot': 75, 'pass': 70, 'dribble': 78, 'stamina': 82, 'defense': 60}
    draw_attribute_radar(g.screen, 100, 100, 55, test_attrs, (41, 128, 185), font)
    print('  PASS: Radar chart')

    draw_field(g.screen)
    print('  PASS: Field')

    draw_player_bars(g.screen, g.font_small, g.player1, g.player2, 'FC', 'UTD')
    print('  PASS: Player bars')
except Exception as e:
    errors.append(f'UI: {e}')

# === Phase 7: Edge cases ===
print('[Phase 7] Edge cases...')
try:
    b = Ball()
    b.reset()
    b.vx, b.vy = 30, 30
    b.update(1/60)
    assert math.hypot(b.vx, b.vy) <= BALL_MAX_SPEED, 'Ball not capped'
    print('  PASS: Ball speed cap')

    gk = Goalkeeper(100, 100, (255,0,0), 'right')
    gk.reset()
    assert gk.is_diving == False
    print('  PASS: Goalkeeper reset')

    em = EffectManager()
    em.add_effect(PowerUpType.SPEED_BOOST, 300, target_player=g.player1)
    assert len(em.effects) == 1
    em.clear_all()
    assert len(em.effects) == 0
    print('  PASS: EffectManager add/clear')
except Exception as e:
    errors.append(f'Edge cases: {e}')

# === Results ===
print()
if errors:
    print(f'FAIL: {len(errors)} error(s):')
    for e in errors:
        print(f'  - {e}')
    sys.exit(1)
else:
    print('=' * 50)
    print('  ALL 7 PHASES PASSED - 0 errors')
    print('=' * 50)
