"""
透视 5×9 草坪网格的便捷入口（参数来自 BackgroundManager）。

GRID_AREA：可种植草坪在屏幕上的外包矩形；单格位置用 cell_rect。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from game.rendering.background_manager import BackgroundManager


def draw_debug_grid(surface: pygame.Surface, bg: "BackgroundManager") -> None:
    """在背景上绘制 5×9 半透明红线透视网格（调试用）。"""
    bg.draw_debug_grid(surface)


class GridManager:
    """薄封装：统一从背景管理器取格点与 GRID_AREA。"""

    def __init__(self, bg: "BackgroundManager") -> None:
        self._bg = bg

    def grid_area(self) -> pygame.Rect:
        return self._bg.grid_area_rect()

    def cell_rect(self, row: int, col: int, fill_ratio: float = 1.0) -> pygame.Rect:
        """fill_ratio≈1 时为草格四边形轴对齐包围盒（与植物/碰撞一致）。"""
        if fill_ratio >= 0.999:
            return self._bg.cell_aabb(row, col)
        return self._bg.cell_plant_rect(row, col, fill_ratio=fill_ratio)
