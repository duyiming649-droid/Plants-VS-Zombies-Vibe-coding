"""
5×9 草地网格系统。

职责：
- 逻辑坐标 (row, col) 与屏幕像素矩形互转，供种植、碰撞、渲染共用同一套规则。
- 处理鼠标点击：判断落在哪一格，并维护“当前选中格”用于高亮反馈。
"""

from __future__ import annotations

from typing import Any, Optional, Tuple

import pygame

from game.config.constants import (
    CELL_HEIGHT,
    CELL_WIDTH,
    COLOR_CELL_LABEL,
    COLOR_GRASS_DARK,
    COLOR_GRASS_LIGHT,
    COLOR_GRID_LINE,
    COLOR_HIGHLIGHT,
    COLOR_HIGHLIGHT_BORDER,
    GRID_COLS,
    GRID_ROWS,
    LAWN_GRID_LINE_WIDTH,
    SHOW_LAWN_CELL_LABELS,
)

# (row, col)，row 从上到下 0..GRID_ROWS-1，col 从左到右 0..GRID_COLS-1
CellPos = Tuple[int, int]


class Grid:
    """战场草地网格：绘制棋盘格、命中测试、选中高亮。"""

    def __init__(
        self,
        origin_x: int,
        origin_y: int,
        lawn_background: Optional[pygame.Surface] = None,
        perspective: Optional[Any] = None,
    ) -> None:
        # 网格原点：相对窗口左上角，把逻辑格对齐到屏幕像素
        self.origin_x = origin_x
        self.origin_y = origin_y
        # 与逻辑格等大的草坪贴图（已缩放到 GRID_PIXEL_*）；None 时用双色棋盘占位
        self.lawn_background = lawn_background
        # 若提供 BackgroundManager，则使用透视四边形的轴对齐包围盒与点击映射
        self._perspective = perspective
        # 当前选中的格子；None 表示未选中（例如点在网格外）
        self.selected_cell: Optional[CellPos] = None

    def cell_to_screen_rect(self, row: int, col: int) -> pygame.Rect:
        """逻辑格转换为屏幕上的像素矩形（用于绘制植物占位、高亮框）。"""
        if self._perspective is not None:
            # 透视下单格外包矩形 = 草格四顶点轴对齐包围盒（与多边形植物碰撞一致）
            return self._perspective.cell_aabb(row, col)
        x = self.origin_x + col * CELL_WIDTH
        y = self.origin_y + row * CELL_HEIGHT
        return pygame.Rect(x, y, CELL_WIDTH, CELL_HEIGHT)

    def screen_to_cell(self, screen_pos: Tuple[int, int]) -> Optional[CellPos]:
        """
        屏幕坐标转格子；若点在网格外返回 None。
        边界：恰好在右/下边缘线外视为网格外，避免误吸最后一格之外的点击。
        """
        if self._perspective is not None:
            hit = self._perspective.screen_to_cell(screen_pos)
            return hit

        mx, my = screen_pos
        lx = mx - self.origin_x
        ly = my - self.origin_y
        if lx < 0 or ly < 0:
            return None
        if lx >= GRID_COLS * CELL_WIDTH or ly >= GRID_ROWS * CELL_HEIGHT:
            return None
        col = lx // CELL_WIDTH
        row = ly // CELL_HEIGHT
        return row, col

    def on_mouse_click(self, screen_pos: Tuple[int, int]) -> Optional[CellPos]:
        """
        左键点击时调用：更新选中状态。
        - 点在有效格内：selected_cell 设为该格并返回。
        - 点在网格外：清除选中（None），返回 None。
        """
        cell = self.screen_to_cell(screen_pos)
        self.selected_cell = cell
        return cell

    def draw(self, surface: pygame.Surface, label_font: pygame.font.Font) -> None:
        """
        绘制草地：优先整张贴图（与每格 80×100 对齐）；否则双色棋盘。
        选中高亮最后绘制。
        """
        if self.lawn_background is not None:
            surface.blit(self.lawn_background, (self.origin_x, self.origin_y))
            if LAWN_GRID_LINE_WIDTH > 0:
                for row in range(GRID_ROWS):
                    for col in range(GRID_COLS):
                        rect = self.cell_to_screen_rect(row, col)
                        pygame.draw.rect(surface, COLOR_GRID_LINE, rect, width=LAWN_GRID_LINE_WIDTH)
            if SHOW_LAWN_CELL_LABELS:
                for row in range(GRID_ROWS):
                    for col in range(GRID_COLS):
                        rect = self.cell_to_screen_rect(row, col)
                        label = label_font.render(f"{row},{col}", True, COLOR_CELL_LABEL)
                        lr = label.get_rect(center=rect.center)
                        surface.blit(label, lr)
        elif self._perspective is not None:
            # 背景由 BackgroundManager 绘制；此处仅可选格线/标签
            if LAWN_GRID_LINE_WIDTH > 0:
                for row in range(GRID_ROWS):
                    for col in range(GRID_COLS):
                        rect = self.cell_to_screen_rect(row, col)
                        pygame.draw.rect(surface, COLOR_GRID_LINE, rect, width=LAWN_GRID_LINE_WIDTH)
            if SHOW_LAWN_CELL_LABELS:
                for row in range(GRID_ROWS):
                    for col in range(GRID_COLS):
                        rect = self.cell_to_screen_rect(row, col)
                        label = label_font.render(f"{row},{col}", True, COLOR_CELL_LABEL)
                        lr = label.get_rect(center=rect.center)
                        surface.blit(label, lr)
        else:
            for row in range(GRID_ROWS):
                for col in range(GRID_COLS):
                    rect = self.cell_to_screen_rect(row, col)
                    base = COLOR_GRASS_LIGHT if (row + col) % 2 == 0 else COLOR_GRASS_DARK
                    pygame.draw.rect(surface, base, rect)
                    pygame.draw.rect(surface, COLOR_GRID_LINE, rect, width=1)
                    label = label_font.render(f"{row},{col}", True, COLOR_CELL_LABEL)
                    lr = label.get_rect(center=rect.center)
                    surface.blit(label, lr)

        # 选中高亮最后画，盖在格子上方
        if self.selected_cell is not None:
            sr, sc = self.selected_cell
            if self._perspective is not None:
                poly = self._perspective.get_cell_polygon_screen(sr, sc)
                ol = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
                pygame.draw.polygon(ol, (*COLOR_HIGHLIGHT, 100), poly)
                surface.blit(ol, (0, 0))
                pygame.draw.polygon(surface, COLOR_HIGHLIGHT_BORDER, poly, width=3)
            else:
                highlight = self.cell_to_screen_rect(sr, sc)
                overlay = pygame.Surface((highlight.width, highlight.height), pygame.SRCALPHA)
                overlay.fill((*COLOR_HIGHLIGHT, 90))
                surface.blit(overlay, highlight.topleft)
                pygame.draw.rect(surface, COLOR_HIGHLIGHT_BORDER, highlight, width=3)
