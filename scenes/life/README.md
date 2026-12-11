# life 场景

`Reading room - illustrated.blend` 保存了可单独编辑的墙体、楼梯、书架、活动书本和预览灯光。网页在 `docs/index.html`，运行资源在 `docs/life/`。

## 视觉与光照

- 以动画背景的质感制作真实 3D 书房。门口看向拱形书墙，左侧楼梯和右侧拱窗围出前景，阅读桌靠窗。用低饱和的书脊、暖色木材和浅灰泥分出大色面。用深棕线脚和小倒角勾勒窗框、书架、扶手。
- 书桌旁设一扇宽拱窗。深木色外框呼应书墙，两根细竖框把玻璃分成三列。从门口能看到窗台植物、近处雨丝、街对面的屋顶和远山，走近时各层自然产生视差。
- 夜景保留琥珀色壁灯、台灯和冷蓝雨窗。白天的主光从拱窗进入，窗格、栏杆和楼梯用真实几何投影，在墙面和地板上形成清楚的明暗块面。
- 网页默认跟随访问设备的本地时间。点击回廊横梁上的挂钟可以预览指定时间，窗外颜色、日光方向和室内灯光会缓动到新状态。「跟随本地时间」恢复实时光照。太阳沿窗外路径移动，阴影随灯光方向和场景遮挡实时计算。

## 重建场景

从仓库根目录运行 `blender --background --python-exit-code 1 --python scenes/life/build-room.py`，生成动画风的 Blender 文件并导出网页模型 `docs/life/assets/room.glb`。生成器会覆盖同名输出。需要手工编辑时，先另存为工作文件。

Blender 用预设灯光检查材质与形体。网页用 Three.js 控制实时日夜和投影。

资产目录保留了旧版使用的 Poly Haven CC0 贴图。[Wood Floor](https://polyhaven.com/a/wood_floor) · [Dark Wood](https://polyhaven.com/a/dark_wood) · [Plaster Grey 04](https://polyhaven.com/a/plaster_grey_04)

## 儿童卧室

运行 `blender --background --python-exit-code 1 --python scenes/life/bedroom.py` 可生成可编辑的 `Children's bedroom.blend` 和自包含的 [`children-bedroom.glb`](../../docs/life/assets/children-bedroom.glb)。房壳、开着的门、窗景、家具和玩具均跟随 `Bedroom` 根节点。原点是门槛中心，Blender 中 `+Y` 朝房内，导出后为 `-Z`。

现有场景在 [`room.js`](../../docs/life/room.js) 中将模块原点对齐第三排最左边的门。重新组装时，在新位置对齐门槛并连接走道。GLB 的 `Bedroom` 节点带有局部通行和家具碰撞范围。

如需按家具组装新的布局，可在生成命令后追加 `-- --parts-blend /tmp/bedroom-parts.blend`。网格和灯光通过 `bedroomPart` 标记归属，可单独提取床、书桌、衣柜、窗帘等部件。

原窗榻已作为独立展品移入杂物间。运行 `blender --background --python-exit-code 1 --python scenes/life/objects/build.py -- tatami-window-seat` 可单独重建。模型宽 1.40 米、深 0.66 米，原点在底面中心。
