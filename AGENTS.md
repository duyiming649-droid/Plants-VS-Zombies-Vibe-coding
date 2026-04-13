# AGENTS.md — AI 与协作开发指南  
# PvZ 风格复刻版（Python + Pygame）

本文档面向**人类开发者**与**自动化编码助手（Agent）**，约定如何在本仓库中安全、一致地实现 `PRD.md` 中的目标。执行功能开发前，应**先读 PRD 对应章节，再读本节相关小节**。

---

## 1. 仓库角色与原则

### 1.1 主架构师职责（人类或长期维护者）

- 维护 `PRD.md` 与 `AGENTS.md` 与代码结构一致。  
- 审批跨模块重构与公共 API 变更。

### 1.2 Agent 职责边界

- **优先**完成用户明确任务；**禁止**无关大重构、禁止删除用户未要求的功能。  
- 每次改动保持**数据驱动**：新数值进配置/常量文件，不在业务逻辑写魔法数。  
- **核心逻辑**（状态切换、伤害结算、碰撞分发、资源增减）必须附带**清晰的中文注释**，说明“为什么”与“边界条件”。

### 1.3 与 PRD 的关系

| 需求来源 | 文档 |
|----------|------|
| 做什么、验收标准、路线图 | `PRD.md` |
| 怎么做、目录约定、提交前检查 | `AGENTS.md`（本文） |

若 PRD 与实现冲突：**以 PRD 为准并先更新代码**；若 PRD 过时，**先改 PRD 再改代码**。

---

## 2. 技术栈与运行约定

- **语言**：Python 3.10+（建议；具体以 `requirements.txt` 为准）。  
- **库**：Pygame 2.x。  
- **入口**：根目录 `main.py`（若尚未创建，创建时保持单一入口）。

### 2.1 依赖

- 使用 `requirements.txt` 固定版本；新增依赖须注明用途一行注释。

### 2.2 如何测试（每次改代码后告知用户）

在回复用户时**必须**包含可执行验证方式，例如：

```text
# 在项目根目录执行
python main.py
```

若存在单元测试：

```text
python -m pytest tests/ -q
```

（测试目录可在首次引入 pytest 时创建。）

### 2.3 缺素材时的行为（强制）

- 检测到资源路径不存在或加载失败时：调用**占位图生成**（彩色块 + 资源标识），缓存后继续使用。  
- 在控制台或日志中输出 **warning**，包含缺失路径与占位尺寸。  
- **不得**因缺图直接 `raise` 导致主循环退出（除非 DEBUG_STRICT_ASSETS 显式开启，该开关若存在须在注释中说明）。

---

## 3. 架构实现检查表（对照 PRD）

实现或修改功能时，快速自检：

- [ ] `Entity` 是否为所有场景实体的统一基类？  
- [ ] `Plant` / `Zombie` / `Projectile` / `Sun` 是否继承 `Entity` 并组合组件？  
- [ ] 状态机是否覆盖 **IDLE, ATTACK, HURT, DIE**（及文档约定的扩展状态）？  
- [ ] 动画是否同时支持**序列帧**与**碎件组合**？  
- [ ] `SpriteSheetLoader` 是否集中处理切割与缓存？  
- [ ] `Grid`（5×9）、`EntityManager`、`ResourceSystem` 是否职责单一、可测试？  
- [ ] 碰撞是否区分**植物阻挡**与**子弹命中**（及阳光拾取）？  
- [ ] 伤害是否支持基础值、减速、溅射扩展点且数据来自配置？

---

## 4. 推荐包与模块划分

以下为推荐布局（可与 PRD 略有出入，但**须在两次提交内把 PRD/AGENTS 同步改一致**）。

```
game/
  __init__.py
  main_loop.py          # 或保留在根 main.py 仅做 import
  core/
    entity.py
    state_machine.py
    events.py           # 可选：解耦系统
  components/
    health.py
    attack/             # strategies: linear, parabolic, aoe, sun_spawner
    animation.py
    movement.py
  systems/
    grid.py
    entity_manager.py
    resource_system.py
    collision.py
  entities/
    plant.py
    zombie.py
    projectile.py
    sun.py
  animation/
    sprite_sheet_loader.py
    animator.py
    composite_actor.py    # 碎件装配
  config/
    loader.py
    constants.py          # 仅全局常量，非逐条数值大表
data/
  plants.json
  zombies.json
  projectiles.json
  levels/
    level_01.json
assets/
  images/
```

**命名**：模块与文件 `snake_case`，类 `PascalCase`，常量 `UPPER_SNAKE`。

---

## 5. 数据驱动规范

### 5.1 禁止事项

- 在 `update()` / `handle_collision()` 中写死 `hp=200`、`damage=20` 等（除 **0/1 等算法本质常量** 外）。  
- 为单个僵尸/植物复制粘贴一整段仅数值不同的类（应走配置 + 工厂）。

