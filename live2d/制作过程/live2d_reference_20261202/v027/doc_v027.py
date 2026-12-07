from pathlib import Path
import re
root=Path(r"I:/工作项目/女仆射击/live2d")
read=root/"README.md"
doc=read.read_text("utf8")
older="[当前 Blender 母版 v026](live2d_reference_puppet_v026.blend)在抬裙阶段补齐白色后衬搭口。打开后停在第 6 帧。"
now="[当前 Blender 母版 v027](live2d_reference_puppet_v027.blend)重做白色后衬全循环搭口。打开后停在第 5 帧。"
assert older in doc or now in doc
if older in doc:read.write_text(doc.replace(older,now,1),"utf8")
log=root/"制作记录/CHANGELOG.md"
s=log.read_text("utf8")
title="# 女仆射击 Live2D 制作记录\n\n"
assert s.startswith(title)
entry="""### 2026-12-04 · Live2D v027 白衬全循环搭接

- [Blender v027](../live2d_reference_puppet_v027.blend)。以图中第 5 帧断口为基准，在后衬增加 10 顶点的蒙皮接边，跟踪前衬末端和腿侧位置，沿用后衬贴图。
- [12 帧接缝实渲](../制作过程/live2d_reference_20261202/v027/v027_frame_by_frame.png)、[关键帧前后对比](../制作过程/live2d_reference_20261202/v027/v027_join_comparison.png)与[循环预览](../制作过程/live2d_reference_20261202/v027/v027_loop.webp)。25 张 Blender 实渲覆盖整数帧、半帧与返回帧。49 个时间采样检查接边覆盖与翻面，原前衬与 v026 一致。

"""
if entry.splitlines()[0] not in s:
    log.write_text(title+entry+s[len(title):],"utf8")
for f in (read,log):
    assert all((f.parent/x).is_file() for x in re.findall(r"\]\(([^)]+)\)",f.read_text("utf8")))
print("Verified project links")

