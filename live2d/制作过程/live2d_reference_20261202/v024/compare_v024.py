from plan_projection_v024 import np, Path, Image, ImageDraw, ImageFont, out
import json
old=out.parent/"v023/renders"
new=out/"renders"
fonts=Path(r"C:/Windows/Fonts/msyh.ttc")
font=ImageFont.truetype(str(fonts),17)
small=ImageFont.truetype(str(fonts),14)
sz=(419,278)
bbox=(604,184,1061,413)
bg=(60,62,66,255)
sheet=Image.new("RGB",(3*sz[0],2*(sz[1]+27)+39),(30,33,38))
d=ImageDraw.Draw(sheet)
d.text((10,10),"白衬裙搭口 · Blender 实渲对照",font=font,fill="#f4f6f9")
def frame(dir,f,pattern="frame_%02d.png"):
    return Image.open(dir/(pattern%f)).convert("RGBA")
def base_image(im):
    b=Image.new("RGBA",im.size,bg)
    b.alpha_composite(im)
    return b.convert("RGB")
for j,(p,label) in enumerate(((old,"v023"),(new,"v024"))):
    for i,f in enumerate((1,6,9)):
        x,y=i*sz[0]+8,j*(sz[1]+27)+36
        im=base_image(frame(p,f).crop(bbox))
        im=im.resize((sz[0]-16,round(im.height*(sz[0]-16)/im.width)),Image.Resampling.LANCZOS)
        sheet.paste(im,(x,y))
        crop=base_image(frame(p,f).crop((622,250,720,363))).resize((84,97),Image.Resampling.LANCZOS)
        sheet.paste(crop,(x+8,y+im.height+5))
        d.text((x+103,y+im.height+8),f"{label} · 第 {f} 帧",font=small,fill="#dde2e9")
sheet.save(out/"v024_lining_comparison.png",optimize=True)
frames=[]
for f in range(1,13):
    frames.append(base_image(frame(new,f).resize((1000,563),Image.Resampling.LANCZOS)))
frames[0].save(out/"v024_animation_loop.webp",save_all=True,append_images=frames[1:],duration=[42,41]*6,loop=0,quality=86,method=5)
assert np.array_equal(np.asarray(frame(new,1)),np.asarray(frame(new,13))),"loop return frame mismatch"
rear_scores={}
for f in (1,5,6,8,9,12):
    diff=np.abs(np.asarray(frame(new,f),dtype=int)-np.asarray(frame(new,f,"without_rear_%02d.png"),dtype=int))
    color_change=np.max(diff,axis=2)>3
    # Nearly all visible rear cloth must be on the inner side of the left overlap.
    outer_fore_edge=int(color_change[246:350,594:668].sum())
    center=int(color_change[343:382,750:833].sum())
    rear_scores[f]={"rear_pixels_near_left_overlap":outer_fore_edge,"rear_pixels_in_center_gap":center,
                    "rear_pixels_total":int(color_change.sum())}
(out/"render_qa_v024.json").write_text(json.dumps(rear_scores,indent=2),"utf8")
print(rear_scores)


