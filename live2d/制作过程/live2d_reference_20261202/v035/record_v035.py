from pathlib import Path
o=Path(__file__).resolve().parent
root=o.parents[2]
p=root/"README.md"
lines=p.read_text("utf-8").splitlines()
lines[2]="- [当前 Blender 母版 v035](live2d_reference_puppet_v035.blend)清理腰结与后发之间的肩背残边。打开后停在第 6 帧，方便核对。"
lines[3]="- [1024 部件图集 v035](制作过程/live2d_reference_20261202/v035/live2d_parts_atlas_v035.png)、[原角色图集 v023](live2d_reference_atlas_v023.png)和[头部图集 v033](制作过程/live2d_reference_20261202/v033/live2d_head_atlas_v033.png)都已打包进工程。"
p.write_text("\n".join(lines)+"\n","utf-8")
p=root/"制作记录"/"CHANGELOG.md"
body=p.read_text("utf-8")
if "### 2026-12-04 · Live2D v035 肩背轮廓清理" not in body:
    first,rest=body.split("\n",1)
    new="""
### 2026-12-04 · Live2D v035 肩背轮廓清理

- [Blender v035](../live2d_reference_puppet_v035.blend)以第 6 帧核对红框位置，在躯干图层局部清除突出到肩背轮廓外的浅色残边。
- [实渲前后对照](../制作过程/live2d_reference_20261202/v035/V035_肩背修整前后.png)与[逐帧验收](../制作过程/live2d_reference_20261202/v035/V035_逐帧验收.png)。49 个采样中网格、UV 和骨骼动作与 v034 一致。首帧和返回帧实渲一致。

"""
    p.write_text(first+"\n"+new+rest.lstrip("\n"),"utf-8")
