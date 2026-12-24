# 琥珀开场对白 · 原画还原版 2.7

用 Amber_Dialogue.psd 检查静态立绘。Review/comparison.png 从左到右是输入原画、2.6 拼回、2.7 拼回。局部细节见 Review/comparison-details.png。Review/rest.png 是透明底稿。

## 拆分依据

Source/Amber.jpg 是上传的双姿图。使用左侧立绘在原画中的实际坐标，保留 760 × 941 画布，右侧角色不参与拆分。各部件可见区域直接按原图像素分配。灰白棋盘格已烘焙在 JPEG 内，发丝与枪口等边缘通过估算透明度去底。上一版 Nano Banana 3 的拆件只补充遮挡后的搭接和闭眼、开口等原图中没有的状态，本次没有新增生图。

PSD、Art/Layers 和实际游戏图集共用 17 个分件，Art/placement.json 登记各层的原始落点及图集格位。默认隐藏 blinkL、blinkR、voice，眨眼与说话时分别替换 eyeL、eyeR 和 lip。游戏用 Three.js 网格驱动，转头与持枪的角度有所收敛，保留入场回弹、头发和呼吸跟随。压缩后的游戏贴图是无损 WebP。

## 验收记录

- 从 PSD 逐层读回叠合，与去底底稿的 RGBA 差异为零。静态图集解码后按原落点合成，再与上传的 JPEG 比较。比较时按输入图估算背景，取离外沿至少 5 像素的内部区域和外沿带分别统计。脸、肩、上衣和短裤抽样内区平均绝对通道差为零。整体内区平均差从 29.556 降到 0.017，边缘带从 40.072 降到 2.923，范围为 0 至 255。见 Review/comparison.json。数据只针对默认姿态，不涵盖说话和呼吸产生的位移。
- 横竖屏开场六句、三次动态出场、原声音轨、跳过与转场通过。实际帧见 Review/line-2.jpg 和 portrait-6.jpg。网格检查见 Review/mesh.txt，画面检查见 Review/review.json。
- 2.7 安卓包已验证签名和贴图文件，未做设备实测。

## 重建

在项目根目录用 Python 3.12、numpy、Pillow、opencv-python-headless、scipy、psd-tools 1.28 和 rectpack 运行 python tools/riders/amber_portrait.py。旧版 Dialogue_NB3/Art/Layers 和 placement.json 为补画来源。原拆件与旧版本基准应保留。用 python tests/amber-fidelity.py 复查两版图集，pnpm build 后运行 node tests/amber-springs.mjs 和 node tests/amber-dialogue.mjs。
