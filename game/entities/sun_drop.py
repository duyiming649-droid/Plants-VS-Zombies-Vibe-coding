"""
可收集阳光：支持 Pvz-master 风格序列帧循环播放、平滑下落与天空掉落随机轨迹。

天空掉落：随机生成间隔、下落时长、草坪内落点纵向范围、横向正弦摆动；
向日葵产出：竖直下落，落点带小幅纵向抖动。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional

import pygame

from game.config.constants import (
    COLOR_SUN_DROP,
    COLOR_SUN_DROP_OUTLINE,
    SUN_DROP_RENDER_HEIGHT,
    SUN_DROP_RENDER_WIDTH,
    SUNLIGHT_FRAME_SECONDS,
    SUN_COLLECT_AMOUNT,
)


@dataclass
class SunDrop:
    """屏幕内下落、可点击收集的阳光。"""

    x: float
    y: float
    start_x: float
    start_y: float
    target_x: float
    target_y: float
    elapsed: float
    duration: float
    radius: int
    collect_value: int = SUN_COLLECT_AMOUNT
    frames: Optional[List[pygame.Surface]] = None
    anim_index: int = 0
    anim_elapsed: float = 0.0
    # 天空专用：绕目标竖线的横向摆动幅度（像素）；向日葵产出为 0
    drift_amp: float = 0.0

    def update(self, dt: float) -> None:
        """平滑插值下落（smoothstep）；无关键帧时仍可运动。"""
        self.elapsed += dt
        t = min(1.0, self.elapsed / self.duration) if self.duration > 0 else 1.0
        te = t * t * (3.0 - 2.0 * t)
        self.y = self.start_y + (self.target_y - self.start_y) * te
        bx = self.start_x + (self.target_x - self.start_x) * te
        self.x = bx + self.drift_amp * math.sin(t * math.pi)

        if self.frames:
            self.anim_elapsed += dt
            step = max(0.001, float(SUNLIGHT_FRAME_SECONDS))
            n = len(self.frames)
            while self.anim_elapsed >= step:
                self.anim_elapsed -= step
                self.anim_index = (self.anim_index + 1) % n

    def contains_point(self, px: float, py: float) -> bool:
        dx = px - self.x
        dy = py - self.y
        return dx * dx + dy * dy <= float(self.radius * self.radius)

    def render(self, surface: pygame.Surface) -> None:
        """有关键帧则缩放绘制；缺失时降级为圆形占位（符合 AGENTS）。"""
        if self.frames:
            raw = self.frames[self.anim_index % len(self.frames)]
            w = max(1, int(SUN_DROP_RENDER_WIDTH))
            h = max(1, int(SUN_DROP_RENDER_HEIGHT))
            scaled = pygame.transform.smoothscale(raw, (w, h))
            rect = scaled.get_rect(center=(int(round(self.x)), int(round(self.y))))
            surface.blit(scaled, rect)
            return
        pygame.draw.circle(surface, COLOR_SUN_DROP, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(
            surface, COLOR_SUN_DROP_OUTLINE, (int(self.x), int(self.y)), self.radius, width=2
        )
