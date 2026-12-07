from pathlib import Path
p=Path(__file__).with_name("prepare_v034.py")
s=p.read_text("utf-8")
a=s.index('    "skirt_bow":("腰后蝴蝶结_重绘原稿.png"')
b=s.index('\n}',a)
s=s[:a]+'''    "skirt_bow":("腰后蝴蝶结_右下垂带.png",[
    ((38,473),(727,187)),((225,366),(746,177)),((460,304),(780,163)),
    ((626,326),(800,168)),((761,173),(812,151.5)),((847,230),(826,162)),
    ((1054,462),(850,193)),((1072,501),(855,195)),
    ((1001,510),(847,196)),((1244,456),(877,189)),((1505,445),(899,191)),
    ((1720,517),(921,203)),((1770,611),(932,219)),((1670,775),(925,232)),
    ((1543,756),(911,232)),((1452,738),(906,226)),((1335,765),(893,232)),
    ((1218,655),(872,218)),((1115,616),(861,212)),((1072,554),(855,202)),
    ])'''+s[b:]
marker='atlas.save(o/"live2d_parts_atlas_v034.png",optimize=True)'
appendix='''
# Remove isolated pixels that belonged to the neighboring components, without
# rescaling the original, unaffected pixels in those atlas tiles.
for role,location,erase in (
    ("torso",(516,264),[(1046,296.5),(1062,301),(1064.5,305.3),(1061.6,307),
                        (1045,303.1),(1043,298)]),
    ("hand_far",(736,264),[(1206,263),(1223.5,266.8),(1231,268),
                           (1232.5,271),(1229,277),(1230,285),(1228,303),(1206,303)]),
):
    asset=data[role]
    coords=np.array([[(u*1024,(1-v)*1024) for u,v in f] for ids,f in asset["faces"]]).reshape(-1,2)
    points=np.array([v["screen"][:2] for v in asset["vertices"]])
    world=np.array([points[i] for ids,_ in asset["faces"] for i in ids])
    affine=np.linalg.lstsq(np.column_stack((world,np.ones(len(world)))),coords,rcond=None)[0]
    lo=np.floor(coords.min(0)).astype(int)-2
    hi=np.ceil(coords.max(0)).astype(int)+2
    crop=np.uint8(np.clip(base_atlas[lo[1]:hi[1],lo[0]:hi[0]]*255+.5,0,255))
    boundary=(np.c_[erase,np.ones(len(erase))]@affine)-lo
    size=crop.shape[:2]
    high=np.zeros((size[0]*8,size[1]*8),np.uint8)
    cv2.fillPoly(high,[np.rint(boundary*8-.5).astype(np.int32)],255)
    opacity=cv2.resize(high,(size[1],size[0]),interpolation=cv2.INTER_AREA)/255.
    crop[...,3]=np.uint8(np.rint(crop[...,3]*(1-opacity)))
    atlas.paste(Image.fromarray(crop,"RGBA"),location)
    layout[role]={"tile":[*location,location[0]+size[1],location[1]+size[0]],
                  "source_origin":lo.tolist()}
'''
s=s.replace(marker,appendix+"\n"+marker)
p.write_text(s,"utf-8")

p=Path(__file__).with_name("build_v034.py")
s=p.read_text("utf-8")
s=s.replace("m=w=scene.render.resolution_x","w=scene.render.resolution_x")
s=s.replace("def build_sheet(role,vertices,polys,weights):",'''
for role,label in (("torso","腋下清边"),("hand_far","远手握持边缘")):
    obj=objects[role]
    original=obj.data.uv_layers.active
    uu,vv=layout[role]["source_origin"]
    ii,jj,_,_=layout[role]["tile"]
    shift=Vector(((ii-uu)/1024,(vv-jj)/1024))
    uvs=[(p.uv+shift)[:] for p in original.data]
    cleaned=obj.data.uv_layers.new(name="V034 原位清边",do_init=False)
    cleaned.data.foreach_set("uv",[c for uv in uvs for c in uv])
    cleaned.active_render=True
    obj.data.uv_layers.active=cleaned
    obj.data.materials[0]=wrap_material(obj.data.materials[0],cleaned.name,label)

def build_sheet(role,vertices,polys,weights):''')
s=s.replace(' ("waist_bow_streamer","waist_bow_knot",(862,192),(882,169),"腰结｜上飘带中段",\n  [0,.3,1.75,4.1,7.5,6.25,1.35,-3.6,-4.0,-.7,.35,0,0]),\n ("waist_bow_streamer_tip","waist_bow_streamer",(882,171),(855,148),"腰结｜上飘带末梢",\n  [0,0,.4,2.0,5.4,8.4,4.9,-1.4,-5.65,-2.1,.6,0,0]),',''' ("waist_bow_drop","waist_bow_knot",(858,197),(878,216),"腰结｜下垂带中段",
  [0,0,-.5,-1.5,-2.9,-3.7,-3.15,-2.0,-.7,-.25,-.1,0,0]),
 ("waist_bow_drop_tip","waist_bow_drop",(879,217),(902,231),"腰结｜下垂带末梢",
  [0,0,-.1,-.45,-1.5,-2.8,-3.3,-2.25,-1.0,-.4,-.1,0,0]),''')
a=s.index('    up=ease(',s.index('def bow_weights'));b=s.index('    values["waist_bow_knot"]',a)
s=s[:a]+'''    guide=196.0+max(0,x-858.)*.57
    drop=ease(855,874,x)*(1-ease(903,920,x))*ease(guide-1.,guide+10.,y)
    left=1-ease(814,853,x)
    tip=1-ease(755,813,x)
    right=ease(862,921,x)*(1-drop)
    distal=ease(872,902,x)*.94
    values={"waist_bow_left":left*(1-tip),"waist_bow_left_tip":left*tip,
            "waist_bow_right":right,
            "waist_bow_drop":drop*(1-distal),"waist_bow_drop_tip":drop*distal}
'''+s[b:]
s=s.replace('左右结耳和上飘带保留独立惯性','左右结耳和右下垂带保留独立惯性')
p.write_text(s,"utf-8")

p=Path(__file__).with_name("qa_v034.py")
s=p.read_text("utf-8").replace('if k not in changed}', 'if k not in (*changed,"torso","hand_far")}')
s=s.replace('    assert obj_count if False else True\n','')
s=s.replace('"waist_bow_streamer_tip"', '"waist_bow_drop_tip"')
p.write_text(s,"utf-8")
