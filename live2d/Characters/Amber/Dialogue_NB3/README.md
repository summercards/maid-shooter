# 琥珀 · 对白动态立绘

《女仆射击》2.6 在琥珀说话时展示这份立绘。首关第 2、4、6 句各有一次独立出场。司机视角、红门教学与后续车上模型沿用原版。系统打开「减少动态效果」时显示静态合成图。

## 美术源

- Source/Amber.jpg 为提供的双姿图，Source/dialogue.png 为左侧裁切。只调用了一次 gemini-nano-banana-3，产出 Art/Amber_parts.png，2048 × 2048。该次接口记录总计 3896 token。
- Amber_Dialogue.psd 为 1520 × 1882 透明分层原稿。睁眼和闭口采用原图局部，后发内层和颈部有搭接补画。持枪手臂和步枪同层，保持枪身笔直。组件的独立 PNG 在 Art/Layers，位置和动画图集坐标在 Art/placement.json。
- 17 层从后到前为后颈发底、后发、颈部搭接、上衣躯干、腰腿、持枪手臂、脸、耳环、左右睁眼、闭口、左右闭眼、张口、刘海、护目镜和发夹。PSD 默认隐藏 blinkL、blinkR 和 voice。显示闭眼或开口时要隐藏其对应的睁眼或闭口层。

## 接入

使用项目内的 Three.js 自定义分层网格，动作曲线见 src/amberDialogue.ts。文件包提供 PSD、美术分件、运行时资源以及接入脚本，不含 Cubism 原生 cmo3 或 moc3。动态效果在游戏时钟上实时计算。signals 控制不同句子的姿态、入场阻尼、呼吸节拍、发梢和衣料延迟、耳环、眨眼及按字数估时的口型。没有角色语音。画面摆位在 src/story.css，首次显示与离场由 src/main.ts 管理。

在项目根目录使用 Python 3.12、numpy、opencv-python-headless、Pillow、scipy、psd-tools 1.28 和 rectpack 执行 python tools/riders/dialogue_amber.py 可从拆件图重建美术文件、图集和坐标。运行 pnpm build，再运行 node tests/amber-springs.mjs 与 node tests/amber-dialogue.mjs。后者需 Chrome 与 ffmpeg。

## 验收

- 三轮各检查 6 秒、每秒 60 个时间步，未发现网格翻折。Review/mesh.txt 记录出场与平静呼吸期间的相对位移。
- 浏览器横屏 1280 × 720、竖屏 390 × 844。开场六句、三次动态立绘、进场镜头与巡航、跳过均通过。证据在 Review。半速片为原始画面每帧延长一倍，静音。
- 2.6 离线单文件验证了动态开场、跳过、重进与减少动态效果。安卓包已验证签名与新资源，未进行本版设备实测。
