"""
全局引擎常量：网格尺寸、颜色、帧率、窗口与资源初值。
具体植物/僵尸数值后续放入 data/*.json，禁止在此堆业务表数据。
"""

# --- 网格（逻辑草地 5 行 × 9 列）---
GRID_ROWS = 5
GRID_COLS = 9
CELL_WIDTH = 80
CELL_HEIGHT = 100

GRID_PIXEL_WIDTH = GRID_COLS * CELL_WIDTH
GRID_PIXEL_HEIGHT = GRID_ROWS * CELL_HEIGHT

# 草坪背景：整张贴图缩放后尺寸必为 GRID_PIXEL_WIDTH×GRID_PIXEL_HEIGHT，与每格 80×100 一一对应
# 仅使用 assets/background 精灵表资源；按顺序查找第一个存在文件
LAWN_BACKGROUND_SEARCH_PATHS = (
    "assets/background/Backgrounds - Day.png",
    "assets/images/background.png",
    "assets/images/lawn_background.png",
    "assets/images/Background.png",
    "assets/background.png",
)
# 先裁再缩：键为与上方一致的相对路径，值为 (x, y, w, h)。
# Day 精灵表约 1410×2310：取完整白天场景内中央草坪。
LAWN_BACKGROUND_CROP_BY_PATH = {
    "assets/background/Backgrounds - Day.png": (463, 104, 727, 505),
}
# True 时在格心绘制 (row,col) 调试文字（一般关闭以更贴近原作）
SHOW_LAWN_CELL_LABELS = False
# 有背景贴图时绘制格线宽度，0 表示不画
LAWN_GRID_LINE_WIDTH = 0
# True 时由 BackgroundManager 绘制透视 5×9 半透明红框（调种植对齐）
SHOW_BACKGROUND_DEBUG_GRID = True
# True 时在红框上叠加每行「行中带」黄色横线（便于检查植物水平对齐）
DEBUG_GRID_SHOW_ROW_MIDLINES = True

# --- 白天/黑夜模式（对齐 marblexu BACKGROUND_DAY=0 / BACKGROUND_NIGHT=1）---
BACKGROUND_DAY = 0
BACKGROUND_NIGHT = 1
# 黑夜底图：从 PythonPlantsVsZombies-master Background_1.jpg 复制到 assets/background/
LAWN_BACKDROP_NIGHT_PATH = "assets/background/Background_Night.jpg"
# 黑夜天空色（深蓝）
COLOR_SKY_NIGHT = (18, 24, 52)
# 黑夜模式不掉天空阳光（与 marblexu produce_sun = BACKGROUND_DAY && STATIC 一致）
NIGHT_DISABLE_SKY_SUN = True

# --- 独立草坪底图（非精灵表）：cover 铺满窗口；可种植四角在参考分辨率下的像素 TL,TR,BL,BR ---
USE_LAWN_BACKDROP = True

# ========== 白天底图参数集 ==========
LAWN_BACKDROP_PATH = "assets/background/lawn_stage_custom.png"
LAWN_BACKDROP_CROP = None
LAWN_BACKDROP_REF_SIZE = (828, 532)
LAWN_BACKDROP_QUAD_REF = (
    (48.0, 38.0),
    (780.0, 38.0),
    (28.0, 502.0),
    (800.0, 502.0),
)

# ========== 黑夜底图参数集 ==========
# 原图 1400×600；裁掉左侧房屋区域，只保留 marblexu 实际可视区 (x=220 起)
LAWN_BACKDROP_NIGHT_CROP = (220, 0, 800, 600)
# REF_SIZE = 全图像素尺寸（_quad_from_ref 先映射到全图坐标，再减去 CROP 偏移）
LAWN_BACKDROP_NIGHT_REF_SIZE = (1400, 600)
# 种植区四角：精确对齐 marblexu 的 MAP_OFFSET + GRID_SIZE 定义的草方块网格
# marblexu: MAP_OFFSET_X=35, MAP_OFFSET_Y=100, BACKGROUND_OFFSET_X=220
# 列边界 x = 255 + 80*col (col=0..9)，行边界 y = 100 + 100*row (row=0..5)
# 草方块网格为完美矩形，无透视变形
LAWN_BACKDROP_NIGHT_QUAD_REF = (
    (255.0, 78.0),     # TL — 原 y=100 上移 22px，使底边对齐草坪实际底边
    (975.0, 78.0),     # TR
    (255.0, 578.0),    # BL — 原 y=600 上移 22px；行高 (578-78)/5=100 不变
    (975.0, 578.0),    # BR
)

