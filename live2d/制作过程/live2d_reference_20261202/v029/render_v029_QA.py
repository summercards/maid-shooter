from project_layers import *
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parent
state=json.loads((out/"actual_pose_v029.json").read_text("utf8"))
plan=json.loads((out/"upper_stitch_v029.json").read_text("utf8"))
marks=json.loads((out/"registered_marks.json").read_text("utf8"))
raw_uv=json.loads((out/"uv_difference_from_disk.json").read_text("utf8"))["live_uv"]["skirt_lace_back_join"][0]
uv={i:[1024*u,1024*(1-v)] for i,(u,v) in raw_uv}
topo=json.loads((out.parent/"v027/blend_projection_v027.json").read_text("utf8"))["tri"]
mesh["join"]={"uv":[uv[i] for i in range(len(uv))],"triangles":topo}
orig=np.array(state["old"])
new=np.array(state["new"])
before=out/"before";after=out/"renders"
def im(folder,i,stem):
    return Image.open(folder/f"{stem}_{i:02d}.png").convert("RGBA")
def rgb(image):
    b=Image.new("RGBA",image.size,(60,63,67,255));b.alpha_composite(image)
    return b.convert("RGB")
report=[]
for f,q in plan["test_holes"].items():
    if not q:
        continue
    i=int(round((float(f)-1)*4))
    pts=np.asarray(q,int)
    mask=raster("join",new[i,:,:2])[...,3]
    hits=mask[pts[:,1]-roi[1],pts[:,0]-roi[0]]
    assert hits.min()>.61,(f,len(pts),hits.min())
    report.append([float(f),len(pts),float(hits.min())])
pixel_stats=[]
for i in range(2,27):
    frame=i/2
    index=(i-2)*2
    a=np.asarray(im(before,i,"base"),dtype=int)
    b=np.asarray(im(after,i,"f"),dtype=int)
    delta=np.max(np.abs(a-b),axis=2)
    rows,cols=np.nonzero(delta)
    if len(rows):
        geometry=orig[index,4:6,:2]
        y=np.interp(cols+.5,geometry[:,0],geometry[:,1])
        assert np.all(rows<=y+1.5),(frame,rows.max(),y.max(),float(np.max(rows-y)))
        assert cols.min()>614 and cols.max()<750,(frame,cols.min(),cols.max())
    pixel_stats.append([frame,int((delta>0).sum()),int((delta>8).sum())])
    if frame in (5,7,8):
        pts=np.load(out/f"hole_pixels_{int(frame)}.npy")
        changed=(delta[pts[:,1],pts[:,0]]>8)
        assert changed.mean()>.94,(frame,changed.mean())
assert np.array_equal(np.asarray(im(after,2,"f")),np.asarray(im(after,26,"f")))
check={"model_frames":49,"render_samples":25,"checked_upper_holes":sum(n for _,n,_ in report),
       "remaining_gaps":0,"visible_changes_below_patch_midline":0,
       "frame1_return_pixel_identical":True,"marked_frames":[5,7,8],"per_frame_render_changes":pixel_stats}
(out/"render_v029_QA.json").write_text(json.dumps(check,indent=2),"utf8")
print(json.dumps(check))
font=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",18)
small=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",16)
width,height=330,240
sheet=Image.new("RGB",(width*3+24,height*2+108),(31,33,37))
draw=ImageDraw.Draw(sheet)
draw.text((12,8),"后衬上方搭口 · v028 现场与 v029",font=font,fill="#f0f2f6")
for i,f in enumerate((5,7,8)):
    x0,y0,x1,y1=marks[str(f)]["box"]
    cx=(x0+x1)//2; cy=(y0+y1)//2
    cut=(cx-40,cy-28,cx+38,cy+30)
    for j,source in enumerate((im(before,2*f,"base"),im(after,2*f,"f"))):
        p=rgb(source).crop(cut)
        p=p.resize((width-6,height),Image.Resampling.LANCZOS)
        x,y=8+i*(width+4),39+j*(height+33)
        sheet.paste(p,(x,y))
        if not j:
            scale_x=p.width/(cut[2]-cut[0])
            scale_y=p.height/(cut[3]-cut[1])
            draw.rectangle((x+(x0-cut[0])*scale_x,y+(y0-cut[1])*scale_y,x+(x1-cut[0])*scale_x,y+(y1-cut[1])*scale_y),outline="#3ee676",width=2)
        draw.text((x,y+height+4),f"{'修正后' if j else '修正前'} · 第 {f} 帧",font=small,fill="#e1e6ed")
sheet.save(out/"v029_upper_join_comparison.png",optimize=True)

