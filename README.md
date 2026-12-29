# 现代极简挑高错层客厅（Modern Minimalist Double-Height Split-Level Living Room）— Blender 原生可编辑 GT 工程

- **订单编号**：`#23570`（`GT 建筑/室内/人造空间·客厅·专家`）
- **制作与校验版本**：**Blender 4.5.17 LTS** 原生构建并保存；已通过 **Blender 4.5.17 LTS** 与 **Blender 5.3.0** 双版本无头重开、结构体检与 3 项可执行任务双通验证
- **渲染引擎与色彩管理**：Cycles + OpenImageDenoise + `AgX - Medium High Contrast`
- **度量单位**：公制 `METRIC`，`Unit Scale = 1.0`，全场景所有对象均为正缩放 `(1.0, 1.0, 1.0)`

---

## 1. 交付目录结构

```text
23570_split_level_living_room_gt/
├── scene.blend                         # 主原生可编辑 Blender 工程（所有资源已 pack_all，零外部缺失）
├── renders/
│   ├── 01_hero_living_room.png         # 1920×1080 Cycles 主视图（28mm 挑高客厅全景）
│   ├── 02_reverse_island_bookwall.png  # 1920×1080 Cycles 反向视图（28mm 开放餐厨中岛+书墙）
│   ├── 03_closeup_sofa_fireplace.png   # 1920×1080 Cycles 细节近景（40mm 茶几、壁炉与绿植）
│   ├── 04_wireframe_clay_structure.png # 1920×1080 白模+线框结构与拓扑验证图
│   └── 05_night_mode_living_room.png   # 1280×720 Cycles 夜景模式验证图（2700K 暖光）
├── scripts/
│   ├── build_scene.py                  # 一键从零重建同等 scene.blend 与渲染图的完整 bpy 源码
│   ├── inspect_blend.py                # 独立无头体检脚本（对象/修改器/GN/约束/资源缺失/焦距检查）
│   └── verify_tasks.py                 # 独立可执行反推任务验证脚本（验证 3 条可拆解 Blender 任务）
├── audit-4.5.json                      # Blender 4.5.17 LTS 自动体检报告
├── audit-5.3.json                      # Blender 5.3.0 跨版本自动体检报告
├── task_verification-4.5.json          # Blender 4.5.17 LTS 三项反推任务实跑结果
├── task_verification-5.3.json          # Blender 5.3.0 三项反推任务实跑结果
├── DESIGN_STUDY.md                     # 空间比例、色彩/材质体系与布光设计文档
├── RIGHTS.md                           # 原创权属与 AI 训练/评测/改编造题完整授权说明
└── README.md                           # 本说明文档
```

---

## 2. 场景原生结构与可编辑特性（无 Apply、无死网格）

全场景包含 **182 个独立命名对象**、**29 套纯程序化 PBR 节点材质**、**175 个活体修改器**、**4 套 Geometry Nodes 参数化节点系统（6 处实例挂点）**与 **1 套机械滑轨限位约束**：