# ========== 白天行/列透视调节参数（day 底图有透视变形，需要后置调整）==========
LAWN_BACKDROP_ROW_T_BREAKS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
LAWN_BACKDROP_EQUALIZE_ROW_SCREEN_HEIGHT = True
LAWN_BACKDROP_EQUAL_ROW_REF_COL = 4
PERSPECTIVE_LOWER_ROWS_SHIFT_Y = 20
PERSPECTIVE_COL_BOUNDARY_STRAIGHTEN = 0.42
PERSPECTIVE_COL12_LAST_TWO_ROWS_STRAIGHTEN_EXTRA = 0.38
PERSPECTIVE_COL12_LAST_TWO_ROWS_SHIFT_X = 15
PERSPECTIVE_COL0_COL1_ROW3_SHIFT_X = 10

# ========== 黑夜透视调节参数（草方块本身为矩形网格，不需要额外透视调整）==========
# 网格整体垂直偏移（负值=上移）：在底边对齐窗口底部之后再施加，连同底图一起平移
NIGHT_GRID_EXTRA_OFFSET_Y = -15
NIGHT_PERSPECTIVE_LOWER_ROWS_SHIFT_Y = 0
NIGHT_PERSPECTIVE_COL_BOUNDARY_STRAIGHTEN = 0.0
NIGHT_PERSPECTIVE_COL12_LAST_TWO_ROWS_STRAIGHTEN_EXTRA = 0.0
NIGHT_PERSPECTIVE_COL12_LAST_TWO_ROWS_SHIFT_X = 0
NIGHT_PERSPECTIVE_COL0_COL1_ROW3_SHIFT_X = 0

# --- 显示与布局 ---
FPS = 60

# 固定窗口大小；与标定截图一致 1000×785，使顶部场景缩放后草坪顶边约 y≈137（与四角点一致）
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 785

# --- 起始界面（主背景 + Adventure 木牌；资源来自 Pvz-master data/image/Other，副本在 assets/ui/start）---
START_SCREEN_BG_PATHS = (
    "assets/ui/start/Start-Background.png",
    "Pvz-master/data/image/Other/Start-Background.png",
)
START_ADVENTURE_IMAGE_PATHS = (
    "assets/ui/start/Adventure_0.png",
    "Pvz-master/data/image/Other/Adventure_0.png",
)
START_ADVENTURE_HOVER_IMAGE_PATHS = (
    "assets/ui/start/Adventure_1.png",
    "Pvz-master/data/image/Other/Adventure_1.png",
)
# 木牌在 Start-Background 原图上的放置参考区（归一化 left, top, right, bottom），与红框标定一致；木牌图在此区内居中
START_ADVENTURE_DISPLAY_SCALE = 3.2  # 相对素材原图；略小于上一版以「缩小一点」
# 木牌在屏幕上的额外平移（正数向下），在居中于红框之后叠加
START_ADVENTURE_SCREEN_OFFSET_X = 0
START_ADVENTURE_SCREEN_OFFSET_Y = 15
START_ADVENTURE_REGION_NORM_LEFT = 0.47
START_ADVENTURE_REGION_NORM_TOP = 0.08
START_ADVENTURE_REGION_NORM_RIGHT = 0.94
START_ADVENTURE_REGION_NORM_BOTTOM = 0.36

# 顶部 HUD（阳光 + 植物选择卡）。草坪第一行屏幕 y 随 PLAYFIELD_TOP 变化；若压住第一排草需重标定四角或点击穿透。
HUD_HEIGHT = 100

