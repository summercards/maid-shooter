from try_panels import *
atlas_width=1024
final=front_expansion(6.8)
# Add depth below the left outer pleat while retaining detail on each far-side fold.
left=np.clip((.48-np.arange(panel.shape[1])/(panel.shape[1]-1))/.48,0,1)[None,:,None]
final[ry:rv,rx:ru,:3]*=1-left*np.array([.12,.12,.105])
RGBA=Image.fromarray(np.round(final*255).astype(np.uint8),"RGBA")
target=project/"live2d_reference_atlas_v023.png"
assert not target.exists(),target
RGBA.save(target,optimize=True)
h0=np.round(atlas*255).astype(np.uint8)
h1=np.asarray(RGBA)
diff=np.any(h0!=h1,axis=2)
allowed=np.zeros_like(diff); allowed[area]=True; allowed[ry:rv,rx:ru]=True
assert not (diff&~allowed).any()
print("Atlas dimensions:",RGBA.size,"changed pixels inside two tiles:",int(diff.sum()))
meta={"rear_source":"skirt_parts_v017/white_back.png","source_asset_sha256":hashlib.sha256(white.read_bytes()).hexdigest(),
      "image_reference":"codex-clipboard-1c4972ae-3fd2-41e0-a5e3-aa8db9ed8f91.png",
      "size":[atlas_width,atlas_width],"atlas_changed_pixels":int(diff.sum()),"rear_slot":layout[rear]["rect"],
      "front_update_area":[19,857,87,945],
      "fit_scale":1.34,"fit_offset":[18,0],"fit_pivot":[771,196],"fit_inset_max":6.,
      "right_hip_vertices":{"1":.22,"2":.66,"3":1.,"4":.91,"5":.32},"right_hip_xy_delta":[-5.5,-.6],
      "right_hip_uv_delta_texels":[2.5,.15]}
(out/"alteration.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf8")

