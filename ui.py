"""
UI绘制模块
包含场地绘制、HUD绘制、帮助界面、模式选择、难度选择等绘制函数
"""

import pygame
import math
from constants import *
from utils import create_gradient_surface, draw_glow_circle, fit_panel, get_safe_font
from resources import ResourceManager


def draw_field(screen, goal_net_shake=0, theme=None):
    """绘制足球场地 — 支持场地主题"""
    from field_themes import get_theme, draw_palm_trees, draw_graffiti
    from field_themes import draw_wall_visuals, draw_chain_link_goal

    if theme is None:
        theme = get_theme('classic')

    res = ResourceManager.get_instance()

    f_dark = theme.field_dark
    f_light = theme.field_light
    line_c = theme.line_color
    bound_c = theme.boundary_color
    goal_c = theme.goal_color
    goal_i1 = theme.goal_inner1
    goal_i2 = theme.goal_inner2
    mark_c = theme.markings_color
    circ_c = theme.center_circle_color

    # 场地渐变背景（缓存）
    grass_bg = res.get_gradient(SCREEN_WIDTH, SCREEN_HEIGHT,
        (f_dark[0] - 10, f_dark[1] - 10, f_dark[2] - 5),
        (f_light[0] + 5, f_light[1] + 5, f_light[2] + 5), vertical=True)
    screen.blit(grass_bg, (0, 0))

    # 条纹（缓存）
    stripe_width = FIELD_WIDTH // 12
    for i in range(12):
        if i % 2 == 0:
            stripe = res.get_gradient(stripe_width, FIELD_HEIGHT,
                (f_light[0], f_light[1], f_light[2]),
                (f_dark[0] + 10, f_dark[1] + 10, f_dark[2] + 10), vertical=False)
            screen.blit(stripe, (FIELD_LEFT + i * stripe_width, FIELD_TOP))

    # 场地边界
    pygame.draw.rect(screen, bound_c, (FIELD_LEFT, FIELD_TOP, FIELD_WIDTH, FIELD_HEIGHT), 3)

    # 中线
    pygame.draw.line(screen, line_c, (CENTER_X, FIELD_TOP), (CENTER_X, FIELD_BOTTOM), 2)

    # 中圈
    pygame.draw.circle(screen, circ_c, (CENTER_X, CENTER_Y), 70, 2)
    pygame.draw.circle(screen, circ_c, (CENTER_X, CENTER_Y), 4)

    # 发球点装饰（使用 SRCALPHA Surface 避免 RGBA 直接绘制到普通屏幕）
    dot_base = line_c[:3]
    for dx, dy in [(0, 0), (-FIELD_WIDTH//4, 0), (FIELD_WIDTH//4, 0), (0, -FIELD_HEIGHT//4), (0, FIELD_HEIGHT//4)]:
        dot_surf = pygame.Surface((7, 7), pygame.SRCALPHA)
        pygame.draw.circle(dot_surf, (*dot_base, 100), (3, 3), 3)
        screen.blit(dot_surf, (CENTER_X + dx - 3, CENTER_Y + dy - 3))

    # 禁区
    penalty_w, penalty_h = 130, 240
    pygame.draw.rect(screen, mark_c, (FIELD_LEFT, CENTER_Y - penalty_h // 2, penalty_w, penalty_h), 2)
    pygame.draw.rect(screen, mark_c, (FIELD_RIGHT - penalty_w, CENTER_Y - penalty_h // 2, penalty_w, penalty_h), 2)

    # 球门区域
    goal_inner_l = res.get_gradient(GOAL_WIDTH, GOAL_HEIGHT, goal_i1, goal_i2, vertical=True)
    screen.blit(goal_inner_l, (FIELD_LEFT - GOAL_WIDTH, GOAL_TOP))
    pygame.draw.rect(screen, goal_c, (FIELD_LEFT - GOAL_WIDTH, GOAL_TOP, GOAL_WIDTH, GOAL_HEIGHT), 2,
                     border_top_left_radius=4, border_bottom_left_radius=4)

    goal_inner_r = res.get_gradient(GOAL_WIDTH, GOAL_HEIGHT, goal_i1, goal_i2, vertical=True)
    screen.blit(goal_inner_r, (FIELD_RIGHT, GOAL_TOP))
    pygame.draw.rect(screen, goal_c, (FIELD_RIGHT, GOAL_TOP, GOAL_WIDTH, GOAL_HEIGHT), 2,
                     border_top_right_radius=4, border_bottom_right_radius=4)

    # 绘制球门网（街头主题使用铁丝网）
    if theme.chain_link_goals:
        draw_chain_link_goal(screen, 'left', theme, goal_net_shake)
        draw_chain_link_goal(screen, 'right', theme, goal_net_shake)
    else:
        draw_goal_net(screen, 'left', goal_net_shake)
        draw_goal_net(screen, 'right', goal_net_shake)

    # 主题装饰
    if theme.palm_trees:
        draw_palm_trees(screen, theme)
    if theme.graffiti:
        draw_graffiti(screen, theme)
    if theme.wall_visuals:
        draw_wall_visuals(screen, theme)


def draw_goal_net(screen, side, shake_amount=0):
    """绘制球门网"""
    if side == 'left':
        start_x = FIELD_LEFT - GOAL_WIDTH + 5
        end_x = FIELD_LEFT - 5
        y_start = GOAL_TOP + 5
        y_end = GOAL_TOP + GOAL_HEIGHT - 5
    else:
        start_x = FIELD_RIGHT + 5
        end_x = FIELD_RIGHT + GOAL_WIDTH - 5
        y_start = GOAL_TOP + 5
        y_end = GOAL_TOP + GOAL_HEIGHT - 5
    
    # 球网颜色
    net_color = (180, 185, 195)
    net_alpha = 150

    # 使用临时 SRCALPHA Surface 绘制半透明球网，避免 RGBA 直接绘制到普通屏幕
    net_width = int(abs(end_x - start_x)) + 2
    net_height = int(y_end - y_start) + 2
    net_surf = pygame.Surface((net_width, net_height), pygame.SRCALPHA)
    net_offset_x = int(min(start_x, end_x)) - 1
    net_offset_y = int(y_start) - 1

    # 垂直线
    num_vertical = 6
    vertical_spacing = (end_x - start_x) / (num_vertical - 1)

    for i in range(num_vertical):
        x = start_x + i * vertical_spacing - net_offset_x
        # 添加抖动效果
        if shake_amount > 0:
            x += shake_amount * (0.5 - i / (num_vertical - 1)) * 3
        pygame.draw.line(net_surf, (*net_color, net_alpha),
                        (int(x), int(y_start - net_offset_y)),
                        (int(x), int(y_end - net_offset_y)), 1)

    # 水平线
    num_horizontal = 8
    horizontal_spacing = (y_end - y_start) / (num_horizontal - 1)

    for i in range(num_horizontal):
        y = y_start + i * horizontal_spacing - net_offset_y
        # 添加抖动效果
        if shake_amount > 0:
            shake = shake_amount * (math.sin(i * 0.8) + 1) * 1.5
            sx = start_x + shake - net_offset_x
            ex = end_x + shake - net_offset_x
        else:
            sx = start_x - net_offset_x
            ex = end_x - net_offset_x
        pygame.draw.line(net_surf, (*net_color, net_alpha),
                        (int(sx), int(y)), (int(ex), int(y)), 1)

    screen.blit(net_surf, (net_offset_x, net_offset_y))


def draw_hud(screen, font_medium, font_large, score_left, score_right, 
             team_name_left, team_name_right, color_left, color_right,
             team_left_idx=None, team_right_idx=None, team_logos=None,
             game_time=0, max_time=90):
    """绘制游戏HUD（比分显示）"""
    panel_w, panel_h = 600, 70
    panel_x = CENTER_X - panel_w // 2
    panel_y = 5
    
    # HUD背景 - 更炫酷的渐变
    hud_bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    
    # 多层渐变背景
    bg_layer1 = create_gradient_surface(panel_w, panel_h, (22, 28, 45, 240), (35, 45, 65, 240), vertical=True)
    hud_bg.blit(bg_layer1, (0, 0))
    
    # 边框装饰
    pygame.draw.rect(hud_bg, GOLD_TEAM, (0, 0, panel_w, panel_h), 3, border_radius=18)
    pygame.draw.rect(hud_bg, (60, 80, 120, 150), (2, 2, panel_w-4, panel_h-4), 2, border_radius=16)
    
    screen.blit(hud_bg, (panel_x, panel_y))
    
    # 左侧区域
    left_start = panel_x + 15
    
    # 左侧队徽 - 更大尺寸
    logo_size = 48
    if team_left_idx is not None and team_logos is not None and 0 <= team_left_idx < len(team_logos):
        logo_l = ResourceManager.get_instance().get_logo_scaled(team_logos[team_left_idx], logo_size, logo_size)
        screen.blit(logo_l, (left_start, panel_y + 11))
    else:
        pygame.draw.circle(screen, color_left, (left_start + logo_size//2, panel_y + 35), logo_size//2)
        pygame.draw.circle(screen, WHITE, (left_start + logo_size//2, panel_y + 35), logo_size//2, 2)
    
    # 左侧队名
    res = ResourceManager.get_instance()
    name_l_font = res.get_font("microsoftyahei", 22, True)
    name_l = name_l_font.render(team_name_left, True, WHITE)
    name_l_rect = name_l.get_rect(midleft=(left_start + logo_size + 12, panel_y + 35))
    screen.blit(name_l, name_l_rect)

    # 右侧区域
    right_end = panel_x + panel_w - 15

    # 右侧队名
    name_r = name_l_font.render(team_name_right, True, WHITE)
    name_r_rect = name_r.get_rect(midright=(right_end - logo_size - 12, panel_y + 35))
    screen.blit(name_r, name_r_rect)
    
    # 右侧队徽
    if team_right_idx is not None and team_logos is not None and 0 <= team_right_idx < len(team_logos):
        logo_r = ResourceManager.get_instance().get_logo_scaled(team_logos[team_right_idx], logo_size, logo_size)
        screen.blit(logo_r, (right_end - logo_size, panel_y + 11))
    else:
        pygame.draw.circle(screen, color_right, (right_end - logo_size//2, panel_y + 35), logo_size//2)
        pygame.draw.circle(screen, WHITE, (right_end - logo_size//2, panel_y + 35), logo_size//2, 2)
    
    # 比分面板
    score_panel_w = 120
    score_panel_x = CENTER_X - score_panel_w // 2
    score_panel_y = panel_y + 10
    
    score_bg = create_gradient_surface(score_panel_w, 50, (30, 40, 60), GOLD_TEAM, vertical=True)
    screen.blit(score_bg, (score_panel_x, score_panel_y))
    pygame.draw.rect(screen, GOLD_TEAM, (score_panel_x, score_panel_y, score_panel_w, 50), 2, border_radius=8)
    
    # 比分文字
    score_font = res.get_font("Impact", 32)
    score_text = f"{score_left} - {score_right}"
    score_surf = score_font.render(score_text, True, WHITE)
    screen.blit(score_surf, score_surf.get_rect(center=(CENTER_X, score_panel_y + 25)))

    # 时间显示
    remaining_time = max(0, int(max_time - game_time))
    time_font = res.get_font("microsoftyahei", 16)
    time_text = f"{remaining_time}s"
    time_surf = time_font.render(time_text, True, SILVER_TEAM)
    screen.blit(time_surf, time_surf.get_rect(center=(CENTER_X, score_panel_y + 48)))


def draw_hud_with_personality(screen, font_medium, font_large, score_left, score_right,
                              team_name_left, team_name_right, color_left, color_right,
                              team_left_idx=None, team_right_idx=None, team_logos=None,
                              game_time=0, max_time=90, ai_personality='balanced'):
    """绘制HUD + AI人格badge（完整版）"""
    draw_hud(screen, font_medium, font_large, score_left, score_right,
             team_name_left, team_name_right, color_left, color_right,
             team_left_idx, team_right_idx, team_logos, game_time, max_time)
    # AI人格badge显示在右侧队名下方
    if ai_personality:
        font_small = ResourceManager.get_instance().get_font("microsoftyahei", 14)
        x = SCREEN_WIDTH - 300
        y = 82
        draw_personality_badge(screen, font_small, x, y, ai_personality)


def draw_player_bars(screen, font_small, player1, player2, team_name_left, team_name_right, ai_personality=None):
    """绘制球员状态条（体力、蓄力、滑铲冷却）+ AI人格图标"""
    bar_w, bar_h = 180, 12
    spacing = 6
    
    # 左侧球员状态条 - 在场地左下角（向上移动，远离底部）
    left_x = FIELD_LEFT + 10
    left_y = FIELD_BOTTOM - 85  # 向上移动，避免被遮挡
    
    # 背景面板（带半透明边框，直接绘制到 SRCALPHA Surface 上）
    panel_l = pygame.Surface((bar_w + 20, 80), pygame.SRCALPHA)
    panel_l.fill((10, 15, 30, 200))
    pygame.draw.rect(panel_l, (60, 80, 120, 150), panel_l.get_rect(), 1, border_radius=8)
    screen.blit(panel_l, (left_x - 10, left_y - 5))
    
    # 球队名标签（超长截断加省略号）
    name_display_l = team_name_left[:7] + '…' if len(team_name_left) > 8 else team_name_left
    name_l = font_small.render(name_display_l, True, BLUE_TEAM)
    screen.blit(name_l, (left_x, left_y - 2))
    
    # 体力条
    _draw_bar(screen, left_x, left_y + 18, bar_w, bar_h, 
              player1.stamina / 100.0, (46, 204, 113), (231, 76, 60), "体力")
    
    # 蓄力条
    if player1.is_charging or player1.charge_power > 0:
        _draw_bar(screen, left_x, left_y + 18 + bar_h + spacing, bar_w, bar_h,
                  player1.charge_power, YELLOW_NEON, (60, 60, 60), "射门")
    else:
        _draw_bar(screen, left_x, left_y + 18 + bar_h + spacing, bar_w, bar_h,
                  0, YELLOW_NEON, (60, 60, 60), "射门")
    
    # 滑铲冷却条
    cd_max1 = getattr(player1, 'tackle_cooldown_max', 210)
    tackle_cd_ratio = max(0, 1 - player1.tackle_cooldown / max(1, cd_max1))
    _draw_bar(screen, left_x, left_y + 18 + (bar_h + spacing) * 2, bar_w, bar_h,
              tackle_cd_ratio, (52, 152, 219), (60, 60, 60), "滑铲")
    
    # 右侧球员状态条 - 在场地右下角（向上移动）
    right_x = FIELD_RIGHT - bar_w - 10
    right_y = FIELD_BOTTOM - 85  # 向上移动，避免被遮挡
    
    # 背景面板（带半透明边框，直接绘制到 SRCALPHA Surface 上）
    panel_r = pygame.Surface((bar_w + 20, 80), pygame.SRCALPHA)
    panel_r.fill((10, 15, 30, 200))
    pygame.draw.rect(panel_r, (60, 80, 120, 150), panel_r.get_rect(), 1, border_radius=8)
    screen.blit(panel_r, (right_x - 10, right_y - 5))
    
    # 球队名标签（右对齐，超长截断加省略号）
    name_display_r = team_name_right[:7] + '…' if len(team_name_right) > 8 else team_name_right
    name_r = font_small.render(name_display_r, True, RED_TEAM)
    name_r_rect = name_r.get_rect(right=right_x + bar_w)
    name_r_rect.y = right_y - 2  # 设置正确的垂直位置
    screen.blit(name_r, name_r_rect)

    # AI人格图标（如果提供）
    if ai_personality:
        from player import AI_PERSONALITY
        pers_info = AI_PERSONALITY.get(ai_personality, {})
        if pers_info:
            pers_icon = font_small.render(pers_info.get('icon', ''), True, YELLOW_NEON)
            screen.blit(pers_icon, (right_x + bar_w - 20, right_y - 2))
    
    # 体力条 - 右侧面板使用正常的左对齐，不是倒过来
    _draw_bar(screen, right_x, right_y + 18, bar_w, bar_h,
              player2.stamina / 100.0, (46, 204, 113), (231, 76, 60), "体力")
    
    # 蓄力条
    if player2.is_charging or player2.charge_power > 0:
        _draw_bar(screen, right_x, right_y + 18 + bar_h + spacing, bar_w, bar_h,
                  player2.charge_power, YELLOW_NEON, (60, 60, 60), "射门")
    else:
        _draw_bar(screen, right_x, right_y + 18 + bar_h + spacing, bar_w, bar_h,
                  0, YELLOW_NEON, (60, 60, 60), "射门")
    
    # 滑铲冷却条
    cd_max2 = getattr(player2, 'tackle_cooldown_max', 210)
    tackle_cd_ratio2 = max(0, 1 - player2.tackle_cooldown / max(1, cd_max2))
    _draw_bar(screen, right_x, right_y + 18 + (bar_h + spacing) * 2, bar_w, bar_h,
              tackle_cd_ratio2, (52, 152, 219), (60, 60, 60), "滑铲")


def _draw_bar(screen, x, y, w, h, ratio, fill_color, bg_color, label):
    """绘制单个状态条"""
    res = ResourceManager.get_instance()
    # 背景
    pygame.draw.rect(screen, bg_color, (x, y, w, h), border_radius=6)

    # 填充
    fill_w = int(w * ratio)
    if fill_w > 0:
        pygame.draw.rect(screen, fill_color, (x, y, fill_w, h), border_radius=6)

    # 边框
    pygame.draw.rect(screen, (100, 110, 130), (x, y, w, h), 1, border_radius=6)

    # 标签
    font = res.get_font("microsoftyahei", 11, True)
    label_surf = font.render(label, True, (200, 200, 210))
    screen.blit(label_surf, (x + 5, y + 1))
    
    # 百分比文字
    pct = font.render(f"{int(ratio * 100)}%", True, WHITE)
    screen.blit(pct, (x + w - pct.get_width() - 5, y + 1))


def draw_goal_effect(screen, font_large, goal_timer, goal_text, goal_pulse_scale, celebration_team, particles):
    """绘制进球特效 — 带发光的动态文字 + 脉冲缩放"""
    if goal_timer > 0:
        alpha = min(255, int(goal_timer * 150))  # goal_timer 现在为秒
        progress = 1.0 - (goal_timer / 1.7)  # 0→1 递增
        # 时间驱动闪烁：每 150ms 切换
        flash_phase = int(pygame.time.get_ticks() / 150) % 2 == 0

        # —— 外层光晕 ——
        res = ResourceManager.get_instance()
        glow_font = res.get_font("impact", 90)
        glow_surf = glow_font.render("GOAL!!!", True, (255, 100, 0))
        glow_surf.set_alpha(int(alpha * 0.3))
        glow_rect = glow_surf.get_rect(center=(CENTER_X, CENTER_Y - 40))
        for ox in (-3, 3):
            for oy in (-3, 3):
                screen.blit(glow_surf, (glow_rect.x + ox, glow_rect.y + oy))

        # —— 主文字：动态队名 + "GOAL!!!"  ——
        goal_surf = font_large.render(goal_text, True, GOLD_TEAM)
        scaled_w = int(goal_surf.get_width() * goal_pulse_scale)
        scaled_h = int(goal_surf.get_height() * goal_pulse_scale)
        scaled_surf = pygame.transform.scale(goal_surf, (scaled_w, scaled_h))
        scaled_rect = scaled_surf.get_rect(center=(CENTER_X, CENTER_Y))
        screen.blit(scaled_surf, scaled_rect)

        # —— 闪烁高亮层 ——
        if flash_phase:
            flash_font = res.get_font("impact", 60)
            flash_surf = flash_font.render("⚽ GOAL!!! ⚽", True, (255, 255, 255))
            flash_surf.set_alpha(80)
            screen.blit(flash_surf, flash_surf.get_rect(center=(CENTER_X, CENTER_Y + 45)))

        # 注意：粒子已由 draw_game_screen() 统一绘制，这里不再重复绘制


def draw_pause_menu(screen, font_large, font_medium, font_small,
                    btn_resume, btn_restart, btn_change_diff,
                    btn_change_personality=None, btn_save_game=None,
                    btn_controls=None, btn_quit_to_menu=None,
                    ai_difficulty='normal', ai_personality='balanced',
                    two_player=False, show_difficulty=False,
                    show_personality=False,
                    btn_easy=None, btn_normal=None, btn_hard=None, btn_back=None,
                    btn_pers_aggressive=None, btn_pers_balanced=None,
                    btn_pers_defensive=None, btn_pers_long_ball=None,
                    btn_pers_wing_play=None, btn_pers_tiki_taka=None,
                    btn_pers_back=None):
    """绘制暂停菜单"""
    from player import AI_PERSONALITY
    # 半透明遮罩
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    screen.blit(overlay, (0, 0))

    # 面板高度自适应
    if show_personality:
        panel_h = 400
    elif show_difficulty:
        panel_h = 380
    else:
        panel_h = 490
    panel_w = 400
    panel_x = CENTER_X - panel_w // 2
    panel_y = max(60, (SCREEN_HEIGHT - panel_h) // 2)

    panel_bg = create_gradient_surface(panel_w, panel_h, (20, 25, 45, 240), (35, 45, 70, 240), vertical=True)
    pygame.draw.rect(panel_bg, GOLD_TEAM, panel_bg.get_rect(), 3, border_radius=20)
    pygame.draw.rect(panel_bg, (60, 80, 120, 150), (2, 2, panel_w - 4, panel_h - 4), 2, border_radius=18)
    screen.blit(panel_bg, (panel_x, panel_y))

    if show_personality:
        # 人格选择界面
        title = font_large.render("🧠 AI战术风格", True, GOLD_TEAM)
        screen.blit(title, title.get_rect(center=(CENTER_X, panel_y + 40)))

        pers_info = AI_PERSONALITY.get(ai_personality, AI_PERSONALITY['balanced'])
        cur_text = font_small.render(f"当前: {pers_info['icon']} {pers_info['name']}", True, YELLOW_NEON)
        screen.blit(cur_text, cur_text.get_rect(center=(CENTER_X, panel_y + 70)))

        mouse_pos = pygame.mouse.get_pos()
        pers_buttons = [
            (btn_pers_aggressive, 'aggressive'),
            (btn_pers_balanced, 'balanced'),
            (btn_pers_defensive, 'defensive'),
            (btn_pers_long_ball, 'long_ball'),
            (btn_pers_wing_play, 'wing_play'),
            (btn_pers_tiki_taka, 'tiki_taka'),
        ]
        for btn, pers_key in pers_buttons:
            if btn is None:
                continue
            p = AI_PERSONALITY.get(pers_key, {})
            is_hover = btn.collidepoint(mouse_pos)
            is_selected = (ai_personality == pers_key)
            color = GOLD_TEAM if is_selected else (SILVER_TEAM if is_hover else (80, 90, 120))
            bg = pygame.Surface((btn.width, btn.height), pygame.SRCALPHA)
            alpha = 200 if (is_selected or is_hover) else 120
            bg.fill((*color, alpha))
            border_w = 3 if is_selected else 1
            pygame.draw.rect(bg, color, bg.get_rect(), border_w, border_radius=8)
            screen.blit(bg, (btn.x, btn.y))
            label = f"{p.get('icon', '')} {p.get('name', pers_key)}"
            txt = font_small.render(label, True, WHITE if is_selected else SILVER_TEAM)
            screen.blit(txt, txt.get_rect(center=btn.center))

        # 返回按钮
        if btn_pers_back:
            is_hover = btn_pers_back.collidepoint(mouse_pos)
            color = SILVER_TEAM
            bg = create_gradient_surface(btn_pers_back.width, btn_pers_back.height,
                (min(255, color[0]+30), min(255, color[1]+30), min(255, color[2]+30)) if is_hover else (35, 45, 65),
                color if is_hover else (25, 35, 55), vertical=True)
            screen.blit(bg, (btn_pers_back.x, btn_pers_back.y))
            pygame.draw.rect(screen, WHITE if is_hover else color, btn_pers_back, 2, border_radius=12)
            txt = font_small.render("← 返回", True, WHITE)
            screen.blit(txt, txt.get_rect(center=btn_pers_back.center))
        return

    if not show_difficulty:
        # 标题
        title = font_large.render("⏸ 比赛暂停", True, GOLD_TEAM)
        screen.blit(title, title.get_rect(center=(CENTER_X, panel_y + 40)))

        # 当前AI难度和人格显示
        diff_text = f"AI难度: {ai_difficulty.upper()}"
        diff_color = GREEN_NEON if ai_difficulty == 'easy' else (YELLOW_NEON if ai_difficulty == 'normal' else RED_TEAM)
        diff_surf = font_small.render(diff_text, True, diff_color)
        screen.blit(diff_surf, diff_surf.get_rect(center=(CENTER_X, panel_y + 72)))

        pers_info = AI_PERSONALITY.get(ai_personality, AI_PERSONALITY['balanced'])
        pers_text = f"AI战术: {pers_info['icon']} {pers_info['name']}"
        pers_surf = font_small.render(pers_text, True, YELLOW_NEON)
        screen.blit(pers_surf, pers_surf.get_rect(center=(CENTER_X, panel_y + 95)))

        mouse_pos = pygame.mouse.get_pos()

        # 绘制按钮
        buttons = [
            (btn_resume, "▶ 继续比赛", BLUE_TEAM, False),
            (btn_restart, "🔄 重新开始", GREEN_NEON, False),
            (btn_change_diff, "⚙️ 更改AI难度" if not two_player else "⚙️ 双人模式",
             SILVER_TEAM if two_player else ORANGE_NEON, two_player),
            (btn_change_personality, "🧠 更改AI战术" if not two_player else "🧠 双人模式",
             SILVER_TEAM if two_player else PURPLE_NEON, two_player),
            (btn_save_game, "💾 保存游戏", BLUE_TEAM, False),
            (btn_controls, "🎮 键位说明", PURPLE_NEON, False),
            (btn_quit_to_menu, "🏠 返回主菜单", RED_TEAM, False),
        ]
        
        for item in buttons:
            btn, label, color = item[0], item[1], item[2]
            is_disabled = item[3] if len(item) > 3 else False
            is_hover = btn and btn.collidepoint(mouse_pos)
            
            if is_disabled:
                color = (80, 80, 80)
            
            if is_hover and not is_disabled:
                glow = pygame.Surface((btn.width + 16, btn.height + 16), pygame.SRCALPHA)
                pygame.draw.rect(glow, (*color, 50), glow.get_rect(), border_radius=16)
                screen.blit(glow, (btn.x - 8, btn.y - 8))
            
            btn_bg = create_gradient_surface(btn.width, btn.height,
                (min(255, color[0]+30), min(255, color[1]+30), min(255, color[2]+30)) if (is_hover and not is_disabled) else (35, 45, 65),
                color if (is_hover and not is_disabled) else (25, 35, 55), vertical=True)
            screen.blit(btn_bg, (btn.x, btn.y))
            pygame.draw.rect(screen, WHITE if (is_hover and not is_disabled) else color, btn, 2, border_radius=12)
            
            txt = font_medium.render(label, True, WHITE)
            screen.blit(txt, txt.get_rect(center=btn.center))
    else:
        # 难度选择界面
        title = font_large.render("⚙️ 选择AI难度", True, GOLD_TEAM)
        screen.blit(title, title.get_rect(center=(CENTER_X, panel_y + 40)))
        
        mouse_pos = pygame.mouse.get_pos()
        
        # 难度按钮
        diff_buttons = [
            (btn_easy, "简单", GREEN_NEON, ai_difficulty == 'easy'),
            (btn_normal, "普通", YELLOW_NEON, ai_difficulty == 'normal'),
            (btn_hard, "困难", RED_TEAM, ai_difficulty == 'hard'),
        ]
        
        for btn, label, color, is_selected in diff_buttons:
            if btn is None:
                continue
            is_hover = btn.collidepoint(mouse_pos)
            
            if is_hover or is_selected:
                glow = pygame.Surface((btn.width + 12, btn.height + 12), pygame.SRCALPHA)
                pygame.draw.rect(glow, (*color, 50), glow.get_rect(), border_radius=12)
                screen.blit(glow, (btn.x - 6, btn.y - 6))
            
            btn_bg = create_gradient_surface(btn.width, btn.height,
                (min(255, color[0]+30), min(255, color[1]+30), min(255, color[2]+30)) if (is_hover or is_selected) else (35, 45, 65),
                color if (is_hover or is_selected) else (25, 35, 55), vertical=True)
            screen.blit(btn_bg, (btn.x, btn.y))
            pygame.draw.rect(screen, WHITE if (is_hover or is_selected) else color, btn, 3 if is_selected else 2, border_radius=10)
            
            txt = font_medium.render(label, True, WHITE)
            screen.blit(txt, txt.get_rect(center=btn.center))
        
        # 返回按钮
        if btn_back is not None:
            is_hover_back = btn_back.collidepoint(mouse_pos)
            back_bg = create_gradient_surface(btn_back.width, btn_back.height,
                (70, 80, 100) if is_hover_back else (50, 60, 80),
                (50, 60, 80) if is_hover_back else (35, 45, 65), vertical=True)
            screen.blit(back_bg, (btn_back.x, btn_back.y))
            pygame.draw.rect(screen, WHITE if is_hover_back else (80, 90, 110), btn_back, 2, border_radius=10)
            back_txt = font_medium.render("返回", True, WHITE)
            screen.blit(back_txt, back_txt.get_rect(center=btn_back.center))


def draw_help(screen, font_large, font_medium, font_small, btn_back_h):
    """绘制帮助界面"""
    bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (8, 10, 22), (18, 25, 45), vertical=True)
    screen.blit(bg, (0, 0))
    
    # 装饰性光晕
    draw_glow_circle(screen, 150, 100, 80, BLUE_TEAM, 30)
    draw_glow_circle(screen, SCREEN_WIDTH - 150, 100, 80, RED_TEAM, 30)
    
    # 主面板（自动适配较小分辨率）
    pw, ph = fit_panel(880, 540)
    panel_rect = pygame.Rect(60, 40, pw, ph)
    panel_bg = create_gradient_surface(panel_rect.width, panel_rect.height, (20, 25, 40, 240), (30, 35, 55, 240), vertical=True)
    screen.blit(panel_bg, (panel_rect.x, panel_rect.y))
    pygame.draw.rect(screen, (60, 80, 120), panel_rect, 3, border_radius=16)
    
    title = font_large.render("🎮 豪门俱乐部高阶教学", True, GOLD_TEAM)
    screen.blit(title, title.get_rect(center=(CENTER_X, 75)))
    
    p1_text = ["[ 1号主控 (默认蓝) ]", "• 移动奔跑：W / A / S / D", "• 磁力带球：近身自动吸附", "• 蓄力变向：长按 SPACE 蓄力时支持转向调整！", "• 战术冲刺：按住 左SHIFT (大耗体力)", "• 决胜滑铲：F 键 (硬直0.8s | 真空长CD)"]
    p2_text = ["[ 2号主控 (默认红/AI) ]", "• 移动奔跑：键盘方向键 ↑ ↓ ← →", "• 磁力带球：近身自动吸附", "• 蓄力变向：长按 ENTER 蓄力时支持转向调整！", "• 战术冲刺：按住 右SHIFT (大耗体力)", "• 决胜滑铲：右 CTRL 键 (AI防守自动开铲)"]
    sys_text = ["• 技巧爆发：射门可以一边按住蓄力键，一边扭动方向更改你的最终射门弹道，可晃骗防守！", "• 策略关键：滑铲极度消耗体力并进入长达3.5秒真空冷却期，无脑乱铲将被对手轻松晃过！"]
    
    for i, line in enumerate(p1_text):
        color = BLUE_TEAM if i == 0 else WHITE
        surf = font_small.render(line, True, color)
        screen.blit(surf, (100, 125 + i * 35))
    for i, line in enumerate(p2_text):
        color = RED_TEAM if i == 0 else WHITE
        surf = font_small.render(line, True, color)
        screen.blit(surf, (530, 125 + i * 35))
    for i, line in enumerate(sys_text):
        surf = font_small.render(line, True, YELLOW_NEON if i==0 else SILVER_TEAM)
        screen.blit(surf, surf.get_rect(center=(CENTER_X, 370 + i*35)))
    
    # 返回按钮
    mouse_pos = pygame.mouse.get_pos()
    is_hover = btn_back_h.collidepoint(mouse_pos)
    if is_hover:
        glow = pygame.Surface((btn_back_h.width + 16, btn_back_h.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*BLUE_TEAM, 50), glow.get_rect(), border_radius=18)
        screen.blit(glow, (btn_back_h.x - 8, btn_back_h.y - 8))
    b_bg = create_gradient_surface(btn_back_h.width, btn_back_h.height,
        (min(255, BLUE_TEAM[0]+30), min(255, BLUE_TEAM[1]+30), min(255, BLUE_TEAM[2]+30)) if is_hover else (35, 45, 65),
        BLUE_TEAM if is_hover else (25, 35, 55), vertical=True)
    screen.blit(b_bg, (btn_back_h.x, btn_back_h.y))
    pygame.draw.rect(screen, WHITE if is_hover else BLUE_TEAM, btn_back_h, 2, border_radius=12)
    t = font_medium.render("领悟并返回", True, WHITE)
    screen.blit(t, t.get_rect(center=btn_back_h.center))


def draw_mode_select(screen, font_large, font_medium, font_small, btn_single, btn_multi, btn_back, two_player,
                     btn_golden_goal=None, btn_time_challenge=None, btn_tournament=None):
    """绘制模式选择界面"""
    bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (8, 10, 22), (18, 25, 45), vertical=True)
    screen.blit(bg, (0, 0))

    # 装饰圆环
    for radius, color, alpha in [(200, BLUE_TEAM, 20), (150, RED_TEAM, 15)]:
        s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*color, alpha), (radius, radius), radius)
        screen.blit(s, (CENTER_X - radius, 80))

    title = font_large.render("⚙️ 竞技模式配置", True, WHITE)
    screen.blit(title, title.get_rect(center=(CENTER_X, 120)))
    
    mouse_pos = pygame.mouse.get_pos()
    
    # 单人模式按钮
    is_hover_single = btn_single.collidepoint(mouse_pos)
    if is_hover_single:
        glow_s = pygame.Surface((btn_single.width + 16, btn_single.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow_s, (*BLUE_TEAM, 50), glow_s.get_rect(), border_radius=16)
        screen.blit(glow_s, (btn_single.x - 8, btn_single.y - 8))
    s_bg = create_gradient_surface(btn_single.width, btn_single.height,
        (min(255, BLUE_TEAM[0]+30), min(255, BLUE_TEAM[1]+30), min(255, BLUE_TEAM[2]+30)) if (not two_player) or is_hover_single else (35, 40, 60),
        BLUE_TEAM if (not two_player) or is_hover_single else (25, 30, 50), vertical=True)
    screen.blit(s_bg, (btn_single.x, btn_single.y))
    pygame.draw.rect(screen, WHITE if not two_player else BLUE_TEAM, btn_single, 3 if not two_player else 2, border_radius=12)
    t1 = font_medium.render("人机对决", True, WHITE)
    t1_sub = font_small.render("(战术AI)", True, (180, 200, 220))
    screen.blit(t1, t1.get_rect(center=(btn_single.centerx, btn_single.centery - 12)))
    screen.blit(t1_sub, t1_sub.get_rect(center=(btn_single.centerx, btn_single.centery + 15)))
    
    # 双人模式按钮
    is_hover_multi = btn_multi.collidepoint(mouse_pos)
    if is_hover_multi:
        glow_m = pygame.Surface((btn_multi.width + 16, btn_multi.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow_m, (*RED_TEAM, 50), glow_m.get_rect(), border_radius=16)
        screen.blit(glow_m, (btn_multi.x - 8, btn_multi.y - 8))
    m_bg = create_gradient_surface(btn_multi.width, btn_multi.height,
        (min(255, RED_TEAM[0]+30), min(255, RED_TEAM[1]+30), min(255, RED_TEAM[2]+30)) if two_player or is_hover_multi else (35, 40, 60),
        RED_TEAM if two_player or is_hover_multi else (25, 30, 50), vertical=True)
    screen.blit(m_bg, (btn_multi.x, btn_multi.y))
    pygame.draw.rect(screen, WHITE if two_player else RED_TEAM, btn_multi, 3 if two_player else 2, border_radius=12)
    t2 = font_medium.render("双人对战", True, WHITE)
    t2_sub = font_small.render("(本地双人)", True, (180, 200, 220))
    screen.blit(t2, t2.get_rect(center=(btn_multi.centerx, btn_multi.centery - 12)))
    screen.blit(t2_sub, t2_sub.get_rect(center=(btn_multi.centerx, btn_multi.centery + 15)))

    # 金球制胜按钮
    if btn_golden_goal is not None:
        is_hover_gg = btn_golden_goal.collidepoint(mouse_pos)
        if is_hover_gg:
            glow_gg = pygame.Surface((btn_golden_goal.width + 16, btn_golden_goal.height + 16), pygame.SRCALPHA)
            pygame.draw.rect(glow_gg, (*GOLD_TEAM, 50), glow_gg.get_rect(), border_radius=16)
            screen.blit(glow_gg, (btn_golden_goal.x - 8, btn_golden_goal.y - 8))
        gg_bg = create_gradient_surface(btn_golden_goal.width, btn_golden_goal.height,
            (60, 50, 10) if is_hover_gg else (40, 35, 15),
            (80, 60, 10) if is_hover_gg else (50, 40, 18), vertical=True)
        screen.blit(gg_bg, (btn_golden_goal.x, btn_golden_goal.y))
        pygame.draw.rect(screen, GOLD_TEAM, btn_golden_goal, 3 if is_hover_gg else 2, border_radius=12)
        t_gg = font_medium.render("⚡ 金球制胜", True, GOLD_TEAM if is_hover_gg else WHITE)
        t_gg_sub = font_small.render("(突然死亡 · 90秒限时)", True, (180, 170, 120))
        screen.blit(t_gg, t_gg.get_rect(center=(btn_golden_goal.centerx, btn_golden_goal.centery - 12)))
        screen.blit(t_gg_sub, t_gg_sub.get_rect(center=(btn_golden_goal.centerx, btn_golden_goal.centery + 15)))

    # 限时挑战按钮
    if btn_time_challenge is not None:
        is_hover_tc = btn_time_challenge.collidepoint(mouse_pos)
        if is_hover_tc:
            glow_tc = pygame.Surface((btn_time_challenge.width + 16, btn_time_challenge.height + 16), pygame.SRCALPHA)
            pygame.draw.rect(glow_tc, (*ORANGE_NEON, 50), glow_tc.get_rect(), border_radius=16)
            screen.blit(glow_tc, (btn_time_challenge.x - 8, btn_time_challenge.y - 8))
        tc_bg = create_gradient_surface(btn_time_challenge.width, btn_time_challenge.height,
            (min(255, ORANGE_NEON[0]+30), min(255, ORANGE_NEON[1]+30), min(255, ORANGE_NEON[2]+30)) if is_hover_tc else (50, 40, 15),
            ORANGE_NEON if is_hover_tc else (40, 30, 10), vertical=True)
        screen.blit(tc_bg, (btn_time_challenge.x, btn_time_challenge.y))
        pygame.draw.rect(screen, WHITE if is_hover_tc else ORANGE_NEON, btn_time_challenge,
                         3 if is_hover_tc else 2, border_radius=12)
        t_tc = font_medium.render("⏱️ 限时挑战", True, WHITE)
        t_tc_sub = font_small.render("(60秒 · 极限进球 · 排行榜)", True, (180, 170, 120))
        screen.blit(t_tc, t_tc.get_rect(center=(btn_time_challenge.centerx, btn_time_challenge.centery - 12)))
        screen.blit(t_tc_sub, t_tc_sub.get_rect(center=(btn_time_challenge.centerx, btn_time_challenge.centery + 15)))

    # 锦标赛按钮
    if btn_tournament is not None:
        is_hover_t = btn_tournament.collidepoint(mouse_pos)
        if is_hover_t:
            glow_t = pygame.Surface((btn_tournament.width + 16, btn_tournament.height + 16), pygame.SRCALPHA)
            pygame.draw.rect(glow_t, (*PURPLE_NEON, 50), glow_t.get_rect(), border_radius=16)
            screen.blit(glow_t, (btn_tournament.x - 8, btn_tournament.y - 8))
        t_bg = create_gradient_surface(btn_tournament.width, btn_tournament.height,
            (min(255, PURPLE_NEON[0]+30), min(255, PURPLE_NEON[1]+30), min(255, PURPLE_NEON[2]+30)) if is_hover_t else (50, 40, 55),
            PURPLE_NEON if is_hover_t else (35, 25, 40), vertical=True)
        screen.blit(t_bg, (btn_tournament.x, btn_tournament.y))
        pygame.draw.rect(screen, WHITE if is_hover_t else PURPLE_NEON, btn_tournament,
                         3 if is_hover_t else 2, border_radius=12)
        t_t = font_medium.render("🏆 锦标赛", True, WHITE)
        t_t_sub = font_small.render("(8队单淘汰 · 争夺冠军)", True, (180, 170, 200))
        screen.blit(t_t, t_t.get_rect(center=(btn_tournament.centerx, btn_tournament.centery - 12)))
        screen.blit(t_t_sub, t_t_sub.get_rect(center=(btn_tournament.centerx, btn_tournament.centery + 15)))

    # 返回按钮
    is_hover_back = btn_back.collidepoint(mouse_pos)
    back_bg = create_gradient_surface(btn_back.width, btn_back.height,
        (70, 80, 100) if is_hover_back else (50, 60, 80),
        (50, 60, 80) if is_hover_back else (35, 45, 65), vertical=True)
    screen.blit(back_bg, (btn_back.x, btn_back.y))
    pygame.draw.rect(screen, WHITE if is_hover_back else (80, 90, 110), btn_back, 2, border_radius=10)
    t3 = font_medium.render("返回", True, WHITE)
    screen.blit(t3, t3.get_rect(center=btn_back.center))


def draw_difficulty_select(screen, font_large, font_medium, font_small, btn_easy, btn_normal, btn_hard, btn_back):
    """绘制难度选择界面"""
    bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (8, 10, 22), (18, 25, 45), vertical=True)
    screen.blit(bg, (0, 0))
    
    title = font_large.render("🎯 选择AI难度", True, WHITE)
    screen.blit(title, title.get_rect(center=(CENTER_X, 100)))
    
    mouse_pos = pygame.mouse.get_pos()
    
    difficulties = [
        (btn_easy, "🌱 简单", "AI反应较慢，适合新手", GREEN_NEON),
        (btn_normal, "⚡ 普通", "AI反应正常，标准体验", YELLOW_NEON),
        (btn_hard, "🔥 困难", "AI反应极快，极限挑战", RED_TEAM),
    ]
    
    for btn, title_text, desc, color in difficulties:
        is_hover = btn.collidepoint(mouse_pos)
        if is_hover:
            glow = pygame.Surface((btn.width + 20, btn.height + 20), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*color, 50), glow.get_rect(), border_radius=18)
            screen.blit(glow, (btn.x - 10, btn.y - 10))
        
        btn_bg = create_gradient_surface(btn.width, btn.height,
            (min(255, color[0]+30), min(255, color[1]+30), min(255, color[2]+30)) if is_hover else (35, 40, 60),
            color if is_hover else (25, 30, 50), vertical=True)
        screen.blit(btn_bg, (btn.x, btn.y))
        pygame.draw.rect(screen, WHITE if is_hover else color, btn, 3 if is_hover else 2, border_radius=14)
        
        t_title = font_medium.render(title_text, True, WHITE)
        screen.blit(t_title, t_title.get_rect(center=(btn.centerx, btn.centery - 15)))
        t_desc = font_small.render(desc, True, SILVER_TEAM)
        screen.blit(t_desc, t_desc.get_rect(center=(btn.centerx, btn.centery + 20)))
    
    # 返回按钮
    is_hover_back = btn_back.collidepoint(mouse_pos)
    back_bg = create_gradient_surface(btn_back.width, btn_back.height,
        (70, 80, 100) if is_hover_back else (50, 60, 80),
        (50, 60, 80) if is_hover_back else (35, 45, 65), vertical=True)
    screen.blit(back_bg, (btn_back.x, btn_back.y))
    pygame.draw.rect(screen, WHITE if is_hover_back else (80, 90, 110), btn_back, 2, border_radius=10)
    t = font_medium.render("返回", True, WHITE)
    screen.blit(t, t.get_rect(center=btn_back.center))


def draw_training_menu(screen, font_large, font_medium, font_small,
                       btn_shooting, btn_dribbling, btn_defense, btn_penalty,
                       btn_back_training, training_best, training_unlocks):
    """绘制训练模式菜单"""
    bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (8, 10, 22), (18, 25, 45), vertical=True)
    screen.blit(bg, (0, 0))
    
    title = font_large.render("🏋️ 训练中心", True, GOLD_TEAM)
    screen.blit(title, title.get_rect(center=(CENTER_X, 80)))
    
    subtitle = font_small.render("磨练技巧，解锁你的足球天赋", True, SILVER_TEAM)
    screen.blit(subtitle, subtitle.get_rect(center=(CENTER_X, 120)))
    
    mouse_pos = pygame.mouse.get_pos()
    
    modes = [
        ('shooting', btn_shooting, "🎯 射门训练", "提升射门精准度", "连续命中10球"),
        ('dribbling', btn_dribbling, "⚡ 盘带训练", "提升控球技巧", "45秒内到达终点5次"),
        ('defense', btn_defense, "🛡️ 防守训练", "提升防守反应", "60秒内扑救10次"),
        ('penalty', btn_penalty, "⚽ 点球大战", "1v1点球对决", "赢得5轮点球大战"),
    ]
    
    for mode, btn, title_text, desc, unlock in modes:
        is_hover = btn.collidepoint(mouse_pos)
        if mode == 'shooting':
            color = BLUE_TEAM
        elif mode == 'dribbling':
            color = GREEN_NEON
        elif mode == 'defense':
            color = RED_TEAM
        elif mode == 'penalty':
            color = PURPLE_NEON
        
        if is_hover:
            glow = pygame.Surface((btn.width + 20, btn.height + 20), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*color, 50), glow.get_rect(), border_radius=18)
            screen.blit(glow, (btn.x - 10, btn.y - 10))
        
        btn_bg = create_gradient_surface(btn.width, btn.height,
            (min(255, color[0]+30), min(255, color[1]+30), min(255, color[2]+30)) if is_hover else (35, 40, 60),
            color if is_hover else (25, 30, 50), vertical=True)
        screen.blit(btn_bg, (btn.x, btn.y))
        pygame.draw.rect(screen, WHITE if is_hover else color, btn, 3 if is_hover else 2, border_radius=14)
        
        t1 = font_medium.render(title_text, True, WHITE)
        screen.blit(t1, t1.get_rect(center=(btn.centerx, btn.centery - 15)))
        t2 = font_small.render(desc, True, SILVER_TEAM)
        screen.blit(t2, t2.get_rect(center=(btn.centerx, btn.centery + 12)))
        
        # 最佳记录 + 解锁标记（同一行避免溢出按钮边界）
        best_text = f"最佳: {training_best[mode]}"
        if training_unlocks[mode]:
            best_text += f"  ✓ {unlock}"
        best_surf = font_small.render(best_text, True, GOLD_TEAM)
        screen.blit(best_surf, best_surf.get_rect(center=(btn.centerx, btn.centery + 30)))
    
    # 返回按钮
    is_hover_back = btn_back_training.collidepoint(mouse_pos)
    b_bg = create_gradient_surface(btn_back_training.width, btn_back_training.height,
        (min(255, BLUE_TEAM[0]+20), min(255, BLUE_TEAM[1]+20), min(255, BLUE_TEAM[2]+20)) if is_hover_back else (50, 55, 70),
        BLUE_TEAM if is_hover_back else (35, 40, 55), vertical=True)
    screen.blit(b_bg, (btn_back_training.x, btn_back_training.y))
    pygame.draw.rect(screen, WHITE if is_hover_back else BLUE_TEAM, btn_back_training, 2, border_radius=10)
    t3 = font_small.render("返回主菜单", True, WHITE)
    screen.blit(t3, t3.get_rect(center=btn_back_training.center))


def draw_setup_screen(screen, font_large, font_medium, font_small,
                      team_name_left, team_name_right, color_left, color_right,
                      team_left_idx, team_right_idx, team_logos, team_logos_real,
                      two_player, ai_difficulty, ai_personality='balanced',
                      box_l=None, box_r=None, logo_btn_l=None, logo_btn_r=None,
                      rect_input_l=None, rect_input_r=None,
                      color_rects_l=None, color_rects_r=None, random_btn_l=None, random_btn_r=None,
                      btn_back_setup=None, btn_enter_game=None, active_input_box=1,
                      show_team_picker=None, team_pick_rects=None, close_picker_btn=None,
                      clear_pick_btn=None, custom_logo_btn=None,
                      btn_pers_aggressive=None, btn_pers_balanced=None, btn_pers_defensive=None,
                      team_attributes_left=None, team_attributes_right=None):
    """绘制球队配置界面"""
    bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (5, 8, 18), (20, 28, 48), vertical=True)
    screen.blit(bg, (0, 0))
    
    # 装饰性足球图案背景
    for i in range(5):
        x = 100 + i * 200
        draw_glow_circle(screen, x, 80, 30, (80, 100, 140), 15)
    
    title = font_large.render("⚽ 豪门俱乐部整备中心", True, GOLD_TEAM)
    screen.blit(title, title.get_rect(center=(CENTER_X, 50)))
    
    subtitle = font_small.render("SELECT YOUR DREAM TEAM", True, SILVER_TEAM)
    screen.blit(subtitle, subtitle.get_rect(center=(CENTER_X, 85)))
    
    mouse_pos = pygame.mouse.get_pos()
    
    # ========== 左侧战队面板 ==========
    bl_active = active_input_box == 1
    l_panel_bg = create_gradient_surface(box_l.width, box_l.height, 
        (25, 32, 52, 235), (38, 48, 72, 235), vertical=True)
    screen.blit(l_panel_bg, (box_l.x, box_l.y))
    pygame.draw.rect(screen, BLUE_TEAM if bl_active else (60, 70, 90), box_l, 3, border_radius=18)
    
    t_l = font_medium.render("左侧战队 (P1)", True, BLUE_TEAM if bl_active else WHITE)
    screen.blit(t_l, (box_l.x + 25, box_l.y + 20))
    
    # 队徽选择按钮
    is_hover_logo_l = logo_btn_l.collidepoint(mouse_pos)
    if is_hover_logo_l:
        glow = pygame.Surface((logo_btn_l.width + 16, logo_btn_l.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*BLUE_TEAM, 45), glow.get_rect(), border_radius=16)
        screen.blit(glow, (logo_btn_l.x - 8, logo_btn_l.y - 8))
    
    logo_bg_l = create_gradient_surface(100, 100, (40, 50, 70), (25, 35, 55), vertical=True)
    screen.blit(logo_bg_l, (logo_btn_l.x, logo_btn_l.y))
    pygame.draw.rect(screen, WHITE if is_hover_logo_l else BLUE_TEAM, logo_btn_l, 2, border_radius=12)
    
    # 显示当前选中的队徽
    if team_left_idx is not None and team_logos is not None:
        logo_surf = pygame.transform.scale(team_logos[team_left_idx], (85, 85))
        screen.blit(logo_surf, (logo_btn_l.x + 7, logo_btn_l.y + 7))
    else:
        pygame.draw.circle(screen, color_left, (logo_btn_l.centerx, logo_btn_l.centery), 38)
        pygame.draw.circle(screen, WHITE, (logo_btn_l.centerx, logo_btn_l.centery), 38, 2)
    
    # 球队名输入框
    input_bg_l = create_gradient_surface(rect_input_l.width, rect_input_l.height,
        (18, 24, 40), (28, 36, 52), vertical=True)
    screen.blit(input_bg_l, (rect_input_l.x, rect_input_l.y))
    pygame.draw.rect(screen, BLUE_TEAM if bl_active else (70, 80, 100), rect_input_l, 2, border_radius=12)
    
    name_surf_l = font_medium.render(team_name_left, True, WHITE)
    screen.blit(name_surf_l, (rect_input_l.x + 15, rect_input_l.y + 38))
    
    name_label_l = font_small.render("球队名称", True, SILVER_TEAM)
    screen.blit(name_label_l, (rect_input_l.x + 15, rect_input_l.y + 12))
    
    # 颜色选择区
    color_title_l = font_small.render("配色方案", True, WHITE)
    screen.blit(color_title_l, (box_l.x + 25, box_l.y + 170))
    
    for rect, col in color_rects_l:
        if color_left == col:
            glow_s = pygame.Surface((rect.width + 8, rect.height + 8), pygame.SRCALPHA)
            pygame.draw.rect(glow_s, (*col, 65), glow_s.get_rect(), border_radius=10)
            screen.blit(glow_s, (rect.x - 4, rect.y - 4))
        
        c_bg = create_gradient_surface(rect.width, rect.height, col, 
            (max(0, col[0]-35), max(0, col[1]-35), max(0, col[2]-35)), vertical=True)
        screen.blit(c_bg, (rect.x, rect.y))
        pygame.draw.rect(screen, WHITE if color_left == col else (100, 110, 130), rect, 
                         3 if color_left == col else 1, border_radius=8)
    
    # 随机球队按钮
    is_hover_random_l = random_btn_l.collidepoint(mouse_pos)
    random_bg_l = create_gradient_surface(random_btn_l.width, random_btn_l.height,
        (130, 60, 60) if is_hover_random_l else (75, 45, 45),
        (100, 40, 40) if is_hover_random_l else (55, 30, 30), vertical=True)
    screen.blit(random_bg_l, (random_btn_l.x, random_btn_l.y))
    pygame.draw.rect(screen, WHITE if is_hover_random_l else (110, 70, 70), random_btn_l, 2, border_radius=10)
    random_text_l = font_small.render("🎲 随机选择豪门球队", True, WHITE)
    screen.blit(random_text_l, random_text_l.get_rect(center=random_btn_l.center))
    
    # ========== 右侧战队面板 ==========
    br_active = active_input_box == 2
    r_panel_bg = create_gradient_surface(box_r.width, box_r.height,
        (25, 32, 52, 235), (38, 48, 72, 235), vertical=True)
    screen.blit(r_panel_bg, (box_r.x, box_r.y))
    pygame.draw.rect(screen, RED_TEAM if br_active else (60, 70, 90), box_r, 3, border_radius=18)
    
    t_r = font_medium.render("右侧战队 (智能AI)" if not two_player else "右侧战队 (P2)", True, RED_TEAM if br_active else WHITE)
    screen.blit(t_r, (box_r.x + 25, box_r.y + 20))
    
    # 队徽选择按钮
    is_hover_logo_r = logo_btn_r.collidepoint(mouse_pos)
    if is_hover_logo_r:
        glow = pygame.Surface((logo_btn_r.width + 16, logo_btn_r.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*RED_TEAM, 45), glow.get_rect(), border_radius=16)
        screen.blit(glow, (logo_btn_r.x - 8, logo_btn_r.y - 8))
    
    logo_bg_r = create_gradient_surface(100, 100, (40, 50, 70), (25, 35, 55), vertical=True)
    screen.blit(logo_bg_r, (logo_btn_r.x, logo_btn_r.y))
    pygame.draw.rect(screen, WHITE if is_hover_logo_r else RED_TEAM, logo_btn_r, 2, border_radius=12)
    
    # 显示当前选中的队徽
    if team_right_idx is not None and team_logos is not None:
        logo_surf_r = pygame.transform.scale(team_logos[team_right_idx], (85, 85))
        screen.blit(logo_surf_r, (logo_btn_r.x + 7, logo_btn_r.y + 7))
    else:
        pygame.draw.circle(screen, color_right, (logo_btn_r.centerx, logo_btn_r.centery), 38)
        pygame.draw.circle(screen, WHITE, (logo_btn_r.centerx, logo_btn_r.centery), 38, 2)
    
    # 球队名输入框
    input_bg_r = create_gradient_surface(rect_input_r.width, rect_input_r.height,
        (18, 24, 40), (28, 36, 52), vertical=True)
    screen.blit(input_bg_r, (rect_input_r.x, rect_input_r.y))
    pygame.draw.rect(screen, RED_TEAM if br_active else (70, 80, 100), rect_input_r, 2, border_radius=12)
    
    name_surf_r = font_medium.render(team_name_right, True, WHITE)
    screen.blit(name_surf_r, (rect_input_r.x + 15, rect_input_r.y + 38))
    
    name_label_r = font_small.render("球队名称", True, SILVER_TEAM)
    screen.blit(name_label_r, (rect_input_r.x + 15, rect_input_r.y + 12))
    
    # 颜色选择区
    color_title_r = font_small.render("配色方案", True, WHITE)
    screen.blit(color_title_r, (box_r.x + 25, box_r.y + 170))
    
    for rect, col in color_rects_r:
        if color_right == col:
            glow_s = pygame.Surface((rect.width + 8, rect.height + 8), pygame.SRCALPHA)
            pygame.draw.rect(glow_s, (*col, 65), glow_s.get_rect(), border_radius=10)
            screen.blit(glow_s, (rect.x - 4, rect.y - 4))
        
        c_bg = create_gradient_surface(rect.width, rect.height, col, 
            (max(0, col[0]-35), max(0, col[1]-35), max(0, col[2]-35)), vertical=True)
        screen.blit(c_bg, (rect.x, rect.y))
        pygame.draw.rect(screen, WHITE if color_right == col else (100, 110, 130), rect, 
                         3 if color_right == col else 1, border_radius=8)
    
    # 随机球队按钮
    is_hover_random_r = random_btn_r.collidepoint(mouse_pos)
    random_bg_r = create_gradient_surface(random_btn_r.width, random_btn_r.height,
        (130, 60, 60) if is_hover_random_r else (75, 45, 45),
        (100, 40, 40) if is_hover_random_r else (55, 30, 30), vertical=True)
    screen.blit(random_bg_r, (random_btn_r.x, random_btn_r.y))
    pygame.draw.rect(screen, WHITE if is_hover_random_r else (110, 70, 70), random_btn_r, 2, border_radius=10)
    random_text_r = font_small.render("🎲 随机选择豪门球队", True, WHITE)
    screen.blit(random_text_r, random_text_r.get_rect(center=random_btn_r.center))

    # ========== AI 战术人格选择（仅单人模式） ==========
    if not two_player and btn_pers_aggressive is not None:
        from player import AI_PERSONALITY
        pers_label = font_small.render("🧠 AI战术风格", True, GOLD_TEAM)
        screen.blit(pers_label, (box_r.x + 25, box_r.y + 253))

        personalities = [
            (btn_pers_aggressive, 'aggressive', AI_PERSONALITY['aggressive']),
            (btn_pers_balanced, 'balanced', AI_PERSONALITY['balanced']),
            (btn_pers_defensive, 'defensive', AI_PERSONALITY['defensive']),
        ]
        for btn, key, pdata in personalities:
            is_selected = (ai_personality == key)
            is_hover = btn.collidepoint(mouse_pos)

            # 高亮选中/悬停
            if is_selected or is_hover:
                glow = pygame.Surface((btn.width + 6, btn.height + 6), pygame.SRCALPHA)
                glow_color = RED_TEAM if key == 'aggressive' else (YELLOW_NEON if key == 'balanced' else BLUE_TEAM)
                pygame.draw.rect(glow, (*glow_color, 50), glow.get_rect(), border_radius=8)
                screen.blit(glow, (btn.x - 3, btn.y - 3))

            # 按钮背景
            if is_selected:
                bg_color = (50, 35, 25) if key == 'aggressive' else ((45, 45, 25) if key == 'balanced' else (25, 30, 50))
                border_color = RED_TEAM if key == 'aggressive' else (YELLOW_NEON if key == 'balanced' else BLUE_TEAM)
            else:
                bg_color = (35, 38, 50)
                border_color = (70, 75, 90)

            btn_bg = create_gradient_surface(btn.width, btn.height, bg_color,
                (max(0, bg_color[0]-15), max(0, bg_color[1]-15), max(0, bg_color[2]-15)), vertical=True)
            screen.blit(btn_bg, (btn.x, btn.y))
            pygame.draw.rect(screen, border_color, btn, 2 if is_selected else 1, border_radius=8)

            # 图标 + 名称
            pers_text = font_small.render(f"{pdata['icon']} {pdata['name']}", True, WHITE)
            screen.blit(pers_text, pers_text.get_rect(center=btn.center))

    # ========== 左右面板雷达图（底部） ==========
    if team_attributes_left is not None:
        draw_attribute_radar(screen, box_l.x + box_l.width - 55, box_l.y + box_l.height - 55, 22,
                             team_attributes_left, color_left, font_small)
    if team_attributes_right is not None:
        draw_attribute_radar(screen, box_r.x + box_r.width - 55, box_r.y + box_r.height - 55, 22,
                             team_attributes_right, color_right, font_small)

    # ========== 球队选择弹窗 ==========
    if show_team_picker is not None and team_pick_rects is not None:
        draw_team_picker(screen, font_large, font_medium, font_small, 
                         show_team_picker, team_pick_rects, team_logos, team_logos_real,
                         team_left_idx, team_right_idx, close_picker_btn, clear_pick_btn, custom_logo_btn)
    
    # ========== 底部按钮 ==========
    # 返回按钮
    is_hover_back = btn_back_setup.collidepoint(mouse_pos)
    back_bg = create_gradient_surface(btn_back_setup.width, btn_back_setup.height,
        (70, 80, 100) if is_hover_back else (50, 60, 80),
        (50, 60, 80) if is_hover_back else (35, 45, 65), vertical=True)
    screen.blit(back_bg, (btn_back_setup.x, btn_back_setup.y))
    pygame.draw.rect(screen, WHITE if is_hover_back else (80, 90, 110), btn_back_setup, 2, border_radius=12)
    back_text = font_medium.render("返回", True, WHITE)
    screen.blit(back_text, back_text.get_rect(center=btn_back_setup.center))
    
    # 开始比赛按钮
    is_hover_enter = btn_enter_game.collidepoint(mouse_pos)
    if is_hover_enter:
        glow = pygame.Surface((btn_enter_game.width + 24, btn_enter_game.height + 24), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*GOLD_TEAM, 45), glow.get_rect(), border_radius=24)
        screen.blit(glow, (btn_enter_game.x - 12, btn_enter_game.y - 12))
    
    enter_bg = create_gradient_surface(btn_enter_game.width, btn_enter_game.height,
        (min(255, GOLD_TEAM[0]+40), min(255, GOLD_TEAM[1]+40), 20) if is_hover_enter else (40, 55, 85),
        GOLD_TEAM if is_hover_enter else (25, 40, 70), vertical=True)
    screen.blit(enter_bg, (btn_enter_game.x, btn_enter_game.y))
    pygame.draw.rect(screen, WHITE if is_hover_enter else GOLD_TEAM, btn_enter_game, 3 if is_hover_enter else 2, border_radius=16)
    
    t_enter = font_large.render("⚽ 开始比赛", True, WHITE)
    screen.blit(t_enter, t_enter.get_rect(center=btn_enter_game.center))


def draw_team_picker(screen, font_large, font_medium, font_small,
                     show_team_picker, team_pick_rects, team_logos, team_logos_real,
                     team_left_idx, team_right_idx, close_picker_btn, clear_pick_btn, custom_logo_btn):
    """绘制球队选择弹窗"""
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))
    
    pw, ph = fit_panel(760, 480)
    picker_rect = pygame.Rect(120, 70, pw, ph)
    picker_bg = create_gradient_surface(picker_rect.width, picker_rect.height, (25, 30, 50), (35, 45, 70), vertical=True)
    screen.blit(picker_bg, (picker_rect.x, picker_rect.y))
    pygame.draw.rect(screen, GOLD_TEAM, picker_rect, 3, border_radius=20)
    
    picker_title = font_large.render("🏆 选择豪门俱乐部", True, GOLD_TEAM)
    screen.blit(picker_title, picker_title.get_rect(center=(CENTER_X, 105)))
    
    # 说明文字
    hint_text = font_small.render("💡 将真实队徽PNG图片放入 assets/logos 文件夹即可显示真实队徽", True, SILVER_TEAM)
    screen.blit(hint_text, hint_text.get_rect(center=(CENTER_X, 140)))
    
    mouse_pos = pygame.mouse.get_pos()
    
    # 绘制球队列表
    for rect, idx in team_pick_rects:
        is_hover = rect.collidepoint(mouse_pos)
        is_selected = (show_team_picker == "left" and team_left_idx == idx) or \
                      (show_team_picker == "right" and team_right_idx == idx)
        
        team_color = TEAMS_DATA[idx]['color']
        
        if is_selected:
            sel_glow = pygame.Surface((rect.width + 12, rect.height + 12), pygame.SRCALPHA)
            pygame.draw.rect(sel_glow, (*GOLD_TEAM, 80), sel_glow.get_rect(), border_radius=14)
            screen.blit(sel_glow, (rect.x - 6, rect.y - 6))
        elif is_hover:
            hover_glow = pygame.Surface((rect.width + 8, rect.height + 8), pygame.SRCALPHA)
            pygame.draw.rect(hover_glow, (*team_color, 50), hover_glow.get_rect(), border_radius=12)
            screen.blit(hover_glow, (rect.x - 4, rect.y - 4))
        
        # 球队背景
        team_bg = create_gradient_surface(rect.width, rect.height,
            (min(255, team_color[0]+20), min(255, team_color[1]+20), min(255, team_color[2]+20)) if is_hover else (35, 40, 60),
            team_color if is_hover else (25, 30, 50), vertical=True)
        screen.blit(team_bg, (rect.x, rect.y))
        pygame.draw.rect(screen, GOLD_TEAM if is_selected else (team_color if is_hover else (80, 90, 110)), 
                         rect, 3 if is_selected else 1, border_radius=10)
        
        # 队徽
        if team_logos is not None and idx < len(team_logos):
            logo_surf = pygame.transform.scale(team_logos[idx], (70, 70))
            screen.blit(logo_surf, (rect.x + 10, rect.y + 5))
        
        # 球队名称
        name_surf = font_small.render(TEAMS_DATA[idx]['name'], True, WHITE)
        screen.blit(name_surf, name_surf.get_rect(center=(rect.centerx, rect.bottom - 12)))
    
    # 悬停球队属性预览（弹窗底部）
    hovered_idx = None
    for rect, idx in team_pick_rects:
        if rect.collidepoint(mouse_pos):
            hovered_idx = idx
            break
    if hovered_idx is not None and 'attributes' in TEAMS_DATA[hovered_idx]:
        preview_attrs = TEAMS_DATA[hovered_idx]['attributes']
        preview_color = TEAMS_DATA[hovered_idx]['color']
        preview_x = picker_rect.centerx
        preview_y = picker_rect.bottom - 75
        # 小雷达图
        draw_attribute_radar(screen, preview_x, preview_y, 28, preview_attrs, preview_color, font_small)
        # 球队名标签
        name_label = font_small.render(TEAMS_DATA[hovered_idx]['name'], True, GOLD_TEAM)
        screen.blit(name_label, name_label.get_rect(center=(preview_x, preview_y - 38)))

    # 关闭按钮
    is_hover_close = close_picker_btn.collidepoint(mouse_pos)
    pygame.draw.circle(screen, (200, 60, 60) if is_hover_close else (150, 50, 50), close_picker_btn.center, 20)
    pygame.draw.circle(screen, WHITE, close_picker_btn.center, 20, 2)
    close_x = font_medium.render("✕", True, WHITE)
    screen.blit(close_x, close_x.get_rect(center=close_picker_btn.center))
    
    # 清除选择按钮
    is_hover_clear = clear_pick_btn.collidepoint(mouse_pos)
    clear_bg = create_gradient_surface(180, 45,
        (80, 70, 70) if is_hover_clear else (60, 55, 55),
        (60, 55, 55) if is_hover_clear else (45, 40, 40), vertical=True)
    screen.blit(clear_bg, (clear_pick_btn.x, clear_pick_btn.y))
    pygame.draw.rect(screen, WHITE if is_hover_clear else (90, 80, 80), clear_pick_btn, 2, border_radius=10)
    clear_text = font_small.render("清除选择", True, WHITE)
    screen.blit(clear_text, clear_text.get_rect(center=clear_pick_btn.center))
    
    # 自定义队徽按钮
    is_hover_custom = custom_logo_btn.collidepoint(mouse_pos)
    custom_bg = create_gradient_surface(180, 45,
        (50, 100, 150) if is_hover_custom else (40, 80, 120),
        (40, 80, 120) if is_hover_custom else (30, 60, 100), vertical=True)
    screen.blit(custom_bg, (custom_logo_btn.x, custom_logo_btn.y))
    pygame.draw.rect(screen, WHITE if is_hover_custom else (60, 100, 160), custom_logo_btn, 2, border_radius=10)
    custom_text = font_small.render("🎨 自定义队徽", True, WHITE)
    screen.blit(custom_text, custom_text.get_rect(center=custom_logo_btn.center))


def draw_menu(screen, font_title, font_medium, font_small, btn_start, btn_mode, btn_training, btn_tutorial, btn_help, btn_save_load=None, btn_settings=None, btn_volume=None, menu_particles=None, skip_background=False, volume_expanded=False, slider_rects=None, slider_volumes=None):
    """绘制主菜单"""
    if not skip_background:
        # 多层渐变背景
        bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (5, 8, 18), (25, 35, 55), vertical=True)
        screen.blit(bg, (0, 0))

        # 添加动态背景装饰 - 多层光晕圆
        for radius, color, alpha in [(300, (0, 80, 150), 25), (240, (50, 30, 100), 20), (180, (0, 50, 100), 15)]:
            s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*color, alpha), (radius, radius), radius)
            screen.blit(s, (CENTER_X - radius, CENTER_Y - radius + 80))

        # 添加星星/闪光效果
        for i in range(5):
            x = 50 + i * 180
            draw_glow_circle(screen, x, 60 + (i % 3) * 30, 8, (255, 255, 255), 10)
            draw_glow_circle(screen, SCREEN_WIDTH - 50 - i * 150, 80 + (i % 2) * 40, 6, (200, 220, 255), 8)
    
    # 绘制菜单粒子（位置更新由 MenuState.update 负责，避免双重更新）
    for p in menu_particles:
        # 发光粒子效果
        glow = pygame.Surface((int(p['size'] * 4), int(p['size'] * 4)), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*p['color'], 50), (int(p['size'] * 2), int(p['size'] * 2)), int(p['size'] * 2))
        screen.blit(glow, (int(p['x'] - p['size'] * 2), int(p['y'] - p['size'] * 2)))
        pygame.draw.circle(screen, p['color'], (int(p['x']), int(p['y'])), int(p['size']))
    
    # 主标题带发光边框效果
    title_text = "⚽ 绿茵豪门：超级联赛 Pro ⚽"
    for dx, dy in [(-3,-3), (3,-3), (-3,3), (3,3), (-2,-2), (2,-2), (-2,2), (2,2)]:
        title_surf = font_title.render(title_text, True, (80, 60, 30))
        screen.blit(title_surf, title_surf.get_rect(center=(CENTER_X + dx, 100 + dy)))
    title_surf = font_title.render(title_text, True, GOLD_TEAM)
    screen.blit(title_surf, title_surf.get_rect(center=(CENTER_X, 100)))
    
    # 副标题
    subtitle = font_small.render("FOOTBALL SUPER LEAGUE PRO", True, (150, 160, 180))
    screen.blit(subtitle, subtitle.get_rect(center=(CENTER_X, 145)))
    
    # 装饰性分隔线
    pygame.draw.line(screen, (60, 80, 110), (CENTER_X - 200, 170), (CENTER_X + 200, 170), 2)
    pygame.draw.circle(screen, GOLD_TEAM, (CENTER_X - 200, 170), 4)
    pygame.draw.circle(screen, GOLD_TEAM, (CENTER_X + 200, 170), 4)
    
    mouse_pos = pygame.mouse.get_pos()
    
    # 按钮列表
    buttons = [
        (btn_start, "▶ 开始比赛", BLUE_TEAM),
        (btn_mode, "⚙️ 模式选择", PURPLE_NEON),
        (btn_training, "🏋️ 训练模式", GREEN_NEON),
        (btn_tutorial, "📖 新手教程", GREEN_NEON),
        (btn_help, "❓ 操作说明", ORANGE_NEON),
        (btn_save_load, "💾 加载存档", SILVER_TEAM),
    ]
    # 过滤掉为 None 的按钮（向后兼容旧调用）
    buttons = [(b, l, c) for b, l, c in buttons if b is not None]
    
    for btn, label, color in buttons:
        is_hover = btn.collidepoint(mouse_pos)
        
        # 按钮发光效果
        if is_hover:
            # 多层发光
            for i in range(3):
                glow = pygame.Surface((btn.width + 20 + i*8, btn.height + 12 + i*8), pygame.SRCALPHA)
                pygame.draw.rect(glow, (*color, 30 - i*10), glow.get_rect(), border_radius=18)
                screen.blit(glow, (btn.x - 10 - i*4, btn.y - 6 - i*4))
        
        # 按钮背景渐变
        btn_bg = create_gradient_surface(btn.width, btn.height,
            (min(255, color[0]+40), min(255, color[1]+40), min(255, color[2]+40)) if is_hover else (30, 40, 55),
            (min(255, color[0]+10), min(255, color[1]+10), min(255, color[2]+10)) if is_hover else (20, 30, 45), vertical=True)
        screen.blit(btn_bg, (btn.x, btn.y))
        
        # 按钮边框
        border_width = 3 if is_hover else 2
        border_color = WHITE if is_hover else color
        pygame.draw.rect(screen, border_color, btn, border_width, border_radius=15)
        
        # 按钮内发光线
        if is_hover:
            inner_glow = pygame.Surface((btn.width - 6, 4), pygame.SRCALPHA)
            inner_glow.fill((*color, 60))
            screen.blit(inner_glow, (btn.x + 3, btn.y + 8))
        
        # 按钮文字
        txt_surf = font_medium.render(label, True, WHITE)
        screen.blit(txt_surf, txt_surf.get_rect(center=btn.center))
    
    # 设置按钮 — 主菜单右上角小图标
    is_hover_settings = btn_settings.collidepoint(mouse_pos)
    if is_hover_settings:
        glow_s = pygame.Surface((btn_settings.width + 16, btn_settings.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow_s, (*SILVER_TEAM, 50), glow_s.get_rect(), border_radius=16)
        screen.blit(glow_s, (btn_settings.x - 8, btn_settings.y - 8))
    s_bg = create_gradient_surface(btn_settings.width, btn_settings.height,
        (min(255, SILVER_TEAM[0]+40), min(255, SILVER_TEAM[1]+40), min(255, SILVER_TEAM[2]+40)) if is_hover_settings else (30, 40, 55),
        SILVER_TEAM if is_hover_settings else (20, 30, 45), vertical=True)
    screen.blit(s_bg, (btn_settings.x, btn_settings.y))
    pygame.draw.rect(screen, WHITE if is_hover_settings else SILVER_TEAM, btn_settings,
                     3 if is_hover_settings else 2, border_radius=14)
    gear_text = font_medium.render("⚙", True, WHITE)
    screen.blit(gear_text, gear_text.get_rect(center=btn_settings.center))

    # 音量按钮 — 主菜单右上角（设置按钮下方）
    is_hover_vol = btn_volume.collidepoint(mouse_pos)
    if is_hover_vol:
        glow_v = pygame.Surface((btn_volume.width + 16, btn_volume.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow_v, (*GOLD_TEAM, 50), glow_v.get_rect(), border_radius=16)
        screen.blit(glow_v, (btn_volume.x - 8, btn_volume.y - 8))
    v_bg = create_gradient_surface(btn_volume.width, btn_volume.height,
        (min(255, GOLD_TEAM[0]+40), min(255, GOLD_TEAM[1]+40), min(255, GOLD_TEAM[2]+40)) if (is_hover_vol or volume_expanded) else (30, 40, 55),
        GOLD_TEAM if (is_hover_vol or volume_expanded) else (20, 30, 45), vertical=True)
    screen.blit(v_bg, (btn_volume.x, btn_volume.y))
    pygame.draw.rect(screen, WHITE if (is_hover_vol or volume_expanded) else GOLD_TEAM, btn_volume,
                     3 if (is_hover_vol or volume_expanded) else 2, border_radius=14)
    # 扬声器图标
    vol_icon = font_medium.render("🔊", True, WHITE)
    screen.blit(vol_icon, vol_icon.get_rect(center=btn_volume.center))

    # 音量面板（展开时显示）
    if volume_expanded and slider_rects is not None and slider_volumes is not None:
        panel_rect = pygame.Rect(SCREEN_WIDTH - 320, 72, 300, 140)
        # 面板背景
        panel_bg = pygame.Surface((panel_rect.width, panel_rect.height), pygame.SRCALPHA)
        panel_bg.fill((15, 20, 35, 235))
        pygame.draw.rect(panel_bg, (*GOLD_TEAM, 100), panel_bg.get_rect(), 2, border_radius=12)
        screen.blit(panel_bg, (panel_rect.x, panel_rect.y))

        # 面板标题
        panel_title = font_small.render("🔊 音量控制", True, GOLD_TEAM)
        screen.blit(panel_title, (panel_rect.x + 15, panel_rect.y + 8))

        slider_labels = [('BGM', GOLD_TEAM), ('SFX', SILVER_TEAM), ('主音量', (150, 160, 180))]
        for i, (rect, (label, label_color)) in enumerate(zip(slider_rects, slider_labels)):
            vol = slider_volumes[i]
            # 标签
            lbl = font_small.render(label, True, label_color)
            screen.blit(lbl, (rect.x - 55, rect.y - 3))

            # 轨道背景
            track_rect = pygame.Rect(rect.x, rect.y + rect.height // 2 - 2, rect.width, 4)
            pygame.draw.rect(screen, (40, 45, 55), track_rect, border_radius=2)

            # 已填充部分
            filled_w = int(rect.width * vol)
            if filled_w > 0:
                fill_color = (60, 140, 220) if label == '主音量' else (
                    GOLD_TEAM if label == 'BGM' else SILVER_TEAM)
                fill_rect = pygame.Rect(rect.x, rect.y + rect.height // 2 - 2, filled_w, 4)
                pygame.draw.rect(screen, fill_color, fill_rect, border_radius=2)

            # 旋钮
            knob_x = rect.x + filled_w
            knob_y = rect.y + rect.height // 2
            knob_radius = 8
            # 发光
            glow = pygame.Surface((knob_radius * 4, knob_radius * 4), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*fill_color, 40), (knob_radius * 2, knob_radius * 2), knob_radius * 2)
            screen.blit(glow, (knob_x - knob_radius * 2, knob_y - knob_radius * 2))
            # 主体
            pygame.draw.circle(screen, WHITE, (knob_x, knob_y), knob_radius)
            pygame.draw.circle(screen, fill_color, (knob_x, knob_y), knob_radius - 2)

            # 百分比数字
            pct = font_small.render(f"{int(vol * 100)}%", True, (180, 190, 200))
            screen.blit(pct, (rect.right + 10, rect.y - 5))

    # 底部版权信息
    ver = font_small.render("© 2024 Football Super League | v3.0", True, (80, 90, 110))
    screen.blit(ver, ver.get_rect(bottomright=(SCREEN_WIDTH - 20, SCREEN_HEIGHT - 15)))


def calculate_player_rating(player):
    """计算球员评分"""
    stats = player.stats
    rating = 50.0  # 基础分
    
    # 进球加成（最重要）
    rating += stats['goals'] * 15.0
    
    # 射门效率加成
    if stats['shots_total'] > 0:
        shot_efficiency = stats['shots_on_goal'] / stats['shots_total']
        rating += shot_efficiency * 10.0
    
    # 铲球成功率加成
    if stats['tackles_attempted'] > 0:
        tackle_rate = stats['tackles_successful'] / stats['tackles_attempted']
        rating += tackle_rate * 8.0
    
    # 射门次数适中加成（3-8次最佳）
    if 3 <= stats['shots_total'] <= 8:
        rating += 5.0
    elif stats['shots_total'] > 8:
        rating += 2.0
    
    # 奖励：成功进球且有射门
    if stats['goals'] > 0 and stats['shots_total'] > 0:
        rating += 7.0
    
    return min(100.0, max(0.0, rating))


def get_rating_grade(rating):
    """根据评分返回等级和颜色"""
    if rating >= 90:
        return "SSS", GOLD_TEAM
    elif rating >= 80:
        return "S", (255, 200, 0)
    elif rating >= 70:
        return "A", GREEN_NEON
    elif rating >= 60:
        return "B", BLUE_TEAM
    elif rating >= 50:
        return "C", SILVER_TEAM
    elif rating >= 40:
        return "D", ORANGE_NEON
    else:
        return "E", RED_TEAM


def draw_stats_screen(screen, font_large, font_medium, font_small,
                     player1, player2, score_left, score_right,
                     team_name_left, team_name_right,
                     color_left, color_right,
                     team_left_idx=None, team_right_idx=None, team_logos=None,
                     possession_time=None, btn_back=None, two_player=False):
    """绘制比赛结算画面"""
    # 半透明遮罩
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))
    
    # 主面板（自动适配较小分辨率）
    panel_w, panel_h = fit_panel(850, 520)
    panel_x = CENTER_X - panel_w // 2
    panel_y = CENTER_Y - panel_h // 2
    
    panel_bg = create_gradient_surface(panel_w, panel_h, (15, 20, 40, 245), (30, 40, 60, 245), vertical=True)
    screen.blit(panel_bg, (panel_x, panel_y))
    pygame.draw.rect(screen, GOLD_TEAM, (panel_x, panel_y, panel_w, panel_h), 3, border_radius=20)
    
    # 标题
    title = font_large.render("📊 比赛报告", True, GOLD_TEAM)
    screen.blit(title, title.get_rect(center=(CENTER_X, panel_y + 35)))
    
    # 比分显示
    score_font, _ = get_safe_font("Impact", 52)
    score_text = f"{score_left} : {score_right}"
    score_surf = score_font.render(score_text, True, WHITE)
    screen.blit(score_surf, score_surf.get_rect(center=(CENTER_X, panel_y + 100)))
    
    # 比分结果
    if score_left > score_right:
        result_left = f"{team_name_left} 胜"
        result_right = f"{team_name_right} 负"
        result_color_l, result_color_r = GREEN_NEON, RED_TEAM
    elif score_right > score_left:
        result_left = f"{team_name_left} 负"
        result_right = f"{team_name_right} 胜"
        result_color_l, result_color_r = RED_TEAM, GREEN_NEON
    else:
        result_left = f"{team_name_left} 平"
        result_right = f"{team_name_right} 平"
        result_color_l = result_color_r = YELLOW_NEON
    
    # 左侧球队信息
    logo_size = 55
    left_x = panel_x + 60
    logo_y = panel_y + 150
    
    # 左侧队徽
    if team_left_idx is not None and team_logos is not None:
        logo_l = pygame.transform.scale(team_logos[team_left_idx], (logo_size, logo_size))
        screen.blit(logo_l, (left_x, logo_y))
    else:
        pygame.draw.circle(screen, color_left, (left_x + logo_size//2, logo_y + logo_size//2), logo_size//2)
        pygame.draw.circle(screen, WHITE, (left_x + logo_size//2, logo_y + logo_size//2), logo_size//2, 2)
    
    # 左侧队名
    name_l_surf = font_medium.render(team_name_left, True, WHITE)
    screen.blit(name_l_surf, (left_x + logo_size + 10, logo_y + 10))
    
    # 左侧评分
    rating_l = calculate_player_rating(player1)
    grade_l, grade_color_l = get_rating_grade(rating_l)
    grade_l_surf = font_large.render(grade_l, True, grade_color_l)
    screen.blit(grade_l_surf, (left_x + logo_size + 10, logo_y + 40))
    rating_l_surf = font_small.render(f"评分: {rating_l:.1f}", True, SILVER_TEAM)
    screen.blit(rating_l_surf, (left_x + logo_size + grade_l_surf.get_width() + 15, logo_y + 48))
    
    # 右侧球队信息
    right_x = panel_x + panel_w - 60 - logo_size
    logo_r_y = logo_y
    
    # 右侧队徽
    if team_right_idx is not None and team_logos is not None:
        logo_r = pygame.transform.scale(team_logos[team_right_idx], (logo_size, logo_size))
        screen.blit(logo_r, (right_x, logo_r_y))
    else:
        pygame.draw.circle(screen, color_right, (right_x + logo_size//2, logo_r_y + logo_size//2), logo_size//2)
        pygame.draw.circle(screen, WHITE, (right_x + logo_size//2, logo_r_y + logo_size//2), logo_size//2, 2)
    
    # 右侧队名
    name_r_surf = font_medium.render(team_name_right, True, WHITE)
    name_r_rect = name_r_surf.get_rect(right=right_x - 10)
    name_r_rect.y = logo_r_y + 10
    screen.blit(name_r_surf, name_r_rect)
    
    # 右侧评分
    rating_r = calculate_player_rating(player2)
    grade_r, grade_color_r = get_rating_grade(rating_r)
    grade_r_surf = font_large.render(grade_r, True, grade_color_r)
    grade_r_rect = grade_r_surf.get_rect(right=right_x - 10)
    grade_r_rect.y = logo_r_y + 40
    screen.blit(grade_r_surf, grade_r_rect)
    rating_r_surf = font_small.render(f"评分: {rating_r:.1f}", True, SILVER_TEAM)
    screen.blit(rating_r_surf, (grade_r_rect.right - rating_r_surf.get_width() - 15, logo_r_y + 48))

    # ---- 球员属性雷达图 ----
    radar_radius = 55
    radar_y = logo_y + logo_size + 80
    # 左侧球员雷达图
    if hasattr(player1, 'attributes') and player1.attributes:
        draw_attribute_radar(screen, left_x + logo_size // 2, radar_y,
                            radar_radius, player1.attributes, color_left, font_small)
    # 右侧球员雷达图
    if hasattr(player2, 'attributes') and player2.attributes:
        draw_attribute_radar(screen, right_x + logo_size // 2, radar_y,
                            radar_radius, player2.attributes, color_right, font_small)

    # 雷达图下方的属性标签
    radar_label_y = radar_y + radar_radius + 22
    rl_surf = font_small.render("六维属性", True, (120, 130, 150))
    screen.blit(rl_surf, rl_surf.get_rect(center=(left_x + logo_size // 2, radar_label_y)))
    rr_surf = font_small.render("六维属性", True, (120, 130, 150))
    screen.blit(rr_surf, rr_surf.get_rect(center=(right_x + logo_size // 2, radar_label_y)))

    # 分割线（放在雷达图下方）
    divider_y = radar_label_y + 18
    pygame.draw.line(screen, (80, 100, 140), (panel_x + 30, divider_y),
                    (panel_x + panel_w - 30, divider_y), 2)
    
    # 统计数据面板（放在雷达图下方）
    stats_y = divider_y + 12
    
    # 计算控球率
    total_possession = (possession_time[0] if possession_time else 0) + (possession_time[1] if possession_time else 0)
    possession_l = (possession_time[0] / total_possession * 100) if total_possession > 0 else 50
    possession_r = 100 - possession_l
    
    # 统计数据
    stats_data = [
        ("控球率", f"{possession_l:.0f}%", f"{possession_r:.0f}%", YELLOW_NEON),
        ("射门", str(player1.stats['shots_total']), str(player2.stats['shots_total']), BLUE_TEAM),
        ("射正", str(player1.stats['shots_on_goal']), str(player2.stats['shots_on_goal']), GREEN_NEON),
        ("进球", str(player1.stats['goals']), str(player2.stats['goals']), GOLD_TEAM),
        ("铲球", f"{player1.stats['tackles_successful']}/{player1.stats['tackles_attempted']}", 
         f"{player2.stats['tackles_successful']}/{player2.stats['tackles_attempted']}", PURPLE_NEON),
    ]
    
    for i, (label, val_l, val_r, color) in enumerate(stats_data):
        row_y = stats_y + i * 40
        
        # 标签
        label_surf = font_small.render(label, True, SILVER_TEAM)
        screen.blit(label_surf, label_surf.get_rect(center=(CENTER_X, row_y + 15)))
        
        # 左侧数值
        val_l_surf = font_small.render(val_l, True, WHITE)
        screen.blit(val_l_surf, (CENTER_X - 150, row_y))
        
        # 中间分隔
        pygame.draw.line(screen, (60, 80, 120), (CENTER_X - 60, row_y + 5), (CENTER_X + 60, row_y + 5), 1)
        
        # 右侧数值
        val_r_surf = font_small.render(val_r, True, WHITE)
        val_r_rect = val_r_surf.get_rect(right=CENTER_X + 150)
        screen.blit(val_r_surf, val_r_rect)
    
    # 底部按钮
    btn_w, btn_h = 180, 45
    btn_y = panel_y + panel_h - 70
    btn_spacing = 20
    
    # 返回主菜单按钮
    btn_menu = pygame.Rect(CENTER_X - btn_w - btn_spacing//2, btn_y, btn_w, btn_h)
    mouse_pos = pygame.mouse.get_pos()
    is_hover_menu = btn_menu.collidepoint(mouse_pos)
    
    if is_hover_menu:
        glow = pygame.Surface((btn_w + 12, btn_h + 12), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*RED_TEAM, 50), glow.get_rect(), border_radius=14)
        screen.blit(glow, (btn_menu.x - 6, btn_menu.y - 6))
    
    btn_bg = create_gradient_surface(btn_w, btn_h,
        (min(255, RED_TEAM[0]+30), min(255, RED_TEAM[1]+30), min(255, RED_TEAM[2]+30)) if is_hover_menu else (45, 55, 75),
        RED_TEAM if is_hover_menu else (30, 40, 60), vertical=True)
    screen.blit(btn_bg, (btn_menu.x, btn_menu.y))
    pygame.draw.rect(screen, WHITE if is_hover_menu else RED_TEAM, btn_menu, 2, border_radius=10)
    menu_txt = font_medium.render("返回主菜单", True, WHITE)
    screen.blit(menu_txt, menu_txt.get_rect(center=btn_menu.center))
    
    # 重新开始按钮
    btn_restart = pygame.Rect(CENTER_X + btn_spacing//2, btn_y, btn_w, btn_h)
    is_hover_restart = btn_restart.collidepoint(mouse_pos)
    
    if is_hover_restart:
        glow = pygame.Surface((btn_w + 12, btn_h + 12), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*GREEN_NEON, 50), glow.get_rect(), border_radius=14)
        screen.blit(glow, (btn_restart.x - 6, btn_restart.y - 6))
    
    btn_bg = create_gradient_surface(btn_w, btn_h,
        (min(255, GREEN_NEON[0]+30), min(255, GREEN_NEON[1]+30), min(255, GREEN_NEON[2]+30)) if is_hover_restart else (45, 55, 75),
        GREEN_NEON if is_hover_restart else (30, 40, 60), vertical=True)
    screen.blit(btn_bg, (btn_restart.x, btn_restart.y))
    pygame.draw.rect(screen, WHITE if is_hover_restart else GREEN_NEON, btn_restart, 2, border_radius=10)
    restart_txt = font_medium.render("再来一局", True, WHITE)
    screen.blit(restart_txt, restart_txt.get_rect(center=btn_restart.center))
    
    # 提示信息
    hint = font_small.render("按 [R] 快速重开  |  按 [ESC] 返回主菜单", True, (100, 110, 130))
    screen.blit(hint, hint.get_rect(center=(CENTER_X, panel_y + panel_h - 20)))
    
    # 底部装饰线
    pygame.draw.line(screen, (60, 80, 100), (20, SCREEN_HEIGHT - 50), (SCREEN_WIDTH - 20, SCREEN_HEIGHT - 50), 1)

    # 返回按钮 rects 供事件处理使用
    return btn_menu, btn_restart


# ============================================================
#  设置页面绘制
# ============================================================

# 分辨率选项
_RESOLUTIONS = [(800, 500), (1000, 620), (1200, 744)]

# 控制显示顺序
_ACTION_ORDER = [
    ("up", "移动上"), ("down", "移动下"), ("left", "移动左"), ("right", "移动右"),
    ("kick", "射门/传球"), ("sprint", "冲刺"), ("tackle", "铲球"),
    ("pass_short", "短传"), ("pass_long", "长传"), ("pass_through", "直塞"),
]


def _key_display_name(key_code):
    """将 pygame 按键常量转为可读名称"""
    name = pygame.key.name(key_code)
    if name is None:
        return "???"
    # 特殊处理 numpad 键
    name_map = {
        "[0]": "Numpad 0", "[.]": "Numpad .", "[-]": "Numpad -",
        "enter": "Numpad Enter",
    }
    if name in name_map:
        return name_map[name]
    # 首字母大写
    parts = name.split()
    return " ".join(p.capitalize() for p in parts)


def _draw_tab_button(screen, font, rect, label, is_active, is_hover):
    """绘制单个标签按钮"""
    if is_active:
        bg_top = (60, 80, 120)
        bg_bot = (35, 50, 80)
        border_color = GOLD_TEAM
        border_width = 3
        text_color = WHITE
    else:
        bg_top = (35, 42, 58) if is_hover else (28, 32, 45)
        bg_bot = (25, 30, 42) if is_hover else (20, 25, 38)
        border_color = WHITE if is_hover else (60, 70, 90)
        border_width = 2
        text_color = WHITE if is_hover else SILVER_TEAM

    if is_hover and not is_active:
        glow = pygame.Surface((rect.width + 12, rect.height + 12), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*SILVER_TEAM, 30), glow.get_rect(), border_radius=14)
        screen.blit(glow, (rect.x - 6, rect.y - 6))

    bg = create_gradient_surface(rect.width, rect.height, bg_top, bg_bot, vertical=True)
    screen.blit(bg, (rect.x, rect.y))
    pygame.draw.rect(screen, border_color, rect, border_width, border_radius=10)
    txt = font.render(label, True, text_color)
    screen.blit(txt, txt.get_rect(center=rect.center))


def _draw_settings_slider(screen, font_small, rect, volume, label, fill_color):
    """绘制单个音量滑块（轨道 + 旋钮 + 标签 + 百分比）"""
    # 标签
    lbl = font_small.render(label, True, fill_color)
    screen.blit(lbl, (rect.x - 55, rect.y - 8))

    # 轨道背景
    track_rect = pygame.Rect(rect.x, rect.y + rect.height // 2 - 2, rect.width, 4)
    pygame.draw.rect(screen, (40, 45, 55), track_rect, border_radius=2)

    # 已填充部分
    filled_w = int(rect.width * volume)
    if filled_w > 0:
        fill_rect = pygame.Rect(rect.x, rect.y + rect.height // 2 - 2, filled_w, 4)
        pygame.draw.rect(screen, fill_color, fill_rect, border_radius=2)

    # 旋钮
    knob_x = rect.x + filled_w
    knob_y = rect.y + rect.height // 2
    knob_radius = 8
    glow = pygame.Surface((knob_radius * 4, knob_radius * 4), pygame.SRCALPHA)
    pygame.draw.circle(glow, (*fill_color, 40), (knob_radius * 2, knob_radius * 2), knob_radius * 2)
    screen.blit(glow, (knob_x - knob_radius * 2, knob_y - knob_radius * 2))
    pygame.draw.circle(screen, WHITE, (knob_x, knob_y), knob_radius)
    pygame.draw.circle(screen, fill_color, (knob_x, knob_y), knob_radius - 2)

    # 百分比
    pct = font_small.render(f"{int(volume * 100)}%", True, (180, 190, 200))
    screen.blit(pct, (rect.right + 10, rect.y - 8))


def _draw_sound_tab(screen, font_medium, font_small, btn_toggle, sound_enabled,
                    slider_master, slider_bgm, slider_sfx, slider_volumes):
    """绘制声音标签页内容"""
    panel_x, panel_y = 80, 130

    # 标题
    title = font_medium.render("🔊 音量设置", True, WHITE)
    screen.blit(title, title.get_rect(center=(CENTER_X, panel_y + 35)))

    # 音效开关按钮
    mouse_pos = pygame.mouse.get_pos()
    is_hover = btn_toggle.collidepoint(mouse_pos)
    toggle_color = GREEN_NEON if sound_enabled else RED_TEAM
    toggle_label = "🔊 音效已开启" if sound_enabled else "🔇 音效已关闭"

    if is_hover:
        glow = pygame.Surface((btn_toggle.width + 16, btn_toggle.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*toggle_color, 50), glow.get_rect(), border_radius=16)
        screen.blit(glow, (btn_toggle.x - 8, btn_toggle.y - 8))

    btn_bg = create_gradient_surface(btn_toggle.width, btn_toggle.height,
        (min(255, toggle_color[0]+30), min(255, toggle_color[1]+30), min(255, toggle_color[2]+30)) if is_hover else (35, 45, 65),
        toggle_color if is_hover else (25, 35, 55), vertical=True)
    screen.blit(btn_bg, (btn_toggle.x, btn_toggle.y))
    pygame.draw.rect(screen, WHITE if is_hover else toggle_color, btn_toggle, 3 if is_hover else 2, border_radius=12)
    txt = font_small.render(toggle_label, True, WHITE)
    screen.blit(txt, txt.get_rect(center=btn_toggle.center))

    # 音量滑块
    master_vol, bgm_vol, sfx_vol = slider_volumes
    _draw_settings_slider(screen, font_small, slider_master, master_vol, "MASTER", (60, 140, 220))
    _draw_settings_slider(screen, font_small, slider_bgm, bgm_vol, "BGM", GOLD_TEAM)
    _draw_settings_slider(screen, font_small, slider_sfx, sfx_vol, "SFX", SILVER_TEAM)


def _draw_display_tab(screen, font_medium, font_small, resolution_rects, current_w, current_h):
    """绘制显示标签页内容"""
    panel_x, panel_y = 80, 130

    title = font_medium.render("🖥️ 显示设置", True, WHITE)
    screen.blit(title, title.get_rect(center=(CENTER_X, panel_y + 35)))

    mouse_pos = pygame.mouse.get_pos()

    for rect, rw, rh in resolution_rects:
        is_selected = (rw == current_w and rh == current_h)
        is_hover = rect.collidepoint(mouse_pos)

        # 卡片背景
        card_bg = create_gradient_surface(rect.width, rect.height,
            (45, 60, 90) if is_hover else (35, 45, 70),
            (30, 40, 60) if is_hover else (22, 30, 50), vertical=True)
        screen.blit(card_bg, (rect.x, rect.y))

        bc = GOLD_TEAM if is_selected else (WHITE if is_hover else (60, 70, 90))
        bw = 3 if is_selected else (2 if is_hover else 1)
        pygame.draw.rect(screen, bc, rect, bw, border_radius=12)

        # 分辨率文字
        res_label = font_medium.render(f"{rw} × {rh}", True, WHITE if is_selected else SILVER_TEAM)
        screen.blit(res_label, res_label.get_rect(center=(rect.centerx, rect.centery - 12)))

        # 宽高比预览小矩形
        preview_w = min(120, rect.width - 40)
        aspect = rh / rw
        preview_h = int(preview_w * aspect)
        preview_x = rect.centerx - preview_w // 2
        preview_y = rect.centery + 15
        preview_bg = create_gradient_surface(preview_w, preview_h, (30, 50, 80), (40, 60, 100), vertical=True)
        screen.blit(preview_bg, (preview_x, preview_y))
        pygame.draw.rect(screen, (80, 100, 130), (preview_x, preview_y, preview_w, preview_h), 1, border_radius=4)

        # 选中标记
        if is_selected:
            check = font_medium.render("✓", True, GOLD_TEAM)
            screen.blit(check, (rect.right - 25, rect.top + 5))

    # 警告文字
    warning = font_small.render("⚠️ 分辨率修改将在重新启动游戏后生效", True, ORANGE_NEON)
    screen.blit(warning, warning.get_rect(center=(CENTER_X, 370)))

    # 当前分辨率
    current_text = font_small.render(f"当前: {current_w} × {current_h}", True, SILVER_TEAM)
    screen.blit(current_text, current_text.get_rect(center=(CENTER_X, 395)))


def _draw_controls_tab(screen, font_medium, font_small, p1_controls, p2_controls):
    """绘制控制标签页内容（只读按键绑定显示）"""
    panel_x, panel_y = 80, 130

    title = font_medium.render("🎮 按键绑定", True, WHITE)
    screen.blit(title, title.get_rect(center=(CENTER_X, panel_y + 35)))

    hint = font_small.render("（只读显示，键位修改功能即将推出）", True, SILVER_TEAM)
    screen.blit(hint, hint.get_rect(center=(CENTER_X, panel_y + 62)))

    # 双列表格
    col_left_x = 200
    col_right_x = 600
    header_y = panel_y + 90

    # P1 表头
    p1_header = font_small.render("[ Player 1 ]", True, BLUE_TEAM)
    screen.blit(p1_header, p1_header.get_rect(center=(col_left_x + 100, header_y)))

    # P2 表头
    p2_header = font_small.render("[ Player 2 ]", True, RED_TEAM)
    screen.blit(p2_header, p2_header.get_rect(center=(col_right_x + 100, header_y)))

    # 表头分隔线
    line_y = header_y + 18
    pygame.draw.line(screen, (60, 80, 110), (col_left_x - 80, line_y), (col_left_x + 280, line_y), 1)
    pygame.draw.line(screen, (60, 80, 110), (col_right_x - 80, line_y), (col_right_x + 280, line_y), 1)

    row_h = 28
    start_y = line_y + 8

    for i, (action_key, action_name) in enumerate(_ACTION_ORDER):
        row_y = start_y + i * row_h

        # P1 键名
        p1_key = p1_controls.get(action_key, 0)
        p1_name = _key_display_name(p1_key)
        p1_action = font_small.render(action_name, True, SILVER_TEAM)
        screen.blit(p1_action, (col_left_x - 50, row_y + 4))
        p1_key_surf = font_small.render(p1_name, True, WHITE)
        screen.blit(p1_key_surf, (col_left_x + 130, row_y + 4))

        # P2 键名
        p2_key = p2_controls.get(action_key, 0)
        p2_name = _key_display_name(p2_key)
        p2_action = font_small.render(action_name, True, SILVER_TEAM)
        screen.blit(p2_action, (col_right_x - 50, row_y + 4))
        p2_key_surf = font_small.render(p2_name, True, WHITE)
        screen.blit(p2_key_surf, (col_right_x + 130, row_y + 4))


def draw_settings_screen(screen, font_large, font_medium, font_small,
                         active_tab, tab_rects,
                         btn_back,
                         btn_sound_toggle, sound_enabled,
                         slider_master, slider_bgm, slider_sfx, slider_volumes,
                         resolution_rects, current_w, current_h,
                         p1_controls, p2_controls):
    """绘制设置页面"""
    # 背景
    bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (5, 8, 20), (20, 30, 55), vertical=True)
    screen.blit(bg, (0, 0))

    # 标题
    title = font_large.render("⚙️ 游戏设置", True, GOLD_TEAM)
    screen.blit(title, title.get_rect(center=(CENTER_X, 42)))

    mouse_pos = pygame.mouse.get_pos()

    # 标签按钮行
    tab_labels = [
        ("sound", "🔊 声音"),
        ("display", "🖥️ 显示"),
        ("controls", "🎮 控制"),
    ]
    for tab_name, tab_label in tab_labels:
        rect = tab_rects[tab_name]
        is_active = (active_tab == tab_name)
        is_hover = rect.collidepoint(mouse_pos)
        _draw_tab_button(screen, font_small, rect, tab_label, is_active, is_hover)

    # 内容面板（自动适配较小分辨率）
    pw, ph = fit_panel(840, 440)
    panel_rect = pygame.Rect(80, 130, pw, ph)
    panel_bg = pygame.Surface((panel_rect.width, panel_rect.height), pygame.SRCALPHA)
    panel_bg.fill((20, 25, 40, 230))
    screen.blit(panel_bg, (panel_rect.x, panel_rect.y))
    pygame.draw.rect(screen, (60, 80, 120), panel_rect, 2, border_radius=16)

    # 标签页内容
    if active_tab == "sound":
        _draw_sound_tab(screen, font_medium, font_small,
                        btn_sound_toggle, sound_enabled,
                        slider_master, slider_bgm, slider_sfx, slider_volumes)
    elif active_tab == "display":
        _draw_display_tab(screen, font_medium, font_small,
                          resolution_rects, current_w, current_h)
    elif active_tab == "controls":
        _draw_controls_tab(screen, font_medium, font_small,
                           p1_controls, p2_controls)

    # 返回按钮
    is_hover_back = btn_back.collidepoint(mouse_pos)
    if is_hover_back:
        glow = pygame.Surface((btn_back.width + 16, btn_back.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*BLUE_TEAM, 50), glow.get_rect(), border_radius=18)
        screen.blit(glow, (btn_back.x - 8, btn_back.y - 8))
    back_bg = create_gradient_surface(btn_back.width, btn_back.height,
        (min(255, BLUE_TEAM[0]+30), min(255, BLUE_TEAM[1]+30), min(255, BLUE_TEAM[2]+30)) if is_hover_back else (50, 60, 80),
        BLUE_TEAM if is_hover_back else (35, 45, 65), vertical=True)
    screen.blit(back_bg, (btn_back.x, btn_back.y))
    pygame.draw.rect(screen, WHITE if is_hover_back else BLUE_TEAM, btn_back, 2, border_radius=12)
    t = font_medium.render("← 返回", True, WHITE)
    screen.blit(t, t.get_rect(center=btn_back.center))


# ============================================================
#  球员属性雷达图
# ============================================================

def draw_attribute_radar(screen, center_x, center_y, radius, attributes, color, font_small):
    """绘制六维属性雷达图（蛛网图）

    Args:
        screen: pygame surface
        center_x, center_y: 雷达图中心坐标
        radius: 最大半径
        attributes: dict with keys 'speed','shoot','pass','dribble','stamina','defense' (0-100)
        color: 填充颜色 (R,G,B)
        font_small: 标签字体
    """
    axes = [
        ('speed', '速度', 90),       # (key, label, angle_degrees from top)
        ('shoot', '射门', 150),
        ('pass', '传球', 210),
        ('dribble', '盘带', 270),
        ('stamina', '体力', 330),
        ('defense', '防守', 30),
    ]

    n = len(axes)
    points = []

    # 计算六个顶点的坐标
    for key, label, angle_deg in axes:
        val = attributes.get(key, 50) / 100.0
        angle = math.radians(angle_deg - 90)  # -90 so 90° points up
        r = radius * val
        px = center_x + math.cos(angle) * r
        py = center_y + math.sin(angle) * r
        points.append((px, py, key, label, angle, val))

    # ---- 绘制背景网格 ----
    grid_levels = [0.25, 0.5, 0.75, 1.0]
    grid_colors = [
        (40, 50, 70, 60),
        (50, 60, 85, 80),
        (60, 70, 100, 100),
        (80, 90, 130, 140),
    ]
    for level, gcol in zip(grid_levels, grid_colors):
        grid_pts = []
        for key, label, angle_deg in axes:
            angle = math.radians(angle_deg - 90)
            r = radius * level
            grid_pts.append((center_x + math.cos(angle) * r,
                           center_y + math.sin(angle) * r))
        if len(grid_pts) >= 3:
            s = pygame.Surface((radius * 2 + 20, radius * 2 + 20), pygame.SRCALPHA)
            offset_x = center_x - radius - 10
            offset_y = center_y - radius - 10
            adj_pts = [(x - offset_x, y - offset_y) for x, y in grid_pts]
            pygame.draw.polygon(s, gcol, adj_pts)
            # 用线段逼近多边形边框
            for i in range(len(adj_pts)):
                pygame.draw.line(s, (*gcol[:3], min(255, gcol[3] + 40)),
                               adj_pts[i], adj_pts[(i + 1) % len(adj_pts)], 1)
            screen.blit(s, (offset_x, offset_y))

    # ---- 绘制轴线 ----
    for key, label, angle_deg in axes:
        angle = math.radians(angle_deg - 90)
        ex = center_x + math.cos(angle) * radius
        ey = center_y + math.sin(angle) * radius
        # 使用不带 alpha 的暗色绘制轴线（避免 RGBA 直接绘制到普通屏幕）
        pygame.draw.line(screen, (50, 60, 80), (center_x, center_y), (ex, ey), 1)

        # 轴标签
        label_surf = font_small.render(label, True, SILVER_TEAM)
        label_r = label_surf.get_rect(center=(ex + math.cos(angle) * 20,
                                               ey + math.sin(angle) * 20))
        screen.blit(label_surf, label_r)

        # 刻度标记 (0, 25, 50, 75, 100)
        for pct in [0.25, 0.5, 0.75, 1.0]:
            tx = center_x + math.cos(angle) * radius * pct
            ty = center_y + math.sin(angle) * radius * pct
            # 小刻度点
            s = pygame.Surface((4, 4), pygame.SRCALPHA)
            s.fill((80, 90, 110, 80))
            screen.blit(s, (tx - 2, ty - 2))

    # ---- 绘制数据多边形 ----
    data_pts = [(px, py) for px, py, _, _, _, _ in points]
    if len(data_pts) >= 3:
        poly_surf = pygame.Surface((radius * 2 + 20, radius * 2 + 20), pygame.SRCALPHA)
        offset_x = center_x - radius - 10
        offset_y = center_y - radius - 10
        adj_pts = [(x - offset_x, y - offset_y) for x, y in data_pts]

        # 半透明填充
        pygame.draw.polygon(poly_surf, (*color, 80), adj_pts)
        # 边框
        for i in range(len(adj_pts)):
            pygame.draw.line(poly_surf, (*color, 220),
                           adj_pts[i], adj_pts[(i + 1) % len(adj_pts)], 2)
        screen.blit(poly_surf, (offset_x, offset_y))

    # ---- 绘制数据点 ----
    for px, py, _, _, _, _ in points:
        draw_glow_circle(screen, int(px), int(py), 3, color, 8)

    # ---- 中心点 ----
    pygame.draw.circle(screen, (100, 110, 130), (center_x, center_y), 4)

    # ---- 数值标注 ----
    for px, py, key, label, angle, val in points:
        val_text = font_small.render(str(int(val * 100)), True, WHITE)
        # 标注位置：数据点外侧
        tx = px + math.cos(angle) * 14
        ty = py + math.sin(angle) * 14
        screen.blit(val_text, val_text.get_rect(center=(tx, ty)))


# ============================================================
#  锦标赛 UI
# ============================================================

def draw_tournament_bracket(screen, font_large, font_medium, font_small, tournament, team_logos, player_team_name, player_color):
    """绘制锦标赛对阵表"""
    bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (5, 8, 18), (20, 28, 48), vertical=True)
    screen.blit(bg, (0, 0))

    title = font_large.render("🏆 锦标赛 · " + tournament.get_match_status_text(), True, GOLD_TEAM)
    screen.blit(title, title.get_rect(center=(CENTER_X, 50)))

    mouse_pos = pygame.mouse.get_pos()
    teams = tournament.teams
    bracket = tournament.bracket
    match_results = tournament.match_results
    player_idx = tournament.player_team_idx

    round_results = {0: {}, 1: {}, 2: {}}
    for r in match_results:
        rnd = r["round"]
        t1, t2 = r["team1_idx"], r["team2_idx"]
        round_results[rnd][(min(t1, t2), max(t1, t2))] = r

    team_y_start = 120
    team_spacing = 55
    for i, team in enumerate(teams):
        y = team_y_start + i * team_spacing
        is_player = (i == player_idx)
        color = team.get("color", WHITE)
        bar = pygame.Surface((140, 45), pygame.SRCALPHA)
        bar.fill((*color, 60 if not is_player else 100))
        screen.blit(bar, (40, y))
        pygame.draw.rect(screen, GOLD_TEAM if is_player else color, (40, y, 140, 45), 2 if is_player else 1, border_radius=8)
        logo_idx = tournament.get_team_logo_idx(i)
        if logo_idx is not None and team_logos and 0 <= logo_idx < len(team_logos):
            logo = pygame.transform.scale(team_logos[logo_idx], (32, 32))
            screen.blit(logo, (48, y + 6))
        else:
            pygame.draw.circle(screen, color, (64, y + 22), 14)
        name_text = font_small.render(team["name"][:4], True, WHITE)
        screen.blit(name_text, (88, y + 14))

    if tournament.round <= 2 and bracket:
        panel = create_gradient_surface(420, 320, (20, 25, 45, 240), (35, 45, 70, 240), vertical=True)
        screen.blit(panel, (CENTER_X - 210, 110))
        pygame.draw.rect(screen, GOLD_TEAM, (CENTER_X - 210, 110, 420, 320), 3, border_radius=18)
        status_text = font_medium.render(tournament.get_match_status_text(), True, GOLD_TEAM)
        screen.blit(status_text, status_text.get_rect(center=(CENTER_X, 140)))
        y_offset = 180
        for t1, t2 in bracket:
            team1 = teams[t1]
            team2 = teams[t2]
            is_player_match = (t1 == player_idx or t2 == player_idx)
            match_h = 50
            match_bg = pygame.Surface((380, match_h), pygame.SRCALPHA)
            match_bg.fill((*GOLD_TEAM, 30) if is_player_match else (40, 50, 70, 180))
            screen.blit(match_bg, (CENTER_X - 190, y_offset))
            pygame.draw.rect(screen, GOLD_TEAM if is_player_match else (80, 90, 110), (CENTER_X - 190, y_offset, 380, match_h), 2, border_radius=10)
            c1 = team1.get("color", WHITE)
            pygame.draw.circle(screen, c1, (CENTER_X - 160, y_offset + 25), 14)
            n1 = font_small.render(team1["name"][:6], True, WHITE)
            screen.blit(n1, (CENTER_X - 140, y_offset + 16))
            vs = font_small.render("VS", True, GOLD_TEAM)
            screen.blit(vs, vs.get_rect(center=(CENTER_X, y_offset + 25)))
            c2 = team2.get("color", WHITE)
            pygame.draw.circle(screen, c2, (CENTER_X + 160, y_offset + 25), 14)
            n2 = font_small.render(team2["name"][:6], True, WHITE)
            n2_r = n2.get_rect(right=CENTER_X + 190)
            n2_r.y = y_offset + 16
            screen.blit(n2, n2_r)
            key = (min(t1, t2), max(t1, t2))
            if key in round_results.get(tournament.round, {}):
                r = round_results[tournament.round][key]
                score = font_medium.render(f"{r['team1_goals']} - {r['team2_goals']}", True, GOLD_TEAM)
                screen.blit(score, score.get_rect(center=(CENTER_X, y_offset + 25)))
            y_offset += 65

    btn_w, btn_h = 220, 55
    btn_start = pygame.Rect(CENTER_X - btn_w // 2, SCREEN_HEIGHT - 130, btn_w, btn_h)
    btn_menu = pygame.Rect(CENTER_X - btn_w // 2, SCREEN_HEIGHT - 65, btn_w, btn_h)

    is_hover_start = btn_start.collidepoint(mouse_pos)
    if tournament.is_player_match_next():
        start_bg = create_gradient_surface(btn_w, btn_h,
            (min(255, GOLD_TEAM[0]+40), min(255, GOLD_TEAM[1]+40), 20) if is_hover_start else (40, 55, 85),
            GOLD_TEAM if is_hover_start else (25, 40, 70), vertical=True)
        screen.blit(start_bg, btn_start.topleft)
        pygame.draw.rect(screen, WHITE if is_hover_start else GOLD_TEAM, btn_start, 3 if is_hover_start else 2, border_radius=16)
        t_start = font_medium.render("⚽ 开始比赛", True, WHITE)
        screen.blit(t_start, t_start.get_rect(center=btn_start.center))
    else:
        done_bg = create_gradient_surface(btn_w, btn_h, (45, 55, 75), (35, 45, 65), vertical=True)
        screen.blit(done_bg, btn_start.topleft)
        pygame.draw.rect(screen, (80, 90, 110), btn_start, 2, border_radius=16)
        t_done = font_medium.render("已结束" if tournament.is_finished() else "进行中", True, SILVER_TEAM)
        screen.blit(t_done, t_done.get_rect(center=btn_start.center))

    is_hover_menu = btn_menu.collidepoint(mouse_pos)
    menu_bg = create_gradient_surface(btn_w, btn_h,
        (70, 80, 100) if is_hover_menu else (50, 60, 80),
        (50, 60, 80) if is_hover_menu else (35, 45, 65), vertical=True)
    screen.blit(menu_bg, btn_menu.topleft)
    pygame.draw.rect(screen, WHITE if is_hover_menu else (80, 90, 110), btn_menu, 2, border_radius=12)
    t_menu = font_medium.render("返回主菜单", True, WHITE)
    screen.blit(t_menu, t_menu.get_rect(center=btn_menu.center))

    return btn_start, btn_menu


def draw_tournament_match_end(screen, font_large, font_medium, font_small, score_left, score_right,
                              team_name_left, team_name_right, color_left, color_right,
                              round_text, is_finished):
    """绘制锦标赛单场比赛结束画面"""
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))

    mouse_pos = pygame.mouse.get_pos()
    panel_w, panel_h = 500, 360
    px = CENTER_X - panel_w // 2
    py = CENTER_Y - panel_h // 2

    panel = create_gradient_surface(panel_w, panel_h, (20, 25, 45, 240), (35, 45, 70, 240), vertical=True)
    screen.blit(panel, (px, py))
    pygame.draw.rect(screen, GOLD_TEAM, (px, py, panel_w, panel_h), 3, border_radius=20)

    round_surf = font_medium.render(round_text, True, GOLD_TEAM)
    screen.blit(round_surf, round_surf.get_rect(center=(CENTER_X, py + 45)))

    score_surf = font_large.render(f"{score_left} - {score_right}", True, WHITE)
    screen.blit(score_surf, score_surf.get_rect(center=(CENTER_X, py + 110)))

    name_l = font_medium.render(team_name_left[:10], True, color_left)
    screen.blit(name_l, name_l.get_rect(center=(CENTER_X - 120, py + 160)))
    name_r = font_medium.render(team_name_right[:10], True, color_right)
    screen.blit(name_r, name_r.get_rect(center=(CENTER_X + 120, py + 160)))

    if is_finished:
        result_text = "🏆 夺得冠军！"
        result_color = GOLD_TEAM
    elif score_left > score_right:
        result_text = "✅ 晋级下一轮！"
        result_color = GREEN_NEON
    else:
        result_text = "❌ 遗憾止步..."
        result_color = RED_TEAM

    result_surf = font_medium.render(result_text, True, result_color)
    screen.blit(result_surf, result_surf.get_rect(center=(CENTER_X, py + 210)))

    btn_w, btn_h = 180, 50
    btn_next = pygame.Rect(CENTER_X - btn_w - 20, py + 270, btn_w, btn_h)
    btn_menu = pygame.Rect(CENTER_X + 20, py + 270, btn_w, btn_h)

    is_hover_next = btn_next.collidepoint(mouse_pos)
    next_bg = create_gradient_surface(btn_w, btn_h,
        (min(255, GOLD_TEAM[0]+40), min(255, GOLD_TEAM[1]+40), 20) if is_hover_next else (40, 55, 85),
        GOLD_TEAM if is_hover_next else (25, 40, 70), vertical=True)
    screen.blit(next_bg, btn_next.topleft)
    pygame.draw.rect(screen, WHITE if is_hover_next else GOLD_TEAM, btn_next, 3 if is_hover_next else 2, border_radius=14)
    t_next = font_medium.render("🏆 颁奖" if is_finished else "下一轮", True, WHITE)
    screen.blit(t_next, t_next.get_rect(center=btn_next.center))

    is_hover_menu = btn_menu.collidepoint(mouse_pos)
    menu_bg = create_gradient_surface(btn_w, btn_h,
        (70, 80, 100) if is_hover_menu else (50, 60, 80),
        (50, 60, 80) if is_hover_menu else (35, 45, 65), vertical=True)
    screen.blit(menu_bg, btn_menu.topleft)
    pygame.draw.rect(screen, WHITE if is_hover_menu else (80, 90, 110), btn_menu, 2, border_radius=12)
    t_menu = font_medium.render("主菜单", True, WHITE)
    screen.blit(t_menu, t_menu.get_rect(center=btn_menu.center))

    return btn_next, btn_menu


def draw_tournament_award(screen, font_large, font_medium, font_small, champion_team, champion_logo, color, particles, timer):
    """绘制锦标赛冠军颁奖画面"""
    bg = create_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (25, 15, 5), (50, 35, 15), vertical=True)
    screen.blit(bg, (0, 0))

    for p in particles:
        p.draw(screen)

    pulse = 1.0 + 0.1 * math.sin(timer * 3.0)
    trophy_size = int(80 * pulse)

    if champion_logo is not None:
        logo_scaled = pygame.transform.scale(champion_logo, (trophy_size, trophy_size))
        logo_rect = logo_scaled.get_rect(center=(CENTER_X, CENTER_Y - 60))
        screen.blit(logo_scaled, logo_rect)
    else:
        pygame.draw.circle(screen, color, (CENTER_X, CENTER_Y - 60), trophy_size // 2)
        pygame.draw.circle(screen, GOLD_TEAM, (CENTER_X, CENTER_Y - 60), trophy_size // 2, 4)

    champ_text = font_large.render(f"🏆 {champion_team['name']} 🏆", True, GOLD_TEAM)
    screen.blit(champ_text, champ_text.get_rect(center=(CENTER_X, CENTER_Y + 50)))

    sub_text = font_medium.render("锦标赛冠军", True, WHITE)
    screen.blit(sub_text, sub_text.get_rect(center=(CENTER_X, CENTER_Y + 100)))

    if int(timer * 2) % 2 == 0:
        hint = font_small.render("按任意键返回主菜单", True, SILVER_TEAM)
        screen.blit(hint, hint.get_rect(center=(CENTER_X, SCREEN_HEIGHT - 40)))


# ============================================================
#  人格 badge 绘制
# ============================================================

def draw_personality_badge(screen, font, x, y, personality, size='small'):
    """绘制AI战术人格badge（图标+名称）"""
    from player import AI_PERSONALITY
    p = AI_PERSONALITY.get(personality, AI_PERSONALITY['balanced'])

    if size == 'small':
        text = f"{p['icon']} {p['name']}"
        surf = font.render(text, True, YELLOW_NEON)
        bw = surf.get_width() + 16
        bh = surf.get_height() + 8
        bg = pygame.Surface((bw, bh), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 140))
        pygame.draw.rect(bg, (*YELLOW_NEON, 120), bg.get_rect(), 1, border_radius=6)
        screen.blit(bg, (x, y))
        screen.blit(surf, (x + 8, y + 4))
    else:
        # 大号badge用于设置界面
        text = f"{p['icon']} {p['name']}"
        surf = font.render(text, True, YELLOW_NEON)
        bw = surf.get_width() + 20
        bh = surf.get_height() + 10
        bg = pygame.Surface((bw, bh), pygame.SRCALPHA)
        bg.fill((20, 25, 40, 200))
        pygame.draw.rect(bg, (*GOLD_TEAM, 180), bg.get_rect(), 2, border_radius=8)
        screen.blit(bg, (x, y))
        screen.blit(surf, (x + 10, y + 5))


# ============================================================
#  存档/读档界面
# ============================================================

def draw_save_load_screen(screen, font_large, font_medium, font_small,
                          mode, slot_info, autosave_info,
                          slot_rects, btn_save, btn_load, btn_delete):
    """绘制存档/读档界面

    Args:
        mode: 'save' 或 'load'
        slot_info: [{exists, timestamp, summary}, ...] x3
        autosave_info: {exists, timestamp, summary}
        slot_rects: 3个槽位矩形
        btn_save/btn_load/btn_delete: 按钮矩形列表
    Returns:
        (btn_back, btn_autosave) 按钮矩形
    """
    # 深色背景
    bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    bg.fill((8, 10, 22))
    screen.blit(bg, (0, 0))

    # 标题栏
    title_bar = pygame.Surface((SCREEN_WIDTH, 60), pygame.SRCALPHA)
    title_bar.fill((15, 20, 35, 220))
    screen.blit(title_bar, (0, 0))
    pygame.draw.line(screen, (50, 60, 90), (0, 60), (SCREEN_WIDTH, 60), 1)

    title_text = "💾 加载游戏" if mode == 'load' else "💾 保存游戏"
    title = font_large.render(title_text, True, GOLD_TEAM)
    screen.blit(title, title.get_rect(center=(CENTER_X, 30)))

    # 自动存档按钮（仅加载模式显示）
    btn_autosave = None
    if mode == 'load' and autosave_info.get("exists"):
        btn_autosave = pygame.Rect(SCREEN_WIDTH - 180, 22, 160, 36)
        auto_color = BLUE_TEAM
        auto_bg = pygame.Surface((btn_autosave.width, btn_autosave.height), pygame.SRCALPHA)
        auto_bg.fill((*auto_color, 100))
        pygame.draw.rect(auto_bg, auto_color, auto_bg.get_rect(), 2, border_radius=8)
        screen.blit(auto_bg, (btn_autosave.x, btn_autosave.y))
        auto_txt = font_small.render("📂 自动存档", True, WHITE)
        screen.blit(auto_txt, auto_txt.get_rect(center=btn_autosave.center))

    # 绘制3个存档位
    for i in range(3):
        r = slot_rects[i]
        info = slot_info[i]

        # 槽位背景面板
        panel = pygame.Surface((r.width, r.height), pygame.SRCALPHA)
        panel.fill((15, 20, 35, 210))
        border_color = (*GOLD_TEAM, 100) if info["exists"] else (60, 70, 100, 100)
        pygame.draw.rect(panel, border_color, panel.get_rect(), 2, border_radius=12)
        screen.blit(panel, (r.x, r.y))

        # 槽位编号
        slot_badge = pygame.Surface((50, 50), pygame.SRCALPHA)
        badge_color = GOLD_TEAM if info["exists"] else (80, 85, 110)
        pygame.draw.circle(slot_badge, (*badge_color, 80), (25, 25), 22)
        pygame.draw.circle(slot_badge, badge_color, (25, 25), 22, 2)
        screen.blit(slot_badge, (r.x + 15, r.y + (r.h - 50) // 2))
        num_text = font_medium.render(str(i + 1), True, badge_color)
        screen.blit(num_text, num_text.get_rect(center=(r.x + 40, r.y + r.h // 2)))

        # 存档信息
        info_x = r.x + 80
        if info["exists"]:
            # 时间戳
            ts = info.get("timestamp", "")
            ts_short = ts[:16].replace("T", " ") if ts else ""
            ts_surf = font_small.render(f"📅 {ts_short}", True, SILVER_TEAM)
            screen.blit(ts_surf, (info_x, r.y + 18))

            # 摘要
            summary = info.get("summary", "")
            sum_surf = font_medium.render(summary, True, WHITE)
            screen.blit(sum_surf, (info_x, r.y + 48))
        else:
            empty_text = font_medium.render("空存档位", True, (80, 85, 110))
            screen.blit(empty_text, (info_x, r.y + r.h // 2 - empty_text.get_height() // 2))

        # 操作按钮（右侧）
        btn_x = r.right - 145
        btn_y = r.y + (r.h - 40) // 2

        if mode == 'save':
            btn_rect = btn_save[i]
            btn_rect.x = r.right - 145
            btn_rect.y = r.y + (r.h - 40) // 2
            btn_color = GREEN_NEON
            btn_label = "💾 保存"
        else:
            btn_rect = btn_load[i]
            btn_rect.x = r.right - 145
            btn_rect.y = r.y + (r.h - 40) // 2
            if info["exists"]:
                btn_color = BLUE_TEAM
                btn_label = "📂 加载"
            else:
                btn_color = (80, 85, 110)
                btn_label = "——"

        btn_bg = pygame.Surface((btn_rect.width, btn_rect.height), pygame.SRCALPHA)
        btn_bg.fill((*btn_color, 160))
        pygame.draw.rect(btn_bg, btn_color, btn_bg.get_rect(), 2, border_radius=8)
        screen.blit(btn_bg, (btn_rect.x, btn_rect.y))
        btn_txt = font_small.render(btn_label, True, WHITE)
        screen.blit(btn_txt, btn_txt.get_rect(center=btn_rect.center))

        # 删除按钮（仅已占用槽位显示）
        btn_del = btn_delete[i]
        btn_del.x = r.right - 40
        btn_del.y = r.top + 8
        if info["exists"]:
            del_bg = pygame.Surface((32, 32), pygame.SRCALPHA)
            del_bg.fill((*RED_TEAM, 120))
            pygame.draw.rect(del_bg, RED_TEAM, del_bg.get_rect(), 1, border_radius=4)
            screen.blit(del_bg, (btn_del.x, btn_del.y))
            del_txt = font_small.render("✕", True, WHITE)
            screen.blit(del_txt, del_txt.get_rect(center=btn_del.center))

    # 返回按钮
    btn_back = pygame.Rect(CENTER_X - 100, SCREEN_HEIGHT - 55, 200, 45)
    back_bg = pygame.Surface((btn_back.width, btn_back.height), pygame.SRCALPHA)
    back_bg.fill((30, 40, 60, 200))
    pygame.draw.rect(back_bg, (80, 100, 140), back_bg.get_rect(), 2, border_radius=10)
    screen.blit(back_bg, (btn_back.x, btn_back.y))
    back_txt = font_small.render("← 返回", True, WHITE)
    screen.blit(back_txt, back_txt.get_rect(center=btn_back.center))

    return btn_back, btn_autosave
