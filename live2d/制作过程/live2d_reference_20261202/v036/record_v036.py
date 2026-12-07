from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[2]
p=root/"README.md"
lines=p.read_text("utf-8").splitlines()
lines[2]="- [当前 Blender 母版 v036](live2d_reference_puppet_v036.blend)含「02｜待机呼吸（V036）」和「01｜射击循环（V035）」两个场景，打开后默认进入待机。"
p.write_text("\n".join(lines)+"\n","utf-8")
c=root/"制作记录"/"CHANGELOG.md"
current=c.read_text("utf-8")
h,b=current.split("\n",1)
note="""
### 2026-12-04 · Live2D v036 待机呼吸

- [Blender v036](../live2d_reference_puppet_v036.blend)新增 24 fps、96 帧的待机骨骼动作。吸气时胸背抬起，呼气时慢放，刘海、耳侧发束、头饰、腰结和裙摆错开回摆。
- [正常速度循环](../制作过程/live2d_reference_20261202/v036/V036_待机呼吸循环.webp)和[关键帧实渲](../制作过程/live2d_reference_20261202/v036/V036_待机关键帧验收.png)。实渲 97 帧并检查 193 个时间点，鞋底固定，握持误差小于 0.001 像素，面片无翻面，首帧与返回帧逐像素一致。

"""
if "### 2026-12-04 · Live2D v036 待机呼吸" not in current:
    c.write_text(h+"\n"+note+b.lstrip("\n"),"utf-8")
