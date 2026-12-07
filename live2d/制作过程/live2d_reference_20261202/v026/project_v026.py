from pathlib import Path
import re
base=Path(r"I:/工作项目/女仆射击/live2d")
readme=base/"README.md"
old="[当前 Blender 母版 v025](live2d_reference_puppet_v025.blend)保留原白色前衬，调整后衬遮挡。打开后停在第 1 帧。"
new="[当前 Blender 母版 v026](live2d_reference_puppet_v026.blend)在抬裙阶段补齐白色后衬搭口。打开后停在第 6 帧。"
s=readme.read_text("utf8")
assert old in s or new in s
if old in s:
    readme.write_text(s.replace(old,new,1),"utf8")
path=base/"制作记录/CHANGELOG.md"
entry="""### 2026-12-04 · Live2D v026 白色后衬抬裙搭口

- [Blender v026](../live2d_reference_puppet_v026.blend)。对白色后衬左接边加局部骨骼蒙皮，在抬裙时接入前衬下方，第 6 帧覆盖参考图标记的缝隙。前衬保持 v025。
- [第 5、6、7 帧对照](../制作过程/live2d_reference_20261202/v026/v026_seam_comparison.png)与[循环预览](../制作过程/live2d_reference_20261202/v026/v026_loop.webp)。49 个采样无后衬翻面，首帧与循环返回帧实渲逐像素一致。

"""
s=path.read_text("utf8")
title="# 女仆射击 Live2D 制作记录\n\n"
assert s.startswith(title)
if entry.splitlines()[0] not in s:
    path.write_text(title+entry+s[len(title):],"utf8")
for f in (path,readme):
    assert all((f.parent/i).is_file() for i in re.findall(r"\]\(([^)]+)\)",f.read_text("utf8")))
print("Verified project links")

