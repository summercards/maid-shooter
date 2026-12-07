from pathlib import Path
o=Path(__file__).resolve().parent
r=o.parents[2]
p=r/"README.md"
ls=p.read_text("utf-8").splitlines()
ls[2]="- [当前 Blender 母版 v043](live2d_reference_puppet_v043.blend)在 V042 待机基础上增强胸部余摆和回弹。"
p.write_text("\n".join(ls)+"\n","utf-8")
p=r/"制作记录"/"CHANGELOG.md"
s=p.read_text("utf-8")
h,b=s.split("\n",1)
t="### 2026-12-05 · Live2D v043 胸部余摆"
if t not in s:
    p.write_text(h+"\n\n"+t+"""

- [Blender v043](../live2d_reference_puppet_v043.blend)只调整待机胸部独立骨骼的五条曲线。相对躯干的上下摆幅约从 5 像素增加到 9 像素，身体伏低后增加缓慢回弹。
- [实渲对照](../制作过程/live2d_reference_20261202/v043/V043_胸部动作对照.png)与[循环预览](../制作过程/live2d_reference_20261202/v043/V043_待机胸部余摆.webp)。149 个时间点验证其他组件的姿势，首帧与闭合帧逐像素一致。

"""+b.lstrip("\n"),"utf-8")
