from pathlib import Path
o=Path(__file__).resolve().parent
root=o.parents[2]
p=root/"README.md"
lines=p.read_text("utf-8").splitlines()
lines[2]="- [当前 Blender 母版 v040](live2d_reference_puppet_v040.blend)从 V037 分支，只微调待机下沉时的裙摆抬幅。"
p.write_text("\n".join(lines)+"\n","utf-8")
p=root/"制作记录"/"CHANGELOG.md"
s=p.read_text("utf-8")
h,b=s.split("\n",1)
title="### 2026-12-04 · Live2D v040 V037 裙摆微调"
if title not in s:
    p.write_text(h+"\n\n"+title+"""

- [Blender v040](../live2d_reference_puppet_v040.blend)以 V037 为基础，在第 23–33 帧轻抬外裙与衬裙，最大增幅约 4.9 像素。149 个样本验证裙摆以外的网格逐点一致。
- [局部前后对照](../制作过程/live2d_reference_20261202/v040/V040_裙摆对照.png)与[待机循环](../制作过程/live2d_reference_20261202/v040/V040_待机循环.webp)。

"""+b.lstrip("\n"),"utf-8")
