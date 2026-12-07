from pathlib import Path
import re
p=Path(r"I:/工作项目/女仆射击/live2d")
read=p/"README.md"
s=read.read_text("utf8")
s=re.sub(r"(?m)^- \[当前 Blender 母版 v029\].*$","- [当前 Blender 母版 v030](live2d_reference_puppet_v030.blend)替换并对齐头顶、后发、刘海与耳侧。打开后停在第 1 帧。",s,count=1)
s=s.replace("[1024 贴图](live2d_reference_atlas_v023.png)","[1024 贴图](live2d_reference_atlas_v030.png)")
assert "live2d_reference_puppet_v030.blend" in s and "live2d_reference_atlas_v030.png" in s
read.write_text(s,"utf8")
log=p/"制作记录/CHANGELOG.md"
s=log.read_text("utf8")
heading="# 女仆射击 Live2D 制作记录\n\n"
assert s.startswith(heading)
entry="""### 2026-12-04 · Live2D v030 三块新发片

- [Blender v030](../live2d_reference_puppet_v030.blend)与[1024 图集](../live2d_reference_atlas_v030.png)。原下方发片槽对齐图 2 的头顶，原上方槽对齐图 4 的后发，图 3 的刘海和耳侧使用单独空位与蒙皮层。
- [更换前母版](../制作过程/live2d_reference_20261202/v030/v029_更换头发前母版.blend)和[头部实渲及单层对照](../制作过程/live2d_reference_20261202/v030/v030_hair_comparison.png)。使用原画发丝保留高光和透明空隙。49 个时间采样无发片翻面，整轮实渲差异限于头发区域。

"""
if entry.splitlines()[0] not in s:
    log.write_text(heading+entry+s[len(heading):],"utf8")
for f in (read,log):
    assert all((f.parent/link).is_file() for link in re.findall(r"\]\(([^)]+)\)",f.read_text("utf8")))
print("Verified project links")

