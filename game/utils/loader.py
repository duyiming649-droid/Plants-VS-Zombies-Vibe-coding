"""
图像加载与基础动画工具。

设计目标：
- 真实项目：load_image 从磁盘加载，可选 crop_rect 切出精灵表子区域（碎件/帧）。
- 开发阶段：文件缺失时生成带标签的彩色占位 Surface，不中断主循环（符合 AGENTS 约定）。
"""

from __future__ import annotations

import logging
import os
import re
from typing import Iterable, List, Optional, Sequence, Tuple, Union

import numpy as np
import pygame

from game.config.constants import (
    NEWSPAPER_WHITE_BG_THRESHOLD,
    ZOMBIE_RENDER_HEIGHT,
    ZOMBIE_RENDER_WIDTH,
)

logger = logging.getLogger(__name__)

# 占位图默认尺寸（当未提供 crop 且文件不存在时使用）
_PLACEHOLDER_DEFAULT_SIZE: Tuple[int, int] = (64, 64)


def make_placeholder_surface(
    width: int,
    height: int,
    label: str,
    color: Optional[Tuple[int, int, int]] = None,
) -> pygame.Surface:
    """
    生成带文字标签的矩形占位图，尺寸与真实碎件/帧一致，便于布局对接。
    """
    w = max(1, int(width))
    h = max(1, int(height))
    if color is None:
        # 由标签简单哈希出稳定色相，便于区分不同碎件名
        hsh = sum(ord(c) for c in label) % 200
        color = (80 + hsh % 100, 120 + (hsh * 3) % 100, 160 + (hsh * 7) % 95)

    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((*color, 255))
    pygame.draw.rect(surf, (255, 255, 255, 200), surf.get_rect(), width=2)

    if pygame.font.get_init():
        try:
            font = pygame.font.SysFont("microsoftyahei,simhei,arial", max(12, min(18, w // 6)))
        except Exception:
            font = pygame.font.Font(None, max(14, min(20, w // 5)))
        text = font.render(label[:12], True, (20, 20, 20))
        tr = text.get_rect(center=(w // 2, h // 2))
        surf.blit(text, tr)
    return surf.convert_alpha()


def load_image(
    path: str,
    crop_rect: Optional[pygame.Rect] = None,
    *,
    placeholder_label: Optional[str] = None,
) -> pygame.Surface:
    """
    加载单张图片；若给定 crop_rect，在加载后裁剪出子区域（精灵表碎件 / 单帧）。

    :param path: 相对或绝对路径
    :param crop_rect: 源图中的矩形区域；若文件不存在，其宽高用于占位图大小
    :param placeholder_label: 占位图上显示的文字，默认使用文件名
    :return: 独立的 Surface（subsurface 会 .copy()，避免父图释放后悬空）
    """
    label = placeholder_label or os.path.basename(path) or "missing"

    if not os.path.isfile(path):
        if crop_rect is not None:
            pw, ph = crop_rect.w, crop_rect.h
        else:
            pw, ph = _PLACEHOLDER_DEFAULT_SIZE
        logger.warning("资源缺失，使用占位图: path=%s size=%sx%s", path, pw, ph)
        return make_placeholder_surface(pw, ph, label)

    try:
        full = pygame.image.load(path).convert_alpha()
    except pygame.error as e:
        pw = crop_rect.w if crop_rect else _PLACEHOLDER_DEFAULT_SIZE[0]
        ph = crop_rect.h if crop_rect else _PLACEHOLDER_DEFAULT_SIZE[1]
        logger.warning("加载失败，使用占位图: path=%s err=%s", path, e)
        return make_placeholder_surface(pw, ph, label)

    if crop_rect is None:
        return full

    # 裁剪区域必须落在图像内；越界时降级为占位，避免 subsurface 抛错导致崩溃
    fr = full.get_rect()
    if not fr.contains(crop_rect):
        logger.warning(
            "裁剪区域越界: path=%s image=%s crop=%s",
            path,
            fr,
            crop_rect,
        )
        return make_placeholder_surface(crop_rect.w, crop_rect.h, label)

    return full.subsurface(crop_rect).copy()


def load_lawn_background_scaled(target_w: int, target_h: int) -> pygame.Surface:
    """
    加载 5×9 草坪整张贴图并缩放到与逻辑战场完全一致（GRID_PIXEL_WIDTH × GRID_PIXEL_HEIGHT）。
    这样每个格子在屏幕上正好占据 CELL_WIDTH×CELL_HEIGHT，与植物/僵尸碰撞盒对齐。
    按 constants.LAWN_BACKGROUND_SEARCH_PATHS 顺序查找第一个存在的文件；若 constants.LAWN_BACKGROUND_CROP_BY_PATH
    对该路径配置了矩形，则先裁再缩放；均不存在则走占位图逻辑。
    """
    from game.config.constants import (
        LAWN_BACKGROUND_CROP_BY_PATH,
        LAWN_BACKGROUND_SEARCH_PATHS,
    )

    chosen: Optional[str] = None
    for p in LAWN_BACKGROUND_SEARCH_PATHS:
        if os.path.isfile(p):
            chosen = p
            break
    if chosen is None:
        chosen = LAWN_BACKGROUND_SEARCH_PATHS[0]

    tw, th = int(target_w), int(target_h)
    crop_tuple = LAWN_BACKGROUND_CROP_BY_PATH.get(chosen)
    crop_rect: Optional[pygame.Rect] = None
    if crop_tuple is not None:
        cx, cy, cw, ch = crop_tuple
        crop_rect = pygame.Rect(cx, cy, cw, ch)
        if os.path.isfile(chosen):
            logger.info(
                "草坪背景贴图: %s 裁剪 %s → 缩放至 %dx%d",
                chosen,
                crop_rect,
                tw,
                th,
            )
    elif os.path.isfile(chosen):
        logger.info("草坪背景贴图: %s → 缩放至 %dx%d", chosen, tw, th)

    raw = load_image(chosen, crop_rect, placeholder_label="lawn_5x9")
    if raw.get_size() == (tw, th):
        return raw
    scaled = pygame.transform.smoothscale(raw, (tw, th))
    return scaled.convert_alpha()


def load_sunflower_keyframes(
    asset_dir: str,
    count: int,
) -> Tuple[List[pygame.Surface], List[pygame.Surface]]:
    """
    加载向日葵 Idle(n)/Shoot(n) 命名序列（n 从 1 到 count）。
    用于将 Pvz-master 复制的关键帧接入本项目的 Plant 渲染；缺失单帧时由 load_image 降级为占位图。
    """
    idle: List[pygame.Surface] = []
    shoot: List[pygame.Surface] = []
    for i in range(1, count + 1):
        idle_path = os.path.join(asset_dir, f"Idle({i}).png")
        shoot_path = os.path.join(asset_dir, f"Shoot({i}).png")
        idle.append(load_image(idle_path, placeholder_label=f"sunflower_idle_{i}"))
        shoot.append(load_image(shoot_path, placeholder_label=f"sunflower_shoot_{i}"))
    return idle, shoot


def load_peashooter_keyframes(
    asset_dir: str,
    idle_count: int,
    shoot_count: int,
) -> Tuple[List[pygame.Surface], List[pygame.Surface]]:
    """
    加载豌豆射手 Idle{n}.png / Shoot{n}.png（Pvz-master 为 Idle1..、Shoot1..，无括号）。
    """
    idle: List[pygame.Surface] = []
    shoot: List[pygame.Surface] = []
    for i in range(1, idle_count + 1):
        path = os.path.join(asset_dir, f"Idle{i}.png")
        idle.append(load_image(path, placeholder_label=f"peashooter_idle_{i}"))
    for i in range(1, shoot_count + 1):
        path = os.path.join(asset_dir, f"Shoot{i}.png")
        shoot.append(load_image(path, placeholder_label=f"peashooter_shoot_{i}"))
    return idle, shoot


def load_potato_mine_assets(
    asset_dir: str,
    armed_count: int,
) -> Tuple[pygame.Surface, List[pygame.Surface], pygame.Surface]:
    """
    土豆地雷：未出土 PotatoMineInit.png；出土后 PotatoMine (n).png；爆炸 PotatoMineExplosion.png（与 Pvz-master 命名一致）。
    """
    init_path = os.path.join(asset_dir, "PotatoMineInit.png")
    init_surf = load_image(init_path, placeholder_label="potato_mine_init")
    armed: List[pygame.Surface] = []
    for i in range(1, armed_count + 1):
        path = os.path.join(asset_dir, f"PotatoMine ({i}).png")
        armed.append(load_image(path, placeholder_label=f"potato_mine_armed_{i}"))
    boom_path = os.path.join(asset_dir, "PotatoMineExplosion.png")
    boom_surf = load_image(boom_path, placeholder_label="potato_mine_explosion")
    return init_surf, armed, boom_surf


def load_spikeweed_frames(asset_dir: str, count: int) -> List[pygame.Surface]:
    """地刺：Spikeweed(1).png … Spikeweed(n).png（Pvz-master data/image/Plant/Spikeweed）。"""
    frames: List[pygame.Surface] = []
    for i in range(1, count + 1):
        path = os.path.join(asset_dir, f"Spikeweed({i}).png")
        frames.append(load_image(path, placeholder_label=f"spikeweed_{i}"))
    return frames


def load_boom_die_frames(asset_dir: str, count: int) -> List[pygame.Surface]:
    """
    爆炸灰烬：BoomDie(1).png … BoomDie(n).png（Pvz-master data/image/Zombie/Burn）。
    原素材多为 166×144 等非 176×176，统一缩放到 ZOMBIE_RENDER_*，与行走/其它死亡演出像素尺寸一致。
    """
    from game.config.constants import ZOMBIE_RENDER_HEIGHT, ZOMBIE_RENDER_WIDTH

    tw = max(1, int(ZOMBIE_RENDER_WIDTH))
    th = max(1, int(ZOMBIE_RENDER_HEIGHT))
    frames: List[pygame.Surface] = []
    for i in range(1, count + 1):
        path = os.path.join(asset_dir, f"BoomDie({i}).png")
        surf = load_image(path, placeholder_label=f"boom_die_{i}")
        w, h = surf.get_size()
        if w > 0 and h > 0 and (w != tw or h != th):
            surf = pygame.transform.smoothscale(surf, (tw, th))
        frames.append(surf)
    return frames


def load_nut_keyframes(
    asset_dir: str,
    tier1_count: int,
    tier2_count: int,
    tier3_count: int,
) -> Tuple[List[pygame.Surface], List[pygame.Surface], List[pygame.Surface]]:
    """
    坚果三档外观：满血 Nut-1(n)、半血 Nut-2 (n)、残血 Nut-3 (n)（Pvz-master 第 2、3 档文件名中 Nut-2/Nut-3 后带空格）。
    """
    t1: List[pygame.Surface] = []
    t2: List[pygame.Surface] = []
    t3: List[pygame.Surface] = []
    for i in range(1, tier1_count + 1):
        path = os.path.join(asset_dir, f"Nut-1({i}).png")
        t1.append(load_image(path, placeholder_label=f"nut_t1_{i}"))
    for i in range(1, tier2_count + 1):
        path = os.path.join(asset_dir, f"Nut-2 ({i}).png")
        t2.append(load_image(path, placeholder_label=f"nut_t2_{i}"))
    for i in range(1, tier3_count + 1):
        path = os.path.join(asset_dir, f"Nut-3 ({i}).png")
        t3.append(load_image(path, placeholder_label=f"nut_t3_{i}"))
    return t1, t2, t3


def load_sunlight_keyframes(asset_dir: str, count: int) -> List[pygame.Surface]:
    """
    加载掉落阳光循环帧 (1).png … (n).png，与 Pvz-master settings['sunlight'] 路径模式一致。
    """
    frames: List[pygame.Surface] = []
    for i in range(1, count + 1):
        path = os.path.join(asset_dir, f"({i}).png")
        frames.append(load_image(path, placeholder_label=f"sunlight_{i}"))
    return frames


def first_existing_dir(paths: Tuple[str, ...]) -> str:
    """返回第一个存在的目录；均不存在时返回 paths[0]（后续 load 会走占位图）。"""
    for p in paths:
        if os.path.isdir(p):
            return p
    return paths[0]


def first_dir_containing_file(paths: Tuple[str, ...], filename: str) -> str:
    """
    返回第一个「目录存在且内含指定文件」的路径，避免空目录占位导致读不到 Pvz-master 资源。
    若均不满足则退回 first_existing_dir(paths)。
    """
    for p in paths:
        if os.path.isdir(p):
            candidate = os.path.join(p, filename)
            if os.path.isfile(candidate):
                return p
    return first_existing_dir(paths)


def first_dir_containing_any(paths: Tuple[str, ...], filenames: Tuple[str, ...]) -> str:
    """
    返回第一个「目录存在且内含任一候选文件名」的路径。
    用于 Headless/die 等资源：不同拷贝包命名不一致（如仅有 Die(1).png），避免只认 Headless(1) 而退回空目录。
    """
    for p in paths:
        if not os.path.isdir(p):
            continue
        for fn in filenames:
            if os.path.isfile(os.path.join(p, fn)):
                return p
    return first_existing_dir(paths)


def first_zombie_headless_dir(paths: Tuple[str, ...]) -> str:
    """含 Headless (1) 等资源的首个目录（与 die 可在不同文件夹）。"""
    return first_dir_containing_any(
        paths,
        ("Headless (1).png", "Headless(1).png", "headless (1).png"),
    )


def first_zombie_die_dir(paths: Tuple[str, ...]) -> str:
    """含 die (1) 等资源的首个目录；常与 Idle/Eat 同在 assets/zombies/common。"""
    return first_dir_containing_any(
        paths,
        ("die (1).png", "Die (1).png", "die(1).png", "Die(1).png"),
    )


# 与目录列表匹配：Headless (12).png、Headless(12).png 等
_RE_HEADLESS_FRAME = re.compile(r"(?i)Headless\s*\((\d+)\)\.png\Z")
# die (10).png、Die(10).png（避免匹配到无关文件名）
_RE_DIE_FRAME = re.compile(r"(?i)die\s*\((\d+)\)\.png\Z")
_RE_HEAD_PARTICLE = re.compile(r"\((\d+)\)\.png\Z")


def _max_frame_index_from_dir(directory: str, pattern: re.Pattern[str]) -> int:
    best = 0
    try:
        names = os.listdir(directory)
    except OSError:
        return 0
    for name in names:
        m = pattern.match(name)
        if m:
            best = max(best, int(m.group(1)))
    return best


def _resolve_headless_path(zombie_dir: str, i: int) -> str:
    """多版本资源包命名：优先存在的文件路径（用于 load_image）。"""
    candidates = (
        f"Headless ({i}).png",
        f"Headless({i}).png",
        f"headless ({i}).png",
        f"HEADLESS ({i}).png",
    )
    for c in candidates:
        p = os.path.join(zombie_dir, c)
        if os.path.isfile(p):
            return p
    return os.path.join(zombie_dir, candidates[0])


def _resolve_die_path(zombie_dir: str, i: int) -> str:
    candidates = (
        f"die ({i}).png",
        f"Die ({i}).png",
        f"die({i}).png",
        f"Die({i}).png",
        f"DIE ({i}).png",
    )
    for c in candidates:
        p = os.path.join(zombie_dir, c)
        if os.path.isfile(p):
            return p
    return os.path.join(zombie_dir, candidates[0])


def _resolve_head_particle_path(head_dir: str, i: int) -> str:
    candidates = (f"({i}).png", f"({i:02d}).png")
    for c in candidates:
        p = os.path.join(head_dir, c)
        if os.path.isfile(p):
            return p
    return os.path.join(head_dir, f"({i}).png")


def load_zombie_headless_die_head(
    headless_dir: str,
    headless_count: int,
    die_dir: str,
    die_count: int,
    head_dir: str,
    head_count: int,
) -> Tuple[List[pygame.Surface], List[pygame.Surface], List[pygame.Surface]]:
    """
    普通僵尸被子弹击杀后的身体序列：Headless (n)、die (n)；与 headless 同步的断头飞出头：(n).png。

    headless_dir 与 die_dir 可不同（例如 Headless 在 Zombie/，die (n) 与 Idle 同在 common/）。
    帧数：按各目录内实际最大序号与配置取 min。
    """
    from game.config.constants import ZOMBIE_RENDER_HEIGHT, ZOMBIE_RENDER_WIDTH

    h_disk = _max_frame_index_from_dir(headless_dir, _RE_HEADLESS_FRAME)
    d_disk = _max_frame_index_from_dir(die_dir, _RE_DIE_FRAME)
    hd_disk = _max_frame_index_from_dir(head_dir, _RE_HEAD_PARTICLE)

    h_use = headless_count
    if h_disk > 0:
        h_use = min(headless_count, h_disk)
        if h_disk < headless_count:
            logger.info(
                "Zombie Headless：目录 %s 最大序号=%s，配置=%s，按实际帧数加载",
                headless_dir,
                h_disk,
                headless_count,
            )

    d_use = die_count
    if d_disk > 0:
        d_use = min(die_count, d_disk)
        if d_disk < die_count:
            logger.info(
                "Zombie die：目录 %s 最大序号=%s，配置=%s，按实际帧数加载",
                die_dir,
                d_disk,
                die_count,
            )

    head_use = head_count
    if hd_disk > 0:
        head_use = min(head_count, hd_disk)
        if hd_disk < head_count:
            logger.info(
                "Zombie_Head：目录 %s 最大序号=%s，配置=%s，按实际帧数加载",
                head_dir,
                hd_disk,
                head_count,
            )

    headless: List[pygame.Surface] = []
    die: List[pygame.Surface] = []
    head: List[pygame.Surface] = []

    for i in range(1, h_use + 1):
        path = _resolve_headless_path(headless_dir, i)
        headless.append(load_image(path, placeholder_label=f"zombie_headless_{i}"))
    for i in range(1, d_use + 1):
        path = _resolve_die_path(die_dir, i)
        die.append(load_image(path, placeholder_label=f"zombie_die_{i}"))

    tw = max(1, int(ZOMBIE_RENDER_WIDTH))
    th = max(1, int(ZOMBIE_RENDER_HEIGHT))
    for i in range(1, head_use + 1):
        path = _resolve_head_particle_path(head_dir, i)
        surf = load_image(path, placeholder_label=f"zombie_head_{i}")
        w, h = surf.get_size()
        if w > 0 and h > 0 and (w != tw or h != th):
            surf = pygame.transform.smoothscale(surf, (tw, th))
        head.append(surf)
    return headless, die, head


def load_zombie_common_walk_eat(
    asset_dir: str,
    walk_count: int,
    eat_count: int,
) -> Tuple[List[pygame.Surface], List[pygame.Surface]]:
    """
    普通僵尸行走 / 啃食：`Idle (n).png`、`Eat (n).png`（与 Pvz-master common_zombie 路径一致，含空格）。
    """
    walk: List[pygame.Surface] = []
    eat: List[pygame.Surface] = []
    for i in range(1, walk_count + 1):
        path = os.path.join(asset_dir, f"Idle ({i}).png")
        walk.append(load_image(path, placeholder_label=f"zombie_idle_{i}"))
    for i in range(1, eat_count + 1):
        path = os.path.join(asset_dir, f"Eat ({i}).png")
        eat.append(load_image(path, placeholder_label=f"zombie_eat_{i}"))
    return walk, eat


def load_buckethead_zombie_walk(asset_dir: str, count: int) -> List[pygame.Surface]:
    """铁桶僵尸行走：BucketheadZombie_1.png … BucketheadZombie_{count}.png（与参考资源命名一致）。"""
    frames: List[pygame.Surface] = []
    for i in range(1, count + 1):
        path = os.path.join(asset_dir, f"BucketheadZombie_{i}.png")
        frames.append(load_image(path, placeholder_label=f"buckethead_walk_{i}"))
    return frames


def load_buckethead_zombie_attack(asset_dir: str, count: int) -> List[pygame.Surface]:
    """铁桶僵尸啃食：BucketheadZombieAttack_0.png … _{count-1}.png。"""
    frames: List[pygame.Surface] = []
    for i in range(count):
        path = os.path.join(asset_dir, f"BucketheadZombieAttack_{i}.png")
        frames.append(load_image(path, placeholder_label=f"buckethead_atk_{i}"))
    return frames


def load_conehead_zombie_walk(asset_dir: str, count: int) -> List[pygame.Surface]:
    """路障僵尸行走：ConeheadZombie_0.png … ConeheadZombie_{count-1}.png。"""
    frames: List[pygame.Surface] = []
    for i in range(count):
        path = os.path.join(asset_dir, f"ConeheadZombie_{i}.png")
        frames.append(load_image(path, placeholder_label=f"conehead_walk_{i}"))
    return frames


def load_conehead_zombie_attack(asset_dir: str, count: int) -> List[pygame.Surface]:
    """路障僵尸啃食：ConeheadZombieAttack_0.png … _{count-1}.png。"""
    frames: List[pygame.Surface] = []
    for i in range(count):
        path = os.path.join(asset_dir, f"ConeheadZombieAttack_{i}.png")
        frames.append(load_image(path, placeholder_label=f"conehead_atk_{i}"))
    return frames


def strip_newspaper_white_background(
    surf: pygame.Surface,
    *,
    threshold: int = NEWSPAPER_WHITE_BG_THRESHOLD,
) -> pygame.Surface:
    """
    读报僵尸资源白底透明化：将「接近白」的像素 alpha 置 0（运行时处理，无需改源文件）。
    使用 numpy 与 pixels_alpha 原地写回，避免逐像素 set_at。
    """
    s = surf.convert_alpha()
    rgb = pygame.surfarray.array3d(s)
    t = max(0, min(255, 255 - int(threshold)))
    # 与 marblexu colorkey 白底一致，略放宽以吃掉抗锯齿浅灰边
    is_bg = (rgb[:, :, 0] >= t) & (rgb[:, :, 1] >= t) & (rgb[:, :, 2] >= t)
    del rgb  # 释放 array3d 对 Surface 的锁定后再写 alpha
    alpha = pygame.surfarray.pixels_alpha(s)
    try:
        alpha[is_bg] = 0
    finally:
        del alpha
    return s


def load_newspaper_zombie_prefix_frames(asset_dir: str, prefix: str, count: int) -> List[pygame.Surface]:
    """
    读报僵尸各序列：`{prefix}_0.png` … `{prefix}_{count-1}.png`（与 marblexu 资源命名一致）。
    每帧：去白底后统一缩放到 ZOMBIE_RENDER_*，与普通僵尸身体绘制尺寸一致（与 BoomDie/飞头加载策略相同）。
    """
    tw = max(1, int(ZOMBIE_RENDER_WIDTH))
    th = max(1, int(ZOMBIE_RENDER_HEIGHT))
    frames: List[pygame.Surface] = []
    for i in range(count):
        path = os.path.join(asset_dir, f"{prefix}_{i}.png")
        raw = load_image(path, placeholder_label=f"{prefix}_{i}")
        surf = strip_newspaper_white_background(raw)
        w, h = surf.get_size()
        if w > 0 and h > 0 and (w != tw or h != th):
            surf = pygame.transform.smoothscale(surf, (tw, th))
        frames.append(surf)
    return frames


def load_zombie_hurt_idle_frames(asset_dir: str, count: int) -> List[pygame.Surface]:
    """
    受击立绘：`HIdle (n).png`（与行走 Idle (n) 同序号），目录如 assets/zombies/common/zombie_hit。
    缩放与 Idle 一致，由 Zombie._blit_scaled_body 统一处理。
    """
    frames: List[pygame.Surface] = []
    for i in range(1, count + 1):
        path = os.path.join(asset_dir, f"HIdle ({i}).png")
        frames.append(load_image(path, placeholder_label=f"zombie_hurt_idle_{i}"))
    return frames


def load_zombie_hurt_eat_frames(asset_dir: str, count: int) -> List[pygame.Surface]:
    """
    啃食受击立绘：`HEat (n).png`（与 Eat (n) 同序号），与 HIdle 同目录。
    """
    frames: List[pygame.Surface] = []
    for i in range(1, count + 1):
        path = os.path.join(asset_dir, f"HEat ({i}).png")
        frames.append(load_image(path, placeholder_label=f"zombie_hurt_eat_{i}"))
    return frames


def load_image_sequence(
    path: str,
    frame_rects: Sequence[Union[pygame.Rect, Tuple[int, int, int, int]]],
) -> List[pygame.Surface]:
    """
    从同一张精灵表按多个矩形切出一组帧，供 Animation 或后续 SpriteSheetLoader 复用。
    """
    frames: List[pygame.Surface] = []
    for r in frame_rects:
        rect = pygame.Rect(r) if not isinstance(r, pygame.Rect) else r
        frames.append(load_image(path, rect))
    return frames


class Animation:
    """
    简单序列帧动画：按时间步切换 Surface 列表，支持循环或单次播放结束停在最后一帧。
    真实资源接入后，frames 通常来自 load_image / load_image_sequence。
    """

    def __init__(
        self,
        frames: Sequence[pygame.Surface],
        frames_per_second: float = 8.0,
        loop: bool = True,
    ) -> None:
        if not frames:
            raise ValueError("Animation 至少需要一帧")
        self._frames: List[pygame.Surface] = list(frames)
        self._fps = max(0.001, float(frames_per_second))
        self._frame_duration = 1.0 / self._fps
        self._loop = loop
        self._index = 0
        self._elapsed = 0.0
        self._finished = False

    @property
    def finished(self) -> bool:
        """非循环且已播放到最后一帧并停留时视为结束。"""
        return self._finished

    @property
    def frame_count(self) -> int:
        return len(self._frames)

    def reset(self) -> None:
        self._index = 0
        self._elapsed = 0.0
        self._finished = False

    def update(self, dt: float) -> None:
        """
        根据 delta 时间（秒）推进帧索引。
        """
        if self._finished and not self._loop:
            return
        self._elapsed += dt
        while self._elapsed >= self._frame_duration:
            self._elapsed -= self._frame_duration
            self._index += 1
            if self._index >= len(self._frames):
                if self._loop:
                    self._index = 0
                else:
                    self._index = len(self._frames) - 1
                    self._finished = True
                    break

    def current_frame(self) -> pygame.Surface:
        return self._frames[self._index]

    @classmethod
    def from_color_placeholders(
        cls,
        labels: Iterable[str],
        size: Tuple[int, int],
        frames_per_second: float = 6.0,
        loop: bool = True,
    ) -> Animation:
        """
        调试/无素材时用一组标签生成占位帧，接口与真实帧列表一致。
        """
        w, h = size
        frames = [make_placeholder_surface(w, h, lab) for lab in labels]
        return cls(frames, frames_per_second=frames_per_second, loop=loop)
