"""
PvZ 场景加载器（基于 assets/background/Backgrounds - Day.png）。

实现目标：
1) 识别并裁剪精灵表上半部分完整场景，统一输出 800x600。
2) 将场景分层为：房子/道路背景层 + 可种植网格层。
3) 生成 5x9 透视网格坐标，并提供“植物脚部锚点（格子中心偏下）”。
4) 支持鼠标点击放置占位方块，验证点击映射和渲染落点。

说明：
- 顶部完整场景在源表中的行区间为 y=35..634（高 600）。
- 由于场景存在透视，网格使用四边形插值，不使用等宽等高直角格。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame

# --- 源资源与裁剪参数（仅用 assets/background 下的图）---
BACKGROUND_SHEET_PATH = "assets/background/Backgrounds - Day.png"
TOP_SCENE_RECT = pygame.Rect(0, 35, 1410, 600)  # 上半部分完整草坪场景
SCENE_SIZE = (800, 600)  # 统一目标分辨率

# 可种植草坪四角（基于 TOP_SCENE_RECT -> 800x600 后的像素坐标）
# 顺序：左上、右上、左下、右下
PLANTABLE_QUAD = (
    (127.0, 260.0),
    (565.0, 260.0),
    (137.0, 540.0),
    (570.0, 540.0),
)

GRID_ROWS = 5
GRID_COLS = 9


@dataclass(frozen=True)
class CellIndex:
    """网格索引：row 0..4，col 0..8。"""

    row: int
    col: int


class PvZSceneLoader:
    """
    简单场景加载器：
    - draw() 循环绘制背景层 + 网格层 + 占位方块
    - on_mouse_click() 将鼠标点映射到透视网格并放置占位方块
    """

    def __init__(self, window_size: Tuple[int, int] = SCENE_SIZE) -> None:
        self.window_size = window_size
        self._sheet = pygame.image.load(BACKGROUND_SHEET_PATH).convert_alpha()

        self.scene_full = self._build_scene_full()
        self.house_road_layer, self.plantable_grid_layer = self._split_layers(self.scene_full)
        self.cell_quads = self._build_cell_quads()
        self.placed_blocks: Dict[CellIndex, pygame.Color] = {}

    def _build_scene_full(self) -> pygame.Surface:
        """裁剪上半完整场景，并缩放为 800x600。"""
        top_scene = self._sheet.subsurface(TOP_SCENE_RECT).copy()
        if top_scene.get_size() == self.window_size:
            return top_scene.convert_alpha()
        return pygame.transform.smoothscale(top_scene, self.window_size).convert_alpha()

    def _split_layers(self, scene: pygame.Surface) -> Tuple[pygame.Surface, pygame.Surface]:
        """
        分层输出：
        - house_road_layer：场景去掉草坪可种植区（该区域 alpha=0）
        - plantable_grid_layer：只保留可种植草坪区（其余 alpha=0）
        """
        w, h = scene.get_size()
        polygon = [PLANTABLE_QUAD[0], PLANTABLE_QUAD[1], PLANTABLE_QUAD[3], PLANTABLE_QUAD[2]]

        # 只保留草坪
        grid_layer = scene.copy().convert_alpha()
        keep_mask = pygame.Surface((w, h), pygame.SRCALPHA)
        keep_mask.fill((0, 0, 0, 0))
        pygame.draw.polygon(keep_mask, (255, 255, 255, 255), polygon)
        grid_layer.blit(keep_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        # 去掉草坪，只保留房子/道路/围栏等
        house_road = scene.copy().convert_alpha()
        cut_mask = pygame.Surface((w, h), pygame.SRCALPHA)
        cut_mask.fill((255, 255, 255, 255))
        pygame.draw.polygon(cut_mask, (255, 255, 255, 0), polygon)
        house_road.blit(cut_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return house_road, grid_layer

    def _build_cell_quads(self) -> List[List[List[float]]]:
        """
        透视网格算法（5x9）：
        通过四边形双线性插值，将可种植区域切分为 45 个小四边形格。
        """
        tl, tr, bl, br = PLANTABLE_QUAD
        rows: List[List[List[float]]] = []
        for row in range(GRID_ROWS):
            t0 = row / GRID_ROWS
            t1 = (row + 1) / GRID_ROWS
            row_l_top = _lerp2(tl, bl, t0)
            row_r_top = _lerp2(tr, br, t0)
            row_l_bottom = _lerp2(tl, bl, t1)
            row_r_bottom = _lerp2(tr, br, t1)

            row_cells: List[List[float]] = []
            for col in range(GRID_COLS):
                s0 = col / GRID_COLS
                s1 = (col + 1) / GRID_COLS
                p00 = _lerp2(row_l_top, row_r_top, s0)      # 左上
                p01 = _lerp2(row_l_top, row_r_top, s1)      # 右上
                p11 = _lerp2(row_l_bottom, row_r_bottom, s1)  # 右下
                p10 = _lerp2(row_l_bottom, row_r_bottom, s0)  # 左下
                row_cells.append([p00, p01, p11, p10])
            rows.append(row_cells)
        return rows

    def get_cell_polygon(self, cell: CellIndex) -> List[Tuple[int, int]]:
        """返回单元格四边形（整数像素）。"""
        quad = self.cell_quads[cell.row][cell.col]
        return [(int(p[0]), int(p[1])) for p in quad]

    def get_cell_foot_anchor(self, cell: CellIndex) -> Tuple[int, int]:
        """
        植物脚部锚点：格子下边中心略上移。
        这样植物“脚”落在格子中心偏下，视觉上更接近原作种植落点。
        """
        q = self.cell_quads[cell.row][cell.col]
        bx = (q[2][0] + q[3][0]) * 0.5
        by = (q[2][1] + q[3][1]) * 0.5
        return int(bx), int(by - 4)

    def mouse_to_cell(self, pos: Tuple[int, int]) -> Optional[CellIndex]:
        """
        点击映射：
        逐格做点在四边形测试（45 格，足够快），可兼容透视导致的非矩形单元。
        """
        mx, my = pos
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                quad = self.cell_quads[row][col]
                if _point_in_polygon(mx, my, quad):
                    return CellIndex(row=row, col=col)
        return None

    def on_mouse_click(self, pos: Tuple[int, int], button: int = 1) -> None:
        """
        左键放置占位，右键移除占位。
        """
        cell = self.mouse_to_cell(pos)
        if cell is None:
            return
        if button == 1:
            shade = 100 + int((cell.row / max(1, GRID_ROWS - 1)) * 90)
            self.placed_blocks[cell] = pygame.Color(40, shade, 70, 210)
        elif button == 3:
            self.placed_blocks.pop(cell, None)

    def draw(self, screen: pygame.Surface, draw_grid_debug: bool = True) -> None:
        """按层绘制：背景层 -> 可种植层 -> 占位方块。"""
        screen.blit(self.house_road_layer, (0, 0))
        screen.blit(self.plantable_grid_layer, (0, 0))

        if draw_grid_debug:
            for row in range(GRID_ROWS):
                for col in range(GRID_COLS):
                    poly = self.get_cell_polygon(CellIndex(row, col))
                    pygame.draw.polygon(screen, (255, 255, 255, 80), poly, width=1)

        for cell, color in self.placed_blocks.items():
            foot_x, foot_y = self.get_cell_foot_anchor(cell)
            # 行越靠下，占位略大，模拟近大远小
            k = 0.82 + 0.28 * (cell.row / max(1, GRID_ROWS - 1))
            w = int(34 * k)
            h = int(48 * k)
            rect = pygame.Rect(foot_x - w // 2, foot_y - h, w, h)
            pygame.draw.rect(screen, color, rect, border_radius=5)
            pygame.draw.rect(screen, (20, 30, 20), rect, width=2, border_radius=5)

    def slice_part_with_alpha(self, rect: pygame.Rect, remove_cyan_bg: bool = True) -> pygame.Surface:
        """
        从精灵表切分零件并保留透明通道。

        处理蓝边问题：
        - 资源图中有大量青蓝底色，切小片（如单行草皮、门框）时容易在边缘带蓝。
        - 开启 remove_cyan_bg 后，会把典型青蓝底色像素 alpha 置 0。
        """
        part = self._sheet.subsurface(rect).copy().convert_alpha()
        if not remove_cyan_bg:
            return part

        w, h = part.get_size()
        part.lock()
        try:
            for y in range(h):
                for x in range(w):
                    c = part.get_at((x, y))
                    # 典型青蓝背景阈值：R 低、G/B 高
                    if c.r < 45 and c.g > 120 and c.b > 200:
                        part.set_at((x, y), (c.r, c.g, c.b, 0))
        finally:
            part.unlock()
        return part


def _lerp2(a: Tuple[float, float], b: Tuple[float, float], t: float) -> List[float]:
    """二维线性插值。"""
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]


def _point_in_polygon(x: float, y: float, poly: List[List[float]]) -> bool:
    """射线法判断点是否在四边形内。"""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        intersects = ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-9) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def run_demo() -> None:
    """独立演示入口：左键放置占位，右键删除，ESC 退出。"""
    pygame.init()
    screen = pygame.display.set_mode(SCENE_SIZE)
    pygame.display.set_caption("PvZ Scene Loader Demo (800x600)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("microsoftyahei,simhei,arial", 20)

    scene = PvZSceneLoader(window_size=SCENE_SIZE)

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        _ = dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                scene.on_mouse_click(event.pos, button=event.button)

        scene.draw(screen, draw_grid_debug=True)
        tip = font.render("左键放置，占位脚点在格子下中；右键删除；ESC 退出", True, (255, 245, 220))
        pygame.draw.rect(screen, (0, 0, 0, 110), pygame.Rect(8, 8, tip.get_width() + 12, tip.get_height() + 8))
        screen.blit(tip, (14, 12))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    run_demo()