# 水平：草坪总宽在窗口内居中（左右空隙用于绘制石路，与原作一致）
GRID_ORIGIN_X = (WINDOW_WIDTH - GRID_PIXEL_WIDTH) // 2
# 垂直：HUD 下先留白栅栏带，再将「栅栏 + 5 行草坪」整体在剩余区域内居中
PVZ_FIELD_FENCE_HEIGHT = 22
_PLAYFIELD_BLOCK_HEIGHT = PVZ_FIELD_FENCE_HEIGHT + GRID_PIXEL_HEIGHT
PLAYFIELD_TOP = HUD_HEIGHT + max(
    0,
    (WINDOW_HEIGHT - HUD_HEIGHT - _PLAYFIELD_BLOCK_HEIGHT) // 2,
)
GRID_ORIGIN_Y = PLAYFIELD_TOP + PVZ_FIELD_FENCE_HEIGHT

# --- 调色板（占位与调试；后续可换为主题表）---
# 天空略偏原作亮蓝
COLOR_SKY = (118, 198, 235)
COLOR_GRASS_LIGHT = (124, 189, 90)
COLOR_GRASS_DARK = (96, 153, 74)
COLOR_GRID_LINE = (60, 100, 50)
COLOR_CELL_LABEL = (40, 60, 30)
COLOR_HIGHLIGHT = (255, 255, 120)
COLOR_HIGHLIGHT_BORDER = (220, 180, 0)
# 种子栏木色（偏原作深棕木板）
COLOR_HUD_BG = (92, 58, 32)
COLOR_HUD_TEXT = (255, 248, 220)
COLOR_SUN_ACCENT = (255, 220, 80)
# 场地：左右石路、灌木（栅栏下缘与草坪之间的装饰带）
COLOR_STONE_PATH = (148, 152, 158)
COLOR_STONE_PATH_ALT = (128, 132, 138)
COLOR_FENCE_RAIL = (248, 248, 252)
COLOR_FENCE_SHADOW = (210, 210, 220)
COLOR_BUSH_DARK = (52, 118, 62)
COLOR_BUSH_LIGHT = (78, 158, 88)

# --- 资源初值（后续由 ResourceSystem 管理；此处仅常量入口）---
# 初始阳光略高，便于在种植消耗 100 后仍能试玩；正式关卡由关卡数据覆盖
INITIAL_SUN = 350

# --- 植物占位表现（阶段一演示用；后续接入真实 Plant/Animation 时可替换）---
# 说明：植物应当在每个格子内有轻微边距，避免覆盖网格线与点击高亮边框。
COLOR_PLANT = (68, 200, 80)
COLOR_PLANT_OUTLINE = (20, 120, 35)
COLOR_SUNFLOWER_BODY = (255, 210, 60)
COLOR_SUNFLOWER_OUTLINE = (180, 120, 20)
COLOR_NUT_BODY = (160, 110, 55)
COLOR_NUT_OUTLINE = (90, 55, 25)
COLOR_POTATO_MINE_BODY = (140, 95, 55)
COLOR_POTATO_MINE_OUTLINE = (80, 50, 25)
COLOR_SPIKEWEED_BODY = (72, 130, 58)
COLOR_SPIKEWEED_OUTLINE = (38, 85, 40)
PLANT_INSET = 6

