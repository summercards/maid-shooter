# 内搭单贴图消除循环闪变 v009

2026-12-03。关联 ASSET-PIPELINE。v008 在同一骨盆面片上混合旧图与 Image 2 贴图，颜色及透明通道随抬摆一起更换，第 3、4、8、9 帧可见布面明暗与裤口跳变。

[Blender v009](../../../art_source/characters/live2d_reference_study/live2d_reference_puppet_v009.blend)直接用已配准的 Image 2 图同时驱动颜色和透明度。全程单个固定 RGBA、同一面片与 UV。裙摆开合决定内搭的可见范围。[27 层 PSD](../../../art_source/characters/live2d_reference_study/live2d_reference_import_v009.psd)沿用同一张图。

## 验收

- 射击、待机和高抬扫描 339 个采样点，母版内始终只有一张内搭图，材质没有贴图混合驱动。三段动作曲线指纹与 v008 一致。
- 射击 13 帧实渲。与 v008 对比，第 5–7 帧实渲完全一致，首帧透明轮廓一致。第 1、13 帧 RGBA 逐像素一致，双脚样区零变化。
- PSD 使用两套读取器核对 27 层像素、坐标与叠放顺序。Cubism 编辑器未实测。实渲和校验在 `ShellStorm2-work/live2d_reference_20261202/v009/`。
