# life 场景

`Reading room - illustrated.blend` 保存了可单独编辑的墙体、楼梯、书架、活动书本和预览灯光。网页在 `docs/index.html`，运行资源在 `docs/life/`。

## 视觉与光照

- 以动画背景的质感制作真实 3D 书房。门口看向拱形书墙，左侧楼梯和右侧拱窗围出前景，阅读桌靠窗。用低饱和的书脊、暖色木材和浅灰泥分出大色面。用深棕线脚和小倒角勾勒窗框、书架、扶手。
- 书桌旁设一扇宽拱窗。深木色外框呼应书墙，两根细竖框把玻璃分成三列。从门口能看到窗台植物、近处雨丝、街对面的屋顶和远山，走近时各层自然产生视差。
- 夜景保留琥珀色壁灯、台灯和冷蓝雨窗。白天的主光从拱窗进入，窗格、栏杆和楼梯用真实几何投影，在墙面和地板上形成清楚的明暗块面。
- 网页使用访问设备的本地时间连续更新窗外颜色、日光方向和室内灯光。太阳按书房构图设计一条从窗外掠过的路径。阴影随灯光方向和场景遮挡实时计算。键盘走动、拖动环顾和站点切换共用同一个场景和时钟。

## 重建场景

从仓库根目录运行 `blender --background --python-exit-code 1 --python scenes/life/build-room.py`，生成动画风的 Blender 文件并导出网页模型 `docs/life/assets/room.glb`。生成器会覆盖同名输出。需要手工编辑时，先另存为工作文件。

Blender 用预设灯光检查材质与形体。网页用 Three.js 控制实时日夜和投影。

资产目录保留了旧版使用的 Poly Haven CC0 贴图。[Wood Floor](https://polyhaven.com/a/wood_floor) · [Dark Wood](https://polyhaven.com/a/dark_wood) · [Plaster Grey 04](https://polyhaven.com/a/plaster_grey_04)
