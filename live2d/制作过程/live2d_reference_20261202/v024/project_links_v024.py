import re
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
change=root/"制作记录/CHANGELOG.md"
s=change.read_text("utf8")
h="# 女仆射击 Live2D 制作记录\n\n"
assert s.startswith(h)
if "### 2026-12-04 · Live2D v024 白衬搭口与胸部回弹" not in s:
    entry="""### 2026-12-04 · Live2D v024 白衬搭口与胸部回弹

- [Blender v024](../live2d_reference_puppet_v024.blend)。重整画面左侧的白衬搭口。后衬收进前衬之后，前衬下缘折回大腿侧，腿间保留后衬。胸部沿用 bust 蒙皮骨，补主回弹和衰减回摆。
- [实渲对比](../制作过程/live2d_reference_20261202/v024/v024_lining_comparison.png)与[循环预览](../制作过程/live2d_reference_20261202/v024/v024_animation_loop.webp)。49 个采样姿势无翻面，首帧与循环返回帧逐像素一致。除 bust 的 3 条曲线外，原动作曲线一致。

"""
    change.write_text(h+entry+s[len(h):],"utf8")
readme=root/"README.md"
s=readme.read_text("utf8")
if "live2d_reference_puppet_v024.blend" not in s:
    old="[当前 Blender 母版 v023](live2d_reference_puppet_v023.blend)包含白色前后衬和腿根接缝修复。打开后停在第 1 帧。"
    new="[当前 Blender 母版 v024](live2d_reference_puppet_v024.blend)修整白色前后衬搭口并更新胸部回弹。打开后停在第 1 帧。"
    assert old in s
    readme.write_text(s.replace(old,new,1),"utf8")
for page in (readme,change):
    assert all((page.parent/link).is_file() for link in re.findall(r"\]\(([^)]+)\)",page.read_text("utf8")))
print("Project links verified")

