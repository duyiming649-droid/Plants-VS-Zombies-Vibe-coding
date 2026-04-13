"""
植物种子选择栏：仅绘制放大的 Pvz PlantCard 图、选中描边、阳光不足压暗。

立绘路径见 constants.PLANT_CARD_IMAGE_*_PATHS；缺失时 loader 生成占位图（不中断主循环）。
"""

from __future__ import annotations

import os
from typing import Dict, List, Tuple

import pygame

from game.config.constants import (
    COLOR_HIGHLIGHT_BORDER,
    COLOR_SEED_CARD_BORDER_IDLE,
    PLANT_CARD_IMAGE_NUT_PATHS,
    PLANT_CARD_IMAGE_PEA_PATHS,
    PLANT_CARD_IMAGE_POTATO_MINE_PATHS,
    PLANT_CARD_IMAGE_SPIKEWEED_PATHS,
    PLANT_CARD_IMAGE_SUNFLOWER_PATHS,
    PLANT_ID_NUT,
    PLANT_ID_PEA_SHOOTER,
    PLANT_ID_POTATO_MINE,
    PLANT_ID_SPIKEWEED,
    PLANT_ID_SUNFLOWER,
    NUT_COST_SUN,
    PEA_SHOOTER_COST_SUN,
    SEED_CARD_GAP,
    SEED_CARD_HEIGHT,
    SEED_CARD_MARGIN_LEFT,
    SEED_CARD_MARGIN_TOP,
    SEED_CARD_WIDTH,
    POTATO_MINE_COST_SUN,
    SPIKEWEED_COST_SUN,
    SUNFLOWER_COST_SUN,
)
from game.utils.loader import load_image

_raw_by_id: Dict[str, pygame.Surface] = {}
_scale_cache: Dict[Tuple[str, int, int], pygame.Surface] = {}


def _first_existing_path(paths: tuple[str, ...]) -> str:
    for p in paths:
        if os.path.isfile(p):
            return p
    return paths[0]


def _get_raw_plant_card(plant_id: str) -> pygame.Surface:
    global _raw_by_id
    if plant_id in _raw_by_id:
        return _raw_by_id[plant_id]

    if plant_id == PLANT_ID_PEA_SHOOTER:
        path = _first_existing_path(PLANT_CARD_IMAGE_PEA_PATHS)
        _raw_by_id[plant_id] = load_image(path, placeholder_label="Peashooter_card")
    elif plant_id == PLANT_ID_SUNFLOWER:
        path = _first_existing_path(PLANT_CARD_IMAGE_SUNFLOWER_PATHS)
        _raw_by_id[plant_id] = load_image(path, placeholder_label="Sunflower_card")
    elif plant_id == PLANT_ID_NUT:
        path = _first_existing_path(PLANT_CARD_IMAGE_NUT_PATHS)
        _raw_by_id[plant_id] = load_image(path, placeholder_label="Nut_card")
    elif plant_id == PLANT_ID_POTATO_MINE:
        path = _first_existing_path(PLANT_CARD_IMAGE_POTATO_MINE_PATHS)
        _raw_by_id[plant_id] = load_image(path, placeholder_label="PotatoMine_card")
    elif plant_id == PLANT_ID_SPIKEWEED:
        path = _first_existing_path(PLANT_CARD_IMAGE_SPIKEWEED_PATHS)
        _raw_by_id[plant_id] = load_image(path, placeholder_label="Spikeweed_card")
    else:
        path = _first_existing_path(PLANT_CARD_IMAGE_PEA_PATHS)
        _raw_by_id[plant_id] = load_image(path, placeholder_label="plant_card_fallback")

    return _raw_by_id[plant_id]


def _scale_contain(surf: pygame.Surface, max_w: int, max_h: int) -> pygame.Surface:
    iw, ih = surf.get_size()
    if iw <= 0 or ih <= 0:
        return surf
    mw, mh = max(1, max_w), max(1, max_h)
    scale = min(mw / iw, mh / ih)
    nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
    if nw == iw and nh == ih:
        return surf
    return pygame.transform.smoothscale(surf, (nw, nh))


def _scaled_art(plant_id: str, max_w: int, max_h: int) -> pygame.Surface:
    key = (plant_id, max_w, max_h)
    if key not in _scale_cache:
        _scale_cache[key] = _scale_contain(_get_raw_plant_card(plant_id), max_w, max_h)
    return _scale_cache[key]


def get_scaled_plant_card(plant_id: str, max_w: int, max_h: int) -> pygame.Surface:
    """供选卡界面等复用：等比缩放 PlantCard 立绘。"""
    return _scaled_art(plant_id, max_w, max_h)


