"""Link the master in the private scene copy, reopen, and compare the original camera, mount and contact landmarks."""
from pathlib import Path
import json,sys,bpy,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
P=Path(__file__).resolve().parents[1];D=P/'Review/Car';dest=D/'V107_Rosalia.blend'
base=P/'Stage01/Rosalia_Base.blend' if (P/'Stage01/Rosalia_Base.blend').is_file() else P/'Rosalia_Base.blend'
assert Path(bpy.data.filepath).resolve()==dest.resolve()
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene;old=s['CharacterRig'];src=json.loads((D/'V107_camera.json').read_text())
if 'RosaliaRig' not in s:
    with bpy.data.libraries.load(str(base),link=True,relative=True) as (a,b):
        assert 'Rosalia_Character' in a.collections;b.collections=['Rosalia_Character']
    lib=b.collections[0];s.collection.children.link(lib);bpy.context.view_layer.update()
    ch=lib.override_hierarchy_create(s,bpy.context.view_layer,do_fully_editable=True)
    if lib in list(s.collection.children):s.collection.children.unlink(lib)
    r=next(o for o in ch.all_objects if o.type=='ARMATURE');r.parent=old.parent;r.matrix_parent_inverse=old.matrix_parent_inverse.copy();r.matrix_basis=old.matrix_basis.copy()
    s['RosaliaRig']=r
    original=bpy.data.collections['Maid_Character']
    for o in original.all_objects:
        if o.type=='MESH':o.hide_render=True;o.hide_set(True)
    original.hide_render=True
    # The review copy has three labelled still poses. The driving property is local to the shot.
    drv=r.driver_add('["View"]').driver;drv.type='SCRIPTED';drv.expression='2 if frame == 88 else (1 if frame == 217 else 0)'
    for v,x in src.items():s.timeline_markers.new('Rosalia • '+v,frame=x['frame'])
    s.frame_set(1);bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
s=bpy.context.scene;r=s['RosaliaRig'];old=s['CharacterRig'];assert r.parent==old.parent
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
delta=lambda a,b:float(np.max(np.abs(np.array(a)-np.array(b))))
report={};parts=json.loads((P/'Art/slots.json').read_text())
anchors=json.loads((P/'Art/pivots.json').read_text())
def project(cam,p):
    z=world_to_camera_view(s,cam,p)
    return np.array([z.x*s.render.resolution_x,(1.-z.y)*s.render.resolution_y])
for v,entry in src.items():
    s.frame_set(entry['frame']);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();E=r.evaluated_get(dg);O=old.evaluated_get(dg);cam=s.camera.evaluated_get(dg)
    vis=[o for o in s.objects if o.type=='MESH' and o.get('part') and not o.hide_render and len(o.evaluated_get(dg).data.vertices)]
    assert all(o.data.library and Path(bpy.path.abspath(o.data.library.filepath)).resolve()==base.resolve() for o in vis)
    assert len(vis)==sum(t['view']==v for t in parts) and all(o['view']==v for o in vis)
    diff=delta(E.matrix_world,O.matrix_world);camdiff=delta(cam.matrix_world,entry['camera_matrix']);origdiff=delta(E.matrix_world,entry['world'])
    assert max(diff,camdiff,origdiff)<1e-6 and abs(cam.data.lens-entry['lens'])<1e-6
    res=report[v]=dict(frame=entry['frame'],rig=E.name,parent=r.parent.name,camera=cam.name,lens=cam.data.lens,instance_matrix_error=diff,camera_matrix_error=camdiff,transform_vs_original=origdiff,scale=list(r.scale),active_meshes=len(vis),library=vis[0].data.library.filepath,contacts={})
    for part in ('Shoe.L','Shoe.R','Bodice'):
        if part=='Bodice' and v=='B':continue
        t=next(t for t in parts if t['view']==v and t['name']==part)
        x,y,w,h=t['rect'];ob=next(o.evaluated_get(dg) for o in vis if o['part']==t['key'])
        # Part mask is an 8-bit grayscale source, using opaque white for truly visible
        # ink and mid-gray for hidden lap paint. Blender stores the first scanline at the bottom.
        png=P/t['source'].replace('.png','_mask.png');im=bpy.data.images.load(str(png),check_existing=False);im.colorspace_settings.name='Non-Color'
        raw=np.empty(w*h*4,'float32');im.pixels.foreach_get(raw);rr=raw.reshape(h,w,4)[::-1,:,0]
        iy,ix=np.where(rr>.98);ix=ix+x;iy=iy+y
        if part=='Bodice':
            target=anchors[v]['Bust.Lower'][0];choose=np.abs(ix-target)<34;ix,iy=ix[choose],iy[choose]
        lowest=int(iy.max());sx=float(np.median(ix[iy>=lowest-2]))+.5;sy=lowest+.5
        p=ob.matrix_world@Vector(((sx-953.04)/500,0,(889.245-sy)/500))
        refname=('Boot contact • '+('0' if part.endswith('L') else '1')) if part.startswith('Shoe') else ('V104 • Left idle • torso contact on roof' if v=='L' else 'Cab roof • chest contact shadow')
        node=s.objects[refname].evaluated_get(dg);center=node.matrix_world@(sum(map(Vector,node.bound_box),Vector())/8)
        a,b=project(cam,p),project(cam,center)
        res['contacts'][part]=dict(orthographic_px=[sx,sy],car_screen_px=a.round(3).tolist(),car_marker=refname,marker_screen_px=b.round(3).tolist(),delta_to_marker_center_px=(a-b).round(3).tolist(),marker_in_rig_BU=list(E.matrix_world.inverted()@center))
        bpy.data.images.remove(im)
    if '--measure-only' not in sys.argv:
        s.render.filepath=str(D/f'{v}_Rosalia.png')
        bpy.ops.render.render(write_still=True)
(D/'原位替换.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('MOUNT',[(v,r['active_meshes'],r['instance_matrix_error'],r['camera_matrix_error']) for v,r in report.items()])
