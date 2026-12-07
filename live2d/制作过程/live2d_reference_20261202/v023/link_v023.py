from pathlib import Path
import re
root=Path(r"I:/工作项目/女仆射击/live2d")
docs=root/"制作记录"
path=docs/"CHANGELOG.md"
text=path.read_text("utf8")
if "### 2026-12-04 · Live2D v023 前后白衬与腿根接缝" not in text:
    addition="""### 2026-12-04 · Live2D v023 前后白衬与腿根接缝

- [Blender 母版](../live2d_reference_puppet_v023.blend)与[1024 图集](../live2d_reference_atlas_v023.png)。使用图 3 对应的高清透明源图重新布置后衬，修复前衬左侧搭口，并调整右侧大腿根部 5 个顶点及相应 UV。四层裙片沿用骨骼蒙皮。
- [第 1、6、9 帧对比](../制作过程/live2d_reference_20261202/v023/white_lining_v023_comparison.png)与[循环预览](../制作过程/live2d_reference_20261202/v023/white_lining_v023_loop.webp)。49 个动画样本无翻面，首帧与循环返回帧逐像素一致。

"""
    heading="# 女仆射击 Live2D 制作记录\n\n"
    assert text.startswith(heading)
    path.write_text(heading+addition+text[len(heading):],"utf8")
readme=root/"README.md"
old=readme.read_text("utf8")
if "live2d_reference_puppet_v023.blend" not in old:
    old=old.replace("[当前 Blender 母版 v022](live2d_reference_puppet_v022.blend)包含裙骨、补帧动画和图集。打开后停在第 6 帧。",
        "[当前 Blender 母版 v023](live2d_reference_puppet_v023.blend)包含白色前后衬和腿根接缝修复。打开后停在第 1 帧。")
    old=old.replace("[1024 贴图](live2d_reference_atlas_v018.png)","[1024 贴图](live2d_reference_atlas_v023.png)")
    readme.write_text(old,"utf8")
for file in (readme,path):
    links=re.findall(r"\]\(([^)]+)\)",file.read_text("utf8"))
    assert all((file.parent/link).is_file() for link in links),file
print("README and changelog links verified")

