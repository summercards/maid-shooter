from pathlib import Path
import hashlib
import json
import bpy

root=Path(__file__).resolve().parent
sheet_file=root/"live2d_reference_atlas_v015.png"
layout=json.loads((root/"live2d_reference_atlas_v015.json").read_text("utf8"))
size,other=layout["size"]
assert size==other==1024 and len(layout["rectangles"])==32
assert hashlib.sha256(sheet_file.read_bytes()).hexdigest()==layout["atlas_sha256"]
scene=bpy.context.scene
assert scene.name.endswith("v014")
atlas=bpy.data.images.load(str(sheet_file),check_existing=False)
atlas.colorspace_settings.name="sRGB"
atlas.alpha_mode="STRAIGHT"
atlas.pack()
atlas.filepath="//"+sheet_file.name
assert hashlib.sha256(bytes(atlas.packed_file.data)).hexdigest()==layout["atlas_sha256"]

used=set()
before=set()
seen=set()
parts={obj.get("layer_id",obj.name):obj for obj in scene.objects if obj.type=="MESH"}
for ident,obj in parts.items():
    uv_layers=obj.data.uv_layers
    original=uv_layers.active
    coordinates=[tuple(item.uv) for item in original.data]
    node_count=0
    for material in obj.data.materials:
        if not material or not material.node_tree:
            continue
        tree=material.node_tree
        for sampler in [n for n in tree.nodes if n.type=="TEX_IMAGE" and n.image]:
            assert sampler not in seen
            seen.add(sampler)
            key=ident
            if ident=="pelvis":
                key={"左胯｜独立贴图":"pelvis_left","右胯｜独立贴图":"pelvis_right"}[sampler.name]
            elif ident.startswith("leg_") and sampler.name=="抬摆时的大腿原色贴图":
                key=ident+"_lift"
            assert key not in used
            used.add(key)
            tile=layout["rectangles"][key]
            old=sampler.image
            before.add(old)
            assert old.alpha_mode=="STRAIGHT" and old.colorspace_settings.name=="sRGB",old.name
            assert hashlib.sha256(bytes(old.packed_file.data)).hexdigest()==tile["source_sha256"],key
            w,h=tile["original_wh"]
            x0,y0,x1,y1=tile["expanded_box"]
            l,t,r,b=tile["rect"]
            sw,sh=tile["resampled_native_wh"]
            mapped=[]
            for u,v in coordinates:
                x=(u*w-x0)*sw/(x1-x0)
                y=((1-v)*h-y0)*sh/(y1-y0)
                if tile["clockwise"]:
                    x,y=sh-y,x
                x,y=x+l,y+t
                assert l+.5<=x<=r-.5 and t+.5<=y<=b-.5,(key,x,y,(l,t,r,b))
                mapped.extend((x/size,1-y/size))
            target=uv_layers.new(name="Atlas UV" if node_count==0 else "Atlas UV B",do_init=False)
            target.data.foreach_set("uv",mapped)
            if node_count==0:
                uv_layers.active=target
                target.active_render=True
            assert not sampler.inputs["Vector"].is_linked
            feed=tree.nodes.new("ShaderNodeUVMap")
            feed.name="Atlas UV · "+key
            feed.label="图集 UV · "+key
            feed.location=(sampler.location.x-235,sampler.location.y)
            feed.uv_map=target.name
            tree.links.new(feed.outputs["UV"],sampler.inputs["Vector"])
            sampler.image=atlas
            node_count+=1
        material["source_atlas"]=sheet_file.name
    assert node_count in (1,2),(ident,node_count)

assert used==set(layout["rectangles"])
for image in before:
    if image.users==0:
        bpy.data.images.remove(image)
scene["主贴图"]=sheet_file.name
scene["主贴图 SHA256"]=layout["atlas_sha256"]
scene["贴图图集子区"]=32
scene["贴图间隔（像素）"]=layout["minimum_between_contents_px"]
scene.name="Live2D｜背面射击循环 v015"
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v015.blend"),compress=True)
print(json.dumps({"objects":len(parts),"bound_texture_samplers":len(used),"file":bpy.data.filepath},ensure_ascii=True))

