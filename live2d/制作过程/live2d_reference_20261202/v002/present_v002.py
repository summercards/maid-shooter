"""Present the native Blender renders and the actual saved mesh UV projection."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "_pydeps"))

import numpy as np
from PIL import Image, ImageDraw, ImageFont

def open_image(name):
    with Image.open(ROOT / name) as raw:
        return raw.convert("RGBA")

rest = open_image("blender_rest.png")
pose = open_image("blender_joint_pose.png")
source = Image.open(ROOT.parent / "reference_chroma_key.png").convert("RGBA")
qa = json.loads((ROOT / "blender_qa_v002.json").read_text(encoding="utf-8"))
coords = json.loads((ROOT / "projected_mesh_v002.json").read_text(encoding="utf-8"))
source_px = np.asarray(source).astype(np.float32)
rest_px = np.asarray(rest).astype(np.float32)
ref_mask = source_px[:,:,3] >= 128
rest_mask = rest_px[:,:,3] >= 128
opaque = (source_px[:,:,3] > 252) & (rest_px[:,:,3] > 252)
rest_fit = {
    "rest_subject_IoU": float((ref_mask & rest_mask).sum() / (ref_mask | rest_mask).sum()),
    "opaque_RGB_MAE_255": float(np.abs(source_px[opaque,:3] - rest_px[opaque,:3]).mean()),
}
(ROOT / "rest_alignment_v002.json").write_text(json.dumps(rest_fit, indent=2), encoding="utf-8")
print(json.dumps(rest_fit, ensure_ascii=True))

font = lambda size: ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",size)
hero = "#343c48"
ink = "#eaeef5"
paper = "#1f242e"
crop = (455,52,1330,918)
render_size = (510,505)
board_size = (1102,603)
offsets = (28,564)
header_y, image_y = 17, 60

def faceplate(img, color):
    resized = img.crop(crop).resize(render_size, Image.Resampling.LANCZOS)
    panel = Image.new("RGBA",render_size,color)
    panel.alpha_composite(resized)
    return panel

def board(a, label_a, b, label_b):
    canvas = Image.new("RGB",board_size,paper)
    layout = ImageDraw.Draw(canvas)
    for x,img,label in zip(offsets,(a,b),(label_a,label_b)):
        layout.text((x,header_y),label, font=font(23),fill=ink)
        canvas.paste(img.convert("RGB"),(x,image_y))
    return canvas

rest_panel = faceplate(rest, hero)
pose_panel = faceplate(pose, hero)
animation_board = board(rest_panel, "第 1 帧 · 原姿势", pose_panel, "第 31 帧 · 屈肘、屈膝")
animation_board.save(ROOT / "blender_preview_v002.png", optimize=True)

mesh_background = Image.blend(rest_panel,Image.new("RGBA",render_size,"#1b2330"), .61)
drawing = ImageDraw.Draw(mesh_background)
groups = [
    (("leg_left","sock_left","shoe_left"), "#64d9ee"),
    (("leg_right","sock_right","shoe_right"), "#85e7af"),
    (("arm_near","hand_near"), "#ffd083"),
    (("torso","neck"), "#78aafa"),
    (("skirt_front","skirt_edge","skirt_bow"), "#f2a4d6"),
    (("hair_front","hair_back","hair_bow"), "#b4a5ff"),
    (("gun",), "#c0d5e7"),
]
sx = render_size[0] / (crop[2]-crop[0])
sy = render_size[1] / (crop[3]-crop[1])
def view(vertex):
    return ((vertex[0]-crop[0])*sx, (vertex[1]-crop[1])*sy)
stitched = qa["parts_data"]
for names, color in groups:
    for part in names:
        verts = [view(v) for v in coords[part]]
        for a,b in stitched[part]["edges"]:
            drawing.line([verts[a],verts[b]],fill=color,width=1)
        for x,y in verts:
            drawing.ellipse((x-1.2,y-1.2,x+1.2,y+1.2), fill=color)
topology_board = board(rest_panel, "Blender 原姿势", mesh_background, "连续轮廓网格 · 实际顶点")
ImageDraw.Draw(topology_board).text((565,573),f'{qa["parts"]} 个连续面片 / 共 {qa["vertices"]} 个顶点',
                                  font=font(17),fill="#c1cad9")
topology_board.save(ROOT / "whole_artmesh_v002.png", optimize=True)

frames = sorted((ROOT / "flipbook").glob("frame_*.png"))
if frames:
    gallery = []
    width, height = rest.size
    image_box = (480,68,1313,908)
    for path in frames:
        with Image.open(path) as rgba:
            fw,fh = rgba.size
            scaled_bounds = tuple(round(p * s) for p,s in zip(image_box,(fw/width,fh/height,fw/width,fh/height)))
            sprite = rgba.convert("RGBA").crop(scaled_bounds).resize((560,564),Image.Resampling.LANCZOS)
        background = Image.new("RGBA", sprite.size, hero)
        background.alpha_composite(sprite)
        gallery.append(background.convert("RGB"))
    gallery[0].save(ROOT / "skinning_loop_v002.webp", save_all=True, append_images=gallery[1:],
                   loop=0, duration=125, quality=87, method=5)

