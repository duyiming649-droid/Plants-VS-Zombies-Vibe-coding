"""
白天关卡背景管理：精灵表切分 **或** 独立草坪整图，等比例缩放 + 透视 5×9 种植区映射。

设计要点：
- 禁止将背景简单非等比例拉伸到整窗，避免压扁。
- 精灵表模式：以窗口高度为基准缩放顶条切片，水平按种植区 min/max 居中。
- 独立草坪图模式：整图按窗口「cover」等比例放大并居中裁切，铺满客户区无留边；四角标定在图内像素坐标（可与常量裁切配合）。
"""

from __future__ import annotations

import logging
import math
import os
from typing import List, Optional, Sequence, Tuple

import pygame

from game.config.constants import (
    BACKGROUND_DAY,
    BACKGROUND_NIGHT,
    COLOR_SKY_NIGHT,
    DEBUG_GRID_SHOW_ROW_MIDLINES,
    LAWN_BACKDROP_CROP,
    LAWN_BACKDROP_EQUAL_ROW_REF_COL,
    LAWN_BACKDROP_EQUALIZE_ROW_SCREEN_HEIGHT,
    LAWN_BACKDROP_NIGHT_CROP,
    LAWN_BACKDROP_NIGHT_PATH,
    LAWN_BACKDROP_NIGHT_QUAD_REF,
    LAWN_BACKDROP_NIGHT_REF_SIZE,
    LAWN_BACKDROP_PATH,
    LAWN_BACKDROP_QUAD_REF,
    LAWN_BACKDROP_REF_SIZE,
    LAWN_BACKDROP_ROW_T_BREAKS,
    NIGHT_GRID_EXTRA_OFFSET_Y,
    NIGHT_PERSPECTIVE_COL0_COL1_ROW3_SHIFT_X,
    NIGHT_PERSPECTIVE_COL12_LAST_TWO_ROWS_SHIFT_X,
    NIGHT_PERSPECTIVE_COL12_LAST_TWO_ROWS_STRAIGHTEN_EXTRA,
    NIGHT_PERSPECTIVE_COL_BOUNDARY_STRAIGHTEN,
    NIGHT_PERSPECTIVE_LOWER_ROWS_SHIFT_Y,
    PERSPECTIVE_COL0_COL1_ROW3_SHIFT_X,
    PERSPECTIVE_COL12_LAST_TWO_ROWS_SHIFT_X,
    PERSPECTIVE_COL12_LAST_TWO_ROWS_STRAIGHTEN_EXTRA,
    PERSPECTIVE_COL_BOUNDARY_STRAIGHTEN,
    PERSPECTIVE_LOWER_ROWS_SHIFT_Y,
    USE_LAWN_BACKDROP,
)

logger = logging.getLogger(__name__)

# 仅使用 assets/background；可同时尝试 png / jpg
DEFAULT_SHEET_PATHS = (
    "assets/background/Backgrounds - Day.png",
    "assets/background/Backgrounds - Day.jpg",
)

# 用户文档约定：顶部大图不超过总高约 32.5%（作安全上界，避免裁到下方 Unsodded）
TOP_SLICE_MAX_HEIGHT_FRACTION = 0.325

# 精灵表模式：可种植四角在「顶部场景切片」内（与 detect 后切片尺寸按比例映射到 1410×600 参考）
_PLANTABLE_QUAD_SLICE: Tuple[Tuple[float, float], ...] = (
    (171.0, 105.0),
    (858.0, 105.0),
    (149.0, 568.0),
    (866.0, 568.0),
)

GRID_ROWS = 5
GRID_COLS = 9


def _lerp2(
    a: Tuple[float, float], b: Tuple[float, float], t: float
) -> List[float]:
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]


def _point_in_polygon(x: float, y: float, poly: List[List[float]]) -> bool:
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


def _detect_cyan_key_mask(sheet: pygame.Surface) -> "object":
    """生成 h×w 布尔 mask：典型精灵表青蓝底（用于找内容行）。"""
    import numpy as np

    # array3d 索引为 (w,h,3)，转置为 (h,w,3) 便于按行统计
    a = np.transpose(pygame.surfarray.array3d(sheet), (1, 0, 2))
    r = a[:, :, 0].astype(int)
    g = a[:, :, 1].astype(int)
    b = a[:, :, 2].astype(int)
    return (b > 220) & (r < 40) & (g > 120) & (g < 220)


