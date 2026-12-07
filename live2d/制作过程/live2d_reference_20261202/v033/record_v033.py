from pathlib import Path
o=Path(__file__).resolve().parent
root=o.parents[2]
readme=root/"README.md"
lines=readme.read_text("utf-8").splitlines()
lines[2]="- [当前 Blender 母版 v033](live2d_reference_puppet_v033.blend)为独立头部增加刘海、耳侧发束和蝴蝶结的骨骼随动。打开后停在第 1 帧，右侧显示头部图集。"
lines[3]="- [1024 头部图集 v033](制作过程/live2d_reference_20261202/v033/live2d_head_atlas_v033.png)、[原 1024 图集 v023](live2d_reference_atlas_v023.png)、[头部图集 v032](live2d_head_atlas_v032.png)和[分层 PSD v014](live2d_reference_import_v014.psd)。"
readme.write_text("\n".join(lines)+"\n","utf-8")
changelog=root/"制作记录"/"CHANGELOG.md"
original=changelog.read_text("utf-8")
if "### 2026-12-04 · Live2D v033 刘海与发饰随动" not in original:
    heading,body=original.split("\n",1)
    entry="""
### 2026-12-04 · Live2D v033 刘海与发饰随动

- [Blender v033](../live2d_reference_puppet_v033.blend)沿用 v032 的 12 帧循环。新增 8 根蒙皮骨骼，刘海在第 4–5 帧先摆，耳侧发尾和缎带在第 6 帧附近达到峰值，第 8–9 帧回弹。
- [1024 头部图集 v033](../制作过程/live2d_reference_20261202/v033/live2d_head_atlas_v033.png)沿用 V032 UV，局部修复缎带摆动后会露出的底发。
- [循环预览](../制作过程/live2d_reference_20261202/v033/V033_发束开枪循环.webp)和[逐帧实渲](../制作过程/live2d_reference_20261202/v033/V033_头部逐帧验收.png)。49 个时间采样检查了遮挡深度和三角形方向，186 条原有骨骼曲线保持一致，首帧与返回帧的头部实渲一致。

"""
    changelog.write_text(heading+"\n"+entry+body.lstrip("\n"),"utf-8")
