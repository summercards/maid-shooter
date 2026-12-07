from pathlib import Path
o=Path(__file__).resolve().parent
r=o.parents[2]
p=r/"README.md"
lines=p.read_text("utf-8").splitlines()
lines[2]="- [当前 Blender 母版 v037](live2d_reference_puppet_v037.blend)包含「02｜待机摆动（V037）」和「01｜射击循环（V035）」两个场景。待机调为 37 帧，24 fps。"
p.write_text("\n".join(lines)+"\n","utf-8")
p=r/"制作记录"/"CHANGELOG.md"
s=p.read_text("utf-8")
h,b=s.split("\n",1)
title="### 2026-12-04 · Live2D v037 参考视频待机摆动"
if title not in s:
    p.write_text(h+"\n\n"+title+"""

- [Blender v037](../live2d_reference_puppet_v037.blend)以附件视频前段背视镜头为参考，按双脚支撑校正屈膝、骨盆、肩背和头部。肩背在 1672×941 原画幅中的上下峰谷差为约 67 像素，同画幅换算的参考约 71 像素。外裙和衬裙分别控制升降，左侧裙摆的抬起与回落匹配视频相位。
- [循环预览](../制作过程/live2d_reference_20261202/v037/V037_参考摆幅待机.webp)、[参考相位对照](../制作过程/live2d_reference_20261202/v037/V037_参考动作对照.png)和[接缝关键帧](../制作过程/live2d_reference_20261202/v037/V037_接缝关键帧验收.png)。75 个采样确认鞋底固定、面片无翻转，实渲 38 帧，循环首尾逐像素一致。

"""+b.lstrip("\n"),"utf-8")
