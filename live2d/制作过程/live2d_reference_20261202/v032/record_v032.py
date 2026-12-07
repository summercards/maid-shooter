from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[2]
readme=root/"README.md"
change=root/"制作记录"/"CHANGELOG.md"
steps=readme.read_text("utf-8").splitlines()
steps[2]="- [当前 Blender 母版 v032](live2d_reference_puppet_v032.blend)从 v029 分支建立独立头部。打开后停在第 1 帧，右侧显示头部图集。"
steps[3]="- [1024 头部图集](live2d_head_atlas_v032.png)、[原 1024 角色图集 v023](live2d_reference_atlas_v023.png)和[分层 PSD v014](live2d_reference_import_v014.psd)位于当前目录。较早的 v003 Blender 与 PSD 也在目录中。"
readme.write_text("\n".join(steps)+"\n","utf-8")
entry="""
### 2026-12-04 · Live2D v032 独立头部

- [Blender v032](../live2d_reference_puppet_v032.blend)以 v029 为母版。按参考图对齐整头，将侧脸与耳朵、头顶与后发、前刘海、耳侧发束和蝴蝶结作为五个蒙皮面片，沿用原头部动作。
- [1024 独立头部图集](../live2d_head_atlas_v032.png)打包进工程，原 v023 图集通过 SHA-256 比对。使用原躯干贴图增加局部肩背前景遮挡。
- [替换前后实渲](../制作过程/live2d_reference_20261202/v032/V032_替换前后对照.png)和[逐帧实渲](../制作过程/live2d_reference_20261202/v032/V032_头部逐帧验收.png)。49 个时间采样的肩部遮挡深度及发片三角形方向通过检查，23 个原非头部物体的 UV 和求值顶点与 v029 一致。第 1 帧和第 13 帧的头部实渲一致。

"""
original=change.read_text("utf-8")
if "### 2026-12-04 · Live2D v032 独立头部" not in original:
    header,rest=original.split("\n",1)
    change.write_text(header+"\n"+entry+rest.lstrip("\n"),"utf-8")
