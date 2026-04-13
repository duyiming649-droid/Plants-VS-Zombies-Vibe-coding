"""
关卡模式选择界面：白天 / 黑夜。

在起始界面点击 Adventure 后、进入选卡前显示。玩家点击对应按钮选择模式，
返回 BACKGROUND_DAY 或 BACKGROUND_NIGHT，由 main 传递给 BackgroundManager。
"""

from __future__ import annotations

from typing import Optional

import pygame

from game.config.constants import (
    BACKGROUND_DAY,
    BACKGROUND_NIGHT,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)

_font: Optional[pygame.font.Font] = None
_day_rect: pygame.Rect = pygame.Rect(0, 0, 1, 1)
_night_rect: pygame.Rect = pygame.Rect(0, 0, 1, 1)
_title_surf: Optional[pygame.Surface] = None
_day_surf: Optional[pygame.Surface] = None
_night_surf: Optional[pygame.Surface] = None

_BTN_W = 260
_BTN_H = 80
_BTN_GAP = 60
_BTN_RADIUS = 16


def init_mode_select_screen(font: pygame.font.Font) -> None:
    """须在 pygame.display.set_mode 之后调用一次。"""
    global _font, _day_rect, _night_rect, _title_surf, _day_surf, _night_surf
    _font = font

    cx = WINDOW_WIDTH // 2
    cy = WINDOW_HEIGHT // 2

    _day_rect = pygame.Rect(0, 0, _BTN_W, _BTN_H)
    _day_rect.center = (cx - _BTN_W // 2 - _BTN_GAP // 2, cy + 20)
    _night_rect = pygame.Rect(0, 0, _BTN_W, _BTN_H)
    _night_rect.center = (cx + _BTN_W // 2 + _BTN_GAP // 2, cy + 20)

    _title_surf = _font.render("选择关卡模式", True, (255, 248, 220))
    _day_surf = _font.render("白天模式", True, (255, 248, 220))
    _night_surf = _font.render("黑夜模式", True, (255, 248, 220))


def draw_mode_select_screen(screen: pygame.Surface) -> None:
    screen.fill((42, 48, 56))

    if _title_surf is not None:
        tr = _title_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 80))
        screen.blit(_title_surf, tr)

    # 白天按钮
    pygame.draw.rect(screen, (80, 160, 80), _day_rect, border_radius=_BTN_RADIUS)
    pygame.draw.rect(screen, (50, 120, 50), _day_rect, width=3, border_radius=_BTN_RADIUS)
    if _day_surf is not None:
        screen.blit(_day_surf, _day_surf.get_rect(center=_day_rect.center))

    # 黑夜按钮
    pygame.draw.rect(screen, (40, 50, 100), _night_rect, border_radius=_BTN_RADIUS)
    pygame.draw.rect(screen, (25, 30, 70), _night_rect, width=3, border_radius=_BTN_RADIUS)
    if _night_surf is not None:
        screen.blit(_night_surf, _night_surf.get_rect(center=_night_rect.center))


def handle_mode_select_click(pos: tuple[int, int]) -> Optional[int]:
    """返回 BACKGROUND_DAY / BACKGROUND_NIGHT；未点中按钮返回 None。"""
    if _day_rect.collidepoint(pos):
        return BACKGROUND_DAY
    if _night_rect.collidepoint(pos):
        return BACKGROUND_NIGHT
    return None
