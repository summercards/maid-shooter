from pathlib import Path
import re
root=Path(r"I:/工作项目/女仆射击/live2d")
read=root/"README.md"
s=read.read_text("utf8")
old="[当前 Blender 母版 v027](live2d_reference_puppet_v027.blend)重做白色后衬全循环搭口。打开后停在第 5 帧。"
new="[当前 Blender 母版 v028](live2d_reference_puppet_v028.blend)更新白色后衬接边 UV，让褶边朝下。打开后停在第 6 帧。"
assert old in s or new in s
if old in s:read.write_text(s.replace(old,new,1),"utf8")
log=root/"制作记录/CHANGELOG.md"
s=log.read_text("utf8")
title="# 女仆射击 Live2D 制作记录\n\n"
assert s.startswith(title)
entry="""### 2026-12-04 · Live2D v028 白后衬接边 UV

- [Blender v028](../live2d_reference_puppet_v028.blend)。只修改后衬接边的 UV，取用原图集的波浪下缘，保持褶皱朝下。49 个时间采样确认模型和动画一致，接边样本无漏缝。
- [UV 展开对照](../制作过程/live2d_reference_20261202/v028/v028_uv_layout.png)、[接边单层和合成实渲](../制作过程/live2d_reference_20261202/v028/v028_hem_comparison.png)与[循环预览](../制作过程/live2d_reference_20261202/v028/v028_loop.webp)。

"""
if entry.splitlines()[0] not in s:
    log.write_text(title+entry+s[len(title):],"utf8")
for p in (read,log):
    assert all((p.parent/u).is_file() for u in re.findall(r"\]\(([^)]+)\)",p.read_text("utf8")))
print("Verified project links")

