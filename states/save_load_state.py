"""存档/读档界面状态"""
import pygame
from states.base import GameState
from ui import draw_save_load_screen
from save_manager import SaveManager
from sound_manager import SoundManager


class SaveLoadState(GameState):
    """存档/读档界面 — 3 个存档位 + 自动存档"""

    def __init__(self, game):
        super().__init__(game)
        self._slot_rects = []
        self._btn_save = []
        self._btn_load = []
        self._btn_delete = []
        self._btn_back = None
        self._btn_autosave = None

    def enter(self):
        self._build_layout()

    def _build_layout(self):
        """构建存档位布局"""
        # 3 个存档位垂直居中排列
        panel_w = 680
        panel_h = 110
        spacing = 20
        total_h = panel_h * 3 + spacing * 2
        start_y = 70 + (620 - 70 - total_h) // 2  # 顶部留 70px 给标题栏

        self._slot_rects = []
        for i in range(3):
            px = (1000 - panel_w) // 2
            py = start_y + i * (panel_h + spacing)
            self._slot_rects.append(pygame.Rect(px, py, panel_w, panel_h))

        # 按钮在面板内部右侧
        btn_w, btn_h = 130, 40
        self._btn_save = []
        self._btn_load = []
        self._btn_delete = []
        for i in range(3):
            r = self._slot_rects[i]
            btn_x = r.right - btn_w - 15
            self._btn_save.append(pygame.Rect(btn_x, r.y + (r.h - btn_h) // 2, btn_w, btn_h))
            self._btn_load.append(pygame.Rect(btn_x, r.y + (r.h - btn_h) // 2, btn_w, btn_h))
            self._btn_delete.append(pygame.Rect(r.right - 50, r.top + 8, 32, 32))

        self._btn_back = pygame.Rect(400, 570, 200, 50)

        # 自动存档按钮（slot 面板上方）
        self._btn_autosave = pygame.Rect(700, 22, 160, 38)

    def handle_event(self, event):
        g = self.game
        sm = SoundManager.get_instance()
        sv = SaveManager.get_instance()

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return g._previous_state or "MENU"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mp = event.pos

            # 返回按钮
            if self._btn_back and self._btn_back.collidepoint(mp):
                sm.play("menu_click")
                return g._previous_state or "MENU"

            # 自动存档加载
            if self._btn_autosave and self._btn_autosave.collidepoint(mp):
                sm.play("menu_click")
                if g.save_load_mode == 'load':
                    data = sv.load_autosave()
                    if data:
                        sv.apply_load(g, data, g.training_manager)
                        if g._previous_state == "MENU":
                            return "MENU"
                return None

            for i in range(3):
                r = self._slot_rects[i]
                if not r.collidepoint(mp):
                    continue

                slot = i + 1
                info = sv.get_slot_info(slot)

                if g.save_load_mode == 'save':
                    if self._btn_save[i].collidepoint(mp):
                        sm.play("menu_click")
                        sv.save(slot, g, g.training_manager, g.tournament)
                        return g._previous_state or "MENU"
                elif g.save_load_mode == 'load':
                    if self._btn_load[i].collidepoint(mp):
                        if info["exists"]:
                            sm.play("menu_click")
                            data = sv.load(slot)
                            if data:
                                sv.apply_load(g, data, g.training_manager)
                                # 恢复锦标赛
                                tdata = data.get("tournament", {})
                                if tdata.get("in_progress"):
                                    restored = sv.restore_tournament(g, data)
                                    if restored:
                                        g.tournament = restored
                                        g.in_tournament = True
                                return g._previous_state or "MENU"

                # 删除按钮（所有模式均可用）
                if info["exists"] and self._btn_delete[i].collidepoint(mp):
                    sm.play("menu_click")
                    sv.delete_slot(slot)

        return None

    def update(self, dt):
        return None

    def render(self, screen):
        g = self.game
        sv = SaveManager.get_instance()
        mode = g.save_load_mode

        # 收集槽位信息
        slot_info = [sv.get_slot_info(i + 1) for i in range(3)]
        autosave_info = sv.get_autosave_info()

        self._btn_back, self._btn_autosave = draw_save_load_screen(
            screen, g.font_large, g.font_medium, g.font_small,
            mode, slot_info, autosave_info,
            self._slot_rects, self._btn_save, self._btn_load, self._btn_delete,
        )
