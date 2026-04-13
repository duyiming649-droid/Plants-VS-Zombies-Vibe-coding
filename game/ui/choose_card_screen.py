"""
开局选卡界面：参照 marblexu `Panel` + `Card`。

参考对应关系（menubar.py）：
- 卡池 `card_list` 用植物索引创建 `Card(x,y,name_index)`，每张卡有 `name_index`；
- 点选后加入 `selected_cards`，顺序为 `x = 78 + selected_num * 55` 的槽位顺序；
- `getSelectedCards()` 返回 `[card.name_index, ...]`，与 `MenuBar.setupCards(card_list)` 传入顺序一致。

本工程用 `plant_id` 字符串代替全局索引；`_selected` 为不重复的 id 列表，顺序即对战中
`game_seed_slots[i]` 与种子栏第 i 格一一对应。
"""

from __future__ import annotations

import os
from typing import List, Literal, Optional, Tuple

import pygame

from game.config.constants import (
    CHOOSE_CARD_SLOT_COUNT,
    CHOOSE_PANEL_PATHS,
    CHOOSE_SCREEN_BG_PATHS,
    CHOOSE_START_BUTTON_PATHS,
    HUD_HEIGHT,
    INITIAL_SUN,
    PLANT_ID_NUT,
    PLANT_ID_PEA_SHOOTER,
    PLANT_ID_POTATO_MINE,
    PLANT_ID_SPIKEWEED,
    PLANT_ID_SUNFLOWER,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from game.ui.choose_assets import ensure_choose_screen_assets
from game.ui.seed_panel import build_seed_slot_rects, get_scaled_plant_card
from game.utils.loader import load_image

# 当前关卡可用植物（卡池）；与参考中传入 Panel 的 card 列表等价
POOL_PLANT_IDS: Tuple[str, ...] = (
    PLANT_ID_PEA_SHOOTER,
    PLANT_ID_SUNFLOWER,
    PLANT_ID_NUT,
    PLANT_ID_POTATO_MINE,
    PLANT_ID_SPIKEWEED,
)

_selected: List[str] = []
_bg_scaled: Optional[pygame.Surface] = None
_panel_surf: Optional[pygame.Surface] = None
_start_surf: Optional[pygame.Surface] = None
_panel_rect: pygame.Rect = pygame.Rect(0, 0, 1, 1)
_start_rect: pygame.Rect = pygame.Rect(0, 0, 1, 1)
_selected_slot_rects: List[pygame.Rect] = []
_pool_rects: List[pygame.Rect] = []
_pool_card_w: int = 72
_pool_card_h: int = 84


def max_selectable_unique() -> int:
    """本局最多可选几种不重复植物：min(顶栏上限, 卡池种类数)。"""
    return min(CHOOSE_CARD_SLOT_COUNT, len(POOL_PLANT_IDS))


def _can_start_game() -> bool:
    """
    可否点击「开始」：卡池种类 ≤8 时必须已选入卡池内全部种类；种类 >8 时必须已选满 8 种（顶栏上限）。
    """
    pool_n = len(POOL_PLANT_IDS)
    sel_n = len(_selected)
    if pool_n <= CHOOSE_CARD_SLOT_COUNT:
        return sel_n == pool_n
    return sel_n == CHOOSE_CARD_SLOT_COUNT


def _first_existing(paths: tuple[str, ...]) -> str:
    for p in paths:
        if os.path.isfile(p):
            return p
    return paths[0]


def reset_choose_card_selection() -> None:
    """进入选卡界面时清空已选（与参考 initChoose 类似）。"""
    global _selected
    _selected = []


def init_choose_card_screen() -> None:
    """加载背景/面板/开始按钮并计算点击矩形（窗口尺寸固定时调用一次即可）。"""
    global _bg_scaled, _panel_surf, _start_surf, _panel_rect, _start_rect
    global _selected_slot_rects, _pool_rects, _pool_card_w, _pool_card_h

    ensure_choose_screen_assets()

    bg_path = _first_existing(CHOOSE_SCREEN_BG_PATHS)
    raw_bg = load_image(bg_path, placeholder_label="choose_bg")
    bw, bh = raw_bg.get_size()
    scale = max(WINDOW_WIDTH / max(1, bw), WINDOW_HEIGHT / max(1, bh))
    nw, nh = max(1, int(bw * scale)), max(1, int(bh * scale))
    _bg_scaled = pygame.transform.smoothscale(raw_bg, (nw, nh))

    panel_path = _first_existing(CHOOSE_PANEL_PATHS)
    _panel_surf = load_image(panel_path, placeholder_label="choose_panel")
    pw, ph = _panel_surf.get_size()
    _panel_rect = _panel_surf.get_rect()
    _panel_rect.centerx = WINDOW_WIDTH // 2
    _panel_rect.top = 168

    btn_path = _first_existing(CHOOSE_START_BUTTON_PATHS)
    _start_surf = load_image(btn_path, placeholder_label="choose_start")
    sw, sh = _start_surf.get_size()
    max_btn_w = min(280, WINDOW_WIDTH - 40)
    if sw > max_btn_w:
        ratio = max_btn_w / sw
        _start_surf = pygame.transform.smoothscale(
            _start_surf, (max_btn_w, max(1, int(sh * ratio)))
        )
        sw, sh = _start_surf.get_size()
    _start_rect = _start_surf.get_rect(center=(WINDOW_WIDTH // 2, _panel_rect.bottom + 48))

    # 顶栏槽位数 = 本局最多可选种类数（与参考「已选区格数」一致，不强制 8 格空框）
    _selected_slot_rects = build_seed_slot_rects(max_selectable_unique())

    _pool_card_w = min(78, max(56, (pw - 80) // max(1, len(POOL_PLANT_IDS)) - 8))
    _pool_card_h = int(_pool_card_w * 1.15)
    pool_total_w = len(POOL_PLANT_IDS) * _pool_card_w + (len(POOL_PLANT_IDS) - 1) * 10
    pool_left = _panel_rect.centerx - pool_total_w // 2
    pool_top = _panel_rect.top + 72
    _pool_rects = []
    for i in range(len(POOL_PLANT_IDS)):
        x = pool_left + i * (_pool_card_w + 10)
        _pool_rects.append(pygame.Rect(x, pool_top, _pool_card_w, _pool_card_h))


def get_chosen_cards() -> List[str]:
    """本局带入种子栏的植物 id 列表，顺序与顶栏从左到右、对战中 MenuBar 槽位一致（不可重复）。"""
    return list(_selected)


def handle_choose_card_click(pos: Tuple[int, int]) -> Literal["none", "start"]:
    """卡池点击等价参考 addCard（已选则 setSelect False）；移除槽位等价 deleteCard 并恢复卡池可选。"""
    mx, my = pos

    if _can_start_game() and _start_rect.collidepoint(mx, my):
        return "start"

    for i, r in enumerate(_selected_slot_rects):
        if i < len(_selected) and r.collidepoint(mx, my):
            _selected.pop(i)
            return "none"

    cap = max_selectable_unique()
    for i, r in enumerate(_pool_rects):
        if not r.collidepoint(mx, my):
            continue
        pid = POOL_PLANT_IDS[i]
        if pid in _selected:
            return "none"
        if len(_selected) >= cap:
            return "none"
        _selected.append(pid)
        return "none"

    return "none"


def _dim_rect(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """参考 Card.setSelect(False)：半透明压暗。"""
    overlay = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    surface.blit(overlay, rect.topleft)


def draw_choose_card_screen(screen: pygame.Surface, font_hud: pygame.font.Font) -> None:
    """全屏背景 + 顶栏已选槽（与对战种子栏顺序一致）+ 卡池（已选种类压暗）。"""
    if _bg_scaled is None or _panel_surf is None or _start_surf is None:
        init_choose_card_screen()

    assert _bg_scaled is not None
    bg_rect = _bg_scaled.get_rect()
    bg_rect.center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
    screen.blit(_bg_scaled, bg_rect)

    hud_rect = pygame.Rect(0, 0, WINDOW_WIDTH, HUD_HEIGHT)
    screen.fill((96, 72, 48), hud_rect)
    pygame.draw.line(screen, (140, 100, 60), (0, HUD_HEIGHT - 1), (WINDOW_WIDTH, HUD_HEIGHT - 1), width=2)

    sun_label = font_hud.render(f"阳光: {INITIAL_SUN}", True, (255, 248, 220))
    screen.blit(sun_label, (14, (HUD_HEIGHT - sun_label.get_height()) // 2))

    need = max_selectable_unique()
    hint = font_hud.render(
        f"已选 {len(_selected)}/{need}（不重复；选满本关可用植物后可开始）",
        True,
        (240, 230, 200),
    )
    screen.blit(hint, (WINDOW_WIDTH // 2 - hint.get_width() // 2, 8))

    for i, slot_r in enumerate(_selected_slot_rects):
        if i < len(_selected):
            art = get_scaled_plant_card(_selected[i], slot_r.w - 4, slot_r.h - 4)
            ar = art.get_rect(center=slot_r.center)
            screen.blit(art, ar)
        pygame.draw.rect(screen, (58, 48, 38), slot_r, width=2, border_radius=8)

    assert _panel_surf is not None
    screen.blit(_panel_surf, _panel_rect.topleft)

    title = font_hud.render("点击卡池加入，点击上方已选可移除", True, (50, 40, 30))
    title_rect = title.get_rect(center=(_panel_rect.centerx, _panel_rect.top + 36))
    screen.blit(title, title_rect)

    for i, pr in enumerate(_pool_rects):
        pid = POOL_PLANT_IDS[i]
        art = get_scaled_plant_card(pid, pr.w - 2, pr.h - 2)
        ar = art.get_rect(center=pr.center)
        screen.blit(art, ar)
        pygame.draw.rect(screen, (70, 58, 42), pr, width=2, border_radius=6)
        if pid in _selected:
            _dim_rect(screen, pr)

    if _can_start_game():
        assert _start_surf is not None
        screen.blit(_start_surf, _start_rect.topleft)
