"""
场地装饰：白栅栏、栅栏后灌木带、左右石路。
与原作布局一致——逻辑 5×9 仍仅占中间 GRID_PIXEL_* 区域，装饰不接收种植点击。
"""

from __future__ import annotations

import pygame

from game.config.constants import (
    COLOR_BUSH_DARK,
    COLOR_BUSH_LIGHT,
    COLOR_FENCE_RAIL,
    COLOR_FENCE_SHADOW,
    COLOR_STONE_PATH,
    COLOR_STONE_PATH_ALT,
    GRID_ORIGIN_X,
    GRID_ORIGIN_Y,
    GRID_PIXEL_HEIGHT,
    GRID_PIXEL_WIDTH,
    PLAYFIELD_TOP,
    PVZ_FIELD_FENCE_HEIGHT,
    WINDOW_WIDTH,
)


def draw_pvz_field_decor(surface: pygame.Surface) -> None:
    """在草坪绘制之前调用：天空下沿到草坪之间的栅栏 + 灌木，以及草坪左右石路。"""
    fence_top = PLAYFIELD_TOP
    fence_bottom = fence_top + PVZ_FIELD_FENCE_HEIGHT
    gy0 = GRID_ORIGIN_Y
    gy1 = gy0 + GRID_PIXEL_HEIGHT

    # --- 栅栏后灌木（填补 HUD 与栅栏之间的空隙，避免露纯色天空断层）---
    bush_bottom = fence_top
    bush_top = max(0, bush_bottom - 14)
    if bush_bottom > bush_top:
        pygame.draw.rect(
            surface,
            COLOR_BUSH_DARK,
            pygame.Rect(0, bush_top, WINDOW_WIDTH, bush_bottom - bush_top),
        )
        for i in range(0, WINDOW_WIDTH, 28):
            pygame.draw.ellipse(
                surface,
                COLOR_BUSH_LIGHT,
                pygame.Rect(i, bush_top - 4, 36, 20),
            )

    # --- 白栅栏（简化竖条 + 横档）---
    pygame.draw.rect(
        surface,
        COLOR_FENCE_SHADOW,
        pygame.Rect(0, fence_top, WINDOW_WIDTH, PVZ_FIELD_FENCE_HEIGHT),
    )
    rail_h = 4
    pygame.draw.rect(
        surface,
        COLOR_FENCE_RAIL,
        pygame.Rect(0, fence_top, WINDOW_WIDTH, rail_h),
    )
    pygame.draw.rect(
        surface,
        COLOR_FENCE_RAIL,
        pygame.Rect(0, fence_bottom - rail_h, WINDOW_WIDTH, rail_h),
    )
    picket_w = 10
    gap = 6
    x = 0
    while x < WINDOW_WIDTH:
        pygame.draw.rect(
            surface,
            COLOR_FENCE_RAIL,
            pygame.Rect(x, fence_top + rail_h - 1, picket_w, PVZ_FIELD_FENCE_HEIGHT - 2 * rail_h + 2),
        )
        x += picket_w + gap

    # --- 左右石路（与草坪同高）---
    left_strip = pygame.Rect(0, gy0, GRID_ORIGIN_X, GRID_PIXEL_HEIGHT)
    right_strip = pygame.Rect(
        GRID_ORIGIN_X + GRID_PIXEL_WIDTH,
        gy0,
        max(0, WINDOW_WIDTH - (GRID_ORIGIN_X + GRID_PIXEL_WIDTH)),
        GRID_PIXEL_HEIGHT,
    )
    for rect in (left_strip, right_strip):
        if rect.width <= 0:
            continue
        surface.fill(COLOR_STONE_PATH, rect)
        # 轻微砖缝：竖线交替色
        for vx in range(rect.left, rect.right, 12):
            c = COLOR_STONE_PATH_ALT if (vx // 12) % 2 == 0 else COLOR_STONE_PATH
            pygame.draw.line(surface, c, (vx, rect.top), (vx, rect.bottom), 1)
        pygame.draw.rect(surface, COLOR_STONE_PATH_ALT, rect, width=1)

    # 草坪与石路交界细线（分隔感）
    pygame.draw.line(
        surface,
        (100, 100, 105),
        (GRID_ORIGIN_X, gy0),
        (GRID_ORIGIN_X, gy1),
        1,
    )
    pygame.draw.line(
        surface,
        (100, 100, 105),
        (GRID_ORIGIN_X + GRID_PIXEL_WIDTH - 1, gy0),
        (GRID_ORIGIN_X + GRID_PIXEL_WIDTH - 1, gy1),
        1,
    )
