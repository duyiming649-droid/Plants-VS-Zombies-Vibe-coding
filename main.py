"""
阶段一入口：窗口 + 5×9 网格 + 阳光 HUD + 动画模块演示。

运行（项目根目录）:
    pip install -r requirements.txt
    python main.py
"""

from __future__ import annotations

import logging
import os
import random
import sys

import pygame

from game.ui.choose_card_screen import (
    draw_choose_card_screen,
    get_chosen_cards,
    handle_choose_card_click,
    init_choose_card_screen,
    reset_choose_card_selection,
)
from game.ui.mode_select_screen import (
    draw_mode_select_screen,
    handle_mode_select_click,
    init_mode_select_screen,
)
from game.ui.seed_panel import build_seed_slot_rects, draw_plant_seed_bar_slots
from game.ui.start_screen import draw_start_screen, get_start_adventure_click_rect, init_start_screen

from game.config.constants import (
    BACKGROUND_DAY,
    BACKGROUND_NIGHT,
    COLOR_HUD_BG,
    COLOR_HUD_TEXT,
    COLOR_SKY,
    COLOR_SKY_NIGHT,
    NIGHT_DISABLE_SKY_SUN,
    SHOW_BACKGROUND_DEBUG_GRID,
    COLOR_NUT_BODY,
    COLOR_NUT_OUTLINE,
    COLOR_POTATO_MINE_BODY,
    COLOR_POTATO_MINE_OUTLINE,
    COLOR_SPIKEWEED_BODY,
    COLOR_SPIKEWEED_OUTLINE,
    COLOR_PLANT,
    COLOR_PLANT_OUTLINE,
    COLOR_SUNFLOWER_BODY,
    COLOR_SUNFLOWER_OUTLINE,
    COLOR_ZOMBIE,
    COLOR_ZOMBIE_HEAD,
    COLOR_ZOMBIE_OUTLINE,
    COLOR_PROJECTILE,
    COLOR_PROJECTILE_OUTLINE,
    FPS,
    PLANT_SHOOT_INTERVAL,
    PLANT_ID_NUT,
    PLANT_ID_PEA_SHOOTER,
    PLANT_ID_POTATO_MINE,
    PLANT_ID_SPIKEWEED,
    PLANT_ID_SUNFLOWER,
    NUT_ASSET_DIR_PATHS,
    NUT_COST_SUN,
    NUT_HP,
    NUT_TIER1_FRAME_COUNT,
    NUT_TIER2_FRAME_COUNT,
    NUT_TIER3_FRAME_COUNT,
    POTATO_MINE_ARMED_FRAME_COUNT,
    POTATO_MINE_ASSET_DIR_PATHS,
    POTATO_MINE_COST_SUN,
    POTATO_MINE_HP,
    SPIKEWEED_ASSET_DIR_PATHS,
    SPIKEWEED_COST_SUN,
    SPIKEWEED_DAMAGE,
    SPIKEWEED_DAMAGE_INTERVAL,
    SPIKEWEED_FRAME_COUNT,
    SPIKEWEED_HP,
    PEA_SHOOTER_COST_SUN,
    PEA_SHOOTER_HP,
    SUNFLOWER_COST_SUN,
    SUNFLOWER_HP,
    SUNFLOWER_PRODUCE_INTERVAL,
    SUNFLOWER_SUN_VALUE,
    SUNFLOWER_ASSET_DIR,
    SUNFLOWER_KEYFRAME_COUNT,
    PEASHOOTER_ASSET_DIR,
    PEASHOOTER_IDLE_FRAME_COUNT,
    PEASHOOTER_SHOOT_FRAME_COUNT,
    HUD_HEIGHT,
    INITIAL_SUN,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    GRID_ROWS,
    PROJECTILE_OUTLINE_WIDTH,
    PROJECTILE_SPEED,
    PROJECTILE_DAMAGE,
    PEA_PROJECTILE_IMAGE_PATHS,
    PEA_PROJECTILE_VISUAL_SCALE,
    SUN_COLLECT_AMOUNT,
    SUN_DROP_RADIUS,
    SUN_FALL_DURATION_MAX,
    SUN_FALL_DURATION_MIN,
    SUNFLOWER_SUN_TARGET_Y_JITTER,
    SUNLIGHT_ASSET_DIR,
    SUNLIGHT_KEYFRAME_COUNT,
    SUN_SKY_HORIZONTAL_DRIFT_AMPLITUDE,
    SUN_SKY_TARGET_Y_MARGIN,
    SUN_SPAWN_INTERVAL_MAX,
    SUN_SPAWN_INTERVAL_MIN,
    GAME_DURATION_SECONDS,
    PROGRESS_BAR_WIDTH,
    PROGRESS_BAR_HEIGHT,
    PROGRESS_BAR_X,
    PROGRESS_BAR_Y,
    COLOR_PROGRESS_FRAME,
    COLOR_PROGRESS_FILL,
    COLOR_VICTORY_TEXT,
    COLOR_VICTORY_BUTTON,
    COLOR_VICTORY_BUTTON_BORDER,
    ZOMBIE_HP,
    BUCKETHEAD_ZOMBIE_HP_MULTIPLIER,
    BUCKETHEAD_WALK_FRAME_COUNT,
    BUCKETHEAD_ATTACK_FRAME_COUNT,
    BUCKETHEAD_WALK_DIR,
    BUCKETHEAD_ATTACK_DIR,
    BUCKETHEAD_SPAWN_CHANCE,
    CONEHEAD_ZOMBIE_HP_MULTIPLIER,
    CONEHEAD_WALK_FRAME_COUNT,
    CONEHEAD_ATTACK_FRAME_COUNT,
    CONEHEAD_WALK_DIR,
    CONEHEAD_ATTACK_DIR,
    CONEHEAD_SPAWN_CHANCE,
    NEWSPAPER_ZOMBIE_HP_MULTIPLIER,
    NEWSPAPER_WALK_FRAME_COUNT,
    NEWSPAPER_ATTACK_FRAME_COUNT,
    NEWSPAPER_NOPAPER_WALK_FRAME_COUNT,
    NEWSPAPER_NOPAPER_ATTACK_FRAME_COUNT,
    NEWSPAPER_LOSTHEAD_FRAME_COUNT,
    NEWSPAPER_DIE_FRAME_COUNT,
    NEWSPAPER_WALK_DIR,
    NEWSPAPER_ATTACK_DIR,
    NEWSPAPER_NOPAPER_WALK_DIR,
    NEWSPAPER_NOPAPER_ATTACK_DIR,
    NEWSPAPER_LOSTHEAD_DIR,
    NEWSPAPER_DIE_DIR,
    NEWSPAPER_SPAWN_CHANCE,
    ZOMBIE_SECONDS_PER_CELL,
    ZOMBIE_SPAWN_INTERVAL,
    ZOMBIE_COMMON_ASSET_DIR,
    ZOMBIE_WALK_FRAME_COUNT,
    ZOMBIE_EAT_FRAME_COUNT,
    ZOMBIE_DIE_DIR_PATHS,
    ZOMBIE_HEADLESS_DIR_PATHS,
    ZOMBIE_HEAD_PARTICLE_DIR_PATHS,
    ZOMBIE_HEADLESS_FRAME_COUNT,
    ZOMBIE_DIE_FRAME_COUNT,
    ZOMBIE_HEAD_FRAME_COUNT,
    ZOMBIE_BOOM_DIE_DIR_PATHS,
    ZOMBIE_BOOM_DIE_FRAME_COUNT,
    ZOMBIE_HURT_IDLE_DIR_PATHS,
)
from game.core.grid import Grid
from game.core.grid_manager import draw_debug_grid
from game.entities import Plant, PlantCellPos, Projectile, SunDrop, Zombie
from game.entities.plant import peashooter_keyframe_uniform_scale
from game.rendering.background_manager import BackgroundManager
from game.utils.loader import (
    first_dir_containing_any,
    first_dir_containing_file,
    first_zombie_die_dir,
    first_zombie_headless_dir,
    load_boom_die_frames,
    load_nut_keyframes,
    load_peashooter_keyframes,
    load_potato_mine_assets,
    load_spikeweed_frames,
    load_sunflower_keyframes,
    load_sunlight_keyframes,
    load_buckethead_zombie_attack,
    load_buckethead_zombie_walk,
    load_conehead_zombie_attack,
    load_conehead_zombie_walk,
    load_newspaper_zombie_prefix_frames,
    load_zombie_common_walk_eat,
    load_zombie_headless_die_head,
    load_zombie_hurt_eat_frames,
    load_zombie_hurt_idle_frames,
    load_image,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def main() -> None:
    pygame.init()
    pygame.display.set_caption("PvZ Clone — 阶段一 · 网格地基")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    init_start_screen()
    init_choose_card_screen()
    clock = pygame.time.Clock()

    # 当前关卡背景类型（白天/黑夜），由 mode_select 屏幕确定
    current_background_type: int = BACKGROUND_DAY

    sunflower_idle_frames, sunflower_shoot_frames = load_sunflower_keyframes(
        SUNFLOWER_ASSET_DIR,
        SUNFLOWER_KEYFRAME_COUNT,
    )
    pea_idle_frames, pea_shoot_frames = load_peashooter_keyframes(
        PEASHOOTER_ASSET_DIR,
        PEASHOOTER_IDLE_FRAME_COUNT,
        PEASHOOTER_SHOOT_FRAME_COUNT,
    )
    # 豌豆子弹：与射手关键帧相同的 contain 缩放系数，再作用于 PeaNormal 贴图（碰撞盒=贴图尺寸）
    _pea_path = next((p for p in PEA_PROJECTILE_IMAGE_PATHS if os.path.isfile(p)), PEA_PROJECTILE_IMAGE_PATHS[0])
    _raw_pea = load_image(_pea_path, placeholder_label="PeaNormal")
    _pea_scale = peashooter_keyframe_uniform_scale(pea_idle_frames[0]) * float(PEA_PROJECTILE_VISUAL_SCALE)
    _pw0, _ph0 = _raw_pea.get_size()
    _pnw = max(1, int(_pw0 * _pea_scale))
    _pnh = max(1, int(_ph0 * _pea_scale))
    pea_projectile_sprite = pygame.transform.smoothscale(_raw_pea, (_pnw, _pnh))

    _nut_dir = first_dir_containing_file(NUT_ASSET_DIR_PATHS, "Nut-1(1).png")
    nut_tier1_frames, nut_tier2_frames, nut_tier3_frames = load_nut_keyframes(
        _nut_dir,
        NUT_TIER1_FRAME_COUNT,
        NUT_TIER2_FRAME_COUNT,
        NUT_TIER3_FRAME_COUNT,
    )
    sunlight_frames = load_sunlight_keyframes(SUNLIGHT_ASSET_DIR, SUNLIGHT_KEYFRAME_COUNT)
    zombie_walk_frames, zombie_eat_frames = load_zombie_common_walk_eat(
        ZOMBIE_COMMON_ASSET_DIR,
        ZOMBIE_WALK_FRAME_COUNT,
        ZOMBIE_EAT_FRAME_COUNT,
    )
    buckethead_walk_frames = load_buckethead_zombie_walk(
        BUCKETHEAD_WALK_DIR,
        BUCKETHEAD_WALK_FRAME_COUNT,
    )
    buckethead_attack_frames = load_buckethead_zombie_attack(
        BUCKETHEAD_ATTACK_DIR,
        BUCKETHEAD_ATTACK_FRAME_COUNT,
    )
    conehead_walk_frames = load_conehead_zombie_walk(
        CONEHEAD_WALK_DIR,
        CONEHEAD_WALK_FRAME_COUNT,
    )
    conehead_attack_frames = load_conehead_zombie_attack(
        CONEHEAD_ATTACK_DIR,
        CONEHEAD_ATTACK_FRAME_COUNT,
    )
    newspaper_paper_walk = load_newspaper_zombie_prefix_frames(
        NEWSPAPER_WALK_DIR,
        "NewspaperZombie",
        NEWSPAPER_WALK_FRAME_COUNT,
    )
    newspaper_paper_attack = load_newspaper_zombie_prefix_frames(
        NEWSPAPER_ATTACK_DIR,
        "NewspaperZombieAttack",
        NEWSPAPER_ATTACK_FRAME_COUNT,
    )
    newspaper_nopaper_walk = load_newspaper_zombie_prefix_frames(
        NEWSPAPER_NOPAPER_WALK_DIR,
        "NewspaperZombieNoPaper",
        NEWSPAPER_NOPAPER_WALK_FRAME_COUNT,
    )
    newspaper_nopaper_attack = load_newspaper_zombie_prefix_frames(
        NEWSPAPER_NOPAPER_ATTACK_DIR,
        "NewspaperZombieNoPaperAttack",
        NEWSPAPER_NOPAPER_ATTACK_FRAME_COUNT,
    )
    newspaper_losthead_frames = load_newspaper_zombie_prefix_frames(
        NEWSPAPER_LOSTHEAD_DIR,
        "NewspaperZombieLostHead",
        NEWSPAPER_LOSTHEAD_FRAME_COUNT,
    )
    newspaper_die_frames = load_newspaper_zombie_prefix_frames(
        NEWSPAPER_DIE_DIR,
        "NewspaperZombieDie",
        NEWSPAPER_DIE_FRAME_COUNT,
    )
    _zombie_hurt_dir = first_dir_containing_file(ZOMBIE_HURT_IDLE_DIR_PATHS, "HIdle (1).png")
    zombie_hurt_idle_frames = load_zombie_hurt_idle_frames(_zombie_hurt_dir, ZOMBIE_WALK_FRAME_COUNT)
    zombie_hurt_eat_frames = load_zombie_hurt_eat_frames(_zombie_hurt_dir, ZOMBIE_EAT_FRAME_COUNT)
    # Headless 与 die 可分目录：die (n) 常与 Idle 同在 assets/zombies/common
    _z_headless = first_zombie_headless_dir(ZOMBIE_HEADLESS_DIR_PATHS)
    _z_die = first_zombie_die_dir(ZOMBIE_DIE_DIR_PATHS)
    _zhead_dir = first_dir_containing_any(ZOMBIE_HEAD_PARTICLE_DIR_PATHS, ("(1).png", "(01).png"))
    zombie_headless_frames, zombie_die_frames, zombie_head_frames = load_zombie_headless_die_head(
        _z_headless,
        ZOMBIE_HEADLESS_FRAME_COUNT,
        _z_die,
        ZOMBIE_DIE_FRAME_COUNT,
        _zhead_dir,
        ZOMBIE_HEAD_FRAME_COUNT,
    )
    _boom_dir = first_dir_containing_file(ZOMBIE_BOOM_DIE_DIR_PATHS, "BoomDie(1).png")
    zombie_boom_die_frames = load_boom_die_frames(_boom_dir, ZOMBIE_BOOM_DIE_FRAME_COUNT)
    _potato_dir = first_dir_containing_file(POTATO_MINE_ASSET_DIR_PATHS, "PotatoMineInit.png")
    potato_init_surf, potato_armed_frames, potato_explosion_surf = load_potato_mine_assets(
        _potato_dir,
        POTATO_MINE_ARMED_FRAME_COUNT,
    )
    _spike_dir = first_dir_containing_file(SPIKEWEED_ASSET_DIR_PATHS, "Spikeweed(1).png")
    spikeweed_frames = load_spikeweed_frames(_spike_dir, SPIKEWEED_FRAME_COUNT)

    # 字体需在 pygame.init() 之后；优先加载系统中文字体，避免中文渲染为“空方框/豆腐块”
    def load_font(size: int) -> pygame.font.Font:
        # Windows 常见中文字体文件路径（按存在性尝试）
        preferred_paths = [
            r"C:\Windows\Fonts\msyh.ttc",    # Microsoft YaHei
            r"C:\Windows\Fonts\msyhbd.ttc",  # Microsoft YaHei Bold
            r"C:\Windows\Fonts\simhei.ttf",  # 黑体
            r"C:\Windows\Fonts\simsun.ttc",   # 宋体
            r"C:\Windows\Fonts\simkai.ttf",  # 楷体（若存在）
        ]
        for p in preferred_paths:
            if os.path.isfile(p):
                try:
                    font = pygame.font.Font(p, size)
                    logging.info("加载中文字体: %s", p)
                    return font
                except Exception:
                    pass

        # 备用：按字体名在系统中匹配
        preferred_names = [
            "Microsoft YaHei",
            "MicrosoftYaHei",
            "SimHei",
            "SimSun",
            "Arial Unicode MS",
            "Noto Sans CJK SC",
            "PingFang SC",
        ]
        for name in preferred_names:
            try:
                font_path = pygame.font.match_font(name)
            except Exception:
                font_path = None
            if font_path:
                try:
                    font = pygame.font.Font(font_path, size)
                    logging.info("匹配中文字体: %s -> %s", name, font_path)
                    return font
                except Exception:
                    pass

        # 最终兜底：系统默认字体（可能仍不支持中文，但保证不崩溃）
        return pygame.font.Font(None, size)

    font_hud = load_font(24)
    font_cell = load_font(15)
    init_mode_select_screen(font_hud)

    def _build_bg_manager(bg_type: int) -> BackgroundManager:
        return BackgroundManager(
            WINDOW_WIDTH,
            WINDOW_HEIGHT,
            HUD_HEIGHT,
            sky_color=COLOR_SKY if bg_type == BACKGROUND_DAY else COLOR_SKY_NIGHT,
            background_type=bg_type,
        )

    # 背景：精灵表顶部完整场景，按窗口高度等比例缩放；透视种植区由 BackgroundManager 映射
    bg_manager = _build_bg_manager(current_background_type)

    def _zombie_center_on_lawn(z: Zombie) -> bool:
        """僵尸中心进入可种植四边形草坪后，本排豌豆才开火。"""
        return bg_manager.point_in_plantable_lawn(z.rect.centerx, z.rect.centery)

    grid = Grid(0, 0, lawn_background=None, perspective=bg_manager)
    sun_amount = INITIAL_SUN

    # 僵尸移速：按全草坪平均格宽换算「走过一格」所需时间（透视下格宽随列变化，取平均更稳）
    zombie_speed = bg_manager.average_cell_width_all_rows() / ZOMBIE_SECONDS_PER_CELL

    # 阶段一：保存已放置植物（按格子去重）
    plants: dict[PlantCellPos, Plant] = {}
    plant_cooldowns: dict[PlantCellPos, float] = {}

    # 僵尸列表与生成节奏
    zombies: list[Zombie] = []
    spawn_timer = 0.0

    # 子弹列表（阶段一：植物射击）
    projectiles: list[Projectile] = []

    # 掉落阳光：随机间隔生成，点击收集
    sun_drops: list[SunDrop] = []
    sun_spawn_timer = 0.0
    sun_spawn_next_at = random.uniform(SUN_SPAWN_INTERVAL_MIN, SUN_SPAWN_INTERVAL_MAX)

    # 选卡：开局选满本关可用植物（不重复）后带入本列表，顺序与种子栏从左到右一致；仅当选中种子时点击草地才放置
    selected_plant_id: str | None = None
    game_seed_slots: list[str] = []
    seed_slot_rects: list[pygame.Rect] = []
    # 向日葵产出计时（仅向日葵格子有键）
    sunflower_produce_timers: dict[PlantCellPos, float] = {}

    # 游戏状态：playing / game_over / victory
    game_state = "playing"
    game_elapsed = 0.0

    # “重新开始”按钮矩形（居中偏下）
    button_width, button_height = 260, 60
    button_rect = pygame.Rect(
        (WINDOW_WIDTH - button_width) // 2,
        (WINDOW_HEIGHT - button_height) // 2 + 60,
        button_width,
        button_height,
    )

    def reset_game() -> None:
        """重置地图状态：清空植物/僵尸/子弹、恢复阳光与计时器。"""
        nonlocal plants, plant_cooldowns, sunflower_produce_timers, zombies, projectiles, sun_drops, sun_spawn_timer, sun_spawn_next_at
        nonlocal sun_amount, spawn_timer, game_state, selected_plant_id, game_elapsed
        plants = {}
        plant_cooldowns = {}
        sunflower_produce_timers = {}
        zombies = []
        projectiles = []
        sun_drops = []
        sun_spawn_timer = 0.0
        sun_spawn_next_at = random.uniform(SUN_SPAWN_INTERVAL_MIN, SUN_SPAWN_INTERVAL_MAX)
        sun_amount = INITIAL_SUN
        spawn_timer = 0.0
        game_state = "playing"
        selected_plant_id = None
        game_elapsed = 0.0

    # title：起始界面；game：当前对战（与 game_state 并行）
    app_mode = "title"

    running = True
    while running:
        dt_ms = clock.tick(FPS)
        dt = dt_ms / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # 起始界面：点击 Adventure 进入白天/黑夜模式选择
                if app_mode == "title":
                    if get_start_adventure_click_rect().collidepoint(event.pos):
                        app_mode = "mode_select"
                    continue

                # 模式选择：白天 / 黑夜
                if app_mode == "mode_select":
                    chosen = handle_mode_select_click(event.pos)
                    if chosen is not None:
                        current_background_type = chosen
                        bg_manager = _build_bg_manager(current_background_type)
                        grid = Grid(0, 0, lawn_background=None, perspective=bg_manager)
                        zombie_speed = bg_manager.average_cell_width_all_rows() / ZOMBIE_SECONDS_PER_CELL
                        reset_choose_card_selection()
                        app_mode = "choose_cards"
                    continue

                # 选卡界面：点满槽位后点「开始」进入对战
                if app_mode == "choose_cards":
                    if handle_choose_card_click(event.pos) == "start":
                        game_seed_slots = list(get_chosen_cards())
                        seed_slot_rects = build_seed_slot_rects(len(game_seed_slots))
                        app_mode = "game"
                    continue

                # 游戏结束时，点击“重新开始”按钮重置状态
                if game_state in ("game_over", "victory"):
                    if button_rect.collidepoint(event.pos):
                        reset_game()
                        app_mode = "mode_select"
                    continue

                # 进行中：选卡、收集阳光、草地种植（须先选中植物卡）
                if game_state == "playing":
                    mx, my = event.pos

                    seed_bar_hit = False
                    for si, slot_r in enumerate(seed_slot_rects):
                        if si >= len(game_seed_slots):
                            break
                        if slot_r.collidepoint(mx, my):
                            pid = game_seed_slots[si]
                            selected_plant_id = None if selected_plant_id == pid else pid
                            seed_bar_hit = True
                            break
                    if seed_bar_hit:
                        continue

                    collected_idx: int | None = None
                    for i, sd in enumerate(sun_drops):
                        if sd.contains_point(mx, my):
                            collected_idx = i
                            break
                    if collected_idx is not None:
                        sun_amount += sun_drops[collected_idx].collect_value
                        sun_drops.pop(collected_idx)
                        continue

                    cell = grid.on_mouse_click(event.pos)
                    if cell is not None:
                        row, col = cell
                        cell_pos = PlantCellPos(row=row, col=col)
                        planted = False
                        if (
                            selected_plant_id == PLANT_ID_PEA_SHOOTER
                            and cell_pos not in plants
                            and sun_amount >= PEA_SHOOTER_COST_SUN
                        ):
                            sun_amount -= PEA_SHOOTER_COST_SUN
                            poly = bg_manager.get_cell_polygon_screen(row, col)
                            vrect = bg_manager.cell_plant_rect(row, col)
                            plants[cell_pos] = Plant(
                                cell_pos=cell_pos,
                                cell_polygon=poly,
                                fill_rgb=COLOR_PLANT,
                                outline_rgb=COLOR_PLANT_OUTLINE,
                                hp=PEA_SHOOTER_HP,
                                max_hp=PEA_SHOOTER_HP,
                                plant_id=PLANT_ID_PEA_SHOOTER,
                                pea_idle_frames=pea_idle_frames,
                                pea_shoot_frames=pea_shoot_frames,
                                visual_rect=vrect,
                            )
                            plant_cooldowns[cell_pos] = 0.0
                            planted = True
                        elif (
                            selected_plant_id == PLANT_ID_SUNFLOWER
                            and cell_pos not in plants
                            and sun_amount >= SUNFLOWER_COST_SUN
                        ):
                            sun_amount -= SUNFLOWER_COST_SUN
                            poly = bg_manager.get_cell_polygon_screen(row, col)
                            vrect = bg_manager.cell_plant_rect(row, col)
                            plants[cell_pos] = Plant(
                                cell_pos=cell_pos,
                                cell_polygon=poly,
                                fill_rgb=COLOR_SUNFLOWER_BODY,
                                outline_rgb=COLOR_SUNFLOWER_OUTLINE,
                                hp=SUNFLOWER_HP,
                                max_hp=SUNFLOWER_HP,
                                plant_id=PLANT_ID_SUNFLOWER,
                                sunflower_idle_frames=sunflower_idle_frames,
                                sunflower_shoot_frames=sunflower_shoot_frames,
                                visual_rect=vrect,
                            )
                            sunflower_produce_timers[cell_pos] = 0.0
                            planted = True
                        elif (
                            selected_plant_id == PLANT_ID_NUT
                            and cell_pos not in plants
                            and sun_amount >= NUT_COST_SUN
                        ):
                            sun_amount -= NUT_COST_SUN
                            poly = bg_manager.get_cell_polygon_screen(row, col)
                            vrect = bg_manager.cell_plant_rect(row, col)
                            plants[cell_pos] = Plant(
                                cell_pos=cell_pos,
                                cell_polygon=poly,
                                fill_rgb=COLOR_NUT_BODY,
                                outline_rgb=COLOR_NUT_OUTLINE,
                                hp=NUT_HP,
                                max_hp=NUT_HP,
                                plant_id=PLANT_ID_NUT,
                                nut_tier1_frames=nut_tier1_frames,
                                nut_tier2_frames=nut_tier2_frames,
                                nut_tier3_frames=nut_tier3_frames,
                                visual_rect=vrect,
                            )
                            plant_cooldowns[cell_pos] = 0.0
                            planted = True
                        elif (
                            selected_plant_id == PLANT_ID_POTATO_MINE
                            and cell_pos not in plants
                            and sun_amount >= POTATO_MINE_COST_SUN
                        ):
                            sun_amount -= POTATO_MINE_COST_SUN
                            poly = bg_manager.get_cell_polygon_screen(row, col)
                            vrect = bg_manager.cell_plant_rect(row, col)
                            plants[cell_pos] = Plant(
                                cell_pos=cell_pos,
                                cell_polygon=poly,
                                fill_rgb=COLOR_POTATO_MINE_BODY,
                                outline_rgb=COLOR_POTATO_MINE_OUTLINE,
                                hp=POTATO_MINE_HP,
                                max_hp=POTATO_MINE_HP,
                                plant_id=PLANT_ID_POTATO_MINE,
                                potato_init_surface=potato_init_surf,
                                potato_armed_frames=potato_armed_frames,
                                potato_explosion_surface=potato_explosion_surf,
                                visual_rect=vrect,
                            )
                            plant_cooldowns[cell_pos] = 0.0
                            planted = True
                        elif (
                            selected_plant_id == PLANT_ID_SPIKEWEED
                            and cell_pos not in plants
                            and sun_amount >= SPIKEWEED_COST_SUN
                        ):
                            sun_amount -= SPIKEWEED_COST_SUN
                            poly = bg_manager.get_cell_polygon_screen(row, col)
                            vrect = bg_manager.cell_plant_rect(row, col)
                            plants[cell_pos] = Plant(
                                cell_pos=cell_pos,
                                cell_polygon=poly,
                                fill_rgb=COLOR_SPIKEWEED_BODY,
                                outline_rgb=COLOR_SPIKEWEED_OUTLINE,
                                hp=SPIKEWEED_HP,
                                max_hp=SPIKEWEED_HP,
                                plant_id=PLANT_ID_SPIKEWEED,
                                spikeweed_frames=spikeweed_frames,
                                visual_rect=vrect,
                            )
                            plant_cooldowns[cell_pos] = 0.0
                            planted = True
                        if planted:
                            # 种植成功后取消选卡，下次需重新点击植物栏
                            selected_plant_id = None
                        logging.info("草地点击 (row,col)=%s selected=%s", cell, selected_plant_id)

        if app_mode == "title":
            draw_start_screen(screen)
            pygame.display.flip()
            continue

        if app_mode == "mode_select":
            draw_mode_select_screen(screen)
            pygame.display.flip()
            continue

        if app_mode == "choose_cards":
            draw_choose_card_screen(screen, font_hud)
            pygame.display.flip()
            continue

        if game_state == "playing":
            game_elapsed += dt
            if game_elapsed >= GAME_DURATION_SECONDS:
                game_state = "victory"

            # 僵尸生成计时：每隔固定时间在随机一行草坪右侧生成一个红色方块僵尸
            spawn_timer += dt
            if spawn_timer >= ZOMBIE_SPAWN_INTERVAL:
                spawn_timer -= ZOMBIE_SPAWN_INTERVAL
                row = random.randint(0, GRID_ROWS - 1)

                # 每行一只僵尸：身体宽高与该行参考草格（第 4 列）边长严格一致，脚底对齐透视行底
                zw, zh = bg_manager.reference_cell_size_for_row(row, ref_col=4)
                lane_bottom = min(bg_manager.row_grass_bottom_y(row), WINDOW_HEIGHT - 2)
                z_rect = pygame.Rect(WINDOW_WIDTH + 10, 0, zw, zh)
                z_rect.bottom = lane_bottom
                head_r = max(4, min(zh // 5, 14))
                spawn_roll = random.random()
                p_cone = CONEHEAD_SPAWN_CHANCE
                p_bucket = BUCKETHEAD_SPAWN_CHANCE
                p_newspaper = NEWSPAPER_SPAWN_CHANCE
                if spawn_roll < p_cone:
                    ch_hp = ZOMBIE_HP * CONEHEAD_ZOMBIE_HP_MULTIPLIER
                    zombies.append(
                        Zombie(
                            rect=z_rect,
                            row=row,
                            walk_speed=zombie_speed,
                            hp=ch_hp,
                            lane_bottom=lane_bottom,
                            head_radius=head_r,
                            walk_frames=zombie_walk_frames,
                            eat_frames=zombie_eat_frames,
                            is_conehead=True,
                            has_cone=True,
                            cone_walk_frames=conehead_walk_frames,
                            cone_eat_frames=conehead_attack_frames,
                            headless_frames=zombie_headless_frames,
                            die_frames=zombie_die_frames,
                            head_frames=zombie_head_frames,
                            burn_frames=zombie_boom_die_frames,
                            hurt_idle_frames=zombie_hurt_idle_frames,
                            hurt_eat_frames=zombie_hurt_eat_frames,
                        )
                    )
                elif spawn_roll < p_cone + p_bucket:
                    bh_hp = ZOMBIE_HP * BUCKETHEAD_ZOMBIE_HP_MULTIPLIER
                    zombies.append(
                        Zombie(
                            rect=z_rect,
                            row=row,
                            walk_speed=zombie_speed,
                            hp=bh_hp,
                            lane_bottom=lane_bottom,
                            head_radius=head_r,
                            walk_frames=zombie_walk_frames,
                            eat_frames=zombie_eat_frames,
                            is_buckethead=True,
                            has_bucket=True,
                            bucket_walk_frames=buckethead_walk_frames,
                            bucket_eat_frames=buckethead_attack_frames,
                            headless_frames=zombie_headless_frames,
                            die_frames=zombie_die_frames,
                            head_frames=zombie_head_frames,
                            burn_frames=zombie_boom_die_frames,
                            hurt_idle_frames=zombie_hurt_idle_frames,
                            hurt_eat_frames=zombie_hurt_eat_frames,
                        )
                    )
                elif spawn_roll < p_cone + p_bucket + p_newspaper:
                    n_hp = int(ZOMBIE_HP * NEWSPAPER_ZOMBIE_HP_MULTIPLIER)
                    zombies.append(
                        Zombie(
                            rect=z_rect,
                            row=row,
                            walk_speed=zombie_speed,
                            hp=n_hp,
                            lane_bottom=lane_bottom,
                            head_radius=head_r,
                            walk_frames=newspaper_nopaper_walk,
                            eat_frames=newspaper_nopaper_attack,
                            is_newspaper=True,
                            has_newspaper=True,
                            newspaper_walk_frames=newspaper_paper_walk,
                            newspaper_eat_frames=newspaper_paper_attack,
                            headless_frames=newspaper_losthead_frames,
                            die_frames=newspaper_die_frames,
                            head_frames=zombie_head_frames,
                            burn_frames=zombie_boom_die_frames,
                            hurt_idle_frames=zombie_hurt_idle_frames,
                            hurt_eat_frames=zombie_hurt_eat_frames,
                        )
                    )
                else:
                    zombies.append(
                        Zombie(
                            rect=z_rect,
                            row=row,
                            walk_speed=zombie_speed,
                            hp=ZOMBIE_HP,
                            lane_bottom=lane_bottom,
                            head_radius=head_r,
                            walk_frames=zombie_walk_frames,
                            eat_frames=zombie_eat_frames,
                            headless_frames=zombie_headless_frames,
                            die_frames=zombie_die_frames,
                            head_frames=zombie_head_frames,
                            burn_frames=zombie_boom_die_frames,
                            hurt_idle_frames=zombie_hurt_idle_frames,
                            hurt_eat_frames=zombie_hurt_eat_frames,
                        )
                    )

            # 天空掉落阳光：白天模式按随机间隔掉落；黑夜模式关闭（与 marblexu produce_sun 逻辑一致）
            _produce_sky_sun = not (NIGHT_DISABLE_SKY_SUN and current_background_type == BACKGROUND_NIGHT)
            if _produce_sky_sun:
                sun_spawn_timer += dt
            if _produce_sky_sun and sun_spawn_timer >= sun_spawn_next_at:
                sun_spawn_timer -= sun_spawn_next_at
                sun_spawn_next_at = random.uniform(SUN_SPAWN_INTERVAL_MIN, SUN_SPAWN_INTERVAL_MAX)
                r = SUN_DROP_RADIUS
                lawn_b = bg_manager.lawn_screen_bounds()
                margin = float(r) + 4.0
                sx = random.uniform(float(lawn_b.left + margin), float(lawn_b.right - margin))
                start_y = random.uniform(2.0, 36.0)
                ty_low = float(lawn_b.top + margin + SUN_SKY_TARGET_Y_MARGIN)
                ty_high = float(lawn_b.bottom - margin)
                if ty_high <= ty_low:
                    ty_high = ty_low + 8.0
                target_y = random.uniform(ty_low, ty_high)
                duration = random.uniform(SUN_FALL_DURATION_MIN, SUN_FALL_DURATION_MAX)
                drift = random.uniform(
                    -SUN_SKY_HORIZONTAL_DRIFT_AMPLITUDE,
                    SUN_SKY_HORIZONTAL_DRIFT_AMPLITUDE,
                )
                sun_drops.append(
                    SunDrop(
                        x=sx,
                        y=start_y,
                        start_x=sx,
                        start_y=start_y,
                        target_x=sx,
                        target_y=target_y,
                        elapsed=0.0,
                        duration=duration,
                        radius=r,
                        collect_value=SUN_COLLECT_AMOUNT,
                        frames=sunlight_frames,
                        drift_amp=drift,
                    )
                )

            for sd in sun_drops:
                sd.update(dt)

            # 坚果：按当前血量档循环 Idle 序列（满血 Nut-1、半血 Nut-2、残血 Nut-3）
            for plant in plants.values():
                if plant.alive:
                    plant.update_nut(dt)
                    plant.update_spikeweed(dt)

            # 土豆地雷：出土计时 / 出土后循环 / 爆炸后待移除
            for plant in plants.values():
                plant.update_potato_mine(dt)
            for _key in [k for k, p in plants.items() if p.potato_mine_should_remove()]:
                plants.pop(_key, None)
                plant_cooldowns.pop(_key, None)
                sunflower_produce_timers.pop(_key, None)

            # 向日葵：计时到达则播放 Shoot 关键帧，并在 Shoot 第 7 帧生成可拾取阳光（与 Pvz-master 一致）
            for cell_pos, plant in list(plants.items()):
                if plant.plant_id != PLANT_ID_SUNFLOWER or not plant.alive:
                    continue
                acc = sunflower_produce_timers.get(cell_pos, 0.0) + dt
                while acc >= SUNFLOWER_PRODUCE_INTERVAL:
                    acc -= SUNFLOWER_PRODUCE_INTERVAL
                    plant.request_sunflower_produce()
                sunflower_produce_timers[cell_pos] = acc

                if plant.update_sunflower(dt):
                    r = SUN_DROP_RADIUS
                    ex, ey = plant.sunflower_emit_anchor()
                    sx = float(ex)
                    start_y = float(ey)
                    jitter = random.randint(
                        -SUNFLOWER_SUN_TARGET_Y_JITTER,
                        SUNFLOWER_SUN_TARGET_Y_JITTER,
                    )
                    target_y = float(plant.visual_bottom_y - r - 4 + jitter)
                    sun_drops.append(
                        SunDrop(
                            x=sx,
                            y=start_y,
                            start_x=sx,
                            start_y=start_y,
                            target_x=sx,
                            target_y=target_y,
                            elapsed=0.0,
                            duration=random.uniform(SUN_FALL_DURATION_MIN, SUN_FALL_DURATION_MAX),
                            radius=r,
                            collect_value=SUNFLOWER_SUN_VALUE,
                            frames=sunlight_frames,
                            drift_amp=0.0,
                        )
                    )

            # 僵尸啃食：停步并对目标植物按间隔造成伤害；收集被啃死的格子
            plants_died_from_bites: set[PlantCellPos] = set()
            for z in zombies:
                if z.alive:
                    for dead_key in z.tick_eat(dt, plants):
                        plants_died_from_bites.add(dead_key)
            for key in plants_died_from_bites:
                plants.pop(key, None)
                plant_cooldowns.pop(key, None)
                sunflower_produce_timers.pop(key, None)

            # 非啃食僵尸向左移动
            for z in zombies:
                if z.alive:
                    z.update_walk(dt)

            # 已出土土豆地雷：本格有僵尸则爆炸，同格全部僵尸化为灰烬（先于啃食，避免与已出土地雷重叠时仍啃食）
            for cell_pos, plant in list(plants.items()):
                if not plant.potato_mine_is_armed():
                    continue
                any_zombie_in_cell = False
                for z in zombies:
                    if not z.alive:
                        continue
                    z_cell = bg_manager.screen_to_cell((z.rect.centerx, z.rect.bottom - 8))
                    if z_cell is not None and z_cell[0] == cell_pos.row and z_cell[1] == cell_pos.col:
                        any_zombie_in_cell = True
                        break
                if not any_zombie_in_cell:
                    continue
                plant.trigger_potato_explosion()
                for z in zombies:
                    if not z.alive:
                        continue
                    z_cell = bg_manager.screen_to_cell((z.rect.centerx, z.rect.bottom - 8))
                    if z_cell is not None and z_cell[0] == cell_pos.row and z_cell[1] == cell_pos.col:
                        z.take_damage(999999, from_projectile=False, from_burn=True)

            # 地刺：不参与啃食（见 Zombie.try_start_eating）；僵尸身体盒与地刺 hit_rect 重叠时按间隔受伤（走过地刺也能持续结算）
            for z in zombies:
                if not z.alive:
                    continue
                zh = z.sprite_hit_rect()
                on_spikeweed = False
                for _cell_pos, plant in plants.items():
                    if plant.plant_id != PLANT_ID_SPIKEWEED or not plant.alive:
                        continue
                    if zh.colliderect(plant.hit_rect()):
                        on_spikeweed = True
                        break
                if on_spikeweed:
                    z.spikeweed_damage_elapsed += dt
                    while z.alive and z.spikeweed_damage_elapsed >= SPIKEWEED_DAMAGE_INTERVAL:
                        z.spikeweed_damage_elapsed -= SPIKEWEED_DAMAGE_INTERVAL
                        z.take_damage(SPIKEWEED_DAMAGE, from_projectile=True)
                else:
                    z.spikeweed_damage_elapsed = 0.0

            for z in zombies:
                if z.alive:
                    z.try_start_eating(plants)
            for z in zombies:
                if z.alive:
                    z.update_animation(dt)
            for z in zombies:
                z.update_death_animation(dt)

            # 植物射击：有僵尸且冷却到时先播 Shoot，关键帧第 6 帧发豌豆（与 Pvz-master peashooter.py 一致）
            plant_row_has_visible_zombie = {z.row for z in zombies if z.alive and _zombie_center_on_lawn(z)}
            for cell_pos, plant in list(plants.items()):
                if not plant.alive:
                    continue
                if plant.plant_id != PLANT_ID_PEA_SHOOTER:
                    continue
                cd = max(0.0, plant_cooldowns.get(cell_pos, 0.0) - dt)

                if plant.peashooter_has_sprite():
                    if plant.update_peashooter(dt):
                        _pw, _ph = pea_projectile_sprite.get_size()
                        p_rect = pygame.Rect(0, 0, _pw, _ph)
                        sx, sy = plant.shoot_anchor()
                        p_rect.center = (sx, sy)
                        projectiles.append(
                            Projectile(
                                rect=p_rect,
                                speed=PROJECTILE_SPEED,
                                damage=PROJECTILE_DAMAGE,
                                sprite=pea_projectile_sprite,
                            )
                        )
                        cd = PLANT_SHOOT_INTERVAL
                    if cd <= 0.0 and cell_pos.row in plant_row_has_visible_zombie:
                        plant.request_peashooter_shoot()
                else:
                    if cd <= 0.0 and cell_pos.row in plant_row_has_visible_zombie:
                        _pw, _ph = pea_projectile_sprite.get_size()
                        p_rect = pygame.Rect(0, 0, _pw, _ph)
                        sx, sy = plant.shoot_anchor()
                        p_rect.center = (sx, sy)
                        projectiles.append(
                            Projectile(
                                rect=p_rect,
                                speed=PROJECTILE_SPEED,
                                damage=PROJECTILE_DAMAGE,
                                sprite=pea_projectile_sprite,
                            )
                        )
                        cd = PLANT_SHOOT_INTERVAL

                plant_cooldowns[cell_pos] = cd

            # 更新子弹位置，并丢弃飞出屏幕过远的子弹
            for p in projectiles:
                p.update(dt)
            projectiles = [p for p in projectiles if p.rect.left < WINDOW_WIDTH + 200]

            # 碰撞检测：仅存活僵尸可被命中；子弹击杀后播 Headless→die，播完再移除
            if projectiles and zombies:
                dead_proj_idx: set[int] = set()

                for pi, p in enumerate(projectiles):
                    for z in zombies:
                        if z.hp > 0 and p.rect.colliderect(z.rect):
                            z.take_damage(p.damage, from_projectile=True)
                            dead_proj_idx.add(pi)
                            break

                if dead_proj_idx:
                    projectiles = [p for i, p in enumerate(projectiles) if i not in dead_proj_idx]

            zombies = [z for z in zombies if z.should_keep_in_list()]

            # 失败判定：存活僵尸完全穿出最左侧（rect.right < 0）
            if any(z.alive and z.rect.right < 0 for z in zombies):
                game_state = "game_over"

        # 背景底图（等比例）→ HUD 覆盖在上方，不替代草坪逻辑行
        bg_manager.draw(screen)
        if SHOW_BACKGROUND_DEBUG_GRID:
            draw_debug_grid(screen, bg_manager)

        hud_rect = pygame.Rect(0, 0, WINDOW_WIDTH, HUD_HEIGHT)
        pygame.draw.rect(screen, COLOR_HUD_BG, hud_rect)
        pygame.draw.line(screen, (140, 100, 60), (0, HUD_HEIGHT - 1), (WINDOW_WIDTH, HUD_HEIGHT - 1), width=2)

        sun_label = font_hud.render(f"阳光: {sun_amount}", True, COLOR_HUD_TEXT)
        screen.blit(sun_label, (14, (HUD_HEIGHT - sun_label.get_height()) // 2))

        # 植物选择卡：PlantCard 图放大、选中金边、阳光不足压暗
        draw_plant_seed_bar_slots(
            screen,
            seed_slot_rects,
            game_seed_slots,
            selected_plant_id,
            sun_amount,
        )

        # 进度条：咖啡色边框 + 绿色填充（随时间增长）
        progress_outer = pygame.Rect(PROGRESS_BAR_X, PROGRESS_BAR_Y, PROGRESS_BAR_WIDTH, PROGRESS_BAR_HEIGHT)
        pygame.draw.rect(screen, COLOR_PROGRESS_FRAME, progress_outer, width=2)
        ratio = max(0.0, min(1.0, game_elapsed / GAME_DURATION_SECONDS))
        fill_w = int((PROGRESS_BAR_WIDTH - 4) * ratio)
        if fill_w > 0:
            fill_rect = pygame.Rect(PROGRESS_BAR_X + 2, PROGRESS_BAR_Y + 2, fill_w, PROGRESS_BAR_HEIGHT - 4)
            pygame.draw.rect(screen, COLOR_PROGRESS_FILL, fill_rect)

        grid.draw(screen, font_cell)

        # 绘制已放置植物（在网格和高亮之后绘制，确保植物可见且高亮仍有边框）
        for plant in plants.values():
            plant.render(screen)

        # 下落阳光：盖在草坪/植物之上，便于看见和点击收集
        for sd in sun_drops:
            sd.render(screen)

        # 绘制子弹（在植物之后、僵尸之前，让交互更直观）
        for p in projectiles:
            p.render(
                screen,
                COLOR_PROJECTILE,
                COLOR_PROJECTILE_OUTLINE,
                outline_width=PROJECTILE_OUTLINE_WIDTH,
            )

        # 绘制僵尸（在植物之上；含被子弹击杀后的死亡演出）
        for z in zombies:
            z.render(screen, COLOR_ZOMBIE, COLOR_ZOMBIE_OUTLINE, COLOR_ZOMBIE_HEAD)

        # 失败叠层
        if game_state == "game_over":
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (0, 0))

            text = font_hud.render("僵尸吃掉了你的脑子！", True, (255, 80, 80))
            text_rect = text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 40))
            screen.blit(text, text_rect)

            pygame.draw.rect(screen, (250, 210, 70), button_rect)
            pygame.draw.rect(screen, (180, 140, 20), button_rect, width=3)
            btn_text = font_hud.render("重新开始", True, (60, 40, 0))
            btn_text_rect = btn_text.get_rect(center=button_rect.center)
            screen.blit(btn_text, btn_text_rect)

        # 胜利叠层
        if game_state == "victory":
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 120))
            screen.blit(overlay, (0, 0))

            v_text = font_hud.render("恭喜你获胜了！:)", True, COLOR_VICTORY_TEXT)
            v_text_rect = v_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 40))
            screen.blit(v_text, v_text_rect)

            pygame.draw.rect(screen, COLOR_VICTORY_BUTTON, button_rect)
            pygame.draw.rect(screen, COLOR_VICTORY_BUTTON_BORDER, button_rect, width=3)
            v_btn = font_hud.render("开始新的一局", True, (10, 60, 20))
            v_btn_rect = v_btn.get_rect(center=button_rect.center)
            screen.blit(v_btn, v_btn_rect)

        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