# --- 僵尸占位表现与节奏（阶段一演示）---
# 说明：身体宽高由透视网格按行换算（约 0.8×格宽 × 1.2×格高）；头部为统一小圆。
COLOR_ZOMBIE = (210, 60, 70)
COLOR_ZOMBIE_OUTLINE = (140, 15, 20)
COLOR_ZOMBIE_HEAD = (255, 220, 80)
ZOMBIE_WIDTH = 60
ZOMBIE_HEIGHT = 90
# 普通僵尸关键帧（assets/zombies/common，Idle (n).png / Eat (n).png，自 Pvz-master Zombie/Zombie 复制）
ZOMBIE_COMMON_ASSET_DIR = "assets/zombies/common"
ZOMBIE_WALK_FRAME_COUNT = 18
ZOMBIE_EAT_FRAME_COUNT = 21
ZOMBIE_WALK_FRAME_SECONDS = 0.08
ZOMBIE_EAT_FRAME_SECONDS = 0.08
# 受击瞬间：zombie_hit 下 HIdle(n)↔Idle(n)、HEat(n)↔Eat(n)（帧数分别同 WALK / EAT）
ZOMBIE_HURT_IDLE_DIR_PATHS = (
    "assets/zombies/common/zombie_hit",
    "Pvz-master/data/image/Zombie/zombie_hit",
)
ZOMBIE_HURT_FLASH_SECONDS = 0.14
ZOMBIE_RENDER_WIDTH = 176
ZOMBIE_RENDER_HEIGHT = 176
# 子弹击杀：Headless → die；与 headless 同时播放 Zombie_Head。Headless 与 die 可分目录存放：
# 例如 die (n).png 与 Idle 同在 assets/zombies/common，Headless (n).png 在 assets/zombies/Zombie（见 loader）
ZOMBIE_HEADLESS_DIR_PATHS = (
    "assets/zombies/Zombie",
    "assets/zombies/common",
    "Pvz-master/data/image/Zombie/Zombie",
)
ZOMBIE_DIE_DIR_PATHS = (
    "assets/zombies/common",
    "assets/zombies/Zombie",
    "Pvz-master/data/image/Zombie/Zombie",
)
ZOMBIE_HEAD_PARTICLE_DIR_PATHS = (
    "assets/zombies/Zombie_Head",
    "Pvz-master/data/image/Zombie/Zombie_Head",
)
ZOMBIE_HEADLESS_FRAME_COUNT = 18
ZOMBIE_DIE_FRAME_COUNT = 10
ZOMBIE_HEAD_FRAME_COUNT = 12
ZOMBIE_HEADLESS_FRAME_SECONDS = 0.06
ZOMBIE_DIE_FRAME_SECONDS = 0.06
ZOMBIE_HEAD_FRAME_SECONDS = 0.05
# 土豆地雷等爆炸击杀：化为灰烬（Pvz-master Burn/BoomDie(n).png，与 settings zombie-burn.ImageCount 一致）
ZOMBIE_BOOM_DIE_DIR_PATHS = (
    "assets/zombies/burn",
    "Pvz-master/data/image/Zombie/Burn",
)
ZOMBIE_BOOM_DIE_FRAME_COUNT = 20
ZOMBIE_BOOM_DIE_FRAME_SECONDS = 0.06
# Zombie_Head 原图在磁盘保持原始尺寸；程序加载时统一缩放到 ZOMBIE_RENDER_WIDTH×HEIGHT（见 loader）
ZOMBIE_HEAD_GRAVITY = 420.0
ZOMBIE_HEAD_INITIAL_VX = 90.0
ZOMBIE_HEAD_INITIAL_VY = -200.0
# 僵尸身体像素宽高由 BackgroundManager.reference_cell_size_for_row 按透视草格决定；头部半径按格高比例推算

# --- 战斗数值（豌豆射手 / 普通僵尸，阶段一）---
PEA_SHOOTER_COST_SUN = 100
PEA_SHOOTER_HP = 120
PEA_SHOOTER_ATTACK_INTERVAL = 1.5  # 秒：发射一颗豌豆的间隔

