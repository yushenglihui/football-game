"""
状态模块 — 导出所有状态类和 STATE_MAP
"""

from states.base import GameState

# 所有状态类（延迟导入以避免循环依赖）
STATE_MAP = {}


def _register_states():
    """注册所有状态类 — 延迟导入避免循环依赖"""
    global STATE_MAP
    if STATE_MAP:
        return  # 已注册

    from states.menu_state import MenuState
    from states.mode_select_state import ModeSelectState
    from states.difficulty_select_state import DifficultySelectState
    from states.setup_state import SetupState
    from states.playing_state import PlayingState
    from states.golden_goal_state import GoldenGoalState
    from states.game_stats_state import GameStatsState
    from states.paused_state import PausedState
    from states.paused_difficulty_state import PausedDifficultyState
    from states.paused_controls_state import PausedControlsState
    from states.training_menu_state import TrainingMenuState
    from states.training_state import TrainingState
    from states.help_state import HelpState
    from states.theme_select_state import ThemeSelectState
    from states.settings_state import SettingsState
    from states.tutorial_state import TutorialState
    from states.time_challenge_state import TimeChallengeState
    from states.tournament_state import TournamentState
    from states.tournament_match_end_state import TournamentMatchEndState
    from states.tournament_award_state import TournamentAwardState
    from states.save_load_state import SaveLoadState
    from states.paused_personality_state import PausedPersonalityState

    STATE_MAP.update({
        "MENU": MenuState,
        "MODE_SELECT": ModeSelectState,
        "DIFFICULTY_SELECT": DifficultySelectState,
        "SETUP": SetupState,
        "THEME_SELECT": ThemeSelectState,
        "PLAYING": PlayingState,
        "GOLDEN_GOAL": GoldenGoalState,
        "GAME_STATS": GameStatsState,
        "PAUSED": PausedState,
        "PAUSED_DIFFICULTY": PausedDifficultyState,
        "PAUSED_CONTROLS": PausedControlsState,
        "TRAINING_MENU": TrainingMenuState,
        "TRAINING": TrainingState,
        "HELP": HelpState,
        "SETTINGS": SettingsState,
        "TUTORIAL": TutorialState,
        "TIME_CHALLENGE": TimeChallengeState,
        "TOURNAMENT": TournamentState,
        "TOURNAMENT_MATCH_END": TournamentMatchEndState,
        "TOURNAMENT_AWARD": TournamentAwardState,
        "SAVE_LOAD": SaveLoadState,
        "PAUSED_PERSONALITY": PausedPersonalityState,
    })


__all__ = ["GameState", "STATE_MAP", "_register_states"]
