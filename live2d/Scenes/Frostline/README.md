# 灰雾大道 · Frostline

《女仆射击》2.9 的默认场景。打开 [独立环境母版](Frostline_Base.blend) 查看街道，或用 [行车验收副本](Review/Frostline_Drive.blend) 播放镜头。保持当前目录结构，母版会按相对路径读取 Textures。实机环境打包在 public/street/frostline.glb，游戏仍用原来的近景构图和角色挂点。

## 画面与来源

用户给出的方向是末世、灰冷的城市。这次没有附新的城市原图，先用 gemini-nano-banana-3 生成[街景概念图](Source/Frostline.jpg)，再用概念图和[同画幅透视标注](Source/Perspective.png)作为每次出图的两张参考。共一张概念图和五张实用图集，原始提示词及生成回执在 Source、Art 内。没有重画玩家、敌人、车辆、UI。路灯、悬牌、护栏、路缘及电缆按图搭成立体几何。

| 图集 | 分辨率 | 使用位置 |
| --- | --- | --- |
| [Shops](Art/Shops.jpg) | 2720 × 1530 | 药房、07 号检查站、卷帘门与办公楼门厅。按四个 UV 区使用 |
| [Towers](Art/Towers.jpg) | 2048 × 2048 | 四类楼面，临街正面与街角回面分开铺设 |
| [Sky](Art/Sky.jpg) | 4096 × 1024 | 弧形天空与断楼远景，底部雾色和道路共用 |
| [Road](Art/Road.jpg) | 2048 × 2048 | 19 米宽湿沥青，镜像平铺。水渍随视角提亮 |
| [Props](Art/Props.png) | 2720 × 1530 | 自带透明通道的两种树、破布、沙袋和碎石。树根与布条上缘固定 |

可见依据包括中央双黄线、斑马线、药房、路灯、破窗、枯树、路障和低云。路宽按游戏实测。焦距、机高、街角回面、背面深度和未画出的后续街区属于推定。原图没有车辆或人物遮挡，补画用于重新展开正立面、侧墙、树冠、积水路面以及无前景遮挡的天际线。游戏与概念图在楼高、店面顺序、断楼轮廓、横道间隔和积水分布上有差异。

## 场景任务与空间记录

- 工程从 Blender 5.2.2 空场景创建。公制，单位比例 1，Z 向上，+Y 行进。导出到 Three.js 为 X、Z、−Y。以 V107、V109 的 Truck • road position 和 Camera • chase springs 为基准，F1 到 F25 前行 6.35 米。主车外包框约 2.73 × 4.52 × 1.80 米。
- 概念图的消失点约在画幅水平 50%、竖直 50.3%。对图相机高 2.62 米，36 毫米片宽、26 毫米焦距，水平朝前。该机位仅供环境对图。实机用 src/chase.ts、src/left.json 和 src/chase.json。近景左侧基准对应 V109 的 F948，等效约 38.28 毫米。原片 F1032 的 73.92 毫米长焦不用于战斗。
- 路面 Z 为 −0.005，宽 19 米。车道中心 X 为 −2.5、0、2.5，间距 2.5 米。路缘中心 ±9.5，顶高 0.213。人行道基准 0.129。近景路段从 3 米至 249 米，拼缝位于 64.5、126、187.5 米，四组各 61.5 米。双黄线各宽 0.07 米，白虚线 6 米一节。覆盖过街区段时让出横道。
- 车身、轮轴、18 辆废车、3 辆停靠车和 39 组路肩残骸沿用 V109 及 coast.glb。占地清单在 [reference-bounds.json](Assets/reference-bounds.json)。由原 Blender 物件名恢复原先混在道路油漆批次里的轮胎和车身，避免只留下玻璃。旧场景保留，可在浏览器网址附加 `?street=coast` 复看。
- 545 个可编辑环境物件合为 35 个绘制批次。32 棵树与 10 条布幔使用错相风摆。八章共用同一路段，由灰蓝天光、雾色和明度表现时间变化。首章用 #adbcc5 距离雾，密度 0.0105。原来的关卡编号、首发、战斗、对话及存档规则不变。

