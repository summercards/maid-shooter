from pathlib import Path
o=Path(__file__).resolve().parent
r=o.parents[2]
p=r/"README.md"
lines=p.read_text("utf-8").splitlines()
lines[2]="- [当前 Blender 母版 v039](live2d_reference_puppet_v039.blend)包含「02｜待机翘胯与裙摆（V039）」和「01｜射击循环（V035）」两个场景。待机采用 37 帧循环。"
p.write_text("\n".join(lines)+"\n","utf-8")
p=r/"制作记录"/"CHANGELOG.md"
x=p.read_text("utf-8")
h,b=x.split("\n",1)
title="### 2026-12-04 · Live2D v039 屈膝、骨盆与裙摆联动"
if title not in x:
    p.write_text(h+"\n\n"+title+"""

- [Blender v039](../live2d_reference_puppet_v039.blend)跟随背视待机参考。左腿屈伸变化约 13°，右腿约 7°，双脚保持支撑。腿骨纵向补偿峰值约 0.62%。第 30 帧屈膝与后胯上翘，第 31–32 帧裙摆到顶，第 12 帧伸腿落裙。右侧裙边沿大腿向上约 8 像素。
- [参考动作对照](../制作过程/live2d_reference_20261202/v039/V039_参考动作与裙摆对照.png)、[裙腿接缝验收](../制作过程/live2d_reference_20261202/v039/V039_裙腿接缝验收.png)与[循环预览](../制作过程/live2d_reference_20261202/v039/V039_待机屈膝与裙摆.webp)。检查了 149 个四分之一帧采样，实渲循环及闭合帧共 38 张，鞋底固定，首帧和闭合帧逐像素一致。

"""+b.lstrip("\n"),"utf-8")
