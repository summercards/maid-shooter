from pathlib import Path
import re
root=Path(r"I:/工作项目/女仆射击/live2d")
readme=root/"README.md"
text=readme.read_text("utf8")
was="[当前 Blender 母版 v024](live2d_reference_puppet_v024.blend)修整白色前后衬搭口并更新胸部回弹。打开后停在第 1 帧。"
now="[当前 Blender 母版 v025](live2d_reference_puppet_v025.blend)保留原白色前衬，调整后衬遮挡。打开后停在第 1 帧。"
if was in text:
    readme.write_text(text.replace(was,now,1),"utf8")
else:
    assert now in text
log=root/"制作记录/CHANGELOG.md"
s=log.read_text("utf8")
heading="# 女仆射击 Live2D 制作记录\n\n"
assert s.startswith(heading)
key="### 2026-12-04 · Live2D v025 白色前衬恢复与后衬遮挡"
if key not in s:
    block=key+"""

- [Blender v025](../live2d_reference_puppet_v025.blend)。恢复 v023 白色前衬的网格和轮廓，沿用 v024 的后衬内收与胸部回弹。
- [第 1、6 帧实渲](../制作过程/live2d_reference_20261202/v025/v025_rear_lining_comparison.png)与[循环预览](../制作过程/live2d_reference_20261202/v025/v025_loop.webp)。49 个时间采样确认前衬与 v023 一致，12 帧实渲中标记区域没有后衬露边。

"""
    log.write_text(heading+block+s[len(heading):],"utf8")
for f in (readme,log):
    assert all((f.parent/x).is_file() for x in re.findall(r"\]\(([^)]+)\)",f.read_text("utf8")))
print("Updated project links")

