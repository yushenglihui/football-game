"""
存档管理器模块
SaveManager 单例 — 管理游戏存档的序列化/反序列化
3 个手动存档位 + 1 个自动存档位，JSON 格式存储在用户配置目录
"""

import json
import os
from datetime import datetime


class SaveManager:
    """存档管理器单例 — 保存/加载游戏进度、训练数据、锦标赛状态"""

    _instance = None
    SAVE_SLOTS = 3  # 手动存档位数量
    AUTOSAVE_SLOT = 0  # 自动存档使用的槽位编号

    def __init__(self):
        self._save_dir = None  # 延迟初始化

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ============================================================
    #  路径
    # ============================================================

    @property
    def save_dir(self):
        """获取存档目录（延迟初始化，复用 ConfigManager 的路径逻辑）"""
        if self._save_dir is None:
            from config_manager import ConfigManager
            self._save_dir = ConfigManager._get_user_config_dir()
            self._ensure_dir(self._save_dir)
        return self._save_dir

    @staticmethod
    def _ensure_dir(path):
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            pass

    def _slot_path(self, slot):
        """获取存档文件路径"""
        return os.path.join(self.save_dir, f"save_slot_{slot}.json")

    def _autosave_path(self):
        """获取自动存档文件路径"""
        return os.path.join(self.save_dir, "autosave.json")

    # ============================================================
    #  序列化
    # ============================================================

    def _build_save_data(self, game, training_manager, tournament):
        """从当前游戏状态构建存档数据字典"""
        data = {
            "version": 1,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "training": self._serialize_training(training_manager),
            "tournament": self._serialize_tournament(tournament),
            "player_preferences": self._serialize_preferences(game),
            "statistics": dict(game.stats) if hasattr(game, 'stats') else {},
            "settings_snapshot": self._serialize_settings(),
        }
        return data

    def _serialize_training(self, tm):
        if tm is None:
            return {"bests": {}, "unlocks": {}}
        return {
            "bests": dict(tm.training_best) if hasattr(tm, 'training_best') else {},
            "unlocks": dict(tm.training_unlocks) if hasattr(tm, 'training_unlocks') else {},
        }

    def _serialize_tournament(self, tournament):
        if tournament is None:
            return {"in_progress": False}
        return {
            "in_progress": True,
            "round": tournament.round,
            "teams": [{"name": t.get("name", ""), "short": t.get("short", ""),
                       "color": list(t.get("color", (255,255,255))),
                       "attributes": t.get("attributes", {}),
                       "_source_idx": t.get("_source_idx")}
                      for t in tournament.teams],
            "bracket": tournament.bracket,
            "match_results": tournament.match_results,
            "player_team_idx": tournament.player_team_idx,
        }

    def _serialize_preferences(self, game):
        return {
            "last_team_left_idx": game.team_left_idx,
            "last_team_right_idx": game.team_right_idx,
            "last_difficulty": game.ai_difficulty,
            "last_personality": game.ai_personality,
            "last_two_player": game.two_player,
        }

    def _serialize_settings(self):
        try:
            from config_manager import ConfigManager
            cfg = ConfigManager.get_instance()
            return {
                "sound": cfg.get_sound_config(),
                "display": {
                    "screen_width": cfg.get("display.screen_width", 1000),
                    "screen_height": cfg.get("display.screen_height", 620),
                },
                "weather": cfg.get_weather_config(),
                "field_theme": cfg.get_theme_config(),
            }
        except Exception:
            return {}

    # ============================================================
    #  保存
    # ============================================================

    def save(self, slot, game, training_manager=None, tournament=None):
        """保存游戏到指定槽位

        Args:
            slot: 存档位编号 (1-3 手动, 0 自动)
            game: Game 实例
            training_manager: TrainingManager 实例 (可选)
            tournament: TournamentManager 实例 (可选)
        """
        data = self._build_save_data(game, training_manager, tournament)

        if slot == self.AUTOSAVE_SLOT:
            path = self._autosave_path()
        else:
            path = self._slot_path(slot)

        try:
            self._ensure_dir(os.path.dirname(path))
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except (OSError, PermissionError) as e:
            print(f"[存档] 保存失败 (slot={slot}): {e}")

    def autosave(self, game, training_manager=None, tournament=None):
        """自动存档（覆盖 autosave.json）"""
        self.save(self.AUTOSAVE_SLOT, game, training_manager, tournament)

    # ============================================================
    #  加载
    # ============================================================

    def load(self, slot):
        """加载存档数据，返回 dict 或 None"""
        path = self._slot_path(slot)
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return None

    def load_autosave(self):
        """加载自动存档"""
        path = self._autosave_path()
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return None

    # ============================================================
    #  槽位信息
    # ============================================================

    def get_slot_info(self, slot):
        """获取槽位预览信息

        Returns:
            dict: {exists, timestamp, summary} 或 {exists: False}
        """
        data = self.load(slot)
        if data is None:
            return {"exists": False, "slot": slot}

        stats = data.get("statistics", {})
        training = data.get("training", {})
        bests = training.get("bests", {})
        tournament = data.get("tournament", {})

        # 生成摘要
        parts = []
        matches = stats.get("total_matches", 0)
        if matches > 0:
            wins = stats.get("total_wins", 0)
            parts.append(f"{matches}场 {wins}胜")

        top_score = max(bests.values()) if bests else 0
        if top_score > 0:
            parts.append(f"训练最佳: {top_score}")

        if tournament.get("in_progress"):
            round_names = {0: "1/4决赛", 1: "半决赛", 2: "决赛"}
            r = tournament.get("round", 0)
            parts.append(f"锦标赛: {round_names.get(r, '')}")

        return {
            "exists": True,
            "slot": slot,
            "timestamp": data.get("timestamp", ""),
            "summary": " | ".join(parts) if parts else "新存档",
            "stats": stats,
        }

    def get_autosave_info(self):
        """获取自动存档预览信息"""
        data = self.load_autosave()
        if data is None:
            return {"exists": False, "slot": 0}

        stats = data.get("statistics", {})
        parts = []
        matches = stats.get("total_matches", 0)
        if matches > 0:
            wins = stats.get("total_wins", 0)
            parts.append(f"{matches}场 {wins}胜")

        return {
            "exists": True,
            "slot": 0,
            "timestamp": data.get("timestamp", ""),
            "summary": " | ".join(parts) if parts else "自动存档",
            "is_autosave": True,
        }

    # ============================================================
    #  删除 / 应用
    # ============================================================

    def delete_slot(self, slot):
        """删除指定存档位"""
        path = self._slot_path(slot)
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass

    def apply_load(self, game, data, training_manager=None):
        """将存档数据应用到游戏状态

        Args:
            game: Game 实例
            data: load() 返回的字典
            training_manager: 可选 TrainingManager 实例
        """
        # 恢复偏好
        prefs = data.get("player_preferences", {})
        if prefs.get("last_team_left_idx") is not None:
            game.team_left_idx = prefs["last_team_left_idx"]
        if prefs.get("last_team_right_idx") is not None:
            game.team_right_idx = prefs["last_team_right_idx"]
        if prefs.get("last_difficulty"):
            game.ai_difficulty = prefs["last_difficulty"]
        if prefs.get("last_personality"):
            game.ai_personality = prefs["last_personality"]
        if prefs.get("last_two_player") is not None:
            game.two_player = prefs["last_two_player"]

        # 恢复统计
        game.stats = dict(data.get("statistics", {}))
        if not game.stats:
            game.stats = {
                'total_matches': 0, 'total_wins': 0, 'total_losses': 0,
                'total_draws': 0, 'total_goals': 0, 'goals_conceded': 0,
            }

        # 恢复训练数据
        if training_manager is not None:
            training_data = data.get("training", {})
            bests = training_data.get("bests", {})
            unlocks = training_data.get("unlocks", {})
            if hasattr(training_manager, 'load_progress'):
                training_manager.load_progress(bests, unlocks)

        # 恢复设置快照
        settings = data.get("settings_snapshot", {})
        if settings:
            self._apply_settings(settings)

    def _apply_settings(self, settings):
        """应用设置快照"""
        try:
            from config_manager import ConfigManager
            cfg = ConfigManager.get_instance()
            sound = settings.get("sound", {})
            if sound:
                cfg.set("sound.enabled", sound.get("enabled", True))
                cfg.set("sound.master_volume", sound.get("master_volume", 0.7))
                cfg.set("sound.sfx_volume", sound.get("sfx_volume", 0.8))
                cfg.set("sound.bgm_volume", sound.get("bgm_volume", 0.45))
            weather = settings.get("weather", {})
            if weather:
                cfg.set("weather.default_type", weather.get("default_type", "random"))
            theme = settings.get("field_theme", {})
            if theme:
                cfg.set("field_theme.current", theme.get("current", "classic"))
        except Exception:
            pass

    # ============================================================
    #  锦标赛恢复
    # ============================================================

    def restore_tournament(self, game, data):
        """从存档数据重建锦标赛（如果存在进行中的锦标赛）"""
        tdata = data.get("tournament", {})
        if not tdata.get("in_progress"):
            return None

        from tournament import TournamentManager
        # 创建空的 TournamentManager（跳过自动生成）
        tm = TournamentManager.__new__(TournamentManager)
        tm.game = game
        tm.round = tdata.get("round", 0)
        tm.player_team_idx = tdata.get("player_team_idx")
        tm.winner = None
        tm.champion_team = None
        tm.match_results = tdata.get("match_results", [])

        # 恢复球队列表
        teams_raw = tdata.get("teams", [])
        tm.teams = []
        for t in teams_raw:
            team = dict(t)
            # 颜色从列表转回元组
            if isinstance(team.get("color"), list):
                team["color"] = tuple(team["color"])
            tm.teams.append(team)

        # 恢复对阵表
        tm.bracket = tdata.get("bracket", [])
        if not tm.bracket:
            tm._build_round_matches()

        return tm