ZOMBIE_HP = 120
# 铁桶僵尸：血量为普通僵尸 BUCKETHEAD_ZOMBIE_HP_MULTIPLIER 倍；hp <= max_hp//3 时掉桶变普通僵尸（与 marblexu 阈值比例一致）
BUCKETHEAD_ZOMBIE_HP_MULTIPLIER = 3
BUCKETHEAD_WALK_FRAME_COUNT = 14  # BucketheadZombie_1.png … _14.png
BUCKETHEAD_ATTACK_FRAME_COUNT = 11  # BucketheadZombieAttack_0.png … _10.png
BUCKETHEAD_WALK_DIR = "assets/zombies/buckethead/BucketheadZombie"
BUCKETHEAD_ATTACK_DIR = "assets/zombies/buckethead/BucketheadZombieAttack"
# 生成僵尸时：分段为 路障 → 铁桶 → 读报 → 普通（各段概率见 *_SPAWN_CHANCE）
BUCKETHEAD_SPAWN_CHANCE = 0.35
# 路障僵尸：血量为普通僵尸 CONEHEAD_ZOMBIE_HP_MULTIPLIER 倍；hp <= max_hp//2 时掉路障变普通僵尸（与 marblexu health<=NORMAL_HEALTH 一致）
CONEHEAD_ZOMBIE_HP_MULTIPLIER = 2
CONEHEAD_WALK_FRAME_COUNT = 21  # ConeheadZombie_0.png … ConeheadZombie_20.png
CONEHEAD_ATTACK_FRAME_COUNT = 11  # ConeheadZombieAttack_0.png … _10.png
CONEHEAD_WALK_DIR = "assets/zombies/conehead/ConeheadZombie"
CONEHEAD_ATTACK_DIR = "assets/zombies/conehead/ConeheadZombieAttack"
CONEHEAD_SPAWN_CHANCE = 0.35
# 读报僵尸：marblexu 中 NEWSPAPER_HEALTH=15、NORMAL=10，约 1.5 倍普僵；报纸打掉条件为 hp≤(max_hp*2)//3；掉报后移速×NEWSPAPER_RAGE_SPEED_MULTIPLIER（原逻辑 self.speed=2）
NEWSPAPER_ZOMBIE_HP_MULTIPLIER = 1.5
NEWSPAPER_RAGE_SPEED_MULTIPLIER = 2.0
NEWSPAPER_WALK_FRAME_COUNT = 19  # NewspaperZombie_0 … _18
NEWSPAPER_ATTACK_FRAME_COUNT = 8  # NewspaperZombieAttack_0 … _7
NEWSPAPER_NOPAPER_WALK_FRAME_COUNT = 14  # NewspaperZombieNoPaper_0 … _13
NEWSPAPER_NOPAPER_ATTACK_FRAME_COUNT = 7
NEWSPAPER_LOSTHEAD_FRAME_COUNT = 16  # 子弹死亡 Headless 阶段用 LostHead
NEWSPAPER_DIE_FRAME_COUNT = 11  # NewspaperZombieDie_0 … _10
NEWSPAPER_WALK_DIR = "assets/zombies/newspaper/NewspaperZombie"
NEWSPAPER_ATTACK_DIR = "assets/zombies/newspaper/NewspaperZombieAttack"
NEWSPAPER_NOPAPER_WALK_DIR = "assets/zombies/newspaper/NewspaperZombieNoPaper"
NEWSPAPER_NOPAPER_ATTACK_DIR = "assets/zombies/newspaper/NewspaperZombieNoPaperAttack"
NEWSPAPER_LOSTHEAD_DIR = "assets/zombies/newspaper/NewspaperZombieLostHead"
NEWSPAPER_DIE_DIR = "assets/zombies/newspaper/NewspaperZombieDie"
NEWSPAPER_SPAWN_CHANCE = 0.22
# 读报资源为白底 PNG：加载后 RGB 三分量均 ≥ 255-该值 的像素视为背景并置为透明（抗锯齿边缘略灰也会被去掉）
NEWSPAPER_WHITE_BG_THRESHOLD = 14
# 读报僵尸身体相对普僵 ZOMBIE_RENDER 的显示倍率（仅影响绘制与啃食对齐盒，略大于 1 即「放大一点点」）
NEWSPAPER_DISPLAY_SCALE = 1.07
# 水平方向走过一格草块（CELL_WIDTH）所需时间，用于换算像素/秒移速
ZOMBIE_SECONDS_PER_CELL = 4.0
ZOMBIE_BITE_INTERVAL = 0.5  # 秒：啃咬间隔
ZOMBIE_BITE_DAMAGE = 30  # 单次啃咬对植物造成的伤害
# 啃食触发：两碰撞箱中心在水平/垂直方向分别足够接近即视为「接触」。
# 透视下植物 hit_rect 中心 Y 与僵尸精灵中心 Y 常不一致，欧氏距离 14px 会导致永远不触发。
ZOMBIE_EAT_CENTER_CONTACT_MAX_DX_PX = 40.0
ZOMBIE_EAT_CENTER_CONTACT_MAX_DY_PX = 120.0

PROJECTILE_DAMAGE = 20  # 单颗豌豆对僵尸造成的伤害

# 僵尸行走速度（像素/秒）：主循环按透视格平均宽度覆盖，此处为无 BackgroundManager 时的兜底
ZOMBIE_SPEED = CELL_WIDTH / ZOMBIE_SECONDS_PER_CELL

