from pathlib import Path
import re
root=Path(r"I:/工作项目/女仆射击/live2d")
readme=root/"README.md"
s=readme.read_text("utf8")
lines=s.splitlines(keepends=True)
hit=[i for i,line in enumerate(lines) if line.startswith("- [当前 Blender 母版 ")]
assert len(hit)==1
i=hit[0]
lines[i]="- [当前 Blender 母版 v029](live2d_reference_puppet_v029.blend)修正白色后衬第 5、7、8 帧的上沿搭口。打开后停在第 5 帧。\n"
readme.write_text("".join(lines),"utf8")
log=root/"制作记录/CHANGELOG.md"
s=log.read_text("utf8")
title="# 女仆射击 Live2D 制作记录\n\n"
assert s.startswith(title)
entry="""### 2026-12-04 · Live2D v029 白后衬上沿搭口

- [Blender v029](../live2d_reference_puppet_v029.blend)。基于 v028 打开现场保留用户 UV，仅微调后衬上沿两根骨骼，修合第 5、7、8 帧的空洞。
- [关键帧前后对照](../制作过程/live2d_reference_20261202/v029/v029_upper_join_comparison.png)。49 个时间采样和 25 张实渲确认，改动限于搭口上方，下缘网格和渲染保持一致。

"""
if entry.splitlines()[0] not in s:
    log.write_text(title+entry+s[len(title):],"utf8")
for f in (readme,log):
    assert all((f.parent/u).is_file() for u in re.findall(r"\]\(([^)]+)\)",f.read_text("utf8")))
print("Verified project links")