def plant_cost_sun(plant_id: str) -> int:
    """阳光造价；未知 id 回退为豌豆，避免静默失败。"""
    if plant_id == PLANT_ID_PEA_SHOOTER:
        return PEA_SHOOTER_COST_SUN
    if plant_id == PLANT_ID_SUNFLOWER:
        return SUNFLOWER_COST_SUN
    if plant_id == PLANT_ID_NUT:
        return NUT_COST_SUN
    if plant_id == PLANT_ID_POTATO_MINE:
        return POTATO_MINE_COST_SUN
    if plant_id == PLANT_ID_SPIKEWEED:
        return SPIKEWEED_COST_SUN
    return PEA_SHOOTER_COST_SUN


def build_seed_slot_rects(
    count: int,
    *,
    margin_left: int = SEED_CARD_MARGIN_LEFT,
    margin_top: int = SEED_CARD_MARGIN_TOP,
    card_w: int = SEED_CARD_WIDTH,
    card_h: int = SEED_CARD_HEIGHT,
    gap: int = SEED_CARD_GAP,
) -> List[pygame.Rect]:
    """水平排列种子槽，与战斗 HUD 一致。"""
    rects: List[pygame.Rect] = []
    for i in range(count):
        x = margin_left + i * (card_w + gap)
        rects.append(pygame.Rect(x, margin_top, card_w, card_h))
    return rects


def draw_plant_seed_bar_slots(
    surface: pygame.Surface,
    slot_rects: list[pygame.Rect],
    slot_plant_ids: list[str],
    selected_plant_id: str | None,
    sun_amount: int,
) -> None:
    """按槽位列表绘制 PlantCard（支持重复植物 id）。"""
    for i, card in enumerate(slot_rects):
        if i >= len(slot_plant_ids):
            break
        pid = slot_plant_ids[i]
        can_afford = sun_amount >= plant_cost_sun(pid)
        selected = selected_plant_id == pid
        _draw_one_card(
            surface,
            card,
            plant_id=pid,
            selected=selected,
            can_afford=can_afford,
        )


def _dim_card(surface: pygame.Surface, rect: pygame.Rect) -> None:
    overlay = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 110))
    surface.blit(overlay, rect.topleft)


def draw_plant_seed_bar(
    surface: pygame.Surface,
    pea_rect: pygame.Rect,
    sunflower_rect: pygame.Rect,
    nut_rect: pygame.Rect,
    potato_rect: pygame.Rect,
    spikeweed_rect: pygame.Rect,
    selected_plant_id: str | None,
    sun_amount: int,
) -> None:
    """
    绘制豌豆 / 向日葵 / 坚果 / 土豆地雷 / 地刺选卡：整卡区域铺满等比放大的 PlantCard 图。
    sun_amount 低于造价时压暗；选中时金边。
    """
    can_pea = sun_amount >= PEA_SHOOTER_COST_SUN
    can_sun = sun_amount >= SUNFLOWER_COST_SUN
    can_nut = sun_amount >= NUT_COST_SUN
    can_potato = sun_amount >= POTATO_MINE_COST_SUN
    can_spike = sun_amount >= SPIKEWEED_COST_SUN

    _draw_one_card(
        surface,
        pea_rect,
        plant_id=PLANT_ID_PEA_SHOOTER,
        selected=selected_plant_id == PLANT_ID_PEA_SHOOTER,
        can_afford=can_pea,
    )
    _draw_one_card(
        surface,
        sunflower_rect,
        plant_id=PLANT_ID_SUNFLOWER,
        selected=selected_plant_id == PLANT_ID_SUNFLOWER,
        can_afford=can_sun,
    )
    _draw_one_card(
        surface,
        nut_rect,
        plant_id=PLANT_ID_NUT,
        selected=selected_plant_id == PLANT_ID_NUT,
        can_afford=can_nut,
    )
    _draw_one_card(
        surface,
        potato_rect,
        plant_id=PLANT_ID_POTATO_MINE,
        selected=selected_plant_id == PLANT_ID_POTATO_MINE,
        can_afford=can_potato,
    )
    _draw_one_card(
        surface,
        spikeweed_rect,
        plant_id=PLANT_ID_SPIKEWEED,
        selected=selected_plant_id == PLANT_ID_SPIKEWEED,
        can_afford=can_spike,
    )


def _draw_one_card(
    surface: pygame.Surface,
    card: pygame.Rect,
    *,
    plant_id: str,
    selected: bool,
    can_afford: bool,
) -> None:
    art = _scaled_art(plant_id, card.w, card.h)
    art_rect = art.get_rect(center=card.center)
    surface.blit(art, art_rect)

    border = COLOR_HIGHLIGHT_BORDER if selected else COLOR_SEED_CARD_BORDER_IDLE
    pygame.draw.rect(surface, border, card, width=3 if selected else 2, border_radius=8)

    if not can_afford:
        _dim_card(surface, card)
