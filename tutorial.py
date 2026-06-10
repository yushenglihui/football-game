"""
新手教程模块
交互式逐步教学，教会玩家基本操作

教程步骤:
  第1步: 基本移动 — WASD 移动到目标圈
  第2步: 战术冲刺 — 按住 LShift 加速移动到远处目标
  第3步: 带球吸附 — 走向球自动吸附
  第4步: 蓄力射门 — 带球时按住Space蓄力→松开射向球门
  第5步: 传球配合 — 按 X/C/V 短传/长传/直塞
  第6步: 决胜滑铲 — 靠近持球对手按 F 铲球
  第7步: 教程总结 — 展示所有操作回顾
"""

import pygame
import math
from constants import *
from utils import create_gradient_surface, draw_glow_circle, get_safe_font
from ball import Ball
from player import Player, AIPlayer
from goalkeeper import Goalkeeper
from config_manager import ConfigManager
from ui import draw_field


class TutorialManager:
    """教程管理器 — 管理教程步骤、游戏对象和完成检测"""

    def __init__(self, game):
        self.game = game
        self.current_step = 0  # 0-6 (共7步)
        self.step_timer = 0.0
        self.completed_steps = [False] * 7

        # 教程配置
        self.num_steps = 7
        self.step_names = [
            "基本移动",
            "战术冲刺",
            "带球吸附",
            "蓄力射门",
            "传球配合",
            "决胜滑铲",
            "教程总结",
        ]

        # 步骤完成后的过渡计时（给玩家短暂的视觉反馈）
        self._completion_flash = 0.0  # 完成闪烁计时
        self._completion_text = ""   # 当前完成的提示文字

        # 控件配置（动态读取，支持用户自定义按键）
        cfg = ConfigManager.get_instance()
        self.controls = cfg.get_controls_dict("player1")

        # 获取可读键名
        self._key_names = {}
        for action, key_code in self.controls.items():
            self._key_names[action] = self._pg_key_to_display_name(key_code)

        # === 创建游戏对象 ===
        # 球员（玩家控制，左侧蓝色）
        player_x = CENTER_X
        player_y = CENTER_Y + 60
        self.player = Player(player_x, player_y, BLUE_TEAM, 'left', self.controls, {
            'speed': 80, 'shoot': 70, 'pass': 70, 'dribble': 70, 'stamina': 90, 'defense': 60,
        })
        self.player.stamina = 100
        # 音效回调
        from sound_manager import SoundManager
        _sfx = SoundManager.get_instance()
        self.player.on_shot_fired = lambda: _sfx.play("shoot")
        self.player.on_tackle_triggered = lambda: _sfx.play("tackle")
        self.player.on_pass_executed = lambda: _sfx.play("pass")

        # 守门员（右侧球门）
        self.goalkeeper = Goalkeeper(FIELD_RIGHT - GOAL_WIDTH - 20, CENTER_Y, RED_TEAM, 'right')

        # 球
        self.ball = Ball()

        # AI 对手（仅在第6步铲球时使用）
        self.opponent = AIPlayer(
            FIELD_RIGHT - 250, CENTER_Y, RED_TEAM, 'right', None,
            difficulty='easy', attack_to_right=False
        )
        self.opponent.stamina = 100

        # === 教程步骤状态 ===
        # 步骤1: 移动目标
        self.target_pos = (player_x - 200, player_y - 50)

        # 步骤2: 冲刺目标
        self.sprint_target_pos = (FIELD_LEFT + 80, CENTER_Y + 60)
        self._sprint_key_was_pressed = False

        # 步骤3: 球初始位置（距离球员一小段距离）
        self._ball_start_pos = (player_x + 150, player_y)

        # 步骤4: 射门检测
        self._had_ball_step4 = False
        self._shot_detected = False
        self._shoot_charge_was_held = False

        # 步骤5: 传球检测
        self._had_ball_step5 = False
        self._pass_detected = False
        self._pass_type_used = None

        # 步骤6: 铲球检测
        self._tackle_detected = False
        self._opponent_has_ball = False

        # === 初始化各步骤 ===
        self._init_current_step()

    def _pg_key_to_display_name(self, key_code):
        """将 pygame 按键常量转换为可读名称"""
        # 特殊键映射
        special = {
            pygame.K_SPACE: "空格键",
            pygame.K_LSHIFT: "左Shift",
            pygame.K_RSHIFT: "右Shift",
            pygame.K_RCTRL: "右Ctrl",
            pygame.K_LCTRL: "左Ctrl",
            pygame.K_RETURN: "回车",
            pygame.K_KP_ENTER: "小键盘回车",
            pygame.K_KP0: "小键盘0",
            pygame.K_KP_PERIOD: "小键盘.",
            pygame.K_UP: "↑",
            pygame.K_DOWN: "↓",
            pygame.K_LEFT: "←",
            pygame.K_RIGHT: "→",
        }
        if key_code in special:
            return special[key_code]
        # 普通字母/数字键
        name = pygame.key.name(key_code)
        if name:
            return name.upper()
        return str(key_code)

    # ================================================================
    #  步骤管理
    # ================================================================

    def _init_current_step(self):
        """初始化当前步骤的游戏对象状态"""
        step = self.current_step
        self.step_timer = 0.0

        if step == 0:
            # 基本移动：球员在中央，目标圈在左方
            self.player.x = CENTER_X
            self.player.y = CENTER_Y + 60
            self.player.stamina = 100
            self.ball.x = CENTER_X
            self.ball.y = CENTER_Y
            self.ball.vx = 0
            self.ball.vy = 0
            self.ball.owner = None
            self.ball.last_shot_power = 0.0
            self.target_pos = (CENTER_X - 200, CENTER_Y + 60)

        elif step == 1:
            # 战术冲刺：球员在中央，远处目标
            self.player.x = CENTER_X
            self.player.y = CENTER_Y + 60
            self.player.stamina = 100
            self.ball.x = CENTER_X
            self.ball.y = CENTER_Y
            self.ball.vx = 0
            self.ball.vy = 0
            self.ball.owner = None
            self.ball.last_shot_power = 0.0
            self.sprint_target_pos = (FIELD_LEFT + 80, CENTER_Y + 60)
            self._sprint_key_was_pressed = False

        elif step == 2:
            # 带球吸附：球在球员附近
            self.player.x = CENTER_X - 80
            self.player.y = CENTER_Y + 60
            self.player.stamina = 100
            self.ball.x = CENTER_X + 100
            self.ball.y = CENTER_Y + 60
            self.ball.vx = 0
            self.ball.vy = 0
            self.ball.owner = None
            self.ball.last_shot_power = 0.0

        elif step == 3:
            # 蓄力射门：球在脚下，面对球门
            self.player.x = CENTER_X - 100
            self.player.y = CENTER_Y
            self.player.facing = 0  # 面向右边球门
            self.player.stamina = 100
            self.ball.x = self.player.x
            self.ball.y = self.player.y
            self.ball.vx = 0
            self.ball.vy = 0
            self.ball.owner = self.player
            self.ball.last_shot_power = 0.0
            self._had_ball_step4 = True  # 一进入就有球
            self._shot_detected = False
            self._shoot_charge_was_held = False
            # 重置守门员位置
            self.goalkeeper.x = FIELD_RIGHT - GOAL_WIDTH - 20
            self.goalkeeper.y = CENTER_Y

        elif step == 4:
            # 传球配合：球在脚下，面对右侧
            self.player.x = CENTER_X - 150
            self.player.y = CENTER_Y
            self.player.facing = 0
            self.player.stamina = 100
            self.ball.x = self.player.x
            self.ball.y = self.player.y
            self.ball.vx = 0
            self.ball.vy = 0
            self.ball.owner = self.player
            self.ball.last_shot_power = 0.0
            self._had_ball_step5 = True
            self._pass_detected = False
            self._pass_type_used = None
            # 对手移到传球目标位置
            self.opponent.x = CENTER_X + 150
            self.opponent.y = CENTER_Y

        elif step == 5:
            # 决胜滑铲：对手持球在中间，玩家在左侧
            self.player.x = CENTER_X - 180
            self.player.y = CENTER_Y
            self.player.facing = 1.0  # 面向右
            self.player.stamina = 100
            self.player.tackle_cooldown = 0
            self.player.tackle_timer = 0
            self.opponent.x = CENTER_X - 20
            self.opponent.y = CENTER_Y
            self.opponent.stamina = 100
            self.opponent.tackle_cooldown = 0
            self.ball.x = self.opponent.x
            self.ball.y = self.opponent.y
            self.ball.vx = 0
            self.ball.vy = 0
            self.ball.owner = self.opponent
            self.ball.last_shot_power = 0.0
            self._tackle_detected = False
            self._opponent_has_ball = True

        elif step == 6:
            # 教程总结
            pass

    def _advance_step(self):
        """进入下一步"""
        if self.current_step < self.num_steps - 1:
            self.completed_steps[self.current_step] = True
            self.current_step += 1
            self._init_current_step()
            self._completion_flash = 1.0
            self._completion_text = "✓ 完成！"

    def skip_to_step(self, step_idx):
        """跳转到指定步骤（0-based）"""
        if 0 <= step_idx < self.num_steps:
            self.current_step = step_idx
            self._init_current_step()

    # ================================================================
    #  更新逻辑
    # ================================================================

    def update(self, dt):
        """更新教程状态"""
        self.step_timer += dt

        # 完成闪烁衰减
        if self._completion_flash > 0:
            self._completion_flash = max(0, self._completion_flash - dt * 2)

        # 获取键盘状态
        keys = pygame.key.get_pressed()

        # 根据当前步骤更新
        step = self.current_step

        if step == 0:
            self._update_step_movement(dt, keys)
        elif step == 1:
            self._update_step_sprint(dt, keys)
        elif step == 2:
            self._update_step_dribble(dt, keys)
        elif step == 3:
            self._update_step_shooting(dt, keys)
        elif step == 4:
            self._update_step_passing(dt, keys)
        elif step == 5:
            self._update_step_tackle(dt, keys)
        elif step == 6:
            self._update_step_summary(dt, keys)

        # 更新游戏对象
        # 对手 AI（仅铲球步骤需要对手自主行动；传球步骤对手作为"队友"保持静止）
        if step == 5:
            self.opponent.update_ai(self.ball, self.player, dt)

        # 球物理
        self.ball.update(dt)

        # 守门员
        if step == 3:
            self.goalkeeper.update(self.ball, dt)
        elif step != 6:
            # 非射门步骤让守门员保持在球门
            self.goalkeeper.x = FIELD_RIGHT - GOAL_WIDTH - 20
            self.goalkeeper.y = CENTER_Y

    # ================================================================
    #  步骤更新实现
    # ================================================================

    def _update_step_movement(self, dt, keys):
        """步骤1：基本移动检测"""
        self.player.update(keys, self.ball, dt)

        # 检查是否到达目标位置
        dx = self.player.x - self.target_pos[0]
        dy = self.player.y - self.target_pos[1]
        dist = math.sqrt(dx * dx + dy * dy)

        if dist < 35:
            self._advance_step()

    def _update_step_sprint(self, dt, keys):
        """步骤2：冲刺移动检测"""
        self.player.update(keys, self.ball, dt)

        # 检测是否按了冲刺键
        sprint_key = self.controls.get('sprint')
        if sprint_key and keys[sprint_key]:
            self._sprint_key_was_pressed = True

        # 检查是否到达目标
        dx = self.player.x - self.sprint_target_pos[0]
        dy = self.player.y - self.sprint_target_pos[1]
        dist = math.sqrt(dx * dx + dy * dy)

        if dist < 40 and self._sprint_key_was_pressed:
            self._advance_step()

    def _update_step_dribble(self, dt, keys):
        """步骤3：带球吸附检测"""
        self.player.update(keys, self.ball, dt)

        # 检查球是否被玩家吸附
        if self.ball.owner == self.player:
            self._advance_step()

    def _update_step_shooting(self, dt, keys):
        """步骤4：蓄力射门检测"""
        # 先更新球员（可能触发射门）
        self.player.update(keys, self.ball, dt)

        # 更新守门员
        self.goalkeeper.update(self.ball, dt)

        # 检测射击：球离开了球员并且有速度
        if self._had_ball_step4 and self.ball.owner is None:
            speed = math.sqrt(self.ball.vx ** 2 + self.ball.vy ** 2)
            if speed > 1.0:
                self._shot_detected = True
                self._had_ball_step4 = False

        if self._shot_detected:
            # 等待球停下来或出界
            speed = math.sqrt(self.ball.vx ** 2 + self.ball.vy ** 2)
            if speed < 0.5 or self.ball.x > FIELD_RIGHT or self.ball.x < FIELD_LEFT:
                self._advance_step()

    def _update_step_passing(self, dt, keys):
        """步骤5：传球配合检测"""
        self.player.update(keys, self.ball, dt)

        # 检测传球：球离开了球员
        if self._had_ball_step5 and self.ball.owner is None:
            self._pass_detected = True
            self._had_ball_step5 = False

        if self._pass_detected:
            speed = math.sqrt(self.ball.vx ** 2 + self.ball.vy ** 2)
            if speed < 0.5:
                self._advance_step()

    def _update_step_tackle(self, dt, keys):
        """步骤6：铲球检测"""
        self.player.update(keys, self.ball, dt)

        # 保持对手持球（如果被铲掉了且球停了就重新给）
        if self.ball.owner is None:
            speed = math.sqrt(self.ball.vx ** 2 + self.ball.vy ** 2)
            if speed < 0.5 and self.player.tackle_timer <= 0 and not self._tackle_detected:
                # 重置：对手重新持球
                self.opponent.x = CENTER_X - 20
                self.opponent.y = CENTER_Y
                self.opponent.stamina = 100
                self.ball.x = self.opponent.x
                self.ball.y = self.opponent.y
                self.ball.vx = 0
                self.ball.vy = 0
                self.ball.owner = self.opponent
                self.ball.last_shot_power = 0.0
                self.player.tackle_cooldown = 0
                self.player.tackle_timer = 0

        # 检测铲球动作（tackle_timer > 0 表示正在滑铲中）
        if self.player.tackle_timer > 0:
            self._tackle_detected = True

        if self._tackle_detected:
            # 铲球冷却结束后进入下一步
            if self.player.tackle_timer <= 0:
                self._advance_step()

    def _update_step_summary(self, dt, keys):
        """步骤7：总结页 — 无游戏逻辑"""
        pass

    # ================================================================
    #  渲染
    # ================================================================

    def draw(self, screen, fonts):
        """绘制教程场景"""
        font_large = fonts.get('font_large')
        font_medium = fonts.get('font_medium')
        font_small = fonts.get('font_small')

        # 绘制足球场背景
        draw_field(screen)

        # 绘制当前步骤的特殊元素
        step = self.current_step
        if step == 0:
            self._draw_step_movement(screen, fonts)
        elif step == 1:
            self._draw_step_sprint(screen, fonts)
        elif step == 2:
            self._draw_step_dribble(screen, fonts)
        elif step == 3:
            self._draw_step_shooting(screen, fonts)
        elif step == 4:
            self._draw_step_passing(screen, fonts)
        elif step == 5:
            self._draw_step_tackle(screen, fonts)
        elif step == 6:
            self._draw_step_summary(screen, fonts)

        # 绘制游戏对象
        if step != 6:
            self.player.draw(screen)
            if step in (4, 5):
                self.opponent.draw(screen)
            self.ball.draw(screen)
            if step == 3:
                self.goalkeeper.draw(screen)

        # === 通用 UI 叠加层 ===
        self._draw_top_bar(screen, fonts)
        self._draw_skip_button(screen, fonts)

        # 完成闪烁文字
        if self._completion_flash > 0:
            alpha = int(255 * self._completion_flash)
            flash_surf = font_large.render(self._completion_text, True, GREEN_NEON)
            flash_surf.set_alpha(alpha)
            screen.blit(flash_surf, flash_surf.get_rect(center=(CENTER_X, CENTER_Y - 30)))

    # ================================================================
    #  顶部栏和通用元素
    # ================================================================

    def _draw_top_bar(self, screen, fonts):
        """绘制顶部步骤进度条和标题"""
        font_medium = fonts.get('font_medium')
        font_small = fonts.get('font_small')

        # 半透明顶部栏
        bar_height = 50
        bar_surf = pygame.Surface((SCREEN_WIDTH, bar_height), pygame.SRCALPHA)
        bar_surf.fill((0, 0, 0, 160))
        screen.blit(bar_surf, (0, 0))

        # 标题
        title = font_medium.render("📖 新手教程", True, GOLD_TEAM)
        screen.blit(title, (20, 10))

        # 步骤进度点
        dot_spacing = 28
        start_x = SCREEN_WIDTH - 40 - (self.num_steps - 1) * dot_spacing
        dot_y = 18

        for i in range(self.num_steps):
            dot_x = start_x + i * dot_spacing
            if i < self.current_step:
                # 已完成 — 绿色实心
                pygame.draw.circle(screen, GREEN_NEON, (dot_x, dot_y), 8)
                check = font_small.render("✓", True, (0, 0, 0))
                screen.blit(check, check.get_rect(center=(dot_x, dot_y)))
            elif i == self.current_step:
                # 当前步骤 — 金色脉动
                pulse = 1.0 + 0.15 * math.sin(self.step_timer * 4)
                r = int(10 * pulse)
                draw_glow_circle(screen, dot_x, dot_y, 6, GOLD_TEAM, r)
            else:
                # 未完成 — 灰色空心
                pygame.draw.circle(screen, (80, 80, 100), (dot_x, dot_y), 6, 2)

        # 步骤计数
        count_text = font_small.render(f"第 {self.current_step + 1}/{self.num_steps} 步", True, WHITE)
        screen.blit(count_text, (start_x - 110, 14))

        # 底部分隔线
        pygame.draw.line(screen, (40, 50, 70), (0, bar_height), (SCREEN_WIDTH, bar_height), 1)

    def _draw_skip_button(self, screen, fonts):
        """绘制右上角跳过按钮"""
        font_small = fonts.get('font_small')
        mouse_pos = pygame.mouse.get_pos()

        btn_w, btn_h = 100, 32
        btn_x = SCREEN_WIDTH - btn_w - 20
        btn_y = 60
        btn_rect = pygame.Rect(btn_x, btn_y, btn_w, btn_h)
        self._skip_btn_rect = btn_rect  # 供状态类检测点击

        is_hover = btn_rect.collidepoint(mouse_pos)
        color = (180, 130, 50) if is_hover else (100, 90, 60)
        bg = create_gradient_surface(btn_w, btn_h, color, (60, 50, 30), vertical=True)
        screen.blit(bg, (btn_x, btn_y))
        pygame.draw.rect(screen, (200, 150, 60) if is_hover else (120, 100, 60), btn_rect, 1, border_radius=6)
        txt = font_small.render("跳过 »", True, WHITE)
        screen.blit(txt, txt.get_rect(center=btn_rect.center))

    # ================================================================
    #  各步骤渲染
    # ================================================================

    def _draw_instruction_box(self, screen, fonts, title, lines, y_offset=None):
        """绘制教学说明框"""
        font_medium = fonts.get('font_medium')
        font_small = fonts.get('font_small')

        # 计算面板尺寸
        max_line_w = 0
        for line in lines:
            surf = font_small.render(line, True, WHITE)
            max_line_w = max(max_line_w, surf.get_width())
        title_surf = font_medium.render(title, True, GOLD_TEAM)
        max_line_w = max(max_line_w, title_surf.get_width())

        panel_w = max(320, max_line_w + 60)
        panel_h = 50 + len(lines) * 28 + 20

        if y_offset is None:
            panel_y = 60
        else:
            panel_y = y_offset

        panel_x = 15

        # 背景面板
        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel.fill((10, 15, 30, 210))
        pygame.draw.rect(panel, (60, 80, 120, 180), panel.get_rect(), 2, border_radius=12)
        screen.blit(panel, (panel_x, panel_y))

        # 标题
        screen.blit(title_surf, (panel_x + 20, panel_y + 12))

        # 说明行
        for i, line in enumerate(lines):
            surf = font_small.render(line, True, WHITE)
            screen.blit(surf, (panel_x + 20, panel_y + 46 + i * 28))

        return pygame.Rect(panel_x, panel_y, panel_w, panel_h)

    def _draw_key_hint(self, screen, fonts, key_text, x, y, highlight=False):
        """绘制按键提示框"""
        font_medium = fonts.get('font_medium')

        # 估算文本宽度
        test_surf = font_medium.render(key_text, True, WHITE)
        kw, kh = test_surf.get_width() + 24, test_surf.get_height() + 14

        if highlight:
            color = YELLOW_NEON
            bg_color = (60, 50, 10)
            border_color = GOLD_TEAM
        else:
            color = WHITE
            bg_color = (40, 40, 55)
            border_color = (80, 80, 110)

        # 背景
        key_bg = pygame.Surface((kw, kh), pygame.SRCALPHA)
        key_bg.fill((*bg_color, 220))
        pygame.draw.rect(key_bg, (*border_color, 200), key_bg.get_rect(), 2, border_radius=8)
        screen.blit(key_bg, (x - kw // 2, y - kh // 2))

        # 文字
        key_surf = font_medium.render(key_text, True, color)
        screen.blit(key_surf, key_surf.get_rect(center=(x, y)))

    def _draw_goal_marker(self, screen, x, y, color=GREEN_NEON, radius=30):
        """绘制目标位置标记（脉冲圆圈）"""
        # 脉动效果
        pulse = 1.0 + 0.08 * math.sin(self.step_timer * 3)
        r = int(radius * pulse)

        # 外发光
        draw_glow_circle(screen, x, y, r, color, int(r * 1.5))

        # 虚线圆圈
        for angle in range(0, 360, 30):
            rad = math.radians(angle)
            dot_x = x + math.cos(rad) * r
            dot_y = y + math.sin(rad) * r
            pygame.draw.circle(screen, color, (int(dot_x), int(dot_y)), 3)

        # 中心十字
        pygame.draw.line(screen, color, (x - 8, y), (x + 8, y), 2)
        pygame.draw.line(screen, color, (x, y - 8), (x, y + 8), 2)

    def _draw_arrow_to_target(self, screen, from_x, from_y, to_x, to_y, color=YELLOW_NEON):
        """绘制指向目标的虚线箭头"""
        dx = to_x - from_x
        dy = to_y - from_y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 1:
            return

        # 方向单位向量
        ux, uy = dx / dist, dy / dist

        # 起点稍微偏离球员
        start_x = from_x + ux * 30
        start_y = from_y + uy * 30
        end_x = to_x - ux * 30
        end_y = to_y - uy * 30

        # 虚线
        seg_dist = math.sqrt((end_x - start_x) ** 2 + (end_y - start_y) ** 2)
        seg_count = max(1, int(seg_dist / 14))
        for i in range(seg_count):
            t = i / seg_count
            seg_x = start_x + (end_x - start_x) * t
            seg_y = start_y + (end_y - start_y) * t
            alpha = 100 + 80 * math.sin(self.step_timer * 5 + i * 0.8)
            s = pygame.Surface((6, 6), pygame.SRCALPHA)
            s.fill((*color, min(255, int(alpha))))
            screen.blit(s, (int(seg_x - 3), int(seg_y - 3)))

        # 箭头头部
        arrow_len = 12
        tip_x = end_x
        tip_y = end_y
        left_x = tip_x - ux * arrow_len + uy * arrow_len * 0.5
        left_y = tip_y - uy * arrow_len - ux * arrow_len * 0.5
        right_x = tip_x - ux * arrow_len - uy * arrow_len * 0.5
        right_y = tip_y - uy * arrow_len + ux * arrow_len * 0.5
        pygame.draw.polygon(screen, color, [(tip_x, tip_y), (left_x, left_y), (right_x, right_y)])

    # ================================================================
    #  步骤1: 基本移动
    # ================================================================

    def _draw_step_movement(self, screen, fonts):
        tx, ty = self.target_pos

        # 绘制目标标记
        self._draw_goal_marker(screen, tx, ty, GREEN_NEON, 30)

        # 箭头指向目标
        self._draw_arrow_to_target(screen, self.player.x, self.player.y, tx, ty)

        # 指令说明
        up_key = self._key_names.get('up', 'W')
        down_key = self._key_names.get('down', 'S')
        left_key = self._key_names.get('left', 'A')
        right_key = self._key_names.get('right', 'D')

        self._draw_instruction_box(screen, fonts,
            "🎯 基本移动",
            [
                f"使用 {up_key} {down_key} {left_key} {right_key} 移动球员",
                "走到发光的目标圈位置",
                "",
                "💡 同时按两个方向键可以斜向移动",
            ])

        # 在目标位置上方标注按键
        self._draw_key_hint(screen, fonts, f"{up_key}{down_key}{left_key}{right_key}", tx, ty - 55, highlight=True)

    # ================================================================
    #  步骤2: 战术冲刺
    # ================================================================

    def _draw_step_sprint(self, screen, fonts):
        tx, ty = self.sprint_target_pos

        # 绘制目标标记
        self._draw_goal_marker(screen, tx, ty, ORANGE_NEON, 35)

        # 箭头
        self._draw_arrow_to_target(screen, self.player.x, self.player.y, tx, ty)

        sprint_key = self._key_names.get('sprint', 'LSHIFT')

        self._draw_instruction_box(screen, fonts,
            "⚡ 战术冲刺",
            [
                f"按住 {sprint_key} + 移动键 加速跑向目标",
                f"冲刺会消耗体力，速度提升 {int(SPRINT_MULTIPLIER * 100)}%",
                "",
                "💡 合理使用冲刺突破防守！",
                "💡 不使用冲刺时体力会自动恢复",
            ])

        # 体力条提醒
        stamina_text = fonts.get('font_small').render(
            f"当前体力: {int(self.player.stamina)}%", True,
            GREEN_NEON if self.player.stamina > 40 else ORANGE_NEON)
        screen.blit(stamina_text, (20, 510))

    # ================================================================
    #  步骤3: 带球吸附
    # ================================================================

    def _draw_step_dribble(self, screen, fonts):
        # 球发光标记
        draw_glow_circle(screen, int(self.ball.x), int(self.ball.y), BALL_SIZE + 4, WHITE, 16)

        # 箭头指向球
        self._draw_arrow_to_target(screen, self.player.x, self.player.y, self.ball.x, self.ball.y, WHITE)

        self._draw_instruction_box(screen, fonts,
            "⚽ 磁力带球",
            [
                "走向足球即可自动吸附带球",
                "带球时球员移动会自动控球",
                "",
                "💡 球附近时有磁力吸附效果",
                "💡 这是足球游戏的基础操作",
            ])

    # ================================================================
    #  步骤4: 蓄力射门
    # ================================================================

    def _draw_step_shooting(self, screen, fonts):
        kick_key = self._key_names.get('kick', 'SPACE')

        # 高亮球门
        goal_rect = pygame.Rect(FIELD_RIGHT - GOAL_WIDTH, GOAL_TOP, GOAL_WIDTH, GOAL_HEIGHT)
        goal_highlight = pygame.Surface((goal_rect.width + 10, goal_rect.height + 10), pygame.SRCALPHA)
        goal_highlight.fill((*GOLD_TEAM, 30))
        screen.blit(goal_highlight, (goal_rect.x - 5, goal_rect.y - 5))
        pygame.draw.rect(screen, GOLD_TEAM, goal_rect, 3)

        # 如果正在蓄力，显示蓄力条
        if hasattr(self.player, 'charge_power') and self.player.charge_power > 0:
            charge = self.player.charge_power
            bar_w, bar_h = 200, 14
            bar_x = CENTER_X - bar_w // 2
            bar_y = self.player.y - 60

            # 背景
            pygame.draw.rect(screen, (40, 40, 50), (bar_x, bar_y, bar_w, bar_h), border_radius=4)
            # 填充
            fill_w = int(bar_w * charge)
            if fill_w > 0:
                fill_color = (
                    int(255 * (1 - charge) + 0 * charge),  # R: 从255到0
                    int(255 * charge + 50 * (1 - charge)),   # G: 增加
                    50
                )
                fill_rect = pygame.Rect(bar_x, bar_y, fill_w, bar_h)
                pygame.draw.rect(screen, fill_color, fill_rect, border_radius=4)
            # 边框
            pygame.draw.rect(screen, YELLOW_NEON, (bar_x, bar_y, bar_w, bar_h), 2, border_radius=4)

            bar_label = fonts.get('font_small').render(f"蓄力: {int(charge * 100)}%", True, WHITE)
            screen.blit(bar_label, (bar_x + bar_w + 8, bar_y - 2))

        # 如果射门完成
        if self._shot_detected:
            self._draw_instruction_box(screen, fonts,
                "⚡ 漂亮！",
                ["射门完成！观察球的飞行轨迹", "", "💡 蓄力时可以用方向键改变射门角度", "💡 这就是香蕉球（马格努斯效应）"],
                y_offset=400)
        else:
            self._draw_instruction_box(screen, fonts,
                "🔥 蓄力射门",
                [
                    f"按住 {kick_key} 蓄力（观察蓄力条）",
                    f"松开 {kick_key} 射门！",
                    "",
                    "💡 蓄力越久，射门力量越大",
                    "💡 蓄力时可用方向键调整射门角度",
                ])

    # ================================================================
    #  步骤5: 传球配合
    # ================================================================

    def _draw_step_passing(self, screen, fonts):
        pass_short_key = self._key_names.get('pass_short', 'X')
        pass_long_key = self._key_names.get('pass_long', 'C')
        pass_through_key = self._key_names.get('pass_through', 'V')

        # 高亮"队友"（对手站位当队友）
        teammate_color = GREEN_NEON if self._pass_detected else WHITE
        draw_glow_circle(screen, int(self.opponent.x), int(self.opponent.y),
                         PLAYER_SIZE + 6, teammate_color, 14)

        # 连接线
        if not self._pass_detected:
            dash_len = 8
            dx = self.opponent.x - self.player.x
            dy = self.opponent.y - self.player.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 0:
                ux, uy = dx / dist, dy / dist
                steps = int(dist / dash_len)
                for i in range(steps):
                    t = i / steps
                    seg_x = self.player.x + dx * t
                    seg_y = self.player.y + dy * t
                    if i % 2 == 0:
                        pygame.draw.circle(screen, (150, 150, 180), (int(seg_x), int(seg_y)), 2)

        # 队友标记
        teammate_label = fonts.get('font_small').render("队友", True, GREEN_NEON)
        screen.blit(teammate_label, teammate_label.get_rect(center=(self.opponent.x, self.opponent.y - 30)))

        # 传球完成提示
        if self._pass_detected:
            self._draw_instruction_box(screen, fonts,
                "🎯 传球成功！",
                [f"球已传向队友位置！", "",
                 "💡 短传 (X) — 近距离精准传球",
                 "💡 长传 (C) — 远距离高球",
                 "💡 直塞 (V) — 穿透防线"],
                y_offset=400)
        else:
            self._draw_instruction_box(screen, fonts,
                "🤝 传球配合",
                [
                    f"● {pass_short_key} — 短传（精准，适合近距）",
                    f"● {pass_long_key} — 长传（远距，弧线球）",
                    f"● {pass_through_key} — 直塞（穿透防线）",
                    "",
                    "试试按下任一传球键传给队友！",
                ])

    # ================================================================
    #  步骤6: 决胜滑铲
    # ================================================================

    def _draw_step_tackle(self, screen, fonts):
        tackle_key = self._key_names.get('tackle', 'F')

        # 红色警告圈标记对手
        if not self._tackle_detected:
            draw_glow_circle(screen, int(self.opponent.x), int(self.opponent.y),
                             PLAYER_SIZE + 8, RED_TEAM, 20)

        # 标记对手
        opponent_label = fonts.get('font_small').render("对手", True, RED_TEAM)
        screen.blit(opponent_label, opponent_label.get_rect(center=(self.opponent.x, self.opponent.y - 30)))

        # 显示铲球冷却状态
        cd_text = ""
        cd_color = WHITE
        if self.player.tackle_cooldown > 0:
            cd_max = getattr(self.player, 'tackle_cooldown_max', 210)
            cd_remaining = self.player.tackle_cooldown / cd_max * 3.5  # 转换为秒
            cd_text = f"冷却中: {cd_remaining:.1f}s"
            cd_color = ORANGE_NEON
        elif self._tackle_detected:
            cd_text = "铲球成功！"
            cd_color = GREEN_NEON

        if cd_text:
            cd_surf = fonts.get('font_small').render(cd_text, True, cd_color)
            screen.blit(cd_surf, (20, 510))

        if self._tackle_detected:
            self._draw_instruction_box(screen, fonts,
                "🛡️ 铲球成功！",
                ["你成功铲断了对手的球！", "",
                 "⚠️ 铲球消耗 45 体力",
                 "⚠️ 铲球后有 3.5 秒冷却期",
                 "💡 谨慎使用，不要随便乱铲"],
                y_offset=400)
        else:
            self._draw_instruction_box(screen, fonts,
                "🛡️ 决胜滑铲",
                [
                    f"靠近持球对手，按下 {tackle_key} 铲球",
                    "铲球可瞬间夺取球权",
                    "",
                    "⚠️ 消耗 45 体力",
                    "⚠️ 冷却时间 3.5 秒",
                    "💡 铲空会被对手轻松晃过！",
                ])

    # ================================================================
    #  步骤7: 教程总结
    # ================================================================

    def _draw_step_summary(self, screen, fonts):
        font_large = fonts.get('font_large')
        font_medium = fonts.get('font_medium')
        font_small = fonts.get('font_small')

        # 深色背景
        bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (8, 10, 22), (18, 25, 45), vertical=True)
        screen.blit(bg, (0, 0))

        # 装饰光晕
        draw_glow_circle(screen, CENTER_X, 60, 60, GOLD_TEAM, 40)

        # 标题
        title = font_large.render("🏆 教程完成！", True, GOLD_TEAM)
        screen.blit(title, title.get_rect(center=(CENTER_X, 60)))

        subtitle = font_small.render("你已经掌握了足球游戏的核心操作", True, SILVER_TEAM)
        screen.blit(subtitle, subtitle.get_rect(center=(CENTER_X, 100)))

        # 主面板
        pw, ph = 700, 380
        panel_rect = pygame.Rect((SCREEN_WIDTH - pw) // 2, 120, pw, ph)
        panel_bg = create_gradient_surface(pw, ph, (20, 25, 40, 230), (30, 35, 55, 230), vertical=True)
        screen.blit(panel_bg, (panel_rect.x, panel_rect.y))
        pygame.draw.rect(screen, (60, 80, 120), panel_rect, 2, border_radius=14)

        # 操作总结列表
        step_summaries = [
            ("🎯", "移动", f"{self._key_names.get('up','W')}{self._key_names.get('down','S')}{self._key_names.get('left','A')}{self._key_names.get('right','D')}"),
            ("⚡", "冲刺", f"{self._key_names.get('sprint','LSHIFT')} + 移动"),
            ("⚽", "带球", "走近足球自动吸附"),
            ("🔥", "射门", f"按住 {self._key_names.get('kick','SPACE')} 蓄力 → 松开射门"),
            ("🤝", "传球", f"{self._key_names.get('pass_short','X')}/{self._key_names.get('pass_long','C')}/{self._key_names.get('pass_through','V')} 短/长/直塞"),
            ("🛡️", "铲球", f"靠近对手按 {self._key_names.get('tackle','F')}"),
        ]

        y_start = panel_rect.y + 15
        for i, (icon, name, key_desc) in enumerate(step_summaries):
            line_y = y_start + i * 55

            # 图标
            icon_surf = font_medium.render(icon, True, WHITE)
            screen.blit(icon_surf, (panel_rect.x + 30, line_y + 5))

            # 操作名
            name_surf = font_medium.render(name, True, YELLOW_NEON)
            screen.blit(name_surf, (panel_rect.x + 80, line_y + 3))

            # 按键
            key_surf = font_small.render(key_desc, True, SILVER_TEAM)
            screen.blit(key_surf, (panel_rect.x + 180, line_y + 10))

            # 完成勾
            check = "✓" if self.completed_steps[i] or i <= self.current_step else ""
            if check:
                check_surf = font_medium.render(check, True, GREEN_NEON)
                screen.blit(check_surf, (panel_rect.x + pw - 60, line_y + 3))

            # 分隔线
            if i < len(step_summaries) - 1:
                pygame.draw.line(screen, (40, 50, 70),
                                 (panel_rect.x + 30, line_y + 48),
                                 (panel_rect.x + pw - 30, line_y + 48), 1)

        # 底部按钮
        mouse_pos = pygame.mouse.get_pos()
        btn_w, btn_h = 220, 50
        btn_gap = 40

        # "开始比赛" 按钮
        play_btn_x = CENTER_X - btn_w - btn_gap // 2
        play_btn_y = 520
        self._play_btn_rect = pygame.Rect(play_btn_x, play_btn_y, btn_w, btn_h)

        is_hover = self._play_btn_rect.collidepoint(mouse_pos)
        color = BLUE_TEAM
        btn_bg = create_gradient_surface(btn_w, btn_h,
            (min(255, color[0]+40), min(255, color[1]+40), min(255, color[2]+40)) if is_hover else (30, 40, 55),
            color if is_hover else (20, 30, 45), vertical=True)
        screen.blit(btn_bg, (play_btn_x, play_btn_y))
        pygame.draw.rect(screen, WHITE if is_hover else color, self._play_btn_rect, 2, border_radius=12)
        play_txt = font_medium.render("⚽ 开始比赛", True, WHITE)
        screen.blit(play_txt, play_txt.get_rect(center=self._play_btn_rect.center))

        # "返回菜单" 按钮
        menu_btn_x = CENTER_X + btn_gap // 2
        menu_btn_y = 520
        self._menu_btn_rect = pygame.Rect(menu_btn_x, menu_btn_y, btn_w, btn_h)

        is_hover = self._menu_btn_rect.collidepoint(mouse_pos)
        color = SILVER_TEAM
        btn_bg = create_gradient_surface(btn_w, btn_h,
            (min(255, color[0]+40), min(255, color[1]+40), min(255, color[2]+40)) if is_hover else (30, 40, 55),
            color if is_hover else (20, 30, 45), vertical=True)
        screen.blit(btn_bg, (menu_btn_x, menu_btn_y))
        pygame.draw.rect(screen, WHITE if is_hover else color, self._menu_btn_rect, 2, border_radius=12)
        menu_txt = font_medium.render("🏠 返回菜单", True, WHITE)
        screen.blit(menu_txt, menu_txt.get_rect(center=self._menu_btn_rect.center))

        # 提示
        hint = font_small.render("按 ESC 也可以返回菜单", True, (120, 130, 150))
        screen.blit(hint, hint.get_rect(center=(CENTER_X, 585)))