def detect_top_scene_rect(sheet: pygame.Surface) -> pygame.Rect:
    """
    自动检测「顶部完整白天场景」矩形：取第一个高度较大的非青蓝内容横带。
    若检测异常，回退为高度 = min(600, H*0.275) 的顶条。
    """
    import numpy as np

    w, h = sheet.get_size()

    mask = _detect_cyan_key_mask(sheet)
    content = ~mask
    row_ratio = content.mean(axis=1)
    ys = np.where(row_ratio > 0.08)[0]
    if ys.size == 0:
        fallback_h = min(600, max(400, int(h * 0.275)))
        logger.warning("未检测到顶部场景横带，使用回退高度 %s", fallback_h)
        return pygame.Rect(0, 0, w, min(fallback_h, h))

    # 连续区间
    runs: List[Tuple[int, int]] = []
    start = int(ys[0])
    prev = int(ys[0])
    for y in ys[1:]:
        y = int(y)
        if y != prev + 1:
            runs.append((start, prev))
            start = y
        prev = y
    runs.append((start, prev))

    # 取高度最大的横带（通常是 Background 全幅）
    runs.sort(key=lambda ab: -(ab[1] - ab[0] + 1))
    y0, y1 = runs[0]
    slice_h = y1 - y0 + 1
    max_h = int(h * TOP_SLICE_MAX_HEIGHT_FRACTION)
    if slice_h > max_h:
        slice_h = max_h
        y1 = y0 + slice_h - 1
        logger.info("顶部切片高度按 %.1f%% 上界截断为 %s 行", TOP_SLICE_MAX_HEIGHT_FRACTION * 100, slice_h)

    return pygame.Rect(0, y0, w, min(slice_h, h - y0))


def _placeholder_native_scene(w: int, h: int, label: str) -> pygame.Surface:
    """缺图时占位，避免主循环崩溃（AGENTS：warning + 占位图）。"""
    surf = pygame.Surface((max(32, w), max(32, h)))
    surf.fill((96, 160, 88))
    logger.warning("草坪底图缺失或无效，使用占位 %sx%s label=%s", w, h, label)
    return surf.convert()


def _quad_from_ref(
    ref_quad: Sequence[Tuple[float, float]],
    ref_wh: Tuple[int, int],
    actual_wh: Tuple[int, int],
) -> List[Tuple[float, float]]:
    """将参考分辨率下的四角映射到实际贴图宽高。"""
    rw, rh = float(ref_wh[0]), float(ref_wh[1])
    aw, ah = float(actual_wh[0]), float(actual_wh[1])
    return [(x * aw / rw, y * ah / rh) for x, y in ref_quad]


