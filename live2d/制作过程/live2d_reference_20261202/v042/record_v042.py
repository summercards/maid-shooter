from pathlib import Path
o=Path(__file__).resolve().parent
r=o.parents[2]
p=r/"README.md"
ls=p.read_text("utf-8").splitlines()
ls[2]="- [当前 Blender 母版 v042](live2d_reference_puppet_v042.blend)下移膝上动作并校准膝导向。保留 V041 的待机时序和裙摆余摆。"
p.write_text("\n".join(ls)+"\n","utf-8")
p=r/"制作记录"/"CHANGELOG.md"
s=p.read_text("utf-8")
h,b=s.split("\n",1)
t="### 2026-12-04 · Live2D v042 膝部伸长与上身位置"
if t not in s:
    p.write_text(h+"\n\n"+t+"""

- [Blender v042](../live2d_reference_puppet_v042.blend)把待机膝上部分整体下移 10.5 像素，校准独立膝导向。上身动作仅做等量位移，双脚固定。大腿最大拉伸由约 7.6% 降至约 4.3%。
- [膝部实渲对照](../制作过程/live2d_reference_20261202/v042/V042_膝部前后对照.png)与[待机循环](../制作过程/live2d_reference_20261202/v042/V042_待机循环.webp)。149 个时间点核对上身轨迹与鞋底坐标，首帧和闭合帧逐像素一致。

"""+b.lstrip("\n"),"utf-8")
