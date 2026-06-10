"""
常量定义模块
包含所有游戏常量：颜色、尺寸、物理参数等
颜色和可配置参数从 config.json 加载
"""

import pygame
from config_manager import ConfigManager

# ==================== 初始化 ====================
# 安全网：仅当 main.py 未预先调用 pygame.init() 时执行初始化
# 正常流程中 main.py 会在导入 constants 之前初始化 pygame
if not pygame.get_init():
    pygame.init()

# 加载配置（首次加载时自动生成 config.json）
_config = ConfigManager.get_instance()

# === 屏幕尺寸 ===
SCREEN_WIDTH = _config.get("display.screen_width", 1000)
SCREEN_HEIGHT = _config.get("display.screen_height", 620)
FPS = _config.get("gameplay.fps", 60)

# === 现代美化色彩方案（从 config.json 加载） ===
WHITE = _config.get_color("white")
GRAY = _config.get_color("gray")
BLACK = _config.get_color("black")
FIELD_DARK = _config.get_color("field_dark")
FIELD_LIGHT = _config.get_color("field_light")
GOAL_LINE_COLOR = _config.get_color("goal_line")

# 电竞阵营色
BLUE_TEAM = _config.get_color("blue_team")
RED_TEAM = _config.get_color("red_team")
YELLOW_NEON = _config.get_color("yellow_neon")
ORANGE_NEON = _config.get_color("orange_neon")
PURPLE_NEON = _config.get_color("purple_neon")
GREEN_NEON = _config.get_color("green_neon")
SILVER_TEAM = _config.get_color("silver_team")
GOLD_TEAM = _config.get_color("gold_team")

# 扩展配色方案 - 球队颜色
CHELSEA_BLUE = _config.get_color("chelsea_blue")
MANCHESTER_RED = _config.get_color("manchester_red")
LIVERPOOL_RED = _config.get_color("liverpool_red")
ARSENAL_RED = _config.get_color("arsenal_red")
MANCHESTER_CITY_SKY = _config.get_color("mancity_sky")
TOTTENHAM_WHITE = _config.get_color("tottenham_white")
BARCELONA_BLUE_GARNET = _config.get_color("barcelona_blue_garnet")
REAL_MADRID_WHITE = _config.get_color("real_madrid_white")
ATLETICO_RED_WHITE = _config.get_color("atletico_red_white")
JUVENTUS_BLACK_WHITE = _config.get_color("juventus_black_white")
MILAN_RED_BLACK = _config.get_color("milan_red_black")
INTER_BLACK_BLUE = _config.get_color("inter_black_blue")
BAYERN_RED = _config.get_color("bayern_red")
DORTMUND_YELLOW = _config.get_color("dortmund_yellow")
PSG_BLUE_RED = _config.get_color("psg_blue_red")
JAPAN_BLUE = _config.get_color("japan_blue")

# 所有可选颜色
COLOR_OPTIONS = _config.get_color_list()

# === 场地参数 ===
FIELD_MARGIN = 40
FIELD_LEFT = FIELD_MARGIN
FIELD_RIGHT = SCREEN_WIDTH - FIELD_MARGIN
FIELD_TOP = FIELD_MARGIN
FIELD_BOTTOM = SCREEN_HEIGHT - FIELD_MARGIN
FIELD_WIDTH = FIELD_RIGHT - FIELD_LEFT
FIELD_HEIGHT = FIELD_BOTTOM - FIELD_TOP
CENTER_X = (FIELD_LEFT + FIELD_RIGHT) // 2
CENTER_Y = (FIELD_TOP + FIELD_BOTTOM) // 2

GOAL_WIDTH = 30
GOAL_HEIGHT = 160
GOAL_TOP = CENTER_Y - GOAL_HEIGHT // 2
GOAL_BOTTOM = CENTER_Y + GOAL_HEIGHT // 2

# === 物理核心参数 ===
BASE_PLAYER_SPEED = 4.0
SPRINT_MULTIPLIER = 1.6
PLAYER_SIZE = 22
BALL_SIZE = 11
BALL_FRICTION = 0.985
BALL_MAX_SPEED = 20
MIN_SHOOT_POWER = 7
MAX_SHOOT_POWER = 18
SPIN_FACTOR = 0.08       # 马格努斯效应系数：每帧曲线力强度
SPIN_MAX = 0.8           # 射门时可施加的最大旋转量
SPIN_DECAY = 0.995       # 旋转衰减系数（每帧）
DRIBBLE_DIST = PLAYER_SIZE + BALL_SIZE + 1

# === 球员/游戏机制常量 ===
SHOOT_CHARGE_RATE = 180.0      # 射门蓄力速率（单位/秒）
STUN_ROTATION_SPEED = 15.0     # 眩晕时旋转速度（弧度/秒）
TACKLE_STUN_DURATION = 48      # 被铲球后眩晕帧数
BOUNCE_PROBABILITY_MULT = 1.2  # 球反弹概率系数（× last_shot_power）
DEFLECTION_SPEED_REDUCTION = 0.8  # 反弹后速度衰减系数

# === 训练模式常量 ===
PENALTY_MIN_POWER = 9
PENALTY_MAX_POWER = 13
SHOOTING_TRAINING_TIME = 60    # 射门训练时长（秒）
DRIBBLING_TRAINING_TIME = 45   # 盘带训练时长（秒）
DEFENSE_TRAINING_TIME = 60     # 防守训练时长（秒）

# === 传递参数（从 config 加载） ===
SHORT_PASS_POWER = _config.get("passing.short_power", 5)
LONG_PASS_POWER = _config.get("passing.long_power", 12)
THROUGH_PASS_POWER = _config.get("passing.through_power", 9)

# === 守门员参数（性能关键：留为字面量） ===
GOALKEEPER_SIZE = PLAYER_SIZE + 3
GOALKEEPER_SPEED = 3.0
GOALKEEPER_REACH = 35

# === AI难度参数（从 config 加载） ===
AI_DIFFICULTY = {
    'easy': _config.get_difficulty_params('easy'),
    'normal': _config.get_difficulty_params('normal'),
    'hard': _config.get_difficulty_params('hard'),
}

DIFFICULTY_NAMES = _config.get("difficulty_names", {'easy': '简单', 'normal': '普通', 'hard': '困难'})
DIFFICULTY_COLORS = {
    'easy': GREEN_NEON,
    'normal': YELLOW_NEON,
    'hard': RED_TEAM,
}

# === 训练模式常量（从 config 加载） ===
TRAINING_MODES = _config.get_training_modes()

# === 道具系统常量（从 config 加载） ===
POWERUP_SPAWN_INTERVAL = _config.get("powerups.spawn_interval", 420)
POWERUP_MAX_ON_FIELD = _config.get("powerups.max_on_field", 3)
POWERUP_LIFETIME = _config.get("powerups.lifetime", 600)
POWERUP_SIZE = _config.get("powerups.size", 14)
POWERUP_GLOW = _config.get("powerups.glow", 22)

# === 音效系统常量 ===
SOUND_ENABLED = _config.get("sound.enabled", True)

# === 金球模式常量 ===
GOLDEN_GOAL_TIME = _config.get("gameplay.golden_goal_time", 90)
GOLDEN_GOAL_FIELD_MARGIN = 20  # 金球模式场地边距（固定）

# === 真实球队数据（从 config 加载，颜色自动转换） ===
TEAMS_DATA = _config.get_teams_data()