class BackgroundManager:
    """
    背景底图 + 透视种植网格。主循环中先于 HUD 绘制 `draw()`，再绘制 UI。
    """

    def __init__(
        self,
        window_width: int,
        window_height: int,
        hud_height: int,
        sheet_path: Optional[str] = None,
        sky_color: Tuple[int, int, int] = (118, 198, 235),
        background_type: int = BACKGROUND_DAY,
    ) -> None:
        self.window_width = window_width
        self.window_height = window_height
        self.hud_height = hud_height
        self.background_type = background_type
        self._use_lawn_backdrop = bool(USE_LAWN_BACKDROP)

        # 黑夜模式：优先使用夜间底图；天空色替换为深蓝
        if background_type == BACKGROUND_NIGHT:
            sky_color = COLOR_SKY_NIGHT
            backdrop_path = LAWN_BACKDROP_NIGHT_PATH
        else:
            backdrop_path = LAWN_BACKDROP_PATH

        self.sky_color = sky_color

        use_backdrop = self._use_lawn_backdrop and os.path.isfile(backdrop_path)
        if self._use_lawn_backdrop and not use_backdrop:
            logger.warning("USE_LAWN_BACKDROP 已开启但文件不存在: %s，回退精灵表模式", backdrop_path)
            self._use_lawn_backdrop = False

        if self._use_lawn_backdrop:
            self.sheet_path = backdrop_path
            try:
                self._sheet = pygame.image.load(backdrop_path).convert_alpha()
            except (pygame.error, OSError) as e:
                logger.warning("加载草坪底图失败: %s，使用占位", e)
                self._sheet = _placeholder_native_scene(828, 569, backdrop_path)
            iw, ih = self._sheet.get_size()

            # 按白天/黑夜选取对应的四角标定与裁切参数
            if background_type == BACKGROUND_NIGHT:
                quad_ref = LAWN_BACKDROP_NIGHT_QUAD_REF
                ref_size = LAWN_BACKDROP_NIGHT_REF_SIZE
                crop_cfg = LAWN_BACKDROP_NIGHT_CROP
            else:
                quad_ref = LAWN_BACKDROP_QUAD_REF
                ref_size = LAWN_BACKDROP_REF_SIZE
                crop_cfg = LAWN_BACKDROP_CROP

            quad_on_sheet = _quad_from_ref(quad_ref, ref_size, (iw, ih))

            if crop_cfg is not None:
                cx, cy, cw, ch = crop_cfg
                crop = pygame.Rect(cx, cy, cw, ch)
                crop.clamp_ip(pygame.Rect(0, 0, iw, ih))
                if crop.width < 2 or crop.height < 2:
                    logger.warning("LAWN_BACKDROP_CROP 无效，使用整图")
                    self._native_scene = self._sheet
                    self.slice_rect = pygame.Rect(0, 0, iw, ih)
                    self._quad_slice = quad_on_sheet
                else:
                    self._native_scene = self._sheet.subsurface(crop).copy()
                    self.slice_rect = pygame.Rect(0, 0, crop.width, crop.height)
                    self._quad_slice = [
                        (x - float(crop.x), y - float(crop.y)) for x, y in quad_on_sheet
                    ]
            else:
                self._native_scene = self._sheet
                self.slice_rect = pygame.Rect(0, 0, iw, ih)
                self._quad_slice = quad_on_sheet
            self._sw, self._sh = self._native_scene.get_size()
            # cover：放大至完全盖住窗口，居中裁掉多余边，避免出现两侧/上下天空条
            s_cov = max(
                float(window_width) / float(self._sw),
                float(window_height) / float(self._sh),
            )
            self._scale = s_cov
            self._scaled_w = int(round(self._sw * self._scale))
            self._scaled_h = int(round(self._sh * self._scale))
            self._blit_x = int(round((window_width - self._scaled_w) / 2.0))
            self._blit_y = int(round((window_height - self._scaled_h) / 2.0))
            self._scaled_surface = pygame.transform.smoothscale(
                self._native_scene, (self._scaled_w, self._scaled_h)
            ).convert_alpha()
        else:
            path = sheet_path
            if path is None:
                path = next(
                    (p for p in DEFAULT_SHEET_PATHS if os.path.isfile(p)),
                    DEFAULT_SHEET_PATHS[0],
                )

            self.sheet_path = path
            try:
                self._sheet = pygame.image.load(path).convert_alpha()
            except (pygame.error, OSError) as e:
                logger.warning("加载精灵表失败: %s，使用占位", e)
                self._sheet = _placeholder_native_scene(1410, 600, path)
            self.slice_rect = detect_top_scene_rect(self._sheet)
            self._native_scene = self._sheet.subsurface(self.slice_rect).copy()

            self._sw, self._sh = self._native_scene.get_size()
            ref_w, ref_h = 1410, 600
            sx_q = self._sw / float(ref_w)
            sy_q = self._sh / float(ref_h)
            self._quad_slice = [(x * sx_q, y * sy_q) for x, y in _PLANTABLE_QUAD_SLICE]

            self._scale = float(window_height) / float(self._sh)
            self._scaled_w = int(round(self._sw * self._scale))
            self._scaled_h = int(round(self._sh * self._scale))
            self._blit_y = 0
            qxs = [p[0] for p in self._quad_slice]
            quad_min_x = min(qxs) * self._scale
            quad_max_x = max(qxs) * self._scale
            quad_w_screen = quad_max_x - quad_min_x
            self._blit_x = int(round((window_width - quad_w_screen) / 2.0 - quad_min_x))

            self._scaled_surface = pygame.transform.smoothscale(
                self._native_scene, (self._scaled_w, self._scaled_h)
            ).convert_alpha()

        # 透视格：先在切片坐标生成，再映射到屏幕（独立草坪可走非均匀行 t，贴合草砖横缝）
        self._row_t_breaks = self._resolve_row_t_breaks()
        self._cell_quads_slice = self._build_cell_quads(self._quad_slice)
        self._cell_quads_screen = self._map_quads_to_screen(self._cell_quads_slice)

        # 按白天/黑夜选取透视调节参数：黑夜草方块为矩形网格，不需要额外透视扭曲
        if background_type == BACKGROUND_NIGHT:
            _p_lower_shift = float(NIGHT_PERSPECTIVE_LOWER_ROWS_SHIFT_Y)
            _p_col_straighten = float(NIGHT_PERSPECTIVE_COL_BOUNDARY_STRAIGHTEN)
            _p_col12_straighten = float(NIGHT_PERSPECTIVE_COL12_LAST_TWO_ROWS_STRAIGHTEN_EXTRA)
            _p_col12_shift_x = float(NIGHT_PERSPECTIVE_COL12_LAST_TWO_ROWS_SHIFT_X)
            _p_col01_r3_shift_x = float(NIGHT_PERSPECTIVE_COL0_COL1_ROW3_SHIFT_X)
        else:
            _p_lower_shift = float(PERSPECTIVE_LOWER_ROWS_SHIFT_Y)
            _p_col_straighten = float(PERSPECTIVE_COL_BOUNDARY_STRAIGHTEN)
            _p_col12_straighten = float(PERSPECTIVE_COL12_LAST_TWO_ROWS_STRAIGHTEN_EXTRA)
            _p_col12_shift_x = float(PERSPECTIVE_COL12_LAST_TWO_ROWS_SHIFT_X)
            _p_col01_r3_shift_x = float(PERSPECTIVE_COL0_COL1_ROW3_SHIFT_X)

        # 第 2～5 行相对首行整体下移（首行仅底边下移），再整体平移贴合窗口底
        self._lower_rows_shift_y = _p_lower_shift
        if abs(self._lower_rows_shift_y) > 1e-6:
            self._apply_lower_rows_shift_y(self._lower_rows_shift_y)
        # 整体下移，使网格最底边贴合窗口底像素（与底图 blit 同步平移，草格仍压在图上）
        self._screen_pan_y = self._compute_pan_y_to_align_grid_bottom()
        if abs(self._screen_pan_y) > 1e-6:
            self._apply_screen_vertical_pan(self._screen_pan_y)

        # 黑夜模式：底边对齐后再整体垂直平移（负值=上移），连同底图一起移动
        if background_type == BACKGROUND_NIGHT and abs(NIGHT_GRID_EXTRA_OFFSET_Y) > 1e-6:
            self._apply_screen_vertical_pan(float(NIGHT_GRID_EXTRA_OFFSET_Y))

        self._col_boundary_straighten = _p_col_straighten
        if self._col_boundary_straighten > 1e-6:
            self._straighten_vertical_boundaries_first_three_cols(
                self._col_boundary_straighten
            )

        self._col12_last2_straighten = _p_col12_straighten
        if self._col12_last2_straighten > 1e-6:
            self._straighten_col1_col2_boundaries_last_two_rows(
                self._col12_last2_straighten
            )

        self._col12_last2_shift_x = _p_col12_shift_x
        if abs(self._col12_last2_shift_x) > 1e-6:
            self._shift_col1_col2_boundaries_last_two_rows_x(self._col12_last2_shift_x)

        self._col01_row3_shift_x = _p_col01_r3_shift_x
        if abs(self._col01_row3_shift_x) > 1e-6:
            self._shift_vertical_boundary_one_row_x(
                boundary=1,
                row=2,
                dx=self._col01_row3_shift_x,
            )

        self._first_row_top_y = min(
            self._cell_quads_screen[0][c][0][1] for c in range(GRID_COLS)
        )
        if self._first_row_top_y < self.hud_height:
            if self._use_lawn_backdrop:
                logger.debug(
                    "草坪 cover 模式下首行上缘 y=%s 低于 HUD=%s；点击已在 screen_to_cell 中忽略 HUD 区域",
                    self._first_row_top_y,
                    self.hud_height,
                )
            else:
                logger.warning(
                    "第一排草坪上缘 y=%s 低于 HUD 高度 %s，可能被种子栏遮挡；可调窗口或 HUD 高度",
                    self._first_row_top_y,
                    self.hud_height,
                )

        # 启动时打印一行便于核对是否运行到本版标定（若数值长期不变，说明未保存/未重启或跑错目录）
        _p00 = self.get_cell_polygon_screen(0, 0)[0]
        _left_bottom = min(
            p[0] for p in self.get_cell_polygon_screen(GRID_ROWS - 1, 0)
        )
        _mode = "lawn_backdrop" if self._use_lawn_backdrop else "sprite_sheet"
        logger.info(
            "种植区标定 [%s]: 窗=%sx%s HUD=%s 首格左上=%s 末行首列最左 x=%s blit=(%s,%s) scale=%.4f pan_y=%.2f lower_rows_shift=%.1f col_straighten=%.2f col12_last2_extra=%.2f col12_last2_dx=%.1f col01_r3_dx=%.1f",
            _mode,
            window_width,
            window_height,
            hud_height,
            _p00,
            _left_bottom,
            self._blit_x,
            self._blit_y,
            self._scale,
            self._screen_pan_y,
            self._lower_rows_shift_y,
            self._col_boundary_straighten,
            self._col12_last2_straighten,
            self._col12_last2_shift_x,
            self._col01_row3_shift_x,
        )

    def _shift_vertical_boundary_one_row_x(
        self, boundary: int, row: int, dx: float
    ) -> None:
        """
        将某条列分界线（boundary=1 即 col0|col1）在 **单行** 上的纵线段整体沿 +x 平移 dx。
        boundary 为左起第几条分界（1 表示 col0 与 col1 之间）。
        """
        if abs(dx) < 1e-9 or boundary < 1 or boundary >= GRID_COLS:
            return
        if row < 0 or row >= GRID_ROWS:
            return
        left_cell = self._cell_quads_screen[row][boundary - 1]
        right_cell = self._cell_quads_screen[row][boundary]
        left_cell[1][0] += dx
        left_cell[2][0] += dx
        right_cell[0][0] += dx
        right_cell[3][0] += dx

    def _shift_col1_col2_boundaries_last_two_rows_x(self, dx: float) -> None:
        """
        左起第 1、2 条列分界线（col0|1、col1|2）在 **最后两行** 上，将纵线段整体沿 +x 平移 dx。
        只改左格右侧 p01/p11 与右格左侧 p00/p10；底图不跟随。
        """
        if abs(dx) < 1e-9:
            return
        for boundary in (1, 2):
            for row in (GRID_ROWS - 2, GRID_ROWS - 1):
                left_cell = self._cell_quads_screen[row][boundary - 1]
                right_cell = self._cell_quads_screen[row][boundary]
                left_cell[1][0] += dx
                left_cell[2][0] += dx
                right_cell[0][0] += dx
                right_cell[3][0] += dx

    def _straighten_col1_col2_boundaries_last_two_rows(self, strength: float) -> None:
        """
        左起第 1、2 条列分界线（col0|1、col1|2）在 **最后两行**（0-based row 3、4）
        再向竖直方向收一次：仅改该格内该纵线底端 x，顶角不动（与首段 straighten 相同公式，可叠加）。
        """
        s = max(0.0, min(1.0, float(strength)))
        if s <= 0.0:
            return
        for boundary in (1, 2):
            for row in (GRID_ROWS - 2, GRID_ROWS - 1):
                left_cell = self._cell_quads_screen[row][boundary - 1]
                right_cell = self._cell_quads_screen[row][boundary]
                top_x = 0.5 * (left_cell[1][0] + right_cell[0][0])
                bot_x = 0.5 * (left_cell[2][0] + right_cell[3][0])
                new_bot_x = bot_x + s * (top_x - bot_x)
                left_cell[2][0] = new_bot_x
                right_cell[3][0] = new_bot_x

    def _straighten_vertical_boundaries_first_three_cols(self, strength: float) -> None:
        """
        第 1、2、3 条列分界线（col0|1、col1|2、col2|3）：仅调整该纵线 **底端** x，
        向「顶端正投影」靠拢，上端点不动；strength=1 时底 x 与顶 x 一致（竖直）。
        """
        s = max(0.0, min(1.0, float(strength)))
        if s <= 0.0:
            return
        for boundary in (1, 2, 3):
            for row in range(GRID_ROWS):
                left_cell = self._cell_quads_screen[row][boundary - 1]
                right_cell = self._cell_quads_screen[row][boundary]
                # 左格右边 p01→p11，右格左边 p00→p10；顶不动，只改 p11/p10 的 x
                top_x = 0.5 * (left_cell[1][0] + right_cell[0][0])
                bot_x = 0.5 * (left_cell[2][0] + right_cell[3][0])
                new_bot_x = bot_x + s * (top_x - bot_x)
                left_cell[2][0] = new_bot_x
                right_cell[3][0] = new_bot_x

    def _apply_lower_rows_shift_y(self, dy: float) -> None:
        """
        将第 2～5 行（0-based 行 1..GRID_ROWS-1）整体下移 dy 像素；
        第 1 行仅下边两顶点下移，与第 2 行顶边共线，避免缝裂开。
        顺序须在「底边对齐窗口」的 uniform pan 之前调用。
        """
        if GRID_ROWS < 2:
            return
        for col in range(GRID_COLS):
            q0 = self._cell_quads_screen[0][col]
            # p00,p01,p11,p10 — 底边为 p10、p11
            q0[2][1] += dy
            q0[3][1] += dy
        for row in range(1, GRID_ROWS):
            for col in range(GRID_COLS):
                for p in self._cell_quads_screen[row][col]:
                    p[1] += dy

    @staticmethod
    def _max_vertex_y_screen(
        quads: List[List[List[List[float]]]],
    ) -> float:
        m = float("-inf")
        for row in quads:
            for cell in row:
                for p in cell:
                    if p[1] > m:
                        m = p[1]
        return m

    def _compute_pan_y_to_align_grid_bottom(self) -> float:
        """使所有格顶点中最大 y 落在窗口最后一行像素上。"""
        bottom = self._max_vertex_y_screen(self._cell_quads_screen)
        target = float(self.window_height - 1)
        return target - bottom

    def _apply_screen_vertical_pan(self, dy: float) -> None:
        for row in self._cell_quads_screen:
            for cell in row:
                for p in cell:
                    p[1] += dy
        self._blit_y = int(round(float(self._blit_y) + dy))

    def _boundary_y_screen(self, t: float, s: float) -> float:
        """
        行参数 t∈[0,1]、横向参数 s∈[0,1] 下，种植区顶边（或行界线）上一点的屏幕 Y。
        s 取列中心时用于「等分行带高度」度量（见 Pvz-master 的均匀 GRID_Y 思路，此处仅在一条竖线上对齐屏幕高度）。
        """
        tl, tr, bl, br = (
            self._quad_slice[0],
            self._quad_slice[1],
            self._quad_slice[2],
            self._quad_slice[3],
        )
        row_l = _lerp2(tl, bl, t)
        row_r = _lerp2(tr, br, t)
        p = _lerp2(row_l, row_r, s)
        return float(self._blit_y) + float(p[1]) * float(self._scale)

    def _compute_equal_screen_row_t_breaks(self) -> List[float]:
        """在参考列竖线上，使行界线的屏幕 Y 等距，反解 t[0..GRID_ROWS]。"""
        s_ref = (float(LAWN_BACKDROP_EQUAL_ROW_REF_COL) + 0.5) / float(GRID_COLS)
        s_ref = max(0.001, min(0.999, s_ref))
        y_top = self._boundary_y_screen(0.0, s_ref)
        y_bot = self._boundary_y_screen(1.0, s_ref)
        if abs(y_bot - y_top) < 1e-3:
            return [i / GRID_ROWS for i in range(GRID_ROWS + 1)]

        increasing = y_bot > y_top

        def y_at(tt: float) -> float:
            return self._boundary_y_screen(max(0.0, min(1.0, tt)), s_ref)

        out: List[float] = [0.0]
        for k in range(1, GRID_ROWS):
            frac = k / float(GRID_ROWS)
            target = y_top + frac * (y_bot - y_top)
            lo, hi = 0.0, 1.0
            for _ in range(28):
                mid = (lo + hi) * 0.5
                ym = y_at(mid)
                if increasing:
                    if ym < target:
                        lo = mid
                    else:
                        hi = mid
                else:
                    if ym > target:
                        lo = mid
                    else:
                        hi = mid
            out.append((lo + hi) * 0.5)
        out.append(1.0)
        # 保证严格递增，避免数值误差导致格退化
        for i in range(1, len(out)):
            if out[i] <= out[i - 1] + 1e-6:
                out[i] = min(1.0, out[i - 1] + 1e-4)
        return out

    def _resolve_row_t_breaks(self) -> List[float]:
        """独立草坪：可选屏幕 Y 等分行带；否则用常量 t；精灵表：均匀划分。"""
        if not self._use_lawn_backdrop:
            return [i / GRID_ROWS for i in range(GRID_ROWS + 1)]
        if LAWN_BACKDROP_EQUALIZE_ROW_SCREEN_HEIGHT:
            return self._compute_equal_screen_row_t_breaks()
        ts = list(LAWN_BACKDROP_ROW_T_BREAKS)
        if len(ts) != GRID_ROWS + 1:
            logger.warning(
                "LAWN_BACKDROP_ROW_T_BREAKS 长度应为 %s，实际 %s，回退均匀",
                GRID_ROWS + 1,
                len(ts),
            )
            return [i / GRID_ROWS for i in range(GRID_ROWS + 1)]
        for i in range(1, len(ts)):
            if ts[i] <= ts[i - 1] - 1e-9:
                logger.warning("LAWN_BACKDROP_ROW_T_BREAKS 非递增，回退均匀")
                return [i / GRID_ROWS for i in range(GRID_ROWS + 1)]
        if abs(ts[0]) > 1e-6 or abs(ts[-1] - 1.0) > 1e-6:
            logger.warning("LAWN_BACKDROP_ROW_T_BREAKS 首尾应为 0 与 1，回退均匀")
            return [i / GRID_ROWS for i in range(GRID_ROWS + 1)]
        return ts

    def _build_cell_quads(
        self, quad: List[Tuple[float, float]]
    ) -> List[List[List[List[float]]]]:
        tl, tr, bl, br = quad
        row_ts = self._row_t_breaks
        rows: List[List[List[List[float]]]] = []
        for row in range(GRID_ROWS):
            t0 = row_ts[row]
            t1 = row_ts[row + 1]
            row_l_top = _lerp2(tl, bl, t0)
            row_r_top = _lerp2(tr, br, t0)
            row_l_bot = _lerp2(tl, bl, t1)
            row_r_bot = _lerp2(tr, br, t1)
            row_cells: List[List[List[float]]] = []
            for col in range(GRID_COLS):
                s0 = col / GRID_COLS
                s1 = (col + 1) / GRID_COLS
                p00 = _lerp2(row_l_top, row_r_top, s0)
                p01 = _lerp2(row_l_top, row_r_top, s1)
                p11 = _lerp2(row_l_bot, row_r_bot, s1)
                p10 = _lerp2(row_l_bot, row_r_bot, s0)
                row_cells.append([p00, p01, p11, p10])
            rows.append(row_cells)
        return rows

    def _map_quads_to_screen(
        self, quads: List[List[List[List[float]]]]
    ) -> List[List[List[List[float]]]]:
        out: List[List[List[List[float]]]] = []
        bx, by = self._blit_x, self._blit_y
        s = self._scale
        for row in range(GRID_ROWS):
            row_out: List[List[List[float]]] = []
            for col in range(GRID_COLS):
                q = quads[row][col]
                row_out.append([[bx + p[0] * s, by + p[1] * s] for p in q])
            out.append(row_out)
        return out

    def slice_sheet_rect(
        self, rect: pygame.Rect, remove_cyan_bg: bool = True
    ) -> pygame.Surface:
        """
        从整张精灵表切出子图并保留 Alpha；可选去除典型青蓝底，避免碎件边缘蓝边。
        """
        part = self._sheet.subsurface(rect).copy().convert_alpha()
        if not remove_cyan_bg:
            return part
        w, h = part.get_size()
        part.lock()
        try:
            for yy in range(h):
                for xx in range(w):
                    c = part.get_at((xx, yy))
                    if c.r < 45 and c.g > 120 and c.b > 200:
                        part.set_at((xx, yy), (c.r, c.g, c.b, 0))
        finally:
            part.unlock()
        return part

    def draw(self, screen: pygame.Surface) -> None:
        """绘制底图：独立草坪图为 cover 铺满；精灵表模式为天空 + 顶条居中。"""
        screen.fill(self.sky_color)
        screen.blit(self._scaled_surface, (self._blit_x, self._blit_y))

    def draw_debug_grid(self, screen: pygame.Surface) -> None:
        """
        在屏幕上绘制 5×9 半透明红框（透视四边形），用于对齐校验。
        可选在每行「行中带」画黄色横线（行参数取相邻行界中点），便于检查植物水平对齐。
        """
        dbg = pygame.Surface((self.window_width, self.window_height), pygame.SRCALPHA)
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                poly = self.get_cell_polygon_screen(row, col)
                pygame.draw.polygon(dbg, (255, 0, 0, 72), poly, width=2)
        if DEBUG_GRID_SHOW_ROW_MIDLINES:
            ts = self._row_t_breaks
            for row in range(GRID_ROWS):
                t_mid = (ts[row] + ts[row + 1]) * 0.5
                tl, tr, bl, br = (
                    self._quad_slice[0],
                    self._quad_slice[1],
                    self._quad_slice[2],
                    self._quad_slice[3],
                )
                row_l = _lerp2(tl, bl, t_mid)
                row_r = _lerp2(tr, br, t_mid)
                bx, by = self._blit_x, self._blit_y
                s = self._scale
                x0 = int(round(bx + row_l[0] * s))
                y0 = int(round(by + row_l[1] * s))
                x1 = int(round(bx + row_r[0] * s))
                y1 = int(round(by + row_r[1] * s))
                pygame.draw.line(dbg, (255, 255, 0, 160), (x0, y0), (x1, y1), width=1)
        screen.blit(dbg, (0, 0))

    def get_cell_polygon_screen(self, row: int, col: int) -> List[Tuple[int, int]]:
        q = self._cell_quads_screen[row][col]
        return [(int(p[0]), int(p[1])) for p in q]

    def cell_aabb(self, row: int, col: int) -> pygame.Rect:
        """轴对齐包围盒：供植物矩形、简单碰撞与 UI 高亮使用。"""
        poly = self.get_cell_polygon_screen(row, col)
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        return pygame.Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))

    def row_aabb(self, row: int) -> pygame.Rect:
        """整行 9 格的并集包围盒（僵尸行高、阳光落点）。"""
        r0 = self.cell_aabb(row, 0)
        for c in range(1, GRID_COLS):
            r0.union_ip(self.cell_aabb(row, c))
        return r0

    @staticmethod
    def _dist2(a: List[float], b: List[float]) -> float:
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def cell_edge_metrics(self, row: int, col: int) -> Tuple[float, float]:
        """
        用透视格四边形边长估计「本格」宽高（比轴对齐 AABB 更紧，避免占位横跨多格）。
        顺序：p00=左上, p01=右上, p11=右下, p10=左下。
        """
        q = self._cell_quads_screen[row][col]
        p00, p01, p11, p10 = q
        w = (self._dist2(p00, p01) + self._dist2(p10, p11)) * 0.5
        h = (self._dist2(p00, p10) + self._dist2(p01, p11)) * 0.5
        return w, h

    def cell_plant_rect(self, row: int, col: int, fill_ratio: float = 0.95) -> pygame.Rect:
        """
        单格植物占位：尺寸≈格边长×fill_ratio，底边对齐本格下边中点附近（不跨格）。
        """
        q = self._cell_quads_screen[row][col]
        p00, p01, p11, p10 = q
        w, h = self.cell_edge_metrics(row, col)
        pw = int(max(6, round(w * fill_ratio)))
        ph = int(max(6, round(h * fill_ratio)))
        mid_top = ((p00[0] + p01[0]) * 0.5, (p00[1] + p01[1]) * 0.5)
        mid_bot = ((p10[0] + p11[0]) * 0.5, (p10[1] + p11[1]) * 0.5)
        cx = (mid_top[0] + mid_bot[0]) * 0.5
        bottom_y = mid_bot[1] - 1.0
        rect = pygame.Rect(0, 0, pw, ph)
        rect.midbottom = (int(round(cx)), int(round(bottom_y)))
        return rect

    def row_average_cell_width(self, row: int) -> float:
        return sum(self.cell_edge_metrics(row, c)[0] for c in range(GRID_COLS)) / GRID_COLS

    def row_average_cell_height(self, row: int) -> float:
        return sum(self.cell_edge_metrics(row, c)[1] for c in range(GRID_COLS)) / GRID_COLS

    def row_grass_bottom_y(self, row: int) -> int:
        """该行 9 格下边中点的平均 Y，僵尸脚底对齐用（透视行底）。"""
        acc = 0.0
        for c in range(GRID_COLS):
            q = self._cell_quads_screen[row][c]
            p10, p11 = q[3], q[2]
            acc += (p10[1] + p11[1]) * 0.5
        return int(round(acc / GRID_COLS))

    def reference_cell_size_for_row(self, row: int, ref_col: int = 4) -> Tuple[int, int]:
        """该行「标准草格」像素宽高（取参考列，与僵尸占位一致）。"""
        w, h = self.cell_edge_metrics(row, ref_col)
        return max(1, int(round(w))), max(1, int(round(h)))

    def average_cell_width_all_rows(self) -> float:
        """用于僵尸移速：走过一格的参考像素宽度。"""
        return sum(self.row_average_cell_width(r) for r in range(GRID_ROWS)) / GRID_ROWS

    def grid_area_rect(self) -> pygame.Rect:
        """逻辑草坪外包矩形（与 lawn_screen_bounds 一致，便于文档中的 GRID_AREA）。"""
        return self.lawn_screen_bounds()

    def plant_foot_anchor(self, row: int, col: int) -> Tuple[int, int]:
        """植物脚部：格子下边中点略上移。"""
        q = self._cell_quads_screen[row][col]
        bx = (q[2][0] + q[3][0]) * 0.5
        by = (q[2][1] + q[3][1]) * 0.5
        return int(bx), int(by - 4)

    def screen_to_cell(self, screen_pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        mx, my = screen_pos
        # 顶部 UI 区域不响应种植（cover 背景时首行可能几何上延伸到 HUD 下方）
        if my < self.hud_height:
            return None
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                if _point_in_polygon(mx, my, self._cell_quads_screen[row][col]):
                    return row, col
        return None

    def lawn_screen_bounds(self) -> pygame.Rect:
        """整块可种植区在屏幕上的外包矩形（用于阳光横向随机范围等）。"""
        r = self.cell_aabb(0, 0)
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                r.union_ip(self.cell_aabb(row, col))
        return r

    def point_in_plantable_lawn(self, x: int, y: int) -> bool:
        """用于判断僵尸中心是否已进入可种植草坪四边形内。"""
        tl, tr, br, bl = (
            self._cell_quads_screen[0][0][0],
            self._cell_quads_screen[0][GRID_COLS - 1][1],
            self._cell_quads_screen[GRID_ROWS - 1][GRID_COLS - 1][2],
            self._cell_quads_screen[GRID_ROWS - 1][0][3],
        )
        poly = [list(tl), list(tr), list(br), list(bl)]
        return _point_in_polygon(float(x), float(y), poly)

    @property
    def approximate_cell_step(self) -> Tuple[float, float]:
        """
        兼容旧常量：透视下用第 0 行平均宽高作为「参考步长」（非精确物理格宽）。
        """
        r = self.row_aabb(0)
        return r.width / GRID_COLS, r.height