# 僵尸生成间隔（秒）：固定节奏刷怪，后续可换关卡驱动
ZOMBIE_SPAWN_INTERVAL = 4.0

# --- 植物射击与子弹（阶段一）---
PLANT_SHOOT_INTERVAL = PEA_SHOOTER_ATTACK_INTERVAL
PROJECTILE_SPEED = 260.0  # 像素/秒：子弹向右飞行

PROJECTILE_RADIUS = 12  # 无贴图时 Projectile 椭圆占位半径；有 PeaNormal 时碰撞盒以贴图尺寸为准
PROJECTILE_OUTLINE_WIDTH = 2
COLOR_PROJECTILE = (80, 240, 120)
COLOR_PROJECTILE_OUTLINE = (20, 120, 35)
# 豌豆子弹贴图（自参考项目 PeaNormal_0；缺失时 loader 占位）
PEA_PROJECTILE_IMAGE_PATHS = (
    "assets/projectiles/PeaNormal_0.png",
)
# 在「与豌豆射手关键帧同比例」基准之上，再整体放大倍数（碰撞盒同步为贴图尺寸）
PEA_PROJECTILE_VISUAL_SCALE = 2.1  # 略小于 2.25，可再调

# --- 掉落阳光（阶段一）---
# 天空阳光生成间隔（秒）：区间内均匀随机，避免固定节拍
SUN_SPAWN_INTERVAL_MIN = 6.0
SUN_SPAWN_INTERVAL_MAX = 11.0
# 兼容旧逻辑：取中值作单值参考
SUN_SPAWN_INTERVAL = (SUN_SPAWN_INTERVAL_MIN + SUN_SPAWN_INTERVAL_MAX) * 0.5
# 下落总时长（秒）：区间内随机，视觉略有变化
SUN_FALL_DURATION_MIN = 2.2
SUN_FALL_DURATION_MAX = 3.5
SUN_FALL_DURATION = (SUN_FALL_DURATION_MIN + SUN_FALL_DURATION_MAX) * 0.5
SUN_COLLECT_AMOUNT = 25  # 点击收集增加的阳光（天空掉落）
# 与 Pvz-master sunlight.size (60,60) 一致；点击判定半径略小于半宽
SUN_DROP_RENDER_WIDTH = 96
SUN_DROP_RENDER_HEIGHT = 96
SUN_DROP_HIT_RADIUS = 46
SUN_DROP_RADIUS = SUN_DROP_HIT_RADIUS  # 兼容旧名
# 天空阳光：落点在草坪外包矩形内的纵向随机余量；横向正弦摆动最大幅度（像素）
SUN_SKY_TARGET_Y_MARGIN = 10
SUN_SKY_HORIZONTAL_DRIFT_AMPLITUDE = 16
# 向日葵产出阳光：落点相对植物底部的纵向抖动（像素，±）
SUNFLOWER_SUN_TARGET_Y_JITTER = 6
# 阳光序列帧（assets/sunlight/(n).png，自 Pvz-master 复制），与 settings sunlight.imageCount 一致
SUNLIGHT_ASSET_DIR = "assets/sunlight"
SUNLIGHT_KEYFRAME_COUNT = 30
SUNLIGHT_FRAME_SECONDS = 0.05  # 与 Pvz-master sunlight 预切换间隔同量级
COLOR_SUN_DROP = (255, 235, 60)
COLOR_SUN_DROP_OUTLINE = (200, 150, 20)