### 5.2 推荐分层

| 内容 | 存放 |
|------|------|
| 全局引擎常量（如网格行列数、逻辑分辨率） | `game/config/constants.py` 或 `data/engine.json` |
| 植物/僵尸/子弹条目 | `data/*.json` |
| 动画切割、碎件偏移 | `data/animations/*.json` 或与条目内嵌 |

### 5.3 配置加载

- 启动时加载并校验必填字段；缺失时：**降级为占位资源 + warning**，并在 AGENTS 测试说明中提示用户补全资源。

---

## 6. 组件与策略模式约定

### 6.1 攻击组件

- `AttackComponent` 持有**策略对象** `AttackStrategy`，由植物数据中的 `attack_profile.type` 决定实例化类型。  
- 新增攻击类型步骤：  
  1. PRD 中补充一行模式说明（若尚未覆盖）；  
  2. 新增 `XxxAttackStrategy`；  
  3. 在工厂中注册 type 字符串；  
  4. 在 `data/plants.json` 增加示例条目。

### 6.2 动画组件

- `AnimationComponent` 不直接 `pygame.image.load` 散落各处；**统一**通过 `SpriteSheetLoader` 取 `Surface` 或 `Frame`。  
- 碎件实体使用 `CompositeActor`（名称可调整）维护子部件列表，每部件引用自己的动画或静态图。

---

## 7. 状态机实现提示

- 使用**表驱动**或**显式 if/字典**迁移均可；关键是**集中**记录迁移条件。  
- 每个状态建议实现：`enter`, `exit`, `update`（可选 `handle_event`）。  
- **HURT** 若与硬直重叠，需定义是否与 **ATTACK** 互斥，避免僵尸啃咬逻辑卡死。  
- **DIE** 结束后将实体放入 `EntityManager` 的移除队列，不要当场 `del` 正在迭代的列表元素。

---

## 8. 碰撞与实体管理

### 8.1 EntityManager

- 职责：**添加、分阶段更新、碰撞配对、销毁**。  
- 更新顺序建议：`ResourceSystem` → 输入映射到命令 → `Plant`/`Zombie`/… → 碰撞 → 清理。  
- 使用**缓冲列表**处理“本帧生成、下帧参与”的对象，避免迭代中修改顺序问题。

### 8.2 碰撞盒

- 从配置读取偏移与尺寸；DEBUG 模式下用矩形线框绘制。  
- 植物**阻挡盒**可与**受击盒**分离：阻挡用于僵尸停步，受击用于投掷类误伤（若关闭友伤则逻辑层过滤）。

---

## 9. 注释语言与粒度

- **中文**：模块 docstring、状态迁移、伤害公式、碰撞分发的非显而易见分支。  
- **英文**：可选用于简短变量名；与团队约定一致即可。  
- 避免废话注释；**解释意图与不变量**（例如：“阳光扣减必须只经 ResourceSystem”）。

---

## 10. Git 与提交（若启用版本控制）

- 提交信息用**完整句子**说明动机与影响范围。  
- 大功能分支：`feature/plant-sunflower`、`fix/collision-layer-order`。  
- 不把**体积巨大的原始美术**无 LFS 强行提交（若后续引入 Git）。

---

## 11. Agent 工作流（建议步骤）

1. 阅读用户任务与 `PRD.md` 相关节。  
2. 搜索现有代码中是否已有同类模式（攻击策略、加载器等）。  
3. 小步提交：先数据与加载，再实体行为，再渲染与动画。  
4. 运行 `python main.py` 做冒烟测试；修 linter/语法错误。  
5. 在回复中写明：**改了什么、如何测试、已知限制**。

---

## 12. 常见扩展场景速查

| 场景 | 应触碰的文件类型 |
|------|-------------------|
| 新植物 | `data/plants.json`、策略类、`assets`、可选新 Projectile 配置 |
| 新僵尸 | `data/zombies.json`、`Zombie` 子逻辑或组件、动画数据 |
| 新关卡波次 | `data/levels/`、读取关卡的系统（后期） |
| 新 Buff | 新增 `BuffComponent` 或字段、PRD 战斗公式一节 |
| 性能优化 | `EntityManager` 对象池、`SpriteSheetLoader` 缓存 |

---

## 13. 安全与边界

- 不要执行不可信路径下的 `eval` 加载配置；使用 `json` 标准库即可。  
- 用户本机路径在文档示例中使用占位符；代码中使用相对 `assets/` 的路径。

---

## 14. 文档维护责任

- 任何**公共 API** 或**目录结构**变更：同步更新 **PRD §4/附录** 与 **AGENTS §4**。  
- 新增系统（编辑器、存档）：先在 PRD 路线图落点，再增一节实现状态。

---

*本文档与 `PRD.md` 配对使用；冲突时以最新 intentional 修改为优先。*
