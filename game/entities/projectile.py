"""
阶段一：Projectile 实体。

职责：
- 以固定速度向右平移；
- 提供渲染与 AABB 碰撞所需的 rect；
- 命中时由外层逻辑进行 hp 扣减与销毁。
- 若提供 sprite，则绘制贴图；否则用椭圆占位（与 AGENTS 缺图策略一致）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import pygame


@dataclass
class Projectile:
    rect: pygame.Rect
    speed: float  # 像素/秒：向右
    damage: int
    sprite: Optional[pygame.Surface] = None  # 豌豆等子弹贴图；与 rect 同尺寸时 blit 铺满

    # 子像素累计横坐标：避免每帧 int(dx)=0 导致无法移动
    _x: float = field(init=False)

    def __post_init__(self) -> None:
        self._x = float(self.rect.x)

    def update(self, dt: float) -> None:
        self._x += self.speed * dt
        self.rect.x = int(self._x)

    def render(self, surface: pygame.Surface, fill_color: tuple[int, int, int], outline_color: tuple[int, int, int], outline_width: int) -> None:
        if self.sprite is not None:
            surface.blit(self.sprite, self.rect.topleft)
            return
        pygame.draw.ellipse(surface, fill_color, self.rect)
        pygame.draw.ellipse(surface, outline_color, self.rect, width=outline_width)

