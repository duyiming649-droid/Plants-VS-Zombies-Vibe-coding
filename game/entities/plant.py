"""
植物实体：透视草格内绘制；向日葵 / 豌豆射手可使用 Idle、Shoot 关键帧序列替代色块。

碰撞与射击锚点使用草格顶点的轴对齐包围盒（与多边形同底对齐）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

import pygame

from game.config.constants import (
    NUT_IDLE_FRAME_SECONDS,
    NUT_RENDER_HEIGHT,
    NUT_RENDER_WIDTH,
    PLANT_ID_NUT,
    PLANT_ID_PEA_SHOOTER,
    PLANT_ID_POTATO_MINE,
    PLANT_ID_SPIKEWEED,
    PLANT_ID_SUNFLOWER,
    PLANT_INSET,
    POTATO_MINE_ARMED_FRAME_SECONDS,
    POTATO_MINE_ARM_SECONDS,
    POTATO_MINE_EXPLOSION_SECONDS,
    POTATO_MINE_RENDER_HEIGHT,
    POTATO_MINE_RENDER_WIDTH,
    PEASHOOTER_IDLE_FRAME_SECONDS,
    SPIKEWEED_IDLE_FRAME_SECONDS,
    SPIKEWEED_RENDER_HEIGHT,
    SPIKEWEED_RENDER_WIDTH,
    PEASHOOTER_RENDER_HEIGHT,
    PEASHOOTER_RENDER_WIDTH,
    PEASHOOTER_SHOOT_FRAME_SECONDS,
    PEASHOOTER_SPAWN_SHOOT_FRAME_ONE_BASED,
    SUNFLOWER_IDLE_FRAME_SECONDS,
    SUNFLOWER_RENDER_HEIGHT,
    SUNFLOWER_RENDER_WIDTH,
    SUNFLOWER_SHOOT_FRAME_SECONDS,
    SUNFLOWER_SUN_SPAWN_SHOOT_FRAME_ONE_BASED,
)


def peashooter_keyframe_uniform_scale(frame: pygame.Surface) -> float:
    """
    与 `_scaled_peashooter_frame` 相同的 contain 缩放系数（缩放到 PEASHOOTER_RENDER 内框），
    供豌豆子弹贴图与射手 Idle/Shoot 关键帧同比例放大。
    """
    margin = PLANT_INSET
    max_w = max(1, int(PEASHOOTER_RENDER_WIDTH) - 2 * margin)
    max_h = max(1, int(PEASHOOTER_RENDER_HEIGHT) - 2 * margin)
    sw, sh = frame.get_size()
    return min(max_w / float(sw), max_h / float(sh))


@dataclass(frozen=True)
class PlantCellPos:
    """植物所在的格子坐标（用于占位/去重）。"""

    row: int
    col: int


class Plant:
    """透视格内多边形贴图 + 血量。"""

    def __init__(
        self,
        cell_pos: PlantCellPos,
        cell_polygon: Sequence[Tuple[int, int]],
        fill_rgb: Tuple[int, int, int],
        outline_rgb: Tuple[int, int, int],
        hp: int,
        max_hp: int,
        plant_id: str,
        *,
        sunflower_disk: bool = False,
        sunflower_idle_frames: Optional[List[pygame.Surface]] = None,
        sunflower_shoot_frames: Optional[List[pygame.Surface]] = None,
        pea_idle_frames: Optional[List[pygame.Surface]] = None,
        pea_shoot_frames: Optional[List[pygame.Surface]] = None,
        nut_tier1_frames: Optional[List[pygame.Surface]] = None,
        nut_tier2_frames: Optional[List[pygame.Surface]] = None,
        nut_tier3_frames: Optional[List[pygame.Surface]] = None,
        potato_init_surface: Optional[pygame.Surface] = None,
        potato_armed_frames: Optional[List[pygame.Surface]] = None,
        potato_explosion_surface: Optional[pygame.Surface] = None,
        spikeweed_frames: Optional[List[pygame.Surface]] = None,
        visual_rect: Optional[pygame.Rect] = None,
    ) -> None:
        self.cell_pos = cell_pos
        self._poly: List[Tuple[int, int]] = [(int(p[0]), int(p[1])) for p in cell_polygon]
        self._fill = fill_rgb
        self._outline = outline_rgb
        self.hp = hp
        self.max_hp = max_hp
        self.plant_id = plant_id
        self._sunflower_disk = sunflower_disk

        # 向日葵：Pvz-master 风格 Idle/Shoot 序列；缺省则仍用色块 + 圆点
        self._sf_idle: Optional[List[pygame.Surface]] = None
        self._sf_shoot: Optional[List[pygame.Surface]] = None
        if (
            plant_id == PLANT_ID_SUNFLOWER
            and sunflower_idle_frames
            and sunflower_shoot_frames
            and len(sunflower_idle_frames) == len(sunflower_shoot_frames)
            and len(sunflower_idle_frames) > 0
        ):
            self._sf_idle = list(sunflower_idle_frames)
            self._sf_shoot = list(sunflower_shoot_frames)

        # 豌豆射手：Pvz-master Idle1.. / Shoot1..；无资源时仍为绿色多边形
        self._ps_idle: Optional[List[pygame.Surface]] = None
        self._ps_shoot: Optional[List[pygame.Surface]] = None
        if (
            plant_id == PLANT_ID_PEA_SHOOTER
            and pea_idle_frames
            and pea_shoot_frames
            and len(pea_idle_frames) > 0
            and len(pea_shoot_frames) > 0
        ):
            self._ps_idle = list(pea_idle_frames)
            self._ps_shoot = list(pea_shoot_frames)

        self._nut_t1: Optional[List[pygame.Surface]] = None
        self._nut_t2: Optional[List[pygame.Surface]] = None
        self._nut_t3: Optional[List[pygame.Surface]] = None
        self._nut_prev_tier: int = 1
        self._nut_idx: int = 0
        self._nut_t: float = 0.0
        if (
            plant_id == PLANT_ID_NUT
            and nut_tier1_frames
            and nut_tier2_frames
            and nut_tier3_frames
            and len(nut_tier1_frames) > 0
            and len(nut_tier2_frames) > 0
            and len(nut_tier3_frames) > 0
        ):
            self._nut_t1 = list(nut_tier1_frames)
            self._nut_t2 = list(nut_tier2_frames)
            self._nut_t3 = list(nut_tier3_frames)

        # 土豆地雷：出土前单帧 Init → 出土后循环 PotatoMine (n) → 遇敌 PotatoMineExplosion 后由主循环移除
        self._potato_init: Optional[pygame.Surface] = None
        self._potato_armed: Optional[List[pygame.Surface]] = None
        self._potato_explosion: Optional[pygame.Surface] = None
        self._potato_phase: str = "arming"  # "arming" | "armed" | "exploding"
        self._potato_arm_elapsed: float = 0.0
        self._potato_explosion_elapsed: float = 0.0
        self._potato_armed_idx: int = 0
        self._potato_armed_t: float = 0.0
        self._potato_pending_remove: bool = False
        if (
            plant_id == PLANT_ID_POTATO_MINE
            and potato_init_surface is not None
            and potato_armed_frames
            and len(potato_armed_frames) > 0
            and potato_explosion_surface is not None
        ):
            self._potato_init = potato_init_surface
            self._potato_armed = list(potato_armed_frames)
            self._potato_explosion = potato_explosion_surface

        self._spike_frames: Optional[List[pygame.Surface]] = None
        self._spike_idx: int = 0
        self._spike_t: float = 0.0
        if plant_id == PLANT_ID_SPIKEWEED and spikeweed_frames and len(spikeweed_frames) > 0:
            self._spike_frames = list(spikeweed_frames)

        self._sf_mode: str = "idle"  # "idle" | "shoot"
        self._sf_idx: int = 0
        self._sf_t: float = 0.0
        self._sf_pending: int = 0
        self._sf_sun_spawned: bool = False
        self._spawn_shoot_idx_0: int = max(0, int(SUNFLOWER_SUN_SPAWN_SHOOT_FRAME_ONE_BASED) - 1)

        self._ps_mode: str = "idle"
        self._ps_idx: int = 0
        self._ps_t: float = 0.0
        self._ps_pea_spawned: bool = False
        self._spawn_pea_idx_0: int = max(0, int(PEASHOOTER_SPAWN_SHOOT_FRAME_ONE_BASED) - 1)

        # 与 BackgroundManager.cell_plant_rect 一致：透视格内「脚底对齐 + 水平中心」占位，避免仅用 AABB 中心导致左右飘移
        self._visual_rect = visual_rect

        xs = [p[0] for p in self._poly]
        ys = [p[1] for p in self._poly]
        self.rect = pygame.Rect(
            min(xs),
            min(ys),
            max(xs) - min(xs),
            max(ys) - min(ys),
        )

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def potato_mine_is_armed(self) -> bool:
        """已出土且可触发爆炸（非 Init、非爆炸演出中）。"""
        return (
            self.plant_id == PLANT_ID_POTATO_MINE
            and self._potato_phase == "armed"
            and self.hp > 0
        )

    def potato_mine_should_remove(self) -> bool:
        """爆炸动画放完后从植物字典移除。"""
        return self.plant_id == PLANT_ID_POTATO_MINE and self._potato_pending_remove

    def trigger_potato_explosion(self) -> None:
        if self.plant_id != PLANT_ID_POTATO_MINE or self._potato_phase == "exploding":
            return
        self.hp = 0
        self._potato_phase = "exploding"
        self._potato_explosion_elapsed = 0.0

    def update_spikeweed(self, dt: float) -> None:
        """地刺：循环 Spikeweed 序列帧（贴地植物，无射击）。"""
        if self.plant_id != PLANT_ID_SPIKEWEED or not self._spike_frames:
            return
        self._spike_t += dt
        sec = max(0.001, float(SPIKEWEED_IDLE_FRAME_SECONDS))
        n = len(self._spike_frames)
        while self._spike_t >= sec:
            self._spike_t -= sec
            self._spike_idx = (self._spike_idx + 1) % n

    def update_potato_mine(self, dt: float) -> None:
        """出土计时、出土后循环帧、爆炸时长；结束后标记待移除。"""
        if self.plant_id != PLANT_ID_POTATO_MINE:
            return
        if not self._potato_init or not self._potato_armed or not self._potato_explosion:
            return
        if self._potato_phase == "arming":
            self._potato_arm_elapsed += dt
            if self._potato_arm_elapsed >= float(POTATO_MINE_ARM_SECONDS):
                self._potato_phase = "armed"
                self._potato_armed_idx = 0
                self._potato_armed_t = 0.0
            return
        if self._potato_phase == "armed":
            self._potato_armed_t += dt
            sec = max(0.001, float(POTATO_MINE_ARMED_FRAME_SECONDS))
            n = len(self._potato_armed)
            while self._potato_armed_t >= sec:
                self._potato_armed_t -= sec
                self._potato_armed_idx = (self._potato_armed_idx + 1) % n
            return
        if self._potato_phase == "exploding":
            self._potato_explosion_elapsed += dt
            if self._potato_explosion_elapsed >= float(POTATO_MINE_EXPLOSION_SECONDS):
                self._potato_pending_remove = True

    @property
    def visual_bottom_y(self) -> int:
        """精灵/阳光落点用的底边 Y：优先透视占位矩形，否则回退 AABB。"""
        if self._visual_rect is not None:
            return int(self._visual_rect.bottom)
        return int(self.rect.bottom)

    def hit_rect(self) -> pygame.Rect:
        """僵尸啃食触发用的可重叠区域：有关键帧植物时为透视占位格，与贴图对齐。"""
        if self._visual_rect is not None:
            return self._visual_rect
        return self.rect

    def take_damage(self, damage: int) -> None:
        self.hp -= int(damage)

    def shoot_anchor(self) -> Tuple[int, int]:
        """豌豆发射点：草格最右侧边中点附近（透视下略稳于 rect.right）。"""
        p00, p01, p11, p10 = self._poly[0], self._poly[1], self._poly[2], self._poly[3]
        rx = int(round((p01[0] + p11[0]) * 0.5))
        ry = int(round((p01[1] + p11[1]) * 0.5))
        return rx, ry

    def sunflower_emit_anchor(self) -> Tuple[int, int]:
        """向日葵产阳光起点：格顶边中点。"""
        p00, p01 = self._poly[0], self._poly[1]
        return int(round((p00[0] + p01[0]) * 0.5)), int(round((p00[1] + p01[1]) * 0.5))

    def request_sunflower_produce(self) -> None:
        """
        产出计时到达时调用：开始播放 Shoot；若正在 Shoot 则排队，避免打断当前序列。
        """
        if not self._sf_idle or not self._sf_shoot:
            return
        if self._sf_mode == "shoot":
            self._sf_pending += 1
            return
        self._sf_mode = "shoot"
        self._sf_idx = 0
        self._sf_t = 0.0
        self._sf_sun_spawned = False

    def update_sunflower(self, dt: float) -> bool:
        """
        每帧推进向日葵动画；若本帧需生成一颗向日葵阳光则返回 True（由主循环创建 SunDrop）。

        无关键帧资源时返回 False，由主循环沿用原有「计时直接掉阳光」逻辑。
        """
        if not self._sf_idle or not self._sf_shoot:
            return False

        emit_sun = False
        if self._sf_mode == "idle":
            self._sf_t += dt
            sec = SUNFLOWER_IDLE_FRAME_SECONDS
            n = len(self._sf_idle)
            while self._sf_t >= sec:
                self._sf_t -= sec
                self._sf_idx = (self._sf_idx + 1) % n
        else:
            self._sf_t += dt
            sec = SUNFLOWER_SHOOT_FRAME_SECONDS
            n_shoot = len(self._sf_shoot)
            while self._sf_t >= sec:
                self._sf_t -= sec
                self._sf_idx += 1
                if self._sf_idx == self._spawn_shoot_idx_0 and not self._sf_sun_spawned:
                    self._sf_sun_spawned = True
                    emit_sun = True
                if self._sf_idx >= n_shoot:
                    # 一轮 Shoot 结束 → 回到 Idle；若排队则立即再开一轮
                    self._sf_mode = "idle"
                    self._sf_idx = 0
                    self._sf_t = 0.0
                    if self._sf_pending > 0:
                        self._sf_pending -= 1
                        self._sf_mode = "shoot"
                        self._sf_idx = 0
                        self._sf_t = 0.0
                        self._sf_sun_spawned = False
                    break

        return emit_sun

    def peashooter_has_sprite(self) -> bool:
        return self._ps_idle is not None and self._ps_shoot is not None

    def request_peashooter_shoot(self) -> bool:
        """
        冷却结束且本排有僵尸时由主循环调用：开始播放 Shoot；已在射击中则忽略。
        """
        if not self._ps_idle or not self._ps_shoot:
            return False
        if self._ps_mode == "shoot":
            return False
        self._ps_mode = "shoot"
        self._ps_idx = 0
        self._ps_t = 0.0
        self._ps_pea_spawned = False
        return True

    def update_peashooter(self, dt: float) -> bool:
        """
        推进豌豆 Idle/Shoot；若本帧应发射豌豆则返回 True（主循环创建 Projectile）。

        无关键帧时始终返回 False，由主循环走「即时发射」分支。
        """
        if not self._ps_idle or not self._ps_shoot:
            return False

        emit_pea = False
        if self._ps_mode == "idle":
            self._ps_t += dt
            sec = PEASHOOTER_IDLE_FRAME_SECONDS
            n = len(self._ps_idle)
            while self._ps_t >= sec:
                self._ps_t -= sec
                self._ps_idx = (self._ps_idx + 1) % n
        else:
            self._ps_t += dt
            sec = PEASHOOTER_SHOOT_FRAME_SECONDS
            n_shoot = len(self._ps_shoot)
            while self._ps_t >= sec:
                self._ps_t -= sec
                self._ps_idx += 1
                if self._ps_idx == self._spawn_pea_idx_0 and not self._ps_pea_spawned:
                    self._ps_pea_spawned = True
                    emit_pea = True
                if self._ps_idx >= n_shoot:
                    self._ps_mode = "idle"
                    self._ps_idx = 0
                    self._ps_t = 0.0
                    break

        return emit_pea

    def _nut_damage_tier(self) -> int:
        """血量 >50% → 档1；>25% → 档2；否则档3（与 Nut-1/2/3 素材对应）。"""
        if self.max_hp <= 0:
            return 1
        r = self.hp / float(self.max_hp)
        if r > 0.5:
            return 1
        if r > 0.25:
            return 2
        return 3

    def update_nut(self, dt: float) -> None:
        """坚果：按当前血量档循环播放对应 Nut-1/2/3 序列帧。"""
        if self.plant_id != PLANT_ID_NUT or not self._nut_t1 or not self._nut_t2 or not self._nut_t3:
            return
        tier = self._nut_damage_tier()
        if tier != self._nut_prev_tier:
            self._nut_prev_tier = tier
            self._nut_idx = 0
            self._nut_t = 0.0
        frames = self._nut_t1 if tier == 1 else self._nut_t2 if tier == 2 else self._nut_t3
        self._nut_t += dt
        sec = max(0.001, float(NUT_IDLE_FRAME_SECONDS))
        n = len(frames)
        while self._nut_t >= sec:
            self._nut_t -= sec
            self._nut_idx = (self._nut_idx + 1) % n

    def _current_nut_frame(self) -> pygame.Surface:
        assert self._nut_t1 and self._nut_t2 and self._nut_t3
        tier = self._nut_damage_tier()
        frames = self._nut_t1 if tier == 1 else self._nut_t2 if tier == 2 else self._nut_t3
        return frames[self._nut_idx % len(frames)]

    def _scaled_spikeweed_frame(self, frame: pygame.Surface) -> pygame.Surface:
        margin = PLANT_INSET
        max_w = max(1, int(SPIKEWEED_RENDER_WIDTH) - 2 * margin)
        max_h = max(1, int(SPIKEWEED_RENDER_HEIGHT) - 2 * margin)
        sw, sh = frame.get_size()
        scale = min(max_w / float(sw), max_h / float(sh))
        nw = max(1, int(sw * scale))
        nh = max(1, int(sh * scale))
        return pygame.transform.smoothscale(frame, (nw, nh))

    def _scaled_potato_frame(self, frame: pygame.Surface) -> pygame.Surface:
        margin = PLANT_INSET
        max_w = max(1, int(POTATO_MINE_RENDER_WIDTH) - 2 * margin)
        max_h = max(1, int(POTATO_MINE_RENDER_HEIGHT) - 2 * margin)
        sw, sh = frame.get_size()
        scale = min(max_w / float(sw), max_h / float(sh))
        nw = max(1, int(sw * scale))
        nh = max(1, int(sh * scale))
        return pygame.transform.smoothscale(frame, (nw, nh))

    def _current_potato_frame(self) -> pygame.Surface:
        assert self._potato_init and self._potato_armed and self._potato_explosion
        if self._potato_phase == "arming":
            return self._potato_init
        if self._potato_phase == "armed":
            return self._potato_armed[self._potato_armed_idx % len(self._potato_armed)]
        return self._potato_explosion

    def _scaled_nut_frame(self, frame: pygame.Surface) -> pygame.Surface:
        margin = PLANT_INSET
        max_w = max(1, int(NUT_RENDER_WIDTH) - 2 * margin)
        max_h = max(1, int(NUT_RENDER_HEIGHT) - 2 * margin)
        sw, sh = frame.get_size()
        scale = min(max_w / float(sw), max_h / float(sh))
        nw = max(1, int(sw * scale))
        nh = max(1, int(sh * scale))
        return pygame.transform.smoothscale(frame, (nw, nh))

    def _scaled_peashooter_frame(self, frame: pygame.Surface) -> pygame.Surface:
        """等比缩放到全局固定占位，各格豌豆视觉大小一致。"""
        margin = PLANT_INSET
        max_w = max(1, int(PEASHOOTER_RENDER_WIDTH) - 2 * margin)
        max_h = max(1, int(PEASHOOTER_RENDER_HEIGHT) - 2 * margin)
        sw, sh = frame.get_size()
        scale = min(max_w / float(sw), max_h / float(sh))
        nw = max(1, int(sw * scale))
        nh = max(1, int(sh * scale))
        return pygame.transform.smoothscale(frame, (nw, nh))

    def _current_peashooter_frame(self) -> pygame.Surface:
        assert self._ps_idle and self._ps_shoot
        if self._ps_mode == "idle":
            return self._ps_idle[self._ps_idx % len(self._ps_idle)]
        return self._ps_shoot[min(self._ps_idx, len(self._ps_shoot) - 1)]

    def _scaled_sunflower_frame(self, frame: pygame.Surface) -> pygame.Surface:
        """
        将帧等比缩放到全局固定占位（SUNFLOWER_RENDER_*），保证每株向日葵视觉大小与占用屏幕空间一致；
        锚点仍用本格 visual_rect 的脚底中心，仅尺寸与格无关。
        """
        margin = PLANT_INSET
        max_w = max(1, int(SUNFLOWER_RENDER_WIDTH) - 2 * margin)
        max_h = max(1, int(SUNFLOWER_RENDER_HEIGHT) - 2 * margin)
        sw, sh = frame.get_size()
        scale = min(max_w / float(sw), max_h / float(sh))
        nw = max(1, int(sw * scale))
        nh = max(1, int(sh * scale))
        return pygame.transform.smoothscale(frame, (nw, nh))

    def _current_sunflower_frame(self) -> pygame.Surface:
        assert self._sf_idle and self._sf_shoot
        if self._sf_mode == "idle":
            return self._sf_idle[self._sf_idx % len(self._sf_idle)]
        return self._sf_shoot[min(self._sf_idx, len(self._sf_shoot) - 1)]

    def render(self, surface: pygame.Surface) -> None:
        if self._spike_frames and self.plant_id == PLANT_ID_SPIKEWEED:
            raw = self._spike_frames[self._spike_idx % len(self._spike_frames)]
            scaled = self._scaled_spikeweed_frame(raw)
            if self._visual_rect is not None:
                r = scaled.get_rect()
                r.midbottom = (self._visual_rect.centerx, self._visual_rect.bottom - 1)
                surface.blit(scaled, r)
            else:
                rect = scaled.get_rect(center=self.rect.center)
                surface.blit(scaled, rect)
            return

        if (
            self.plant_id == PLANT_ID_POTATO_MINE
            and self._potato_init
            and self._potato_armed
            and self._potato_explosion
        ):
            raw = self._current_potato_frame()
            scaled = self._scaled_potato_frame(raw)
            if self._visual_rect is not None:
                r = scaled.get_rect()
                r.midbottom = (self._visual_rect.centerx, self._visual_rect.bottom - 1)
                surface.blit(scaled, r)
            else:
                rect = scaled.get_rect(center=self.rect.center)
                surface.blit(scaled, rect)
            return

        if self._nut_t1 and self._nut_t2 and self._nut_t3 and self.plant_id == PLANT_ID_NUT:
            raw = self._current_nut_frame()
            scaled = self._scaled_nut_frame(raw)
            if self._visual_rect is not None:
                r = scaled.get_rect()
                r.midbottom = (self._visual_rect.centerx, self._visual_rect.bottom - 1)
                surface.blit(scaled, r)
            else:
                rect = scaled.get_rect(center=self.rect.center)
                surface.blit(scaled, rect)
            return

        if self._sf_idle and self._sf_shoot and self.plant_id == PLANT_ID_SUNFLOWER:
            raw = self._current_sunflower_frame()
            scaled = self._scaled_sunflower_frame(raw)
            if self._visual_rect is not None:
                r = scaled.get_rect()
                r.midbottom = (self._visual_rect.centerx, self._visual_rect.bottom - 1)
                surface.blit(scaled, r)
            else:
                rect = scaled.get_rect(center=self.rect.center)
                surface.blit(scaled, rect)
            return

        if self._ps_idle and self._ps_shoot and self.plant_id == PLANT_ID_PEA_SHOOTER:
            raw = self._current_peashooter_frame()
            scaled = self._scaled_peashooter_frame(raw)
            if self._visual_rect is not None:
                r = scaled.get_rect()
                r.midbottom = (self._visual_rect.centerx, self._visual_rect.bottom - 1)
                surface.blit(scaled, r)
            else:
                rect = scaled.get_rect(center=self.rect.center)
                surface.blit(scaled, rect)
            return

        pygame.draw.polygon(surface, self._fill, self._poly)
        pygame.draw.polygon(surface, self._outline, self._poly, width=2)
        if self._sunflower_disk:
            cx = sum(p[0] for p in self._poly) // len(self._poly)
            cy = sum(p[1] for p in self._poly) // len(self._poly)
            r = max(2, min(self.rect.w, self.rect.h) // 5)
            pygame.draw.circle(surface, (120, 80, 20), (cx, cy), r)
