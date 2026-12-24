# 女仆射击 2.5 · 琥珀

打开 Amber_Base.blend 可检查无本地动作的母版。Animations 中的十个工程相对链接本目录母版。Export 中的 GLB 为游戏实际使用的未压缩文件，十段骨骼 FBX 从 Stage03 原样保留。保留目录结构解压后再打开。Blender 5.2.2 LTS。

## 图稿范围

主视图使用 Art/NB3_Amber_Test01 的两张既有试稿，未追加生成。01 为主要可见区域与头像、漫画来源，02 用于被遮住的头发、躯干、步枪、手臂和下身搭接。按 Stage03 轮廓与握点配准，拆件中缺少的扣件、手指和衣料接缝沿用原蒙皮及原画细节。关节继续使用连续网格与原权重。正背及右视没有新增独立原画，使用原有姿势并按新版材质匹配颜色和配件细节。原法线、遮挡、动作、相机与游戏节奏保持不变。

Art/Layers 有 83 个 RGBA 分件，位置与 UV 见 Art/slots.json。Art 下三张原位合成图的 Alpha 与原稿逐像素一致。Textures 内含两页 1024 彩图、部件 ID、法线与覆盖表。

## 验收记录

- Blender 重开确认母版 99 根骨骼、零动作，十个动作的相对链接及两页内嵌彩图均已核对。详见 Review/blender.json。
- Three.js 与 Stage03 同帧对比 10 段共 327 帧。可见顶点 3,349,161 次采样最大位移差为零，包含脚部、枪和枪焰，遮挡与透明通道一致。此项只衡量此次替换引入的变化。详见 Review/rig.txt 和 atlas.json。
- Chrome 1280×720，原版与新版同一套输入，14 秒 420 帧静音。左中右往返、回摆、巡航、红门转蓝、穿门强化和第一波战斗通过，未观察到新增穿帮。Review/left-and-fire.jpg 左为旧版，右为新版。
- Android 15 模拟器完整安装 2.5 后进入首关。Review 内 android 开头的截图分别记录主页、漫画、巡航和射击。模拟器冷启动约一分钟，宿主机图形加速模式下有 GL_INVALID_ENUM 和 GL_INVALID_VALUE 日志，所验画面可用。尚未进行实体设备性能测试。

## 仓库内重建

在仓库根目录使用 Python 3.12、numpy、scipy、Pillow、opencv-python-headless 运行 python tools/riders/amber_nb3.py，再用 Blender 后台脚本 tools/riders/amber_master.py 构建独立母版。运行 node tests/amber-rig.mjs 和 pnpm build。录制前后两版分别使用 node tests/amber-review.mjs before 和 after，需先准备对应版本的 dist。原始母版留在相邻 Stage03 目录。
