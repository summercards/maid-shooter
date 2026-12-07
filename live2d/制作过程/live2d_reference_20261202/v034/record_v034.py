from pathlib import Path
from PIL import Image
o=Path(__file__).resolve().parent
root=o.parents[2]
readme=root/"README.md"
lines=readme.read_text("utf-8").splitlines()
lines[2]="- [当前 Blender 母版 v034](live2d_reference_puppet_v034.blend)精修手臂边缘、重绘完整枪械轮廓，并为腰后蝴蝶结制作右下垂带。打开后停在第 1 帧。"
lines[3]="- [1024 部件图集 v034](制作过程/live2d_reference_20261202/v034/live2d_parts_atlas_v034.png)、[原角色图集 v023](live2d_reference_atlas_v023.png)和[头部图集 v033](制作过程/live2d_reference_20261202/v033/live2d_head_atlas_v033.png)都已打包进工程。"
readme.write_text("\n".join(lines)+"\n","utf-8")
changelog=root/"制作记录"/"CHANGELOG.md"
orig=changelog.read_text("utf-8")
if "### 2026-12-04 · Live2D v034 手臂、腰结与枪械" not in orig:
    first,rest=orig.split("\n",1)
    entry="""
### 2026-12-04 · Live2D v034 手臂、腰结与枪械

- [Blender v034](../live2d_reference_puppet_v034.blend)清理肩顶、上臂外缘、肘下和腋下的毛边及残色，重绘枪械贴图并复用原手部绑定。腰后蝴蝶结重绘为右下垂带，使用六根骨骼蒙皮，结心随骨盆移动。
- [修整前后实渲](../制作过程/live2d_reference_20261202/v034/V034_修整前后对照.png)、[逐帧验收](../制作过程/live2d_reference_20261202/v034/V034_逐帧验收.png)与[循环预览](../制作过程/live2d_reference_20261202/v034/V034_循环预览.webp)。13 张实渲覆盖 12 帧循环及返回帧，49 次采样检查腰结翻面，首帧与返回帧逐像素相同。

"""
    changelog.write_text(first+"\n"+entry+rest.lstrip("\n"),"utf-8")

crop=(609,50,1370,460)
frames=[]
for f in range(1,13):
    src=Image.open(o/"验收实渲"/f"whole_{f:02d}.png").convert("RGBA").crop(crop)
    bg=Image.new("RGBA",src.size,(63,66,71,255));bg.alpha_composite(src)
    frames.append(bg.convert("RGB"))
dur=[round((i+1)*1000/24)-round(i*1000/24) for i in range(12)]
frames[0].save(o/"V034_循环预览.webp",save_all=True,append_images=frames[1:],duration=dur,loop=0,quality=94,method=5)
