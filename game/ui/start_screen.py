"""
游戏起始界面：主背景 cover 全屏；Adventure_0 按 START_ADVENTURE_DISPLAY_SCALE 等比放大后，居中叠在背景上指定归一化矩形内（与标定红框一致）。

鼠标悬停木牌区域时换用 Adventure_1（缩放到与 Adventure_0 完全相同的像素尺寸与位置）。

点击木牌贴图区域进入对战（由 main 切换 app_mode）。
"""

from __future__ import annotations

import os

import pygame

from game.config.constants import (
    START_ADVENTURE_DISPLAY_SCALE,
    START_ADVENTURE_HOVER_IMAGE_PATHS,
    START_ADVENTURE_IMAGE_PATHS,
    START_ADVENTURE_REGION_NORM_BOTTOM,
    START_ADVENTURE_REGION_NORM_LEFT,
    START_ADVENTURE_REGION_NORM_RIGHT,
    START_ADVENTURE_REGION_NORM_TOP,
    START_ADVENTURE_SCREEN_OFFSET_X,
    START_ADVENTURE_SCREEN_OFFSET_Y,
    START_SCREEN_BG_PATHS,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from game.utils.loader import load_image

_start_background: pygame.Surface | None = None
_start_adventure: pygame.Surface | None = None
_start_adventure_hover: pygame.Surface | None = None
# 木牌在屏幕上的绘制矩形，与点击检测、悬停检测一致
_start_adventure_rect: pygame.Rect | None = None


def _first_existing_path(paths: tuple[str, ...]) -> str:
    for p in paths:
        if os.path.isfile(p):
            return p
    return paths[0]


def _norm_rect_to_screen(
    ow: int,
    oh: int,
    scale: float,
    off_x: int,
    off_y: int,
    nl: float,
    nt: float,
    nr: float,
    nb: float,
) -> pygame.Rect:
    """主背景原图上的归一化矩形 → 与 cover 同变换后的屏幕矩形。"""
    x0 = int(nl * ow * scale - off_x)
    y0 = int(nt * oh * scale - off_y)
    x1 = int(nr * ow * scale - off_x)
    y1 = int(nb * oh * scale - off_y)
    return pygame.Rect(x0, y0, max(1, x1 - x0), max(1, y1 - y0))


def init_start_screen() -> None:
    """
    须在 pygame.display.set_mode 之后调用一次。

    Adventure_0 先按 START_ADVENTURE_DISPLAY_SCALE 等比放大，再居中放在「红框」对应的屏幕区域内；与背景使用同一 cover 参数，保证对齐。
    """
    global _start_background, _start_adventure, _start_adventure_hover, _start_adventure_rect

    bg_path = _first_existing_path(START_SCREEN_BG_PATHS)
    adv0_path = _first_existing_path(START_ADVENTURE_IMAGE_PATHS)
    adv1_path = _first_existing_path(START_ADVENTURE_HOVER_IMAGE_PATHS)
    raw_bg = load_image(bg_path, placeholder_label="Start-Background")
    raw_adv0 = load_image(adv0_path, placeholder_label="Adventure_0")
    raw_adv1 = load_image(adv1_path, placeholder_label="Adventure_1")
    aw, ah = raw_adv0.get_size()
    if aw < 1 or ah < 1:
        aw, ah = 166, 70
    sc = START_ADVENTURE_DISPLAY_SCALE
    tw = max(1, int(round(aw * sc)))
    th = max(1, int(round(ah * sc)))
    # 默认与悬停图强制同一输出尺寸，保证位置与点击区域不变
    _start_adventure = pygame.transform.smoothscale(raw_adv0, (tw, th))
    _start_adventure_hover = pygame.transform.smoothscale(raw_adv1, (tw, th))

    ow, oh = raw_bg.get_size()
    if ow < 1 or oh < 1:
        ow, oh = WINDOW_WIDTH, WINDOW_HEIGHT

    s = max(WINDOW_WIDTH / ow, WINDOW_HEIGHT / oh)
    sw = max(1, int(ow * s))
    sh = max(1, int(oh * s))
    scaled_bg = pygame.transform.smoothscale(raw_bg, (sw, sh))
    off_x = (sw - WINDOW_WIDTH) // 2
    off_y = (sh - WINDOW_HEIGHT) // 2
    off_x = max(0, min(off_x, sw - WINDOW_WIDTH))
    off_y = max(0, min(off_y, sh - WINDOW_HEIGHT))
    _start_background = scaled_bg.subsurface((off_x, off_y, WINDOW_WIDTH, WINDOW_HEIGHT)).copy()

    # 红框在屏幕上的范围；放大后的木牌居中于该框
    box = _norm_rect_to_screen(
        ow,
        oh,
        s,
        off_x,
        off_y,
        START_ADVENTURE_REGION_NORM_LEFT,
        START_ADVENTURE_REGION_NORM_TOP,
        START_ADVENTURE_REGION_NORM_RIGHT,
        START_ADVENTURE_REGION_NORM_BOTTOM,
    )
    _start_adventure_rect = _start_adventure.get_rect(center=box.center)
    _start_adventure_rect.x += START_ADVENTURE_SCREEN_OFFSET_X
    _start_adventure_rect.y += START_ADVENTURE_SCREEN_OFFSET_Y


def draw_start_screen(surface: pygame.Surface) -> None:
    """绘制起始全屏界面。"""
    if _start_background is None:
        surface.fill((40, 30, 50))
        return
    surface.blit(_start_background, (0, 0))
    if _start_adventure is not None and _start_adventure_rect is not None:
        mx, my = pygame.mouse.get_pos()
        use_hover = (
            _start_adventure_hover is not None
            and _start_adventure_rect.collidepoint(mx, my)
        )
        tile = _start_adventure_hover if use_hover else _start_adventure
        surface.blit(tile, _start_adventure_rect)


def get_start_adventure_click_rect() -> pygame.Rect:
    """木牌贴图在屏幕上的点击区域（与绘制尺寸一致）。"""
    if _start_adventure_rect is None:
        return pygame.Rect(0, 0, 1, 1)
    return _start_adventure_rect.copy()


# 兼容旧名（起始界面曾用墓碑按钮）
def get_start_button_rect() -> pygame.Rect:
    return get_start_adventure_click_rect()