| Collection 分组 | 核心内容与保留的原生编辑能力 |
|---|---|
| `01_Architecture` | 6.8m×7.0m 闭合围护墙体、4.2m 双层挑高天窗井与 `Array` 橡木天花梁、3 级错层踏步（含暖光 LED 踏步灯带、沙发背至首级踏步 87.5cm 宽敞动线）与玻璃护栏、`Array` 竖向胡桃木格栅背景墙、单块无缝整石洞石壁炉（火膛/焦木/动态暖焰自发光）、黑框落地玻璃推拉门（`CTRL_Sliding_Door` 挂 `LIMIT_LOCATION` 滑轨限位约束）、**`GN_Herringbone_Floor`（`NG_Herringbone_Floor` 参数化人字拼实木地板）** |
| `01b_Exterior_Courtyard` | 室外阳光露台、庭院围墙、`Array` 雪松格栅屏风、洞石花槽与 **`NG_Courtyard_Foliage` 参数化庭院橄榄树叶群** |
| `02_Hero_Furniture` | 模块化 L 型羊羔绒布艺沙发（底座/坐垫/靠背/4 只抱枕分层保留 `Bevel + Subsurf`）、卡拉卡塔大理石茶几（距沙发前沿 38cm 黄金人机间距）与软装（黄铜托盘/陶瓷器皿/画册）、悬浮橡木格栅电视柜（`Array`）与壁挂超薄 OLED 电视、拉丝黄铜悬臂弧形落地灯（3D `Bezier Curve + Bevel` + `Solidify` 灯罩，距踏步入口 1.50m）、错层开放餐厨中岛（`Array` 竖条饰面 + 大理石瀑布台面 + 3 把安全退让吧椅 + 线性黄铜吊灯 + 85cm 宽敞后厨通道 + 哑光鼠尾草绿厨柜与大理石台面） |
| `03_GN_Decor_Greenery` | 编织羊毛地毯（`Solidify + Subsurf`）、通顶橡木书墙（`Array` 层板与立板）+ **`GN_Bookwall_Decor`（`NG_Bookwall_Decor` 参数化书籍散布系统）**、16.4cm 立体垂褶亚麻窗帘（`Wave + Solidify + Subsurf`）、黄铜框立体灰泥浮雕挂画、大型陶盆琴叶榕（多枝曲线树干 + **`GN_FiddleLeaf_Canopy` 参数化叶片实例化系统**） |
| `04_Lighting_Cameras` | 双照明预设集合：`Lights_Day`（日景斜射暖阳 + 窗口柔和天光 + 天窗漫反射，默认启用）与 `Lights_Night`（夜景 2700K 灯槽/落地灯/岛台吊灯/壁炉暖光/冷蓝月光，一键切换）；4 台 `>=28mm` 建筑相机（`Cam_01` 28mm、`Cam_02` 28mm、`Cam_03` 40mm、`Cam_04` 28mm） |

---

## 3. 快速复现与自动体检命令

在任意已安装 Blender 4.5+（或 5.x）的机器上运行：

```bash
# 1. 结构与资源完整性自动体检（退出码 0 表示全项通过）
blender -b scene.blend -P scripts/inspect_blend.py -- audit.json

# 2. 执行 3 条反推评测任务自动化验证（退出码 0 表示全项通过）
blender -b scene.blend -P scripts/verify_tasks.py -- task_verification.json

# 3. 可选：从零完全程序化重建 scene.blend 并重新渲染全部 4 张 1080p 图
blender -b --factory-startup -P scripts/build_scene.py -- --render
```

---

## 4. 可反推拆解的可执行 Blender 评测任务（均已通过 `verify_tasks.py` 实测）

1. **任务 1（机械约束与推拉门交互）**：将推拉玻璃门控制器 `CTRL_Sliding_Door` 沿轨道 `+Y` 滑动 `1.20m`，并施加超行程测试位移 `+2.50m`。
   - **达标判定**：门扇世界坐标精确平移 `+1.20m`（误差 `< 1e-3m`），超行程被 `LIMIT_LOCATION` 精确钳制在轨道上限 `Y = -0.14m` 且与外侧固定玻璃零穿模。
2. **任务 2（Geometry Nodes 参数化拓扑更新）**：
   - 将人字拼地板 `GN_Herringbone_Floor` 的 `Grid_Cols_X` 参数加 `6`，校验依赖图求值后的木板实例化数量按比例增长（实测 `280 → 448`）。
   - 将通顶书墙 `GN_Bookwall_Decor` 的 `Book_Density` 从 `0.25` 调整至 `0.95`，校验实例化书籍数量单调增长（实测 `63 → 269`）。
3. **任务 3（日景/夜景建筑照明模式切换）**：关闭 `Lights_Day` 集合并开启 `Lights_Night` 集合。
   - **达标判定**：夜景活动光源数量 `>= 4`，平均蓝通道色温显著降低（实测 `0.748 → 0.468`），场景由自然日光切换为 2700K 暖调晚间氛围（详见 `renders/05_night_mode_living_room.png`）。

---

## 5. 版权与授权摘要

全部工程文件、脚本与渲染图 100% 为本单原创，零外部受限资产或第三方插件依赖，已明确授权委托方用于 AI 模型训练、内部评测、分析及改编造题。完整声明见 `RIGHTS.md`。
