"""
僵尸实体：行走、啃食、受击；普通僵尸 Idle/Eat；铁桶/路障有护具时用对应行走/啃食序列，
铁桶 hp≤max_hp//3、路障 hp≤max_hp//2 后与普通僵尸一致；读报僵尸持报时走报纸序列，
hp≤(max_hp*2)//3 掉报后改用 NoPaper 序列且移速×NEWSPAPER_RAGE_SPEED_MULTIPLIER（死亡用专用 LostHead / Die + 通用飞头）。

啃食触发：两碰撞箱中心在 dx/dy 容差内（透视下须放宽纵向）；进入啃食后对齐双方中心（脚底锚点与 rect.midbottom 一致）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, List, Optional

import pygame

from game.config.constants import (
    NEWSPAPER_DISPLAY_SCALE,
    NEWSPAPER_RAGE_SPEED_MULTIPLIER,
    PLANT_ID_SPIKEWEED,
    ZOMBIE_BITE_DAMAGE,
    ZOMBIE_BITE_INTERVAL,
    ZOMBIE_BOOM_DIE_FRAME_SECONDS,
    ZOMBIE_DIE_FRAME_SECONDS,
    ZOMBIE_EAT_CENTER_CONTACT_MAX_DX_PX,
    ZOMBIE_EAT_CENTER_CONTACT_MAX_DY_PX,
    ZOMBIE_EAT_FRAME_SECONDS,
    ZOMBIE_HEAD_FRAME_SECONDS,
    ZOMBIE_HEAD_GRAVITY,
    ZOMBIE_HEAD_INITIAL_VX,
    ZOMBIE_HEAD_INITIAL_VY,
    ZOMBIE_HEADLESS_FRAME_SECONDS,
    ZOMBIE_RENDER_HEIGHT,
    ZOMBIE_RENDER_WIDTH,
    ZOMBIE_HURT_FLASH_SECONDS,
    ZOMBIE_WALK_FRAME_SECONDS,
)

if TYPE_CHECKING:
    from game.entities.plant import Plant, PlantCellPos


@dataclass
class ZombieHeadEffect:
    """子弹爆头时与 Headless 同步播放的飞头序列 + 简单抛物线位移。"""

    frames: List[pygame.Surface]
    x: float
    y: float
    # 该行草皮底边（与僵尸 lane_bottom / 调试红线一致）：飞头中心 y 不得大于此值，避免头沉入草坪下方
    max_center_y: float
    vx: float = ZOMBIE_HEAD_INITIAL_VX
    vy: float = ZOMBIE_HEAD_INITIAL_VY
    idx: int = 0
    elapsed: float = 0.0
    frames_done: bool = False

    def update(self, dt: float) -> None:
        if not self.frames_done:
            self.elapsed += dt
            step = max(0.001, float(ZOMBIE_HEAD_FRAME_SECONDS))
            while self.elapsed >= step:
                self.elapsed -= step
                if self.idx < len(self.frames) - 1:
                    self.idx += 1
                else:
                    self.frames_done = True
                    break
        self.vy += float(ZOMBIE_HEAD_GRAVITY) * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        # 贴图以中心为锚，底边 = center_y + H/2，不得超过该行草皮底（lane_bottom）
        if self.y > self.max_center_y:
            self.y = self.max_center_y
            if self.vy > 0.0:
                self.vy = 0.0


@dataclass
class Zombie:
    rect: pygame.Rect
    row: int
    walk_speed: float  # 像素/秒，向左
    hp: int
    lane_bottom: int
    eating: bool = False
    bite_timer: float = 0.0
    eating_target: "PlantCellPos | None" = None
    head_radius: int = 9
    walk_frames: Optional[List[pygame.Surface]] = None
    eat_frames: Optional[List[pygame.Surface]] = None
    headless_frames: Optional[List[pygame.Surface]] = None
    die_frames: Optional[List[pygame.Surface]] = None
    head_frames: Optional[List[pygame.Surface]] = None
    burn_frames: Optional[List[pygame.Surface]] = None  # 土豆地雷等：化为灰烬 BoomDie 序列
    hurt_idle_frames: Optional[List[pygame.Surface]] = None  # 受击瞬间（行走）：HIdle 与 Idle 同序号
    hurt_eat_frames: Optional[List[pygame.Surface]] = None  # 受击瞬间（啃食）：HEat 与 Eat 同序号
    spikeweed_damage_elapsed: float = 0.0  # 站在地刺格内累计，达间隔则受击
    # 铁桶/路障：满血上限；普通僵尸为 0 时在 __post_init__ 用初始 hp 填充
    max_hp: int = 0
    is_buckethead: bool = False
    has_bucket: bool = False
    bucket_walk_frames: Optional[List[pygame.Surface]] = None
    bucket_eat_frames: Optional[List[pygame.Surface]] = None
    is_conehead: bool = False
    has_cone: bool = False
    cone_walk_frames: Optional[List[pygame.Surface]] = None
    cone_eat_frames: Optional[List[pygame.Surface]] = None
    is_newspaper: bool = False
    has_newspaper: bool = False
    newspaper_walk_frames: Optional[List[pygame.Surface]] = None  # 持报行走
    newspaper_eat_frames: Optional[List[pygame.Surface]] = None  # 持报啃食

    _x: float = field(init=False)
    _anim_elapsed: float = field(default=0.0, repr=False)
    _walk_idx: int = field(default=0, repr=False)
    _eat_idx: int = field(default=0, repr=False)
    # 被子弹击杀后的死亡演出：headless → die；爆炸击杀：burn（无飞头）
    _death_phase: Optional[str] = field(default=None, repr=False)  # "headless" | "die" | "burn"
    _headless_idx: int = field(default=0, repr=False)
    _die_idx: int = field(default=0, repr=False)
    _burn_idx: int = field(default=0, repr=False)
    _death_anim_elapsed: float = field(default=0.0, repr=False)
    _head_effect: Optional[ZombieHeadEffect] = field(default=None, repr=False)
    _hurt_flash_remaining: float = field(default=0.0, repr=False)  # >0 时绘制 HIdle 而非 Idle/Eat

    def __post_init__(self) -> None:
        self._x = float(self.rect.x)
        if self.max_hp <= 0:
            self.max_hp = max(1, int(self.hp))

    def _walk_frames_active(self) -> Optional[List[pygame.Surface]]:
        """有铁桶/路障时用对应行走序列，掉护具后与普僵相同。"""
        if self.is_buckethead and self.has_bucket:
            return self.bucket_walk_frames
        if self.is_conehead and self.has_cone:
            return self.cone_walk_frames
        if self.is_newspaper and self.has_newspaper:
            return self.newspaper_walk_frames
        return self.walk_frames

    def _eat_frames_active(self) -> Optional[List[pygame.Surface]]:
        if self.is_buckethead and self.has_bucket:
            return self.bucket_eat_frames
        if self.is_conehead and self.has_cone:
            return self.cone_eat_frames
        if self.is_newspaper and self.has_newspaper:
            return self.newspaper_eat_frames
        return self.eat_frames

    def _body_animation_ready(self) -> bool:
        w, e = self._walk_frames_active(), self._eat_frames_active()
        return bool(w and e)

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def should_keep_in_list(self) -> bool:
        """hp>0 或仍在播放死亡序列（供主循环保留实体直到 die 播完）。"""
        if self.hp > 0:
            return True
        return self._death_phase is not None

    def take_damage(self, damage: int, *, from_projectile: bool = True, from_burn: bool = False) -> None:
        if self.hp <= 0:
            return
        self.hp -= int(damage)
        if self.hp > 0:
            # 铁桶：血量 ≤ 满血/3 时掉桶；路障：≤ 满血/2 时掉路障；帧序号重置避免与护具序列长度不一致
            if self.is_buckethead and self.has_bucket and self.hp <= self.max_hp // 3:
                self.has_bucket = False
                self._walk_idx = 0
                self._eat_idx = 0
                self._anim_elapsed = 0.0
            if self.is_conehead and self.has_cone and self.hp <= self.max_hp // 2:
                self.has_cone = False
                self._walk_idx = 0
                self._eat_idx = 0
                self._anim_elapsed = 0.0
            # 读报：hp≤满血的 2/3 时掉报，移速加倍（对齐 marblexu health<=NORMAL_HEALTH 时 helmet=False 且 speed=2）
            if self.is_newspaper and self.has_newspaper and self.hp <= (self.max_hp * 2) // 3:
                self.has_newspaper = False
                self.walk_speed *= float(NEWSPAPER_RAGE_SPEED_MULTIPLIER)
                self._walk_idx = 0
                self._eat_idx = 0
                self._anim_elapsed = 0.0
            # 未死：受击闪白（读报僵尸全程不播普僵 HIdle/HEat；护具状态无专用 H 图同理）
            if (
                not (self.is_buckethead and self.has_bucket)
                and not (self.is_conehead and self.has_cone)
                and not self.is_newspaper
            ):
                if (self.hurt_idle_frames and len(self.hurt_idle_frames) > 0) or (
                    self.hurt_eat_frames and len(self.hurt_eat_frames) > 0
                ):
                    self._hurt_flash_remaining = float(ZOMBIE_HURT_FLASH_SECONDS)
            return
        self.hp = 0
        self._clear_eating()
        # 爆炸灰烬：不播掉脑袋与飞头
        if from_burn and self.burn_frames and len(self.burn_frames) > 0:
            self._death_phase = "burn"
            self._burn_idx = 0
            self._death_anim_elapsed = 0.0
            self._head_effect = None
            return
        # 仅子弹击杀且资源齐全时播 Headless→die；否则直接退场
        if from_projectile and self.headless_frames and self.die_frames:
            self._death_phase = "headless"
            self._headless_idx = 0
            self._die_idx = 0
            self._death_anim_elapsed = 0.0
            self._spawn_head_effect()
        else:
            self._death_phase = None

    def _spawn_head_effect(self) -> None:
        if not self.head_frames:
            return
        half_h = float(ZOMBIE_RENDER_HEIGHT) * 0.5
        # 与调试网格「行底红线」一致：僵尸脚底 lane_bottom 即该行草皮下缘
        max_cy = float(self.lane_bottom) - half_h
        start_y = float(self.rect.top + max(8, self.rect.height // 6))
        if start_y > max_cy:
            start_y = max_cy
        self._head_effect = ZombieHeadEffect(
            frames=self.head_frames,
            x=float(self.rect.centerx),
            y=start_y,
            max_center_y=max_cy,
        )

    def _clear_eating(self) -> None:
        self.eating = False
        self.eating_target = None
        self.bite_timer = 0.0
        self._anim_elapsed = 0.0

    def update_death_animation(self, dt: float) -> None:
        """hp==0 时推进 Headless / die；飞头与 headless 同周期更新。"""
        if self.hp > 0 or self._death_phase is None:
            return
        if self._head_effect is not None:
            self._head_effect.update(dt)

        if self._death_phase == "headless":
            n = len(self.headless_frames or [])
            if n <= 0:
                self._death_phase = "die"
                self._die_idx = 0
                self._death_anim_elapsed = 0.0
                return
            self._death_anim_elapsed += dt
            step = max(0.001, float(ZOMBIE_HEADLESS_FRAME_SECONDS))
            while self._death_anim_elapsed >= step:
                self._death_anim_elapsed -= step
                self._headless_idx += 1
                if self._headless_idx >= n:
                    self._death_phase = "die"
                    self._die_idx = 0
                    self._death_anim_elapsed = 0.0
                    break
        elif self._death_phase == "die":
            n = len(self.die_frames or [])
            if n <= 0:
                self._death_phase = None
                return
            self._death_anim_elapsed += dt
            step = max(0.001, float(ZOMBIE_DIE_FRAME_SECONDS))
            while self._death_anim_elapsed >= step:
                self._death_anim_elapsed -= step
                self._die_idx += 1
                if self._die_idx >= n:
                    self._death_phase = None
                    break
        elif self._death_phase == "burn":
            n = len(self.burn_frames or [])
            if n <= 0:
                self._death_phase = None
                return
            self._death_anim_elapsed += dt
            step = max(0.001, float(ZOMBIE_BOOM_DIE_FRAME_SECONDS))
            while self._death_anim_elapsed >= step:
                self._death_anim_elapsed -= step
                self._burn_idx += 1
                if self._burn_idx >= n:
                    self._death_phase = None
                    break

    def _body_blit_pixel_size(self) -> tuple[int, int]:
        """身体贴图绘制尺寸：读报僵尸略大于普僵 ZOMBIE_RENDER。"""
        w = max(1, int(ZOMBIE_RENDER_WIDTH))
        h = max(1, int(ZOMBIE_RENDER_HEIGHT))
        if self.is_newspaper:
            w = max(1, int(ZOMBIE_RENDER_WIDTH * float(NEWSPAPER_DISPLAY_SCALE)))
            h = max(1, int(ZOMBIE_RENDER_HEIGHT * float(NEWSPAPER_DISPLAY_SCALE)))
        return w, h

    def sprite_hit_rect(self) -> pygame.Rect:
        """与植物 hit_rect 做啃食重叠检测的精灵包围盒（与 render 缩放一致）。"""
        if not self._body_animation_ready():
            return self.rect
        w, h = self._body_blit_pixel_size()
        r = pygame.Rect(0, 0, w, h)
        r.midbottom = self.rect.midbottom
        return r

    def update_animation(self, dt: float) -> None:
        """推进行走或啃食循环帧（存活且未在死亡演出时）。"""
        if self.hp <= 0:
            return
        if self._hurt_flash_remaining > 0:
            self._hurt_flash_remaining = max(0.0, self._hurt_flash_remaining - dt)
        if not self._body_animation_ready():
            return
        self._anim_elapsed += dt
        if self.eating:
            step = max(0.001, float(ZOMBIE_EAT_FRAME_SECONDS))
            eat_src = self._eat_frames_active()
            n = len(eat_src) if eat_src else 1
            while self._anim_elapsed >= step:
                self._anim_elapsed -= step
                self._eat_idx = (self._eat_idx + 1) % n
        else:
            step = max(0.001, float(ZOMBIE_WALK_FRAME_SECONDS))
            walk_src = self._walk_frames_active()
            n = len(walk_src) if walk_src else 1
            while self._anim_elapsed >= step:
                self._anim_elapsed -= step
                self._walk_idx = (self._walk_idx + 1) % n

    def update_walk(self, dt: float) -> None:
        """非啃食状态下向左移动。"""
        if self.hp <= 0:
            return
        if self.eating:
            return
        self._x += -self.walk_speed * dt
        self.rect.x = int(self._x)
        self.rect.bottom = self.lane_bottom

    def try_start_eating(self, plants: dict["PlantCellPos", "Plant"]) -> None:
        """
        同排且僵尸与植物两碰撞箱中心在水平/垂直方向均落在容差内时进入啃食（透视下纵向单独放宽）。
        """
        if self.eating or not self.alive:
            return
        zh = self.sprite_hit_rect()
        cx, cy = float(zh.centerx), float(zh.centery)
        max_dx = float(ZOMBIE_EAT_CENTER_CONTACT_MAX_DX_PX)
        max_dy = float(ZOMBIE_EAT_CENTER_CONTACT_MAX_DY_PX)
        candidates: list[tuple["PlantCellPos", "Plant"]] = []
        for pos, pl in plants.items():
            if not pl.alive:
                continue
            # 地刺不可啃食：僵尸从上方走过，由主循环用地刺 hit_rect 与僵尸盒重叠来结算伤害
            if pl.plant_id == PLANT_ID_SPIKEWEED:
                continue
            if pos.row != self.row:
                continue
            ph = pl.hit_rect()
            dx = abs(cx - float(ph.centerx))
            dy = abs(cy - float(ph.centery))
            if dx > max_dx or dy > max_dy:
                continue
            candidates.append((pos, pl))
        if not candidates:
            return
        best_pos, best_plant = max(candidates, key=lambda t: t[0].col)
        self.eating = True
        self.eating_target = best_pos
        self.bite_timer = 0.0
        self._anim_elapsed = 0.0
        self._eat_idx = 0
        self._align_eating_pose_to_plant(best_plant)

    def _align_eating_pose_to_plant(self, plant: "Plant") -> None:
        """
        啃食时使僵尸碰撞箱中心与植物 hit_rect 中心重合：贴图以 rect.midbottom 为锚，
        故 center = (rect.centerx, rect.bottom - H/2)，令其与植物 hit_rect.center 对齐。
        """
        ph = plant.hit_rect()
        if not self._body_animation_ready():
            self.rect.center = ph.center
            self._x = float(self.rect.x)
            return
        _, bh = self._body_blit_pixel_size()
        h = float(bh)
        self.rect.centerx = ph.centerx
        self.rect.bottom = int(round(float(ph.centery) + h * 0.5))
        self._x = float(self.rect.x)

    def tick_eat(self, dt: float, plants: dict["PlantCellPos", "Plant"]) -> list["PlantCellPos"]:
        died: list["PlantCellPos"] = []
        if not self.eating or self.eating_target is None:
            return died
        plant = plants.get(self.eating_target)
        if plant is None or not plant.alive:
            self._clear_eating()
            return died
        if plant.plant_id == PLANT_ID_SPIKEWEED:
            self._clear_eating()
            return died
        self.bite_timer += dt
        while self.bite_timer >= ZOMBIE_BITE_INTERVAL and plant.alive:
            self.bite_timer -= ZOMBIE_BITE_INTERVAL
            plant.take_damage(ZOMBIE_BITE_DAMAGE)
            if not plant.alive:
                died.append(self.eating_target)
                self._clear_eating()
                break
        return died

    def _blit_scaled_body(self, surface: pygame.Surface, raw: pygame.Surface) -> None:
        w, h = self._body_blit_pixel_size()
        scaled = pygame.transform.smoothscale(raw, (w, h))
        dest = scaled.get_rect(midbottom=self.rect.midbottom)
        surface.blit(scaled, dest)

    def _render_head_effect(self, surface: pygame.Surface) -> None:
        if self._head_effect is None or not self._head_effect.frames:
            return
        # 帧已在 loader 中缩放到 ZOMBIE_RENDER_WIDTH×HEIGHT（与身体一致）
        raw = self._head_effect.frames[self._head_effect.idx]
        dest = raw.get_rect(center=(int(self._head_effect.x), int(self._head_effect.y)))
        surface.blit(raw, dest)

    def render(
        self,
        surface: pygame.Surface,
        fill_color: tuple[int, int, int],
        outline_color: tuple[int, int, int],
        head_color: tuple[int, int, int] = (255, 220, 80),
    ) -> None:
        # 死亡演出：灰烬（爆炸）优先；再 headless / die + 飞头
        if self.hp <= 0 and self._death_phase == "burn" and self.burn_frames:
            raw = self.burn_frames[min(self._burn_idx, len(self.burn_frames) - 1)]
            self._blit_scaled_body(surface, raw)
            return
        # 死亡演出：先身体（headless / die），再飞头（盖在上层）
        if self.hp <= 0 and self._death_phase == "headless" and self.headless_frames:
            raw = self.headless_frames[min(self._headless_idx, len(self.headless_frames) - 1)]
            self._blit_scaled_body(surface, raw)
            self._render_head_effect(surface)
            return
        if self.hp <= 0 and self._death_phase == "die" and self.die_frames:
            raw = self.die_frames[min(self._die_idx, len(self.die_frames) - 1)]
            self._blit_scaled_body(surface, raw)
            self._render_head_effect(surface)
            return
        if self.hp <= 0:
            # 无资源或其它击杀：占位矩形
            pygame.draw.rect(surface, fill_color, self.rect)
            pygame.draw.rect(surface, outline_color, self.rect, width=2)
            return

        # 受击瞬间：行走用 HIdle(n)↔Idle(n)；啃食用 HEat(n)↔Eat(n)（读报僵尸不走此分支）
        if self._hurt_flash_remaining > 0 and not self.is_newspaper:
            if self.eating and self.hurt_eat_frames and len(self.hurt_eat_frames) > 0:
                ne = len(self.hurt_eat_frames)
                raw = self.hurt_eat_frames[self._eat_idx % ne]
                self._blit_scaled_body(surface, raw)
                return
            if not self.eating and self.hurt_idle_frames and len(self.hurt_idle_frames) > 0:
                nh = len(self.hurt_idle_frames)
                raw = self.hurt_idle_frames[self._walk_idx % nh]
                self._blit_scaled_body(surface, raw)
                return
            # 仅有一套资源时退化：啃食仍可用 HIdle 取模
            if self.hurt_idle_frames and len(self.hurt_idle_frames) > 0:
                nh = len(self.hurt_idle_frames)
                seq_idx = self._eat_idx % nh if self.eating else self._walk_idx % nh
                raw = self.hurt_idle_frames[seq_idx]
                self._blit_scaled_body(surface, raw)
                return

        if self._body_animation_ready():
            eat_a = self._eat_frames_active()
            walk_a = self._walk_frames_active()
            frames = eat_a if self.eating else walk_a
            idx = self._eat_idx if self.eating else self._walk_idx
            assert frames is not None
            raw = frames[idx % len(frames)]
            self._blit_scaled_body(surface, raw)
            return
        pygame.draw.rect(surface, fill_color, self.rect)
        pygame.draw.rect(surface, outline_color, self.rect, width=2)
        hr = self.head_radius
        hc = (int(self.rect.centerx), int(self.rect.top + hr))
        pygame.draw.circle(surface, head_color, hc, hr)
        pygame.draw.circle(surface, outline_color, hc, hr, width=1)
