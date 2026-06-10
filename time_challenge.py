"""
限时挑战模式模块
60 秒限时，尽可能多进球，AI 防守随进球递增，本地排行榜
"""

import pygame
import math
import random
import json
import os
from constants import *
from utils import create_gradient_surface, draw_glow_circle, get_safe_font
from ball import Ball
from player import Player, AIPlayer
from goalkeeper import Goalkeeper

LEADERBOARD_FILE = "challenge_scores.json"
MAX_LEADERBOARD = 10


class TimeChallengeManager:
    """限时挑战管理器"""

    def __init__(self, game):
        self.game = game
        self.time_left = 60.0          # 60 秒倒计时
        self.max_time = 60.0
        self.score = 0                  # 进球数
        self.game_over = False
        self.goal_scored_timer = 0.0   # 进球后短暂暂停计时
        self.ball_lost_timer = 0.0      # 丢球后重置计时

        # AI 难度随得分递增
        self._base_difficulty_level = 0

        # 控件
        from config_manager import ConfigManager
        cfg = ConfigManager.get_instance()
        self.controls = cfg.get_controls_dict("player1")

        # 球员
        self.player = Player(CENTER_X - 150, CENTER_Y, BLUE_TEAM, 'left', self.controls, {
            'speed': 82, 'shoot': 75, 'pass': 72, 'dribble': 75, 'stamina': 90, 'defense': 55,
        })
        self.player.stamina = 100
        # 音效回调
        from sound_manager import SoundManager
        _sfx = SoundManager.get_instance()
        self.player.on_shot_fired = lambda: _sfx.play("shoot")
        self.player.on_tackle_triggered = lambda: _sfx.play("tackle")
        self.player.on_pass_executed = lambda: _sfx.play("pass")

        # 守门员
        self.goalkeeper = Goalkeeper(FIELD_RIGHT - GOAL_WIDTH - 20, CENTER_Y, RED_TEAM, 'right')

        # AI 对手（防守方）
        self.opponent = AIPlayer(
            FIELD_RIGHT - 200, CENTER_Y, RED_TEAM, 'right', None,
            difficulty='easy', attack_to_right=False
        )
        self.opponent.stamina = 100
        self.opponent.on_shot_fired = lambda: _sfx.play("shoot")
        self.opponent.on_tackle_triggered = lambda: _sfx.play("tackle")

        # 球
        self.ball = Ball()
        # 应用场地主题和天气物理参数
        theme = game._get_theme() if hasattr(game, '_get_theme') else None
        if theme:
            self.ball.bounce_mult = theme.ball_bounce_mult
            self.ball.friction_mult = theme.ball_friction_mod
        if hasattr(game, 'weather_system'):
            self.ball.friction_mult *= game.weather_system.get_ball_friction()

        # 粒子
        self.particles = []

        # 给玩家球权
        self._give_ball_to_player()

        # 按钮 rects（在 draw_result 中设置）
        self._retry_btn = None
        self._menu_btn = None

    @property
    def ai_difficulty(self):
        """根据得分动态调整 AI 难度"""
        if self.score >= 10:
            return 'hard'
        elif self.score >= 6:
            return 'normal'
        else:
            return 'easy'

    def _give_ball_to_player(self):
        """球权给玩家"""
        self.ball.reset()
        self.ball.x = self.player.x
        self.ball.y = self.player.y
        self.ball.owner = self.player
        # 重新应用场地主题和天气物理参数
        theme = self.game._get_theme() if hasattr(self.game, '_get_theme') else None
        if theme:
            self.ball.bounce_mult = theme.ball_bounce_mult
            self.ball.friction_mult = theme.ball_friction_mod
        if hasattr(self.game, 'weather_system'):
            self.ball.friction_mult *= self.game.weather_system.get_ball_friction()

    def _reset_after_goal(self):
        """进球后重置"""
        self.score += 1
        self.goal_scored_timer = 0.8  # 短暂庆祝时间
        self.player.x = CENTER_X - 150
        self.player.y = CENTER_Y
        self.player.stamina = 100
        self.player.tackle_cooldown = 0
        self.player.tackle_timer = 0
        self.opponent.x = FIELD_RIGHT - 200
        self.opponent.y = CENTER_Y
        self.opponent.stamina = 100
        self.goalkeeper.x = FIELD_RIGHT - GOAL_WIDTH - 20
        self.goalkeeper.y = CENTER_Y
        self._give_ball_to_player()

        # 更新对手难度
        self.opponent.difficulty = self.ai_difficulty
        # 重新设置难度参数
        self.opponent.difficulty_params = AI_DIFFICULTY[self.ai_difficulty]

    def _reset_ball_lost(self):
        """丢球后重置场景"""
        self.player.x = CENTER_X - 150
        self.player.y = CENTER_Y
        self.player.stamina = 100
        self.player.tackle_cooldown = 0
        self.player.tackle_timer = 0
        self.opponent.x = FIELD_RIGHT - 200
        self.opponent.y = CENTER_Y
        self.opponent.stamina = 100
        self.goalkeeper.x = FIELD_RIGHT - GOAL_WIDTH - 20
        self.goalkeeper.y = CENTER_Y
        self._give_ball_to_player()

    # ================================================================
    #  更新
    # ================================================================

    def update(self, dt):
        if self.game_over:
            return

        keys = pygame.key.get_pressed()

        # 进球庆祝暂停
        if self.goal_scored_timer > 0:
            self.goal_scored_timer -= dt
            # 更新粒子
            for p in self.particles[:]:
                p.update()
                if p.life <= 0:
                    self.particles.remove(p)
            if self.goal_scored_timer <= 0:
                self.goal_scored_timer = 0
            return

        # 丢球后重置暂停
        if self.ball_lost_timer > 0:
            self.ball_lost_timer -= dt
            if self.ball_lost_timer <= 0:
                self._reset_ball_lost()
                self.ball_lost_timer = 0
            # 仍然更新倒计时
            self.time_left -= dt
            return

        # 正常倒计时
        self.time_left -= dt
        if self.time_left <= 0:
            self.time_left = 0
            self.game_over = True
            self._save_leaderboard()
            return

        # 更新球员
        self.player.update(keys, self.ball, dt)
        self.opponent.update_ai(self.ball, self.player, dt)
        self.goalkeeper.update(self.ball, dt)
        self.ball.update(dt)

        # 检查进球（球进入右侧球门）
        self._check_goal()

        # 检查是否丢球（球被对手抢走且远离玩家）
        if self.ball.owner == self.opponent and self.ball_lost_timer <= 0:
            dist = math.hypot(self.ball.x - self.player.x, self.ball.y - self.player.y)
            if dist > 150:
                self.ball_lost_timer = 1.5  # 1.5 秒后重置

        # 如果球出了左侧边线（玩家半场），重置
        if self.ball.x < FIELD_LEFT - 20:
            if self.ball.owner != self.player:
                self.ball_lost_timer = 1.0

        # 更新粒子
        for p in self.particles[:]:
            p.update()
            if p.life <= 0:
                self.particles.remove(p)

    def _check_goal(self):
        """检查是否进球（球进入右侧球门）"""
        # 球在球门区域内（球进入球门才算）
        in_goal_x = FIELD_RIGHT <= self.ball.x <= FIELD_RIGHT + GOAL_WIDTH
        in_goal_y = GOAL_TOP <= self.ball.y <= GOAL_BOTTOM

        if in_goal_x and in_goal_y:
            # 确认球进入了球门
            self._reset_after_goal()

            # 进球粒子
            from utils import Particle
            for _ in range(25):
                angle = random.uniform(0, math.pi * 2)
                speed = random.uniform(2, 10)
                self.particles.append(Particle(
                    self.ball.x, self.ball.y, GOLD_TEAM,
                    math.cos(angle) * speed, math.sin(angle) * speed,
                    random.randint(20, 50), random.randint(3, 8)
                ))

            # 进球音效
            sm = SoundManager.get_instance()
            sm.play("goal")
            sm.play("crowd_cheer")

    # ================================================================
    #  排行榜
    # ================================================================

    def _load_leaderboard(self):
        """加载排行榜"""
        path = self._get_leaderboard_path()
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return []
        return []

    def _save_leaderboard(self):
        """保存分数到排行榜"""
        scores = self._load_leaderboard()
        scores.append({
            'score': self.score,
            'date': self._get_date_string(),
        })
        # 按分数降序排列，保留前 N 名
        scores.sort(key=lambda x: x['score'], reverse=True)
        scores = scores[:MAX_LEADERBOARD]

        path = self._get_leaderboard_path()
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
        except Exception:
            pass
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(scores, f, ensure_ascii=False, indent=2)
        except IOError:
            pass

    def _get_leaderboard_path(self):
        """获取排行榜文件路径"""
        try:
            import sys
            if sys.platform == 'win32':
                log_dir = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), 'FootballGame')
            else:
                log_dir = os.path.join(os.path.expanduser('~'), '.config', 'FootballGame')
        except Exception:
            log_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(log_dir, LEADERBOARD_FILE)

    def _get_date_string(self):
        """获取日期字符串"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M")

    # ================================================================
    #  渲染
    # ================================================================

    def draw(self, screen, fonts):
        font_large = fonts.get('font_large')
        font_medium = fonts.get('font_medium')
        font_small = fonts.get('font_small')

        # 球场
        from ui import draw_field
        draw_field(screen)

        # 游戏对象
        self.player.draw(screen)
        self.opponent.draw(screen)
        self.goalkeeper.draw(screen)
        self.ball.draw(screen)

        # 粒子
        for p in self.particles:
            p.draw(screen)

        # HUD
        self._draw_hud(screen, fonts)

        # 游戏结束
        if self.game_over:
            self._draw_result(screen, fonts)

    def _draw_hud(self, screen, fonts):
        font_medium = fonts.get('font_medium')
        font_small = fonts.get('font_small')

        # 顶部栏
        bar_h = 44
        bar = pygame.Surface((SCREEN_WIDTH, bar_h), pygame.SRCALPHA)
        bar.fill((0, 0, 0, 160))
        screen.blit(bar, (0, 0))

        # 模式标签
        mode_label = font_medium.render("⏱️ 限时挑战", True, GOLD_TEAM)
        screen.blit(mode_label, (15, 8))

        # 计时器
        if self.time_left > 10:
            time_color = WHITE
        elif self.time_left > 5:
            time_color = YELLOW_NEON
        else:
            # 最后 5 秒闪红
            pulse = int(255 * (0.6 + 0.4 * math.sin(pygame.time.get_ticks() * 0.008)))
            time_color = (255, pulse, pulse)

        time_text = font_medium.render(f"{self.time_left:.1f}s", True, time_color)
        screen.blit(time_text, time_text.get_rect(center=(CENTER_X, bar_h // 2)))

        # 得分
        score_text = font_medium.render(f"⚽ {self.score}", True, WHITE)
        screen.blit(score_text, (SCREEN_WIDTH - 120, 8))

        # AI 难度指示
        diff_color = {
            'easy': GREEN_NEON,
            'normal': YELLOW_NEON,
            'hard': RED_TEAM,
        }.get(self.ai_difficulty, WHITE)
        diff_label = font_small.render(f"AI: {DIFFICULTY_NAMES.get(self.ai_difficulty, self.ai_difficulty)}", True, diff_color)
        screen.blit(diff_label, (SCREEN_WIDTH - 240, 12))

        # 底部分隔线
        pygame.draw.line(screen, (40, 50, 70), (0, bar_h), (SCREEN_WIDTH, bar_h), 1)

        # 底部提示
        hint = font_small.render("ESC 退出  |  尽可能多进球！", True, (120, 130, 150))
        screen.blit(hint, hint.get_rect(center=(CENTER_X, SCREEN_HEIGHT - 20)))

    def _draw_result(self, screen, fonts):
        font_large = fonts.get('font_large')
        font_medium = fonts.get('font_medium')
        font_small = fonts.get('font_small')

        # 半透明遮罩
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))

        # 结果面板
        pw, ph = 480, 440
        px = (SCREEN_WIDTH - pw) // 2
        py = (SCREEN_HEIGHT - ph) // 2 - 20
        panel = pygame.Surface((pw, ph), pygame.SRCALPHA)
        panel.fill((15, 20, 35, 240))
        pygame.draw.rect(panel, (*GOLD_TEAM, 120), panel.get_rect(), 3, border_radius=16)
        screen.blit(panel, (px, py))

        # 标题
        title = font_large.render("⏱️ 时间到！", True, GOLD_TEAM)
        screen.blit(title, title.get_rect(center=(CENTER_X, py + 40)))

        # 得分展示
        score_big = font_large.render(f"进球数: {self.score}", True, WHITE)
        screen.blit(score_big, score_big.get_rect(center=(CENTER_X, py + 95)))

        # 评级
        if self.score >= 15:
            rank = "🏆 传奇射手！"
            rank_color = GOLD_TEAM
        elif self.score >= 10:
            rank = "🌟 超级前锋！"
            rank_color = ORANGE_NEON
        elif self.score >= 6:
            rank = "⚽ 优秀射手"
            rank_color = GREEN_NEON
        elif self.score >= 3:
            rank = "👍 继续努力"
            rank_color = YELLOW_NEON
        else:
            rank = "💪 多加练习"
            rank_color = SILVER_TEAM

        rank_text = font_medium.render(rank, True, rank_color)
        screen.blit(rank_text, rank_text.get_rect(center=(CENTER_X, py + 135)))

        # 分隔线
        pygame.draw.line(screen, (60, 80, 120), (px + 40, py + 160), (px + pw - 40, py + 160), 1)

        # 排行榜
        lb_title = font_medium.render("🏅 排行榜 TOP 10", True, SILVER_TEAM)
        screen.blit(lb_title, (px + 40, py + 170))

        scores = self._load_leaderboard()
        # 确保当前分数在列表中
        current_in_list = any(s['score'] == self.score for s in scores[:5])
        if not current_in_list:
            # 临时插入当前分数用于显示
            pass

        # 显示前 10
        y_start = py + 205
        for i, entry in enumerate(scores[:10]):
            line_y = y_start + i * 24
            # 高亮当前分数
            is_current = (entry['score'] == self.score) and (i < 10)
            color = YELLOW_NEON if is_current else WHITE

            rank_str = f"#{i + 1}"
            score_str = f"{entry['score']} 球"
            date_str = entry.get('date', '')

            rank_surf = font_small.render(rank_str, True, color)
            score_surf = font_small.render(score_str, True, color)
            date_surf = font_small.render(date_str, True, (120, 130, 150))

            screen.blit(rank_surf, (px + 45, line_y))
            screen.blit(score_surf, (px + 100, line_y))
            screen.blit(date_surf, (px + 200, line_y))

            if is_current:
                pygame.draw.rect(screen, (*YELLOW_NEON, 80),
                                 (px + 38, line_y - 1, pw - 80, 20), border_radius=4)

        # 按钮
        mouse_pos = pygame.mouse.get_pos()
        btn_w, btn_h = 180, 48
        btn_gap = 30

        # 再来一局
        retry_x = CENTER_X - btn_w - btn_gap // 2
        retry_y = py + ph - 60
        self._retry_btn = pygame.Rect(retry_x, retry_y, btn_w, btn_h)

        is_hover = self._retry_btn.collidepoint(mouse_pos)
        color = BLUE_TEAM
        bg = create_gradient_surface(btn_w, btn_h,
            (min(255, color[0]+40), min(255, color[1]+40), min(255, color[2]+40)) if is_hover else (30, 40, 55),
            color if is_hover else (20, 30, 45), vertical=True)
        screen.blit(bg, (retry_x, retry_y))
        pygame.draw.rect(screen, WHITE if is_hover else color, self._retry_btn, 2, border_radius=12)
        txt = font_medium.render("🔄 再来一局", True, WHITE)
        screen.blit(txt, txt.get_rect(center=self._retry_btn.center))

        # 返回菜单
        menu_x = CENTER_X + btn_gap // 2
        menu_y = retry_y
        self._menu_btn = pygame.Rect(menu_x, menu_y, btn_w, btn_h)

        is_hover = self._menu_btn.collidepoint(mouse_pos)
        color = SILVER_TEAM
        bg = create_gradient_surface(btn_w, btn_h,
            (min(255, color[0]+40), min(255, color[1]+40), min(255, color[2]+40)) if is_hover else (30, 40, 55),
            color if is_hover else (20, 30, 45), vertical=True)
        screen.blit(bg, (menu_x, menu_y))
        pygame.draw.rect(screen, WHITE if is_hover else color, self._menu_btn, 2, border_radius=12)
        txt = font_medium.render("🏠 返回菜单", True, WHITE)
        screen.blit(txt, txt.get_rect(center=self._menu_btn.center))
