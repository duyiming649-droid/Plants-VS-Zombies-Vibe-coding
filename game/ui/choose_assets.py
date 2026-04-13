"""
选卡界面素材兜底：仅当 constants 中列出的路径都不存在时，才在 assets/ui/choose/ 生成简易占位图。

你已将 Background_0.jpg、PanelBackground.png、StartButton.png 放入项目时，不会写入任何文件。
"""

from __future__ import annotations

import logging
import os

import pygame

from game.config.constants import (
    CHOOSE_PANEL_PATHS,
    CHOOSE_SCREEN_BG_PATHS,
    CHOOSE_START_BUTTON_PATHS,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)

logger = logging.getLogger(__name__)

CHOOSE_DIR = "assets/ui/choose"
FALLBACK_BG_PNG = f"{CHOOSE_DIR}/Background_0.png"
FALLBACK_PANEL = f"{CHOOSE_DIR}/PanelBackground.png"
FALLBACK_START = f"{CHOOSE_DIR}/StartButton.png"

_PANEL_W = 680
_PANEL_H = 300


def _any_file_exists(paths: tuple[str, ...]) -> bool:
    return any(os.path.isfile(p) for p in paths)


def _lerp_color(
    a: tuple[int, int, int], b: tuple[int, int, int], t: float
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _write_background_png(path: str) -> None:
    w, h = WINDOW_WIDTH, WINDOW_HEIGHT
    surf = pygame.Surface((w, h))
    top = (118, 198, 235)
    mid = (160, 210, 160)
    bot = (96, 140, 74)
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.55:
            c = _lerp_color(top, mid, t / 0.55)
        else:
            c = _lerp_color(mid, bot, (t - 0.55) / 0.45)
        pygame.draw.line(surf, c, (0, y), (w, y))
    pygame.image.save(surf, path)


def _write_panel_png(path: str) -> None:
    w, h = _PANEL_W, _PANEL_H
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((120, 88, 58, 255))
    r = surf.get_rect()
    pygame.draw.rect(surf, (72, 52, 36), r, width=5, border_radius=14)
    inner = pygame.Rect(10, 10, w - 20, h - 20)
    pygame.draw.rect(surf, (165, 130, 92), inner, width=2, border_radius=10)
    pygame.image.save(surf, path)


def _write_start_button_png(path: str) -> None:
    w, h = 220, 56
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((48, 130, 48, 255))
    pygame.draw.rect(surf, (24, 70, 24), surf.get_rect(), width=3, border_radius=10)
    try:
        font = pygame.font.SysFont("microsoftyahei,simhei,arial", 22)
    except Exception:
        font = pygame.font.Font(None, 26)
    text = font.render("开始游戏", True, (255, 255, 245))
    surf.blit(text, text.get_rect(center=(w // 2, h // 2)))
    pygame.image.save(surf, path)


def ensure_choose_screen_assets() -> None:
    """
    若 CHOOSE_*_PATHS 中每一类都至少有一个文件存在，则不做任何事。
    否则仅为缺失的类别写入 assets/ui/choose/ 下的兜底文件。
    """
    has_bg = _any_file_exists(CHOOSE_SCREEN_BG_PATHS)
    has_panel = _any_file_exists(CHOOSE_PANEL_PATHS)
    has_start = _any_file_exists(CHOOSE_START_BUTTON_PATHS)

    if has_bg and has_panel and has_start:
        return

    os.makedirs(CHOOSE_DIR, exist_ok=True)
    logger.warning(
        "选卡素材部分缺失，将向 %s 写入兜底图（请补全 assets/background 与 assets/else 下文件）",
        CHOOSE_DIR,
    )

    if not has_bg:
        _write_background_png(FALLBACK_BG_PNG)
    if not has_panel:
        _write_panel_png(FALLBACK_PANEL)
    if not has_start:
        _write_start_button_png(FALLBACK_START)