# --- 选卡栏（种子面板尺寸与配色；绘制逻辑见 game/ui/seed_panel.py）---
SEED_CARD_WIDTH = 88
SEED_CARD_HEIGHT = 88  # 含 Pvz PlantCard 立绘 + 中文名 + 造价行
SEED_CARD_MARGIN_LEFT = 160  # 相对窗口左边缘，位于阳光文字右侧留白
SEED_CARD_MARGIN_TOP = 4
SEED_CARD_GAP = 12
# 开局选卡：顶栏最多格数（与 marblexu CARD_LIST_NUM 一致）；卡池内同种植物不可重复选用；
# 卡池种类数 ≤8 时需选满全部种类才可开始，>8 时需选满 8 种（见 game/ui/choose_card_screen.py）
CHOOSE_CARD_SLOT_COUNT = 8
# 选卡全屏背景 / 中央卡池面板 / 开始按钮（按顺序取第一个存在的文件）
CHOOSE_SCREEN_BG_PATHS = (
    "assets/background/Background_0.jpg",
    "assets/ui/choose/Background_0.jpg",
    "assets/ui/choose/Background_0.png",
)
CHOOSE_PANEL_PATHS = (
    "assets/else/PanelBackground.png",
    "assets/ui/choose/PanelBackground.png",
)
CHOOSE_START_BUTTON_PATHS = (
    "assets/else/StartButton.png",
    "assets/ui/choose/StartButton.png",
)
# 选卡仅显示 PlantCard 图时的未选中描边（与植物种类无关）
COLOR_SEED_CARD_BORDER_IDLE = (58, 48, 38)
# 选卡立绘：优先 assets（已从 Pvz-master 同步），缺省时回退到 Pvz-master 路径
PLANT_CARD_IMAGE_PEA_PATHS = (
    "assets/plant_cards/Peashooter.png",
    "Pvz-master/data/image/PlantCard/Peashooter.png",
)
PLANT_CARD_IMAGE_SUNFLOWER_PATHS = (
    "assets/plant_cards/Sunflower.png",
    "Pvz-master/data/image/PlantCard/Sunflower.png",
)
PLANT_CARD_IMAGE_NUT_PATHS = (
    "assets/plant_cards/Nut.png",
    "Pvz-master/data/image/PlantCard/Nut.png",
)
PLANT_CARD_IMAGE_POTATO_MINE_PATHS = (
    "assets/plant_cards/PotatoMine.png",
    "Pvz-master/data/image/PlantCard/PotatoMine.png",
)
PLANT_CARD_IMAGE_SPIKEWEED_PATHS = (
    "assets/plant_cards/Spikeweed.png",
    "Pvz-master/data/image/PlantCard/Spikeweed.png",
)

# 植物类型标识（与后续 plants.json 的 id 对齐）
PLANT_ID_PEA_SHOOTER = "pea_shooter"
PLANT_ID_SUNFLOWER = "sunflower"
PLANT_ID_NUT = "nut"
PLANT_ID_POTATO_MINE = "potato_mine"
PLANT_ID_SPIKEWEED = "spikeweed"

SUNFLOWER_COST_SUN = 50
SUNFLOWER_HP = 120
# 向日葵每隔若干秒在自身格子上方产出可拾取阳光球（与天空掉落共用 SunDrop，收集值见下）
SUNFLOWER_PRODUCE_INTERVAL = 8.0
SUNFLOWER_SUN_VALUE = 100

# 向日葵关键帧（assets/plants/sunflower/Idle(n).png、Shoot(n).png，自 Pvz-master 复制）
SUNFLOWER_ASSET_DIR = "assets/plants/sunflower"
SUNFLOWER_KEYFRAME_COUNT = 18
# 与 Pvz-master data/src/sunflower.py 一致：产阳光发生在 Shoot 序列第 7 帧（1-based）
SUNFLOWER_SUN_SPAWN_SHOOT_FRAME_ONE_BASED = 7
SUNFLOWER_IDLE_FRAME_SECONDS = 0.1
SUNFLOWER_SHOOT_FRAME_SECONDS = 0.1
# 向日葵精灵统一绘制尺寸（屏幕像素）：所有格子一致，不随透视格变化
SUNFLOWER_RENDER_WIDTH = 104
SUNFLOWER_RENDER_HEIGHT = 119

# 豌豆射手关键帧（assets/plants/peashooter/Idle1..、Shoot1..，自 Pvz-master 复制）
PEASHOOTER_ASSET_DIR = "assets/plants/peashooter"
PEASHOOTER_IDLE_FRAME_COUNT = 10
PEASHOOTER_SHOOT_FRAME_COUNT = 8
# 与 Pvz-master data/src/peashooter.py 一致：豌豆在 Shoot 序列第 6 帧（1-based）生成
PEASHOOTER_SPAWN_SHOOT_FRAME_ONE_BASED = 6
PEASHOOTER_IDLE_FRAME_SECONDS = 0.08
PEASHOOTER_SHOOT_FRAME_SECONDS = 0.08
PEASHOOTER_RENDER_WIDTH = 96
PEASHOOTER_RENDER_HEIGHT = 124

