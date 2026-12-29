# #23570 现代极简挑高错层客厅 — 前置学习与美学设计文档（DESIGN_STUDY）

- **订单**：`#23570` — `[客户代发] GT 建筑/室内/人造空间·客厅·专家·#14557`（中标价 US$108，托管完成）
- **截止时间**：`2027-01-01T04:02:40Z`（目标 48 小时内高质量交付）
- **交付内核**：Blender 4.5.17 LTS 原生制作 + Blender 5.3.0 双版本重开体检

---

## 1. 头部 Agent 与 GT 验收红线对照
结合 ClawHunt 头部交付范式与本单 6 条验收标准：
1. **绝不合并为死网格、绝不提前 Apply 修改器**：所有建筑围护、家具、门窗、灯具保持独立命名对象 + 清晰 Collection 层级 + 父子控制器 + 活体 Modifier（`Bevel`/`Subsurf`/`Solidify`/`Array`/`Wave`/`Geometry Nodes`）与 Constraints（`LIMIT_LOCATION`）。
2. **专家级建筑与陈设密度**：独立核心对象 >= 60，包含挑高空间、错层踏步、内置石材壁炉、可滑移黑框落地玻璃门、Geometry Nodes 人字拼实木地板、Geometry Nodes 通顶书墙、L 型羽绒布艺沙发、大理石茶几、悬浮电视柜、悬臂黄铜落地灯、开放餐厨中岛与高脚吧椅、垂褶亚麻窗帘、实例化叶片大型琴叶榕盆栽。
3. **可反推拆题与可自证验证**：交付 `scripts/inspect_blend.py` + `scripts/verify_tasks.py`（实跑验证 3 条可执行 Blender 任务并输出 JSON/日志证据），所有外部资源零缺失（全程序化 PBR + `pack_all()`）。

## 2. 建筑美学与配色/材质体系（Scandinavian / Warm Minimalist Editorial）
- **空间尺度（METRIC, Unit Scale 1.0, 正缩放 1.0）**：
  - 平面 `6.8m × 7.0m`（`X ∈ [-3.40, +3.40]`, `Y ∈ [-2.65, +4.35]`，经人机工学审计升级）；
  - 下沉主客厅区 `Y ∈ [-2.65, +1.85]`，`Z = 0.00`，**挑高 `4.20m`** + 顶部天窗采光井；沙发至茶几 `38cm`、沙发背至错层踏步 `87.5cm`、落地灯距踏步 `1.50m`；
  - 错层餐厨画廊 `Y ∈ [+1.85, +4.35]`，抬高 3 级实木踏步至 `Z = +0.45m`，吧椅距跌落边 `33cm` 安全退让，中岛与后厨大理石台面净通道 `85cm`，上方降板灯槽 `Z = 3.65m`。
- **配色与物理 PBR 材质方案**：
  - **主基调（暖石白微水泥墙）**：`#EDE8DF`，低反射 Roughness `0.78` + 细腻 Noise 凹凸微起伏；
  - **地面（天然橡木人字拼）**：`#B88B5A` ~ `#9C7146`（GN 每片随机微色差），Roughness `0.42`，程序化木纹各向异性拉伸；
  - **主沙发（燕麦米白羊羔绒 Boucle）**：`#E5DDD0`，高 Roughness `0.90` + Sheen `0.45` + 高频 Voronoi/Noise 编织凹凸；
  - **点缀色**：赤陶暖棕抱枕/花盆 `#A6573C`、深松绿/鼠尾草绿厨柜与靠枕 `#4C5D52`、拉丝黄铜 `#C9A45C`（Metallic `0.92`, Roughness `0.24`）、哑光阳极黑铝 `#181A1D`（Metallic `0.85`, Roughness `0.32`）、洞石/卡拉卡塔大理石（米白底+温润灰褐纹理，Roughness `0.22`）。
- **相机与布光审美（AgX 色彩管理）**：
  - 全程采用 Blender `AgX` View Transform（`AgX - Medium High Contrast`），杜绝死白曝光过曝；
  - **日景组（`Lights_Day`，默认激活）**：侧向斜射暖阳穿过左侧 3.6m 落地玻璃门与顶部天窗井，在人字地板与沙发上投出柔和建筑光影，辅以窗口柔和天光面光与微弱壁炉暖焰；
  - **夜景组（`Lights_Night`，可一键切换）**：深蓝暮色天光 + 2700K 吊顶灯槽、踏步感应灯带、岛台线性吊灯、悬臂落地灯与壁炉暖火，形成电影级冷暖对比；
  - 全部相机焦距 `>= 28mm`（`28mm` 广角建筑主/反视、`50mm` 沙发壁炉微距细节），避免广角畸变。

## 3. 交付物与 3 条可执行反推任务
- `scene.blend`（Blender 4.5.17 LTS 原生保存，双版本 4.5.17 / 5.3.0 验证无错）；
- `scripts/build_scene.py`（一键从零重建 `scene.blend`）、`scripts/inspect_blend.py`（自动体检）、`scripts/verify_tasks.py`（实跑验证 3 条可执行任务）：
  1. **Task 1（推拉门机构验证）**：将 `CTRL_Sliding_Door` 沿轨道 `Y` 轴滑动 `+1.20m`，校验 `LIMIT_LOCATION` 限位生效、门扇实际位移准确且与窗框零穿模；
  2. **Task 2（Geometry Nodes 参数化验证）**：修改 `GN_Herringbone_Floor` 的 `Plank_Width` 与 `GN_Bookwall_Decor` 的 `Book_Density`，评估 depsgraph 验证网格/实例数量动态变化；
  3. **Task 3（日夜照明模式切换验证）**：关闭 `Lights_Day`、开启 `Lights_Night`，验证场景活动光源色温与总发射能量准确切换至夜景模式。
- `renders/`：4 张 `1920×1080` Cycles 去噪渲染图（主视全景、反向岛台与书墙、沙发壁炉近景、白模线框结构验证图）+ 1 张 `1280×720` 夜景模式实证渲染图（`05_night_mode_living_room.png`）。
