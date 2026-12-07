from project_layers import *
base=np.load(out/"evaluated_join.npz")
data=json.loads((out/"render_v026_QA.json").read_text())
marks=np.asarray(json.loads((out/"annotation_registered.json").read_text())["mark"])
f=6
x=np.rint(marks[:,0]+4-roi[0]).astype(int)
y=np.rint(marks[:,1]-3-roi[1]).astype(int)
key="skirt_lace_back"
_,a=compose(f)
_,b=compose(f,pos={key:base["new"][(f-1)*4,:,:2]})
near=("skirt_lace","skirt_lace_back","leg_left","leg_right","pelvis")
sample_mask=lambda layer:np.maximum.reduce([layer[n][y,x,3] for n in near])>.6
old,new=sample_mask(a),sample_mask(b)
assert 0<new.size and not new[~old].size==0
assert np.all(new),(int(new.sum()),len(new))
for f,n,bounds in data["changes_by_frame"]:
    if n:
        x1,y1,x2,y2=bounds
        assert 615<=x1<=x2<=758 and 218<=y1<=y2<=315,(f,bounds)
data.update({"aligned_mark_frame":6,"old_gap_samples":int((~old).sum()),"remaining_gap_samples":int((~new).sum()),
             "original_render_at_frame1":data["changes_by_frame"][0][1]==0,
             "render_changes_only_near_rear_join":True})
(out/"render_v026_QA.json").write_text(json.dumps(data,indent=2),"utf8")
print(json.dumps({k:data[k] for k in ("aligned_mark_frame","old_gap_samples","remaining_gap_samples",
                                      "original_render_at_frame1","render_changes_only_near_rear_join")}))

