from pathlib import Path
o=Path(__file__).resolve().parent
r=o.parents[2]
p=r/"README.md"
ls=p.read_text("utf-8").splitlines()
ls[2]="- [当前 Blender 母版 v041](live2d_reference_puppet_v041.blend)微调待机里外裙摆，身体伏低后裙摆短暂保持高位，再回落。"
p.write_text("\n".join(ls)+"\n","utf-8")
p=r/"制作记录"/"CHANGELOG.md"
s=p.read_text("utf-8")
h,b=s.split("\n",1)
t="### 2026-12-04 · Live2D v041 里外裙高位余摆"
if t not in s:
    p.write_text(h+"\n\n"+t+"""

- [Blender v041](../live2d_reference_puppet_v041.blend)只调裙摆曲线。身体第 28 帧伏低，外裙和白衬在第 30–34 帧保持在各自峰值附近，之后平滑回落。
- [高位时序对照](../制作过程/live2d_reference_20261202/v041/V041_裙摆高位时序对照.png)与[循环预览](../制作过程/live2d_reference_20261202/v041/V041_裙摆余摆循环.webp)。149 个采样确认裙摆以外的网格逐点一致，首帧与闭合帧逐像素一致。

"""+b.lstrip("\n"),"utf-8")
