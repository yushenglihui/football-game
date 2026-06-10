"""
游戏核心模块
包含 Game 类的核心逻辑
"""

import pygame
import sys
import math
import random
from constants import *
from utils import create_gradient_surface, Particle, load_team_logo, create_team_logo_surface, draw_glow_circle, get_safe_font
from ball import Ball
from player import Player, AIPlayer
from goalkeeper import Goalkeeper
from ui import (draw_field, draw_hud, draw_goal_effect, draw_help,
                draw_mode_select, draw_difficulty_select, draw_training_menu,
                draw_setup_screen, draw_menu, draw_pause_menu, draw_player_bars,
                draw_stats_screen)
from training import TrainingManager
from menu_animation import MenuAnimation
from powerup import PowerUp, PowerUpType, ActiveEffect, EffectManager, PowerUpSpawner
from states import STATE_MAP, _register_states
from sound_manager import SoundManager
from weather import WeatherSystem, WeatherType
from replay import ReplaySystem


class Game:
    """游戏主类"""
    def __init__(self):
        # 如果 main.py 已经创建了相同尺寸的窗口，直接复用
        current_surface = pygame.display.get_surface()
        if current_surface is not None and current_surface.get_size() == (SCREEN_WIDTH, SCREEN_HEIGHT):
            self.screen = current_surface
        else:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("⚽ 绿茵豪门：超级联赛 Pro")
        self.clock = pygame.time.Clock()

        # 字体（使用安全回退链，跨平台兼容）
        self.font_title, _ = get_safe_font("microsoftyahei", 45, bold=True)
        self.font_large, _ = get_safe_font("microsoftyahei", 36, bold=True)
        self.font_medium, _ = get_safe_font("microsoftyahei", 24, bold=True)
        self.font_small, _ = get_safe_font("microsoftyahei", 18, bold=True)

        # 游戏状态（直接设置内部字段，避免触发 setter 产生待处理转换）
        self._state_name = "MENU"
        self.two_player = False
        self.team_name_left = "FC_BLUE"
        self.team_name_right = "UNITED_RED"
        self.color_left = BLUE_TEAM
        self.color_right = RED_TEAM
        self.active_input_box = 1
        
        # 球队选择
        self.team_left_idx = None
        self.team_right_idx = None
        self.show_team_picker = None
        self.team_logos = []
        self.team_logos_real = []
        
        # 预加载队徽
        for team in TEAMS_DATA:
            real_logo = load_team_logo(team, 80)
            if real_logo is not None:
                self.team_logos.append(real_logo)
                self.team_logos_real.append(True)
            else:
                self.team_logos.append(create_team_logo_surface(team, 80))
                self.team_logos_real.append(False)
        
        # AI难度 + 战术人格
        self.ai_difficulty = 'normal'
        self.ai_personality = 'balanced'

        # 比分
        self.score_left = 0
        self.score_right = 0
        self.goal_timer = 0
        self.goal_text = ""
        self.goal_pulse_scale = 1.0
        self.celebration_team = None
        self.game_time = 0.0
        self.max_time = 90
        
        # 控球时间追踪
        self.possession_time = [0.0, 0.0]  # [left, right] 以秒为单位
        self.last_possession_owner = None  # 记录上一次控球的球员
        
        # 慢镜头效果
        self.slow_motion_timer = 0

        # 游戏对象
        self.ball = Ball()
        self.player1 = None
        self.player2 = None

        # 粒子系统
        self.particles = []
        self.menu_particles = []
        self.init_menu_particles()
        
        # 训练模式管理器
        self.training_manager = TrainingManager(self)

        # 主菜单背景动画
        self.menu_animation = MenuAnimation()

        # 道具系统
        self.powerups = []                    # 场上道具列表
        self.powerup_spawner = PowerUpSpawner()
        self.effect_manager = EffectManager()
        self._powerup_enabled = True          # 道具开关（可在模式中关闭）

        # 金球模式
        self.golden_goal_time_left = GOLDEN_GOAL_TIME

        # 场地主题
        self.field_theme_key = ConfigManager.get_instance().get("field_theme.current", "classic")
        self.field_theme = None  # 由 field_themes 模块延迟加载

        # 天气系统
        self.weather_system = WeatherSystem()
        self.weather_selection = ConfigManager.get_instance().get("weather.default_type", "random")

        # 回放系统
        self.replay_system = ReplaySystem(self)

        # 预分配 Rect 对象，避免每帧在道具拾取中重新创建
        rect_sz = PLAYER_SIZE * 2
        self._p1_pickup_rect = pygame.Rect(0, 0, rect_sz, rect_sz)
        self._p2_pickup_rect = pygame.Rect(0, 0, rect_sz, rect_sz)

        # 锦标赛系统
        self.in_tournament = False
        self.tournament = None

        # 终身统计
        self.stats = {
            'total_matches': 0,
            'total_wins': 0,
            'total_losses': 0,
            'total_draws': 0,
            'total_goals': 0,
            'goals_conceded': 0,
        }
        self._match_stats_recorded = False  # 防止终场统计每帧重复记录

        # 存档/读档模式
        self.save_load_mode = 'save'   # 'save' 或 'load'
        self._previous_state = None    # 从哪个状态进入存档界面

        # === 状态机 ===
        self.current_state = None           # 当前活跃的 GameState 对象
        self._pending_transition = None     # 待处理的转换目标（延迟到下一帧）
        self._state_name = "MENU"           # 当前状态名（兼容 TrainingManager）

        # 初始化按钮
        self.init_buttons()

    # ============================================================
    #  状态属性（兼容 TrainingManager 的 self.game.state = "..." 写法）
    # ============================================================

    @property
    def state(self):
        return self._state_name

    @state.setter
    def state(self, value):
        """兼容旧代码：设置 self.game.state = 'TRAINING_MENU' 触发延迟转换"""
        self._pending_transition = value

    def _apply_transition(self):
        """应用待处理的状态转换（每帧开始时调用一次）"""
        if self._pending_transition is None:
            return
        target = self._pending_transition
        _register_states()
        if target not in STATE_MAP:
            print(f"[警告] 未知状态 '{target}'，忽略转换")
            self._pending_transition = None
            return
        if self.current_state:
            self.current_state.exit()
        state_cls = STATE_MAP[target]
        self.current_state = state_cls(self)
        self._state_name = target
        self._pending_transition = None
        self.current_state.enter()
        # BGM 切换
        self._handle_bgm_transition(self._state_name)

    def _handle_bgm_transition(self, state_name):
        """根据状态切换 BGM"""
        sm = SoundManager.get_instance()
        # 比赛状态 → 比赛 BGM
        match_states = ("PLAYING", "GOLDEN_GOAL", "TRAINING", "TIME_CHALLENGE")
        # 菜单状态 → 菜单 BGM
        menu_states = ("MENU", "HELP", "SETUP", "MODE_SELECT",
                       "DIFFICULTY_SELECT", "TRAINING_MENU", "GAME_STATS",
                       "THEME_SELECT", "SETTINGS", "TUTORIAL")
        # 暂停 → 降低音量 (在 PausedState.enter 中处理)
        if state_name in match_states:
            sm.play_bgm("match")
        elif state_name in menu_states:
            sm.play_bgm("menu")

    def _get_theme(self):
        """延迟加载场地主题"""
        if self.field_theme is None:
            from field_themes import get_theme
            self.field_theme = get_theme(self.field_theme_key)
        return self.field_theme

    def init_buttons(self):
        """初始化所有按钮"""
        # 主菜单按钮
        self.btn_start = pygame.Rect(CENTER_X - 160, 245, 320, 55)
        self.btn_mode = pygame.Rect(CENTER_X - 160, 305, 320, 55)
        self.btn_training = pygame.Rect(CENTER_X - 160, 365, 320, 55)
        self.btn_tutorial = pygame.Rect(CENTER_X - 160, 425, 320, 55)
        self.btn_help = pygame.Rect(CENTER_X - 160, 485, 320, 55)
        self.btn_save_load = pygame.Rect(CENTER_X - 160, 545, 320, 55)
        # 设置按钮 — 主菜单右上角小图标
        self.btn_settings = pygame.Rect(SCREEN_WIDTH - 70, 15, 55, 55)
        # 音量按钮 — 主菜单右上角（设置按钮下方）
        self.btn_volume = pygame.Rect(SCREEN_WIDTH - 70, 75, 55, 55)
        self.volume_panel_expanded = False  # 音量面板是否展开
        # 音量滑块 rects — 在音量面板内绘制
        slider_w, slider_h = 180, 6
        slider_x = SCREEN_WIDTH - 290
        self.slider_bgm = pygame.Rect(slider_x, 100, slider_w, slider_h)
        self.slider_sfx = pygame.Rect(slider_x, 134, slider_w, slider_h)
        self.slider_master = pygame.Rect(slider_x, 168, slider_w, slider_h)
        self._dragging_slider = None  # 'bgm' / 'sfx' / 'master' / None
        
        # 模式选择按钮
        self.btn_single = pygame.Rect(CENTER_X - 250, 220, 230, 70)
        self.btn_multi = pygame.Rect(CENTER_X + 20, 220, 230, 70)
        self.btn_golden_goal = pygame.Rect(CENTER_X - 150, 310, 300, 60)
        self.btn_time_challenge = pygame.Rect(CENTER_X - 160, 385, 320, 55)
        self.btn_tournament = pygame.Rect(CENTER_X - 160, 450, 320, 55)
        self.btn_back = pygame.Rect(CENTER_X - 100, 530, 200, 50)
        
        # 难度选择按钮
        btn_width, btn_height = 200, 160
        spacing = 40
        total_width = btn_width * 3 + spacing * 2
        start_x = CENTER_X - total_width // 2
        y_pos = 220
        self.btn_easy = pygame.Rect(start_x, y_pos, btn_width, btn_height)
        self.btn_normal = pygame.Rect(start_x + btn_width + spacing, y_pos, btn_width, btn_height)
        self.btn_hard = pygame.Rect(start_x + (btn_width + spacing) * 2, y_pos, btn_width, btn_height)
        self.btn_back_diff = pygame.Rect(CENTER_X - 100, 450, 200, 50)
        
        # 训练模式按钮
        self.btn_shooting = pygame.Rect(CENTER_X - 200, 160, 400, 70)
        self.btn_dribbling = pygame.Rect(CENTER_X - 200, 250, 400, 70)
        self.btn_defense = pygame.Rect(CENTER_X - 200, 340, 400, 70)
        self.btn_penalty = pygame.Rect(CENTER_X - 200, 430, 400, 70)
        self.btn_back_training = pygame.Rect(CENTER_X - 100, 530, 200, 50)
        
        # 帮助界面按钮
        self.btn_back_h = pygame.Rect(CENTER_X - 120, 495, 240, 55)
        
        # 球队配置界面按钮和元素（自适应屏幕宽度）
        setup_box_w = min(420, (SCREEN_WIDTH - 160) // 2)
        setup_box_l_x = max(30, (SCREEN_WIDTH // 2 - setup_box_w - 30))
        setup_box_r_x = min(SCREEN_WIDTH - setup_box_w - 30, SCREEN_WIDTH // 2 + 30)
        self.box_l = pygame.Rect(setup_box_l_x, 110, setup_box_w, 400)
        self.box_r = pygame.Rect(setup_box_r_x, 110, setup_box_w, 400)
        self.logo_btn_l = pygame.Rect(self.box_l.x + 25, self.box_l.y + 55, 100, 100)
        self.logo_btn_r = pygame.Rect(self.box_r.x + 25, self.box_r.y + 55, 100, 100)
        input_w = min(260, setup_box_w - 160)
        self.rect_input_l = pygame.Rect(self.box_l.x + 135, self.box_l.y + 55, input_w, 100)
        self.rect_input_r = pygame.Rect(self.box_r.x + 135, self.box_r.y + 55, input_w, 100)
        self.btn_back_setup = pygame.Rect(120, 535, 180, 55)
        self.btn_enter_game = pygame.Rect(CENTER_X - 160, 535, 340, 60)
        self.random_btn_l = pygame.Rect(self.box_l.x + 25, self.box_l.y + 340, setup_box_w - 50, 45)
        self.random_btn_r = pygame.Rect(self.box_r.x + 25, self.box_r.y + 340, setup_box_w - 50, 45)

        # AI 战术人格选择按钮（仅在单人模式显示，在右侧面板下半部）
        pers_btn_w = (setup_box_w - 70) // 3
        pers_y = self.box_r.y + 280
        self.btn_pers_aggressive = pygame.Rect(self.box_r.x + 25, pers_y, pers_btn_w, 42)
        self.btn_pers_balanced = pygame.Rect(self.box_r.x + 30 + pers_btn_w, pers_y, pers_btn_w, 42)
        self.btn_pers_defensive = pygame.Rect(self.box_r.x + 35 + pers_btn_w * 2, pers_y, pers_btn_w, 42)
        
        # 颜色选择区域
        self.color_rects_l = []
        self.color_rects_r = []
        # 显示全部20种颜色（5列×4行）
        cols_count = 5
        cell_w, cell_h = 78, 42
        for idx, col in enumerate(COLOR_OPTIONS):
            rx_l = self.box_l.x + 25 + (idx % cols_count) * (cell_w + 7)
            ry_l = self.box_l.y + 198 + (idx // cols_count) * (cell_h + 8)
            self.color_rects_l.append((pygame.Rect(rx_l, ry_l, cell_w, cell_h), col))

            rx_r = self.box_r.x + 25 + (idx % cols_count) * (cell_w + 7)
            ry_r = self.box_r.y + 198 + (idx // cols_count) * (cell_h + 8)
            self.color_rects_r.append((pygame.Rect(rx_r, ry_r, cell_w, cell_h), col))
        
        # 球队选择弹窗元素
        self.team_pick_rects = []
        picker_rect = pygame.Rect(120, 70, 760, 480)
        cols = 7
        for idx, team in enumerate(TEAMS_DATA):
            col = idx % cols
            row = idx // cols
            rx = picker_rect.x + 35 + col * 100
            ry = picker_rect.y + 160 + row * 100
            self.team_pick_rects.append((pygame.Rect(rx, ry, 90, 90), idx))
        
        self.close_picker_btn = pygame.Rect(picker_rect.right - 60, picker_rect.top + 20, 40, 40)
        self.clear_pick_btn = pygame.Rect(picker_rect.left + 35, picker_rect.bottom - 55, 180, 45)
        self.custom_logo_btn = pygame.Rect(picker_rect.right - 220, picker_rect.bottom - 55, 180, 45)

        # 暂停菜单按钮
        btn_w, btn_h = 280, 55
        start_y = 170
        self.btn_resume = pygame.Rect(CENTER_X - btn_w // 2, start_y, btn_w, btn_h)
        self.btn_restart = pygame.Rect(CENTER_X - btn_w // 2, start_y + 65, btn_w, btn_h)
        self.btn_change_diff = pygame.Rect(CENTER_X - btn_w // 2, start_y + 130, btn_w, btn_h)
        self.btn_change_personality = pygame.Rect(CENTER_X - btn_w // 2, start_y + 195, btn_w, btn_h)
        self.btn_save_game = pygame.Rect(CENTER_X - btn_w // 2, start_y + 260, btn_w, btn_h)
        self.btn_controls = pygame.Rect(CENTER_X - btn_w // 2, start_y + 325, btn_w, btn_h)
        self.btn_quit_to_menu = pygame.Rect(CENTER_X - btn_w // 2, start_y + 390, btn_w, btn_h)
        
        # 暂停界面难度选择按钮
        diff_w, diff_h = 160, 45
        self.btn_pause_easy = pygame.Rect(CENTER_X - diff_w * 1.5 - 10, 280, diff_w, diff_h)
        self.btn_pause_normal = pygame.Rect(CENTER_X - diff_w // 2, 280, diff_w, diff_h)
        self.btn_pause_hard = pygame.Rect(CENTER_X + diff_w // 2 + 10, 280, diff_w, diff_h)
        self.btn_pause_diff_back = pygame.Rect(CENTER_X - 100, 360, 200, 45)

        # 暂停界面人格选择按钮（2行×3列）
        pers_btn_w2, pers_btn_h2 = 150, 45
        pers_start_x = CENTER_X - pers_btn_w2 * 1.5 - 20
        pers_row1_y = 230
        pers_row2_y = 285
        self.btn_pause_pers_aggressive = pygame.Rect(pers_start_x, pers_row1_y, pers_btn_w2, pers_btn_h2)
        self.btn_pause_pers_balanced = pygame.Rect(pers_start_x + pers_btn_w2 + 10, pers_row1_y, pers_btn_w2, pers_btn_h2)
        self.btn_pause_pers_defensive = pygame.Rect(pers_start_x + (pers_btn_w2 + 10) * 2, pers_row1_y, pers_btn_w2, pers_btn_h2)
        self.btn_pause_pers_long_ball = pygame.Rect(pers_start_x, pers_row2_y, pers_btn_w2, pers_btn_h2)
        self.btn_pause_pers_wing_play = pygame.Rect(pers_start_x + pers_btn_w2 + 10, pers_row2_y, pers_btn_w2, pers_btn_h2)
        self.btn_pause_pers_tiki_taka = pygame.Rect(pers_start_x + (pers_btn_w2 + 10) * 2, pers_row2_y, pers_btn_w2, pers_btn_h2)
        self.btn_pause_pers_back = pygame.Rect(CENTER_X - 100, 350, 200, 45)

    def init_menu_particles(self):
        """初始化菜单粒子"""
        for _ in range(30):
            self.menu_particles.append({
                'x': random.randint(0, SCREEN_WIDTH),
                'y': random.randint(0, SCREEN_HEIGHT),
                'vx': random.uniform(-0.5, 0.5),
                'vy': random.uniform(-0.5, 0.5),
                'size': random.uniform(1, 3),
                'color': random.choice([BLUE_TEAM, RED_TEAM, YELLOW_NEON, WHITE]),
            })

    def run(self):
        """游戏主循环 — 状态机驱动"""
        self._pending_transition = "MENU"  # 初始状态
        self._apply_transition()           # 激活初始状态
        running = True

        while running:
            dt = self.clock.tick(FPS) / 1000.0

            # 配置管理器延迟写入（避免滑块拖拽时高频写盘）
            ConfigManager.get_instance().update(dt)

            # 应用上一帧产生的待处理状态转换
            self._apply_transition()

            # 将事件分发给当前状态
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                else:
                    result = self.current_state.handle_event(event)
                    if result:
                        self._pending_transition = result

            # 更新当前状态
            result = self.current_state.update(dt)
            if result:
                self._pending_transition = result

            # 渲染当前状态
            self.current_state.render(self.screen)

            pygame.display.flip()

        ConfigManager.get_instance().flush()
        pygame.quit()
        sys.exit()

    def _get_team_attributes(self, team_idx, default_attrs=None):
        """获取指定球队的属性，未选择球队时返回默认值"""
        if default_attrs is None:
            default_attrs = {'speed': 80, 'shoot': 70, 'pass': 70, 'dribble': 70, 'stamina': 80, 'defense': 60}
        if team_idx is not None and 0 <= team_idx < len(TEAMS_DATA):
            return TEAMS_DATA[team_idx].get('attributes', default_attrs)
        return default_attrs

    def reset_game(self):
        """重置游戏"""
        self.score_left = 0
        self.score_right = 0
        self.game_time = 0.0
        self.max_time = 90       # 恢复普通比赛时长
        self.goal_timer = 0
        self.particles = []
        self.field_theme = None  # 清除主题缓存，下次 _get_theme() 重新加载

        # 设置天气
        if self.weather_selection == 'random':
            self.weather_system.set_random()
        else:
            self.weather_system.set_weather(self.weather_selection)

        # 重置道具系统
        self.powerups.clear()
        self.effect_manager.clear_all()
        self._powerup_enabled = True

        # 重置控球时间
        self.possession_time = [0.0, 0.0]
        self.last_possession_owner = None
        self._match_stats_recorded = False  # 重置比赛统计记录标志

        # 初始化球员（带属性 — 根据选中球队的 attributes 决定）
        cfg = ConfigManager.get_instance()
        controls1 = cfg.get_controls_dict("player1")
        player1_attrs = self._get_team_attributes(self.team_left_idx)
        self.player1 = Player(CENTER_X - 220, CENTER_Y, self.color_left, 'left', controls1, player1_attrs)
        self.player1.on_super_shot_used = lambda: self.effect_manager.remove_effect(
            PowerUpType.SUPER_SHOT, target_player=self.player1)
        # 音效回调
        _sfx = SoundManager.get_instance()
        self.player1.on_shot_fired = lambda: _sfx.play("shoot")
        self.player1.on_tackle_triggered = lambda: _sfx.play("tackle")
        self.player1.on_pass_executed = lambda: _sfx.play("pass")

        if self.two_player:
            controls2 = ConfigManager.get_instance().get_controls_dict("player2")
            player2_attrs = self._get_team_attributes(self.team_right_idx)
            self.player2 = Player(CENTER_X + 220, CENTER_Y, self.color_right, 'right', controls2, player2_attrs)
            self.player2.on_super_shot_used = lambda: self.effect_manager.remove_effect(
                PowerUpType.SUPER_SHOT, target_player=self.player2)
            self.player2.on_shot_fired = lambda: _sfx.play("shoot")
            self.player2.on_tackle_triggered = lambda: _sfx.play("tackle")
            self.player2.on_pass_executed = lambda: _sfx.play("pass")
        else:
            player2_attrs = self._get_team_attributes(self.team_right_idx)
            self.player2 = AIPlayer(CENTER_X + 220, CENTER_Y, self.color_right, 'right', None,
                                    difficulty=self.ai_difficulty,
                                    personality=self.ai_personality,
                                    attack_to_right=False,  # 右队进攻左球门
                                    attributes=player2_attrs)
            self.player2.on_shot_fired = lambda: _sfx.play("shoot")
            self.player2.on_tackle_triggered = lambda: _sfx.play("tackle")

        # 初始化守门员
        self.goalkeeper_left = Goalkeeper(FIELD_LEFT + GOAL_WIDTH // 2, CENTER_Y, self.color_left, 'left')
        self.goalkeeper_right = Goalkeeper(FIELD_RIGHT - GOAL_WIDTH // 2, CENTER_Y, self.color_right, 'right')
        self.goalkeeper_left.on_save_made = lambda: _sfx.play("save")
        self.goalkeeper_right.on_save_made = lambda: _sfx.play("save")

        self.reset_round()

    def start_golden_goal(self):
        """启动金球模式：1v1 突然死亡，90秒限时，无出界无犯规"""
        # 注意：self.state 由状态机的 GoldenGoalState.enter() 管理，此处不再设置
        self.two_player = False  # 固定 PvE
        self.ai_difficulty = 'normal'
        self.score_left = 0
        self.score_right = 0
        self.game_time = 0.0
        self.goal_timer = 0
        self.golden_goal_time_left = GOLDEN_GOAL_TIME
        self.max_time = 999999  # 金球模式不使用普通计时器
        self.possession_time = [0.0, 0.0]
        self.last_possession_owner = None
        self.particles = []
        self._powerup_enabled = True  # 金球模式开启道具
        self.powerups.clear()
        self.effect_manager.clear_all()

        # 初始化单挑球员（使用选中球队的属性）
        controls1 = ConfigManager.get_instance().get_controls_dict("player1")
        player1_attrs = self._get_team_attributes(self.team_left_idx,
            {'speed': 85, 'shoot': 80, 'pass': 70, 'dribble': 80, 'stamina': 90, 'defense': 60})
        _sfx = SoundManager.get_instance()
        self.player1 = Player(CENTER_X - 120, CENTER_Y, self.color_left, 'left', controls1, player1_attrs)
        self.player1.on_super_shot_used = lambda: self.effect_manager.remove_effect(
            PowerUpType.SUPER_SHOT, target_player=self.player1)
        self.player1.on_shot_fired = lambda: _sfx.play("shoot")
        self.player1.on_tackle_triggered = lambda: _sfx.play("tackle")
        self.player1.on_pass_executed = lambda: _sfx.play("pass")

        player2_attrs = self._get_team_attributes(self.team_right_idx,
            {'speed': 82, 'shoot': 78, 'pass': 72, 'dribble': 75, 'stamina': 80, 'defense': 62})
        self.player2 = AIPlayer(CENTER_X + 120, CENTER_Y, self.color_right, 'right', None,
                                difficulty=self.ai_difficulty,
                                personality=self.ai_personality,
                                attack_to_right=False,  # 右队进攻左球门
                                attributes=player2_attrs)
        self.player2.on_shot_fired = lambda: _sfx.play("shoot")
        self.player2.on_tackle_triggered = lambda: _sfx.play("tackle")

        # 金球模式无守门员（或可选小守门员）
        self.goalkeeper_left = Goalkeeper(FIELD_LEFT + GOAL_WIDTH // 2, CENTER_Y, self.color_left, 'left')
        self.goalkeeper_right = Goalkeeper(FIELD_RIGHT - GOAL_WIDTH // 2, CENTER_Y, self.color_right, 'right')
        self.goalkeeper_left.on_save_made = lambda: _sfx.play("save")
        self.goalkeeper_right.on_save_made = lambda: _sfx.play("save")

        self.reset_round()

    def reset_round(self):
        """重置回合"""
        self.ball.reset()
        # 应用场地主题物理参数 + 天气摩擦（叠加）
        theme = self._get_theme()
        self.ball.bounce_mult = theme.ball_bounce_mult
        self.ball.friction_mult = theme.ball_friction_mod * self.weather_system.get_ball_friction()
        self.player1.x, self.player1.y = CENTER_X - 220, CENTER_Y
        self.player2.x, self.player2.y = CENTER_X + 220, CENTER_Y
        self.player1.facing = 0.0 if self.player1.team == 'left' else math.pi
        self.player2.facing = 0.0 if self.player2.team == 'left' else math.pi
        self.goalkeeper_left.reset()
        self.goalkeeper_right.reset()
        self.player1.render_offset_y = 0
        self.player2.render_offset_y = 0
        
        # 重置滑铲相关状态
        self.player1.tackle_timer = 0
        self.player2.tackle_timer = 0
        self.player1.tackle_cooldown = 0
        self.player2.tackle_cooldown = 0
        
        # 重置蓄力状态
        self.player1.is_charging = False
        self.player2.is_charging = False
        self.player1.charge_power = 0.0
        self.player2.charge_power = 0.0
        
        # 重置僵直状态
        self.player1.stun_timer = 0
        self.player2.stun_timer = 0
        
        # 重置体力
        self.player1.stamina = 100
        self.player2.stamina = 100

    def _handle_goal(self, scoring_side):
        """统一进球处理：慢动作、粒子特效、音效、回放、数据统计
        scoring_side: 'left' = 左侧球员得分（球进右门）, 'right' = 右侧球员得分（球进左门）
        """
        self.slow_motion_timer = 1.0

        if scoring_side == 'left':
            self.score_left += 1
            self.player1.stats['goals'] += 1
            self.goalkeeper_right.stats['goals_conceded'] += 1
            self.goal_text = f" GOAL!!!  【{self.team_name_left}】 轰破球网！"
            self.goal_timer, self.celebration_team, self.goal_pulse_scale = 1.7, 'left', 1.0
        else:
            self.score_right += 1
            self.player2.stats['goals'] += 1
            self.goalkeeper_left.stats['goals_conceded'] += 1
            self.goal_text = f" GOAL!!!  【{self.team_name_right}】 绝地破门！"
            self.goal_timer, self.celebration_team, self.goal_pulse_scale = 1.7, 'right', 1.0

        # 进球粒子
        for _ in range(20):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 8)
            self.particles.append(Particle(
                CENTER_X, CENTER_Y, GOLD_TEAM,
                math.cos(angle) * speed, math.sin(angle) * speed,
                random.randint(30, 60), random.randint(3, 8)
            ))

        sm = SoundManager.get_instance()
        sm.play("goal")
        sm.play("crowd_cheer")

        if self.replay_system:
            self.replay_system.trigger_replay()

    def update_game(self, dt):
        """更新游戏逻辑"""
        # 天气系统更新
        self.weather_system.update(dt)

        # 比赛时间到：立即停止逻辑更新（防止终场后进球等异常）
        if self.game_time >= self.max_time and self.goal_timer == 0:
            # 只记录一次终场统计，防止每帧重复累加
            if not self._match_stats_recorded:
                self._match_stats_recorded = True
                # 将控球时间更新到球员统计数据
                self.player1.stats['possession_time'] = self.possession_time[0]
                self.player2.stats['possession_time'] = self.possession_time[1]
                # 更新终身统计
                self.stats['total_matches'] += 1
                self.stats['total_goals'] += self.score_left
                self.stats['goals_conceded'] += self.score_right
                if self.score_left > self.score_right:
                    self.stats['total_wins'] += 1
                elif self.score_right > self.score_left:
                    self.stats['total_losses'] += 1
                else:
                    self.stats['total_draws'] += 1
            return

        # 慢镜头效果（基于时间的慢动作，1.0秒持续时间）
        if self.slow_motion_timer > 0:
            self.slow_motion_timer -= dt  # 真实时间倒计时（先减再用半速 dt）
            dt *= 0.5  # 游戏逻辑半速运行

        if self.goal_timer > 0:
            self.goal_timer -= dt  # 秒为单位（初始 1.7s）
            # 进球文字脉冲缩放动画：从 1.5 渐缩到 1.0
            progress = 1.0 - (self.goal_timer / 1.7)
            self.goal_pulse_scale = 1.5 - progress * 0.5
            dance = pygame.time.get_ticks() * 0.025
            if self.celebration_team == 'left':
                self.player1.render_offset_y = math.sin(dance) * 18.0
                self.player1.facing += 0.2
            elif self.celebration_team == 'right':
                self.player2.render_offset_y = math.sin(dance) * 18.0
                self.player2.facing += 0.2
            if self.goal_timer <= 0:
                self.goal_timer = 0
                self.reset_round()
        else:
            keys = pygame.key.get_pressed()
            self.game_time += dt
            # 注意：终场检测已移至 update_game() 顶部 early return，此处不再检查

            # === 道具效果应用（每帧重置+重新设置） ===
            self._apply_powerup_effects(dt)

            self.player1.update(keys, self.ball, dt)
            if self.two_player:
                self.player2.update(keys, self.ball, dt)
            else:
                self.player2.update_ai(self.ball, self.player1, dt)

            # 更新守门员
            self.goalkeeper_left.update(self.ball, dt)
            self.goalkeeper_right.update(self.ball, dt)
            # 触发守门员扑救判断（update 仅处理移动，attempt_save 负责扑救决策）
            self.goalkeeper_left.attempt_save(self.ball)
            self.goalkeeper_right.attempt_save(self.ball)

            # 球员碰撞
            dist = math.hypot(self.player1.x - self.player2.x, self.player1.y - self.player2.y)
            if dist < PLAYER_SIZE * 2:
                nx, ny = ((self.player2.x - self.player1.x) / dist, 
                          (self.player2.y - self.player1.y) / dist) if dist > 0 else (1, 0)
                overlap = PLAYER_SIZE * 2 - dist
                if self.player1.tackle_timer <= 0 and self.player2.tackle_timer <= 0:
                    self.player1.x -= nx * overlap * 0.5
                    self.player1.y -= ny * overlap * 0.5
                    self.player2.x += nx * overlap * 0.5
                    self.player2.y += ny * overlap * 0.5

            self.ball.update(dt)

            # 回放帧录制
            if self.replay_system:
                self.replay_system.record_frame()

            # 检查守门员扑救
            if self.goalkeeper_left.check_save(self.ball):
                # 左侧守门员扑救成功
                pass
            if self.goalkeeper_right.check_save(self.ball):
                # 右侧守门员扑救成功
                pass
            
            # 追踪控球时间
            if self.ball.owner == self.player1:
                self.possession_time[0] += dt
                self.last_possession_owner = self.player1
            elif self.ball.owner == self.player2:
                self.possession_time[1] += dt
                self.last_possession_owner = self.player2

            # === 道具系统更新 ===
            if self._powerup_enabled:
                self._update_powerups(dt)

            # 进球检测（考虑守门员）
            goal = self.ball.check_goal()
            if goal == 'right':
                self._handle_goal('left')
            elif goal == 'left':
                self._handle_goal('right')

        # 更新粒子
        self.particles = [p for p in self.particles if p.life > 0]
        for p in self.particles:
            p.update()

    # ============================================================
    #  道具系统方法
    # ============================================================

    def _apply_powerup_effects(self, dt):
        """每帧重置并重新应用道具效果到球员/球/守门员"""
        # 重置所有修饰符
        self.player1.speed_multiplier = 1.0
        self.player1.magnet_active = False
        self.player1.frozen = False
        self.player2.speed_multiplier = 1.0
        self.player2.magnet_active = False
        self.player2.frozen = False
        self.goalkeeper_left.reach_multiplier = 1.0
        self.goalkeeper_right.reach_multiplier = 1.0
        self.ball.invisible_active = False
        # super_shot 由效果管理，不在每帧重置（它是触发式的）

        # 更新效果管理器
        self.effect_manager.update(dt)

        # 应用效果
        for effect in self.effect_manager.effects:
            etype = effect.pu_type

            if etype == PowerUpType.SPEED_BOOST and effect.target_player:
                effect.target_player.speed_multiplier = 1.6
            elif etype == PowerUpType.FREEZE and effect.target_player:
                effect.target_player.frozen = True
            elif etype == PowerUpType.MAGNET and effect.target_player:
                effect.target_player.magnet_active = True
            elif etype == PowerUpType.GIANT_KEEPER and effect.target_goalkeeper:
                effect.target_goalkeeper.reach_multiplier = 2.0
            elif etype == PowerUpType.INVISIBLE_BALL:
                self.ball.invisible_active = True

    def _update_powerups(self, dt):
        """更新道具生成、拾取逻辑"""
        # 更新生成器
        self.powerup_spawner.update(dt)

        # 尝试生成新道具
        if self.powerup_spawner.should_spawn and len(self.powerups) < PowerUpSpawner.MAX_ON_FIELD:
            PowerUpSpawner.spawn(self.powerups, self.player1, self.player2)
            self.powerup_spawner.reset_timer()

        # 更新场上道具（检查过期）
        for pu in self.powerups[:]:
            pu.update(dt)
            if pu.is_expired:
                self.powerups.remove(pu)

        # 检查道具拾取
        for pu in self.powerups[:]:
            pu_rect = pu.get_rect()
            props = PowerUpType.PROPERTIES[pu.pu_type]
            duration = props['duration']

            # 玩家1拾取检测（复用预分配Rect）
            self._p1_pickup_rect.x = self.player1.x - PLAYER_SIZE
            self._p1_pickup_rect.y = self.player1.y - PLAYER_SIZE
            if self._p1_pickup_rect.colliderect(pu_rect):
                self._collect_powerup(pu, 'player1', duration)
                self.powerups.remove(pu)
                continue

            # 玩家2拾取检测（复用预分配Rect）
            self._p2_pickup_rect.x = self.player2.x - PLAYER_SIZE
            self._p2_pickup_rect.y = self.player2.y - PLAYER_SIZE
            if self._p2_pickup_rect.colliderect(pu_rect):
                self._collect_powerup(pu, 'player2', duration)
                self.powerups.remove(pu)

    def _collect_powerup(self, pu, collector, duration):
        """处理道具拾取"""
        props = PowerUpType.PROPERTIES[pu.pu_type]
        etype = pu.pu_type

        if etype == PowerUpType.SUPER_SHOT:
            # 超级射门：标记到球上（一次性消耗）
            self.ball.super_shot_active = True
            owner = self.player1 if collector == 'player1' else self.player2
            # 也用 effect 跟踪显示
            self.effect_manager.add_effect(etype, duration,
                                          target_player=owner,
                                          owner_player=owner)
        elif etype == PowerUpType.FREEZE:
            # 冰冻对手
            owner = self.player1 if collector == 'player1' else self.player2
            target = self.player2 if collector == 'player1' else self.player1
            self.effect_manager.add_effect(etype, duration, target_player=target,
                                          owner_player=owner)
        elif etype == PowerUpType.GIANT_KEEPER:
            # 巨大化自己的守门员
            owner = self.player1 if collector == 'player1' else self.player2
            gk = self.goalkeeper_left if collector == 'player1' else self.goalkeeper_right
            self.effect_manager.add_effect(etype, duration, target_goalkeeper=gk,
                                          owner_player=owner)
        elif etype == PowerUpType.MAGNET:
            # 磁铁脚给自己
            owner = self.player1 if collector == 'player1' else self.player2
            target = self.player1 if collector == 'player1' else self.player2
            self.effect_manager.add_effect(etype, duration, target_player=target,
                                          owner_player=owner)
        elif etype == PowerUpType.SPEED_BOOST:
            # 加速自己
            owner = self.player1 if collector == 'player1' else self.player2
            target = self.player1 if collector == 'player1' else self.player2
            self.effect_manager.add_effect(etype, duration, target_player=target,
                                          owner_player=owner)
        elif etype == PowerUpType.INVISIBLE_BALL:
            # 隐身球（触发者带球时球隐身）
            owner = self.player1 if collector == 'player1' else self.player2
            self.effect_manager.add_effect(etype, duration, target_player=owner,
                                          owner_player=owner)

        # 拾取音效
        SoundManager.get_instance().play("pickup")
        # 拾取粒子特效
        for _ in range(12):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 6)
            self.particles.append(Particle(
                pu.x, pu.y, props['color'],
                math.cos(angle) * speed, math.sin(angle) * speed,
                random.randint(15, 30), random.randint(2, 5)
            ))

    # ============================================================
    #  绘制
    # ============================================================

    def draw_game_screen(self):
        """绘制游戏画面"""
        # 计算球网抖动值
        goal_net_shake = 0
        if self.goal_timer > 0:
            goal_net_shake = math.sin(self.goal_timer * 0.3) * (self.goal_timer / 30)
        
        draw_field(self.screen, goal_net_shake, theme=self._get_theme())
        
        # 先绘制守门员（在球员后面）
        self.goalkeeper_left.draw(self.screen)
        self.goalkeeper_right.draw(self.screen)
        
        self.ball.draw(self.screen)
        self.player1.draw(self.screen)
        self.player2.draw(self.screen)
        
        # 绘制道具
        for pu in self.powerups:
            pu.draw(self.screen)

        # 绘制粒子（进球特效粒子也在其中）
        for p in self.particles:
            p.draw(self.screen)

        # 天气效果（最上层）
        self.weather_system.render(self.screen)
    
    # ============================================================
    #  道具效果指示器
    # ============================================================

    def _draw_powerup_indicators(self):
        """在屏幕顶部绘制活跃道具效果图标"""
        # 排除球相关效果（它们在屏幕中央单独显示）
        ball_types = (PowerUpType.SUPER_SHOT, PowerUpType.INVISIBLE_BALL)

        # 使用 owner_player 查询，确保效果显示在拾取道具的球员一侧
        effects_p1 = [e for e in self.effect_manager.get_effects_for_owner(owner_player=self.player1)
                      if e.pu_type not in ball_types]
        effects_p2 = [e for e in self.effect_manager.get_effects_for_owner(owner_player=self.player2)
                      if e.pu_type not in ball_types]
        # GK 效果：通过 target_goalkeeper 查询（giant_keeper 效果的目标是 GK）
        effects_gk_left = self.effect_manager.get_effects_for(target_goalkeeper=self.goalkeeper_left)
        effects_gk_right = self.effect_manager.get_effects_for(target_goalkeeper=self.goalkeeper_right)

        indicator_y = 82  # HUD 面板底部 (y=75) 下方，避免重叠
        icon_size = 24

        # 左侧球员的效果
        all_p1 = effects_p1 + effects_gk_left
        for i, effect in enumerate(all_p1):
            props = PowerUpType.PROPERTIES[effect.pu_type]
            x = 10 + i * (icon_size + 8)
            self._draw_effect_icon(x, indicator_y, icon_size, effect, props)

        # 右侧球员的效果
        all_p2 = effects_p2 + effects_gk_right
        for i, effect in enumerate(all_p2):
            props = PowerUpType.PROPERTIES[effect.pu_type]
            x = SCREEN_WIDTH - icon_size - 10 - i * (icon_size + 8)
            self._draw_effect_icon(x, indicator_y, icon_size, effect, props)

        # 球的效果（隐身/超级射门）— 屏幕居中显示
        ball_effects = [e for e in self.effect_manager.effects if e.pu_type in ball_types]
        if ball_effects:
            # 若有多个球效果，并排显示
            total_w = len(ball_effects) * (icon_size * 2 + 6)
            start_x = CENTER_X - total_w // 2
            y = 5
            for i, effect in enumerate(ball_effects):
                props = PowerUpType.PROPERTIES[effect.pu_type]
                x = start_x + i * (icon_size * 2 + 6)
                bg = pygame.Surface((icon_size * 2, icon_size + 12), pygame.SRCALPHA)
                bg.fill((0, 0, 0, 100))
                self.screen.blit(bg, (x - icon_size // 2, y))
                self._draw_effect_icon(x, y + 2, icon_size, effect, props)

    def _draw_effect_icon(self, x, y, size, effect, props):
        """绘制单个道具效果图标"""
        # 背景
        bg = pygame.Surface((size, size), pygame.SRCALPHA)
        progress = effect.progress
        pygame.draw.rect(bg, (*props['color'], 60), (0, 0, size, size), border_radius=4)
        # 倒计时条
        bar_h = 3
        bar_y = size - bar_h
        pygame.draw.rect(bg, (0, 0, 0, 180), (0, bar_y, size, bar_h))
        if progress > 0:
            pygame.draw.rect(bg, (*props['color'], 220), (0, bar_y, int(size * progress), bar_h))
        self.screen.blit(bg, (x, y))

        # 图标文字
        icon_text = self.font_small.render(props['icon'], True, WHITE)
        icon_rect = icon_text.get_rect(center=(x + size // 2, y + size // 2 - 1))
        self.screen.blit(icon_text, icon_rect)

    # ============================================================
    #  金球模式 UI
    # ============================================================

    def _draw_golden_goal_overlay(self):
        """金球模式界面覆盖层"""
        # 顶部横幅
        banner = pygame.Surface((SCREEN_WIDTH, 50), pygame.SRCALPHA)
        banner.fill((0, 0, 0, 140))
        self.screen.blit(banner, (0, 0))

        # 模式标题
        title_text = self.font_medium.render("⚡ 金球制胜 · 突然死亡 ⚡", True, GOLD_TEAM)
        title_rect = title_text.get_rect(center=(CENTER_X, 25))
        self.screen.blit(title_text, title_rect)

        # 倒计时
        time_left = max(0, int(self.golden_goal_time_left))
        if time_left <= 15:
            time_color = RED_TEAM if int(time_left * 2) % 2 == 0 else GOLD_TEAM
        else:
            time_color = WHITE
        timer_text = self.font_large.render(f"{time_left}s", True, time_color)
        timer_rect = timer_text.get_rect(center=(CENTER_X, CENTER_Y - 180))
        # 发光背景
        glow_surf = pygame.Surface((timer_rect.width + 20, timer_rect.height + 10), pygame.SRCALPHA)
        glow_surf.fill((0, 0, 0, 100))
        self.screen.blit(glow_surf, (timer_rect.x - 10, timer_rect.y - 5))
        self.screen.blit(timer_text, timer_rect)

        # 底部提示
        hint = "率先进球者获胜！90秒未分胜负则平局"
        hint_text = self.font_small.render(hint, True, SILVER_TEAM)
        hint_rect = hint_text.get_rect(center=(CENTER_X, SCREEN_HEIGHT - 15))
        self.screen.blit(hint_text, hint_rect)

    def _draw_golden_goal_result(self):
        """金球模式结束画面"""
        # 暗色遮罩
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))

        # 结果面板
        panel_w, panel_h = 500, 300
        panel = create_gradient_surface(panel_w, panel_h,
            (20, 25, 45, 230), (35, 45, 70, 230), vertical=True)
        pygame.draw.rect(panel, GOLD_TEAM, (0, 0, panel_w, panel_h), 3)
        px, py = CENTER_X - panel_w // 2, CENTER_Y - panel_h // 2

        # 结果文字
        if self.score_left > self.score_right:
            result = f"🏆 {self.team_name_left} 获胜！"
            result_color = self.color_left
        elif self.score_right > self.score_left:
            result = f"🏆 {self.team_name_right} 获胜！"
            result_color = self.color_right
        else:
            result = "🤝 平局！"
            result_color = GOLD_TEAM

        result_text = self.font_large.render(result, True, result_color)
        result_rect = result_text.get_rect(center=(panel_w // 2, 60))
        panel.blit(result_text, result_rect)

        # 比分
        score_text = self.font_title.render(f"{self.score_left} - {self.score_right}", True, WHITE)
        score_rect = score_text.get_rect(center=(panel_w // 2, 130))
        panel.blit(score_text, score_rect)

        # 时间信息
        time_info = f"用时: {GOLDEN_GOAL_TIME - max(0, int(self.golden_goal_time_left))}秒"
        time_text = self.font_small.render(time_info, True, SILVER_TEAM)
        time_rect = time_text.get_rect(center=(panel_w // 2, 180))
        panel.blit(time_text, time_rect)

        # 按钮
        btn_w, btn_h = 160, 45
        self._gg_menu_btn = pygame.Rect(px + 60, py + 230, btn_w, btn_h)
        self._gg_retry_btn = pygame.Rect(px + panel_w - btn_w - 60, py + 230, btn_w, btn_h)

        for btn, label, color in [
            (self._gg_menu_btn, "返回菜单", BLUE_TEAM),
            (self._gg_retry_btn, "再来一局", GREEN_NEON),
        ]:
            btn_surf = pygame.Surface((btn_w, btn_h), pygame.SRCALPHA)
            btn_surf.fill((*color, 180))
            pygame.draw.rect(btn_surf, color, (0, 0, btn_w, btn_h), 2)
            label_text = self.font_small.render(label, True, WHITE)
            lr = label_text.get_rect(center=(btn_w // 2, btn_h // 2))
            btn_surf.blit(label_text, lr)
            panel.blit(btn_surf, (btn.x - px, btn.y - py))

        self.screen.blit(panel, (px, py))