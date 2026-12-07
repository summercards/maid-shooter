from pathlib import Path
o=Path(__file__).resolve().parent
root=o.parents[2]
f=root/"README.md"
lines=f.read_text("utf-8").splitlines()
lines[2]="- [当前 Blender 母版 v038](live2d_reference_puppet_v038.blend)包含「02｜待机摆动（V038）」和「01｜射击循环（V035）」两个场景。待机为 37 帧，双腿使用关闭拉伸的两段 IK。"
f.write_text("\n".join(lines)+"\n","utf-8")
p=root/"制作记录"/"CHANGELOG.md"
s=p.read_text("utf-8")
h,b=s.split("\n",1)
title="### 2026-12-04 · Live2D v038 固定腿长待机"
if title not in s:
    p.write_text(h+"\n\n"+title+"""

- [Blender v038](../live2d_reference_puppet_v038.blend)把待机的大腿和小腿改为固定骨长 IK，双脚作为支撑。缩小骨盆的上下摆幅，并同步修正右裙边蒙皮，保留裤腿与裙摆的自然衔接。
- [屈膝前后对照](../制作过程/live2d_reference_20261202/v038/V038_双腿屈膝对照.png)、[逐帧验收](../制作过程/live2d_reference_20261202/v038/V038_腿部逐帧验收.png)与[循环预览](../制作过程/live2d_reference_20261202/v038/V038_待机屈膝循环.webp)。149 个时间点复核腿骨恒长，38 张实渲覆盖循环及闭合帧，鞋底固定。

"""+b.lstrip("\n"),"utf-8")