## 三阶段复核

1. [原画与白模](Review/01-layout/matching.mp4) · [白模工程](Review/Frostline_White.blend) · [白模行车](Review/Frostline_White_Drive.blend)。先按原图空街机位检查，再检查原速直行与两侧极端机位。
2. [白模和成景同步对比](Review/02-assembly/comparison.mp4) · [成景实拍](Review/02-assembly/drive.mp4)。两次导出的镜头、路段和车身轨迹逐帧相同。下半屏放大路肩。相机在 1、57、141、229、288 帧分别处于中、左、右、推近、回程。第 229 帧的 0.55 米推近只用于验收。
3. [原图与最终场景](Review/03-match/matching.mp4) · [40 秒整圈](Review/03-drive/drive.mp4) · [关键帧](Review/03-drive/shots.jpg) · [新旧城市](../../../releases/女仆射击-2.9-城市前后对比.mp4)。片源为 1920 × 1080、24 fps、无声。实拍使用游戏渲染器、琥珀、原车、数字门和敌人，隐藏网页 HUD。另有[离线版 HUD 画面](Review/offline/right.jpg)。布景副本使用车和人的尺度占位，WebGL 负责实机车辆、镜头虚化及随角度变化的水渍高光。

在成景复查中调整了近景招牌、路树和地平线过渡，补回旧车轮胎和车身。40 秒连续播放跨过全部四段，行程 253.68 米。以 0 起帧，回收在 65、297、530、762 帧，过 246 米的画面在 930 帧附近。

[支撑点报告](Review/supports.json)逐帧核对 931 帧、208 个支撑点和 108 个路肩阴影。路侧最小横向距离 4.2505 米，三车道外边界为 3.75 米。最大纵向误差约 0.008 毫米，发生在第 14 帧的 WinterTree_027。旧车最低点与沥青约差 0.117 毫米，地砖覆盖根部至多 3 毫米，阴影面高于基准 4 毫米。原车网格已有 580 个零面积三角形，原样保留。新增环境的 19,762 个三角形及恢复的路边细节均无退化。

[搬移重开报告](Review/relocation.log)记录了四个 Blender 文件在临时目录重开的结果。贴图齐全，288 帧相机投影误差小于 0.003 像素，风摆检查的最大顶点误差小于 0.003 毫米。Android 包已验签和核对 GLB、JS 文件，未做真机测试。

## 在原项目中重建

需要 Node 24、pnpm、Python 3、Blender 5.2、FFmpeg 和 Chrome。保留原 public/street/coast.glb，使用 tools/street 下的锁文件安装导出依赖。按以下顺序从仓库根目录执行，默认复用已有原图。

```sh
f=tools/street/frostline
d=live2d/Scenes/Frostline
bash "$f/prepare.sh"
bash "$f/blender.sh"
pnpm build
node tests/frost-matching.mjs --white --glb "$d/Review/white.glb" --out "$d/Review/01-layout"
node tests/frost-matching.mjs --glb public/street/frostline.glb --out "$d/Review/03-match"
node tests/frost-city.mjs --before "$d/Review/white.glb" --glb public/street/frostline.glb --out "$d/Review/02-assembly"
node tests/frost-city.mjs --glb public/street/coast.glb --out "$d/Review/03-original"
node tests/frost-city.mjs --glb public/street/frostline.glb --loop --out "$d/Review/03-drive"
bash "$f/compare.sh"
```

仅更新车辆引用时，在只读打开的 V109 中用 Blender 后台执行 references.py。素材绘制入口是 art.sh 和 mark.mjs，现有成品会自动跳过，重新生成将调用 Nano Banana 3。
