from pathlib import Path

root=Path(__file__).resolve().parent
p=root/"assemble_v007.py"
s=p.read_text(encoding="utf-8-sig")
s=s.replace('old_order = baseline["layers"]', '''old_order = [r for r in baseline["layers"] if r["id"]!="pelvis"]
pelvis = next(r for r in baseline["layers"] if r["id"]=="pelvis")
old_order.insert(next(i for i,r in enumerate(old_order) if r["id"]=="leg_left"),pelvis)''')
p.write_text(s,encoding="utf8")
p=root/"stage_v007.py"
s=p.read_text(encoding="utf-8-sig")
s=s.replace('"pelvis": parts["pelvis"].location.z', '"pelvis": .018')
s=s.replace('红后裙〈白后衬〈双腿／腰臀〈白前衬〈红前裙〈右侧包边', '红后裙〈白后衬〈腰臀底片／双腿〈白前衬〈红前裙〈右侧包边')
s=s.replace('((802, 331), (803, 410), "skirt_back",', '((792, 332), (799, 410), "skirt_back",')
p.write_text(s,encoding="utf8")
p=root/"inspect_v007.py"
s=p.read_text(encoding="utf-8-sig")
s=s.replace('    motion={}','    motion={}\n    normalization={}').replace('    d0 = np.array(rig.pose.bones["pelvis"].matrix)', '    d0 = rig.pose.bones["pelvis"].matrix.copy()')
s=s.replace('            sections={n:extent(', '''            now=rig.pose.bones["pelvis"].matrix.copy() @ d0.inverted()
            scale=np.array(((.01,0,0),(0,-.01,9.41),(0,0,1)))
            planar=np.array(((now[0][0],now[0][1],now[0][3]),(now[1][0],now[1][1],now[1][3]),(0,0,1)))
            normalization[str(frame)]=(np.linalg.inv(scale) @ planar @ scale).tolist()
            sections={n:extent(''')
s=s.replace('"inversions":failures,"per_frame_pelvis_relative_extents_px":motion}', '"inversions":failures,"per_frame_pelvis_relative_extents_px":motion, "from_rest_image_affine":normalization}')
s=s.replace('if args.render:', '''if args.mode=="final":
    assert len(objects)==27 and len(rig.data.bones)==47
    depth_order=("skirt_back","skirt_lace_back","pelvis","leg_right","skirt_lace","skirt_front","skirt_edge")
    actual_depths=[objects[n].location.z for n in depth_order]
    assert actual_depths==sorted(set(actual_depths))
    for label,item in report["poses"].items():
        assert not item["inversions"] and item["foot_max_px"] < 0.001 and item["seam_max_px"] < 0.001
        assert report["body_error_px"][label]["max"]<0.001
    fire_review=report["poses"]["fire"]
    assert fire_review["contact_max_px"]<1.0 and fire_review["frame_12_skirt_error_px"]<0.001
    assert fire_review["per_frame_pelvis_relative_extents_px"]["5"]["skirt_back_gap"][3]>15
    assert all(len(o.modifiers)==1 and o.modifiers[0].type=="ARMATURE" for o in objects.values())
    for obj in objects.values():
        tex=next(n.image for n in obj.active_material.node_tree.nodes if n.type=="TEX_IMAGE")
        assert tex.packed_file
if args.render:''')
p.write_text(s,encoding="utf8")