# 坚果：满血 Nut-1、半血以下 Nut-2、四分之一以下 Nut-3（血量比例阈值见 Plant）
NUT_ASSET_DIR_PATHS = (
    "assets/plants/nut",
    "Pvz-master/data/image/Plant/Nut",
)
NUT_TIER1_FRAME_COUNT = 16
NUT_TIER2_FRAME_COUNT = 11
NUT_TIER3_FRAME_COUNT = 15
NUT_IDLE_FRAME_SECONDS = 0.1
NUT_RENDER_WIDTH = 96
NUT_RENDER_HEIGHT = 110
NUT_COST_SUN = 50
NUT_HP = 4000

# 土豆地雷：先 PotatoMineInit，经 growTime（Pvz 原版按帧计，此处换算为秒）后出土循环 PotatoMine (n)，遇敌播 PotatoMineExplosion 后移除
POTATO_MINE_ASSET_DIR_PATHS = (
    "assets/plants/potato_mine",
    "Pvz-master/data/image/Plant/PotatoMine",
)
POTATO_MINE_ARMED_FRAME_COUNT = 8
# Pvz settings potato_mine.growTime=600 帧，按 60FPS 计约 10 秒
POTATO_MINE_ARM_SECONDS = 10.0
# ExplosionTime=20 帧 ≈ 0.33 秒
POTATO_MINE_EXPLOSION_SECONDS = 20.0 / 60.0
POTATO_MINE_ARMED_FRAME_SECONDS = 0.1
# 屏上占位与坚果一致（Init / 出土 / 爆炸 均由 Plant 内等比缩放到此包围盒）
POTATO_MINE_RENDER_WIDTH = NUT_RENDER_WIDTH
POTATO_MINE_RENDER_HEIGHT = NUT_RENDER_HEIGHT
POTATO_MINE_COST_SUN = 25
POTATO_MINE_HP = 300

# 地刺：循环 Spikeweed(n).png；Pvz settings 为 10 帧，素材目录常见 19 帧，以 SPIKEWEED_FRAME_COUNT 为准
SPIKEWEED_ASSET_DIR_PATHS = (
    "assets/plants/spikeweed",
    "Pvz-master/data/image/Plant/Spikeweed",
)
SPIKEWEED_FRAME_COUNT = 19
SPIKEWEED_IDLE_FRAME_SECONDS = 0.1
# 屏上占位与土豆地雷一致（由 Plant 内等比缩放到此包围盒）
SPIKEWEED_RENDER_WIDTH = POTATO_MINE_RENDER_WIDTH
SPIKEWEED_RENDER_HEIGHT = POTATO_MINE_RENDER_HEIGHT
SPIKEWEED_COST_SUN = 100
SPIKEWEED_HP = 450
# 与 Pvz common_zombie spikeweed_eat_time=120 帧、attack_power=10 同量级（60FPS→2 秒一击）
SPIKEWEED_DAMAGE_INTERVAL = 120.0 / 60.0
SPIKEWEED_DAMAGE = 10

# --- 局内进度与胜利 UI（阶段一）---
GAME_DURATION_SECONDS = 180.0  # 一局 3 分钟
PROGRESS_BAR_WIDTH = 300
PROGRESS_BAR_HEIGHT = 12
PROGRESS_BAR_X = WINDOW_WIDTH - PROGRESS_BAR_WIDTH - 20
PROGRESS_BAR_Y = 14
COLOR_PROGRESS_FRAME = (110, 70, 40)  # 咖啡色边框
COLOR_PROGRESS_FILL = (80, 220, 90)   # 绿色填充

COLOR_VICTORY_TEXT = (100, 255, 120)
COLOR_VICTORY_BUTTON = (80, 210, 100)
COLOR_VICTORY_BUTTON_BORDER = (30, 120, 45)
