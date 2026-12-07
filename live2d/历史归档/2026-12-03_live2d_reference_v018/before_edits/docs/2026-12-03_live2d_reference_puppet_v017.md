# 新原画裙片与循环首尾校准 v017

2026-12-03。关联 ASSET-PIPELINE。按两张新附件的翻褶线拆出酒红外裙前后片和白衬裙前后片。前层可见布面直接取自附件，后片沿相邻布纹补齐被挡住的布面。透明边做了去碎屑和净边处理。

## 制作

- [酒红前片](../../../art_source/characters/live2d_reference_study/skirt_parts_v017/red_front.png)、[酒红后片](../../../art_source/characters/live2d_reference_study/skirt_parts_v017/red_back.png)、[白衬前片](../../../art_source/characters/live2d_reference_study/skirt_parts_v017/white_front.png)、[白衬后片](../../../art_source/characters/live2d_reference_study/skirt_parts_v017/white_back.png)保留 1447 × 1087 的原画坐标。四张透明片各为一个实心连通主体。
- [1024 图集](../../../art_source/characters/live2d_reference_study/live2d_reference_atlas_v017.png)仅替换原图集中的四个裙片区域，每边保留 5 像素透明保护区。用整身原画的翻褶位置校准两张前片的中心和右侧下缘。外裙和衬裙继续用各自的前后深度。
- [Blender v017](../../../art_source/characters/live2d_reference_study/live2d_reference_puppet_v017.blend)打包新图集。UV、骨骼和现有动作继承操作前的实际会话。PSD 继续用作 v014 的独立分层源。

## 验收

- 按从原画追踪的 255 个横截位置检查首帧褶口。红外裙下缘平均偏差由 8.35 降至 3.29 像素，白衬下缘由 9.05 降至 2.40 像素。
- Blender 分别渲染首帧、实际末帧和补充闭环帧。裙装单独渲染的第 1、12、13 帧逐像素相同。整身动画第 1 和第 13 帧逐像素相同。
- 第 1、4、6、9 帧独立切换四片可见性，皆能在画面里检验对应层贡献。独立像素验收无错误和警告，图集四区域以外逐像素一致。339 个动作采样与原会话一致。MCP 重开正式母版并停在第 1 帧。

分层对照、首尾实渲、原图轮廓追踪和验收数据在工程外 `ShellStorm2-work/live2d_reference_20261202/v017/`。

