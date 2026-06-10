"""
配置管理器模块
单例模式，启动时加载 config.json，提供统一配置访问接口
"""

import json
import os
import sys
import pygame


class ConfigManager:
    """单例配置管理器 — 加载 config.json，提供类型安全的配置访问"""

    _instance = None

    # 字符串键名 → pygame 常量
    KEY_NAME_MAP = {
        "K_w": pygame.K_w, "K_a": pygame.K_a, "K_s": pygame.K_s, "K_d": pygame.K_d,
        "K_SPACE": pygame.K_SPACE, "K_LSHIFT": pygame.K_LSHIFT, "K_f": pygame.K_f,
        "K_x": pygame.K_x, "K_c": pygame.K_c, "K_v": pygame.K_v,
        "K_UP": pygame.K_UP, "K_DOWN": pygame.K_DOWN, "K_LEFT": pygame.K_LEFT,
        "K_RIGHT": pygame.K_RIGHT, "K_RETURN": pygame.K_RETURN,
        "K_RSHIFT": pygame.K_RSHIFT, "K_RCTRL": pygame.K_RCTRL,
        "K_KP0": pygame.K_KP0, "K_KP_PERIOD": pygame.K_KP_PERIOD,
        "K_KP_ENTER": pygame.K_KP_ENTER,
    }

    def __init__(self, config_path="config.json"):
        self._config_path = config_path
        self._data = {}
        self._dirty = False       # 延迟写入标记
        self._save_timer = 0.0    # 延迟写入计时器（秒）
        self._load()

    @classmethod
    def get_instance(cls, config_path=None):
        if cls._instance is None:
            if config_path is None:
                cls._instance = cls()
            else:
                cls._instance = cls(config_path)
        return cls._instance

    # ============================================================
    #  加载与持久化
    # ============================================================

    @staticmethod
    def _get_user_config_dir():
        """获取用户配置目录（跨平台）"""
        app_name = "FootballGame"
        if sys.platform == 'win32':
            base = os.environ.get('APPDATA', os.path.expanduser('~'))
            return os.path.join(base, app_name)
        elif sys.platform == 'darwin':
            return os.path.join(os.path.expanduser('~'), 'Library', 'Application Support', app_name)
        else:
            # Linux / other
            xdg = os.environ.get('XDG_CONFIG_HOME', os.path.join(os.path.expanduser('~'), '.config'))
            return os.path.join(xdg, app_name)

    @staticmethod
    def _ensure_dir(path):
        """确保目录存在"""
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            pass  # 目录创建失败则在 save 时再处理

    def _load(self):
        """加载 config.json，文件不存在时从内置默认值生成"""
        search_paths = []

        # 用户配置目录（优先 — 可读写）
        user_config_dir = self._get_user_config_dir()
        user_config_path = os.path.join(user_config_dir, self._config_path)
        search_paths.append(user_config_path)

        # PyInstaller EXE 模式：其次查 EXE 同目录的 config.json（旧版迁移）
        if getattr(sys, 'frozen', False):
            exe_dir = os.path.dirname(sys.executable)
            search_paths.append(os.path.join(exe_dir, self._config_path))
            # 再查 _MEIPASS 中的默认 config.json
            if hasattr(sys, '_MEIPASS'):
                search_paths.append(os.path.join(sys._MEIPASS, self._config_path))
        else:
            # 开发模式：相对于当前工作目录 / 模块目录
            try:
                base_dir = os.path.dirname(__file__)
                search_paths.append(os.path.join(base_dir, self._config_path))
            except (NameError, TypeError):
                pass
            search_paths.append(self._config_path)

        loaded = False
        for path in search_paths:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
                loaded = True
                # 记住实际加载路径，后续保存时优先使用用户配置目录
                self._loaded_from = path
                break
            except (FileNotFoundError, json.JSONDecodeError):
                continue

        if not loaded:
            self._data = self._get_defaults()
            self._loaded_from = user_config_path
        else:
            # 如果是从旧位置加载的，下次保存时迁移到用户配置目录
            self._loaded_from = user_config_path

    def _get_defaults(self):
        """内置默认配置（与 config.json 结构一致，作为后备）"""
        return {
            "gameplay": {"fps": 60, "match_time": 90, "golden_goal_time": 90},
            "display": {"screen_width": 1000, "screen_height": 620},
            "controls": {
                "player1": {
                    "up": "K_w", "down": "K_s", "left": "K_a", "right": "K_d",
                    "kick": "K_SPACE", "sprint": "K_LSHIFT", "tackle": "K_f",
                    "pass_short": "K_x", "pass_long": "K_c", "pass_through": "K_v"
                },
                "player2": {
                    "up": "K_UP", "down": "K_DOWN", "left": "K_LEFT", "right": "K_RIGHT",
                    "kick": "K_RETURN", "sprint": "K_RSHIFT", "tackle": "K_RCTRL",
                    "pass_short": "K_KP0", "pass_long": "K_KP_PERIOD", "pass_through": "K_KP_ENTER"
                }
            },
            "colors": {
                "white": "#F5F5FA", "gray": "#808080", "black": "#0F0F14",
                "field_dark": "#1C7339", "field_light": "#238242", "goal_line": "#DCDCE6",
                "blue_team": "#2980B9", "red_team": "#E74C3C", "yellow_neon": "#F1C40F",
                "orange_neon": "#E67E22", "purple_neon": "#9B59B6", "green_neon": "#2ECC71",
                "silver_team": "#95A5A6", "gold_team": "#FFD700",
                "chelsea_blue": "#034694", "manchester_red": "#DA291C",
                "liverpool_red": "#C8102E", "arsenal_red": "#EF0107",
                "mancity_sky": "#9CC5EB", "tottenham_white": "#FFFFFF",
                "barcelona_blue_garnet": "#004E98", "real_madrid_white": "#FFFFFF",
                "atletico_red_white": "#DC124F", "juventus_black_white": "#000000",
                "milan_red_black": "#FF0000", "inter_black_blue": "#000000",
                "bayern_red": "#DC052D", "dortmund_yellow": "#FFDD00",
                "psg_blue_red": "#0039A6", "japan_blue": "#0047AB"
            },
            "colors_list": [
                "blue_team", "red_team", "yellow_neon", "orange_neon", "white", "purple_neon",
                "chelsea_blue", "manchester_red", "liverpool_red", "arsenal_red",
                "mancity_sky", "barcelona_blue_garnet", "real_madrid_white",
                "atletico_red_white", "juventus_black_white", "milan_red_black",
                "bayern_red", "dortmund_yellow", "psg_blue_red", "japan_blue"
            ],
            "difficulty": {
                "easy": {"speed_mult": 0.6, "reaction_time": 12, "prediction_factor": 0.3,
                         "tackle_range": 50, "tackle_cooldown_mult": 1.5, "shoot_power": 0.5,
                         "position_error": 40, "sprint_threshold": 120},
                "normal": {"speed_mult": 0.85, "reaction_time": 6, "prediction_factor": 0.6,
                           "tackle_range": 75, "tackle_cooldown_mult": 1.0, "shoot_power": 0.75,
                           "position_error": 15, "sprint_threshold": 90},
                "hard": {"speed_mult": 1.0, "reaction_time": 3, "prediction_factor": 1.0,
                         "tackle_range": 100, "tackle_cooldown_mult": 0.7, "shoot_power": 0.95,
                         "position_error": 5, "sprint_threshold": 60},
            },
            "difficulty_names": {"easy": "简单", "normal": "普通", "hard": "困难"},
            "passing": {"short_power": 5, "long_power": 12, "through_power": 9},
            "powerups": {"spawn_interval": 420, "max_on_field": 3, "lifetime": 600,
                         "size": 14, "glow": 22,
                         "types": {
                             "super_shot": {"name": "超级射门", "icon": "🔥", "color": "#FF6400",
                                            "glow_color": "#FF9632", "duration": 480,
                                            "description": "下一次射门力量翻倍！"},
                             "freeze": {"name": "冰冻", "icon": "❄️", "color": "#64C8FF",
                                        "glow_color": "#B4E6FF", "duration": 180,
                                        "description": "冻结对手3秒！"},
                             "giant_keeper": {"name": "巨大化", "icon": "🧤", "color": "#FFD700",
                                              "glow_color": "#FFF096", "duration": 360,
                                              "description": "你的守门员扑救范围翻倍！"},
                             "magnet": {"name": "磁铁脚", "icon": "🧲", "color": "#C832FF",
                                        "glow_color": "#DC78FF", "duration": 300,
                                        "description": "球自动吸附到你脚下！"},
                             "speed_boost": {"name": "加速", "icon": "⚡", "color": "#32FF64",
                                             "glow_color": "#82FFA0", "duration": 300,
                                             "description": "移动速度提升60%！"},
                             "invisible": {"name": "隐身球", "icon": "👻", "color": "#B4B4C8",
                                           "glow_color": "#D2D2E6", "duration": 240,
                                           "description": "球变为半透明，对手难以判断！"},
                         }},
            "training": {"modes": {}, "thresholds": {"shooting": 10, "dribbling": 5, "defense": 10, "penalty": 3}},
            "player_attributes": {
                "default": {"speed": 80, "shoot": 70, "pass": 70, "dribble": 70, "stamina": 80, "defense": 60},
            },
            "ui": {"fonts": {}},
            "teams": [
                {"name": "蓝队", "short": "BLU", "color": "blue_team", "logo": "default_blue", "league": "默认",
                 "attributes": {"speed": 80, "shoot": 70, "pass": 70, "dribble": 70, "stamina": 80, "defense": 60}},
                {"name": "红队", "short": "RED", "color": "red_team", "logo": "default_red", "league": "默认",
                 "attributes": {"speed": 78, "shoot": 72, "pass": 68, "dribble": 70, "stamina": 78, "defense": 62}},
                {"name": "黄队", "short": "YLW", "color": "yellow_neon", "logo": "default_yellow", "league": "默认",
                 "attributes": {"speed": 85, "shoot": 68, "pass": 65, "dribble": 72, "stamina": 75, "defense": 55}},
                {"name": "绿队", "short": "GRN", "color": "green_neon", "logo": "default_green", "league": "默认",
                 "attributes": {"speed": 75, "shoot": 65, "pass": 72, "dribble": 68, "stamina": 82, "defense": 65}},
            ],
            "strings": {"game_title": "Football Game", "version": "v3.0"},
            "player_preferences": {
                "last_team_left_idx": None,
                "last_team_right_idx": None,
                "difficulty": "normal",
                "personality": "balanced",
                "two_player": False,
            },
            "user_stats": {
                "total_matches": 0,
                "total_wins": 0,
                "total_losses": 0,
                "total_draws": 0,
                "total_goals": 0,
                "goals_conceded": 0,
            }
        }

    def save(self):
        """持久化当前配置到用户配置目录（跨平台，无需管理员权限）"""
        path = getattr(self, '_loaded_from', None)
        if path is None:
            path = os.path.join(self._get_user_config_dir(), self._config_path)
        try:
            self._ensure_dir(os.path.dirname(path))
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
            self._dirty = False
        except (OSError, PermissionError):
            # 无法写入配置文件（例如磁盘满或权限问题），静默忽略
            # 游戏仍可正常运行，只是设置不会被持久化
            self._dirty = False

    def update(self, dt):
        """每帧调用：dirty 状态下延迟 1.5 秒后自动保存"""
        if not self._dirty:
            return
        self._save_timer -= dt
        if self._save_timer <= 0:
            self.save()

    def flush(self):
        """立即保存（退出前调用）"""
        if self._dirty:
            self.save()

    def set(self, key, value):
        """通过点号路径设置配置值并标记待持久化 (如 'sound.bgm_volume')

        使用延迟写入策略：标记 dirty 并在 1.5 秒无操作后自动保存，
        避免滑块拖拽等高频操作产生大量磁盘写入。
        """
        keys = key.split(".")
        node = self._data
        for k in keys[:-1]:
            if k not in node:
                node[k] = {}
            node = node[k]
        node[keys[-1]] = value
        self._dirty = True
        self._save_timer = 1.5  # 重置延迟计时器

    # ============================================================
    #  通用访问
    # ============================================================

    def get(self, key, default=None):
        """dot-notation 访问：config.get('gameplay.match_time') → 90"""
        keys = key.split(".")
        node = self._data
        for k in keys:
            if isinstance(node, dict) and k in node:
                node = node[k]
            else:
                return default
        return node

    # ============================================================
    #  颜色
    # ============================================================

    def get_color(self, name):
        """从 hex 字符串获取 RGB 元组：get_color('blue_team') → (41, 128, 185)"""
        hex_str = self.get(f"colors.{name}")
        if hex_str is None:
            return (255, 255, 255)
        hex_str = hex_str.lstrip('#')
        return tuple(int(hex_str[i:i + 2], 16) for i in (0, 2, 4))

    def get_color_list(self):
        """获取所有可选颜色的 RGB 元组列表"""
        names = self.get("colors_list", [])
        return [self.get_color(name) for name in names]

    # ============================================================
    #  按键绑定
    # ============================================================

    def get_key_binding(self, player_num, action):
        """获取单个按键的 pygame 常量"""
        key_name = self.get(f"controls.{player_num}.{action}")
        return self.KEY_NAME_MAP.get(key_name, pygame.K_SPACE)

    def get_controls_dict(self, player_num):
        """获取完整 controls 字典，可直接传给 Player 构造函数"""
        actions = ['up', 'down', 'left', 'right', 'kick', 'sprint', 'tackle',
                   'pass_short', 'pass_long', 'pass_through']
        return {a: self.get_key_binding(player_num, a) for a in actions}

    # ============================================================
    #  难度
    # ============================================================

    def get_difficulty_params(self, level):
        """获取 AI 难度参数字典"""
        return self.get(f"difficulty.{level}", {})

    def get_difficulty_name(self, level):
        """获取难度中文名"""
        return self.get(f"difficulty_names.{level}", level)

    def get_difficulty_color(self, level):
        """获取难度对应颜色"""
        color_map = {'easy': 'green_neon', 'normal': 'yellow_neon', 'hard': 'red_team'}
        return self.get_color(color_map.get(level, 'white'))

    # ============================================================
    #  字体
    # ============================================================

    def get_font_config(self, name):
        """获取字体配置：(family, size, bold)"""
        font_data = self.get(f"ui.fonts.{name}")
        if font_data is None:
            return ("microsoftyahei", 24, True)
        return (font_data["family"], font_data["size"], font_data.get("bold", False))

    # ============================================================
    #  球队数据
    # ============================================================

    def get_teams_data(self):
        """获取球队数据列表（颜色从 hex 转换为 RGB）"""
        teams = self.get("teams", [])
        result = []
        for t in teams:
            team = dict(t)
            color_name = team.get("color", "white")
            team["color"] = self.get_color(color_name)
            result.append(team)
        return result

    # ============================================================
    #  训练
    # ============================================================

    def get_training_modes(self):
        """获取训练模式配置"""
        return self.get("training.modes", {})

    def get_training_thresholds(self):
        """获取训练模式解锁阈值"""
        return self.get("training.thresholds", {})

    # ============================================================
    #  道具
    # ============================================================

    def get_powerup_properties(self):
        """获取道具属性（颜色从 hex 转换）

        优先从 config.json 加载，缺失时回退到 powerup.py 中硬编码的默认值。
        """
        types = self.get("powerups.types", {})
        if not types:
            return {}  # 调用方应使用自己的回退逻辑
        result = {}
        for key, props in types.items():
            p = dict(props)
            p["color"] = self._hex_to_rgb(p.get("color", "#FFFFFF"))
            p["glow_color"] = self._hex_to_rgb(p.get("glow_color", "#FFFFFF"))
            result[key] = p
        return result

    @staticmethod
    def _hex_to_rgb(hex_str):
        hex_str = hex_str.lstrip('#')
        # 支持 3 字符简写 (#RGB → #RRGGBB)
        if len(hex_str) == 3:
            hex_str = ''.join(c * 2 for c in hex_str)
        return tuple(int(hex_str[i:i + 2], 16) for i in (0, 2, 4))

    # ============================================================
    #  音效
    # ============================================================

    def is_sound_enabled(self):
        return self.get("sound.enabled", True)

    def get_sound_config(self):
        """获取音效配置"""
        return {
            'enabled': self.get("sound.enabled", True),
            'master_volume': self.get("sound.master_volume", 0.7),
            'sfx_volume': self.get("sound.sfx_volume", 0.8),
            'bgm_volume': self.get("sound.bgm_volume", 0.45),
        }

    # ============================================================
    #  天气
    # ============================================================

    def is_weather_enabled(self):
        return self.get("weather.enabled", True)

    def get_weather_config(self):
        """获取天气配置"""
        return {
            'enabled': self.get("weather.enabled", True),
            'default_type': self.get("weather.default_type", "random"),
            'rain_particle_limit': self.get("weather.rain_particle_limit", 150),
            'snow_particle_limit': self.get("weather.snow_particle_limit", 100),
        }

    # ============================================================
    #  场地主题
    # ============================================================

    def is_theme_enabled(self):
        return self.get("field_theme.enabled", True)

    def get_theme_config(self):
        """获取场地主题配置"""
        return {
            'enabled': self.get("field_theme.enabled", True),
            'current': self.get("field_theme.current", "classic"),
        }

    # ============================================================
    #  回放
    # ============================================================

    def is_replay_enabled(self):
        return self.get("replay.enabled", True)

    def get_replay_config(self):
        """获取回放配置"""
        return {
            'enabled': self.get("replay.enabled", True),
            'buffer_frames': self.get("replay.buffer_frames", 120),
            'duration_seconds': self.get("replay.duration_seconds", 3.0),
        }
