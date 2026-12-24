"""Author the ten local Actions against one linked, unmodified Rosalia armature."""
import sys,bpy
from pathlib import Path
P=Path(__file__).resolve().parents[2];sys.path.insert(0,str(P/'Stage02/Tools'))
from motion import clips,sample
bundle=P/'Stage02' if (P/'Stage02/Rosalia_Base.blend').is_file() else P
for nm in sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else clips:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.name=nm;db=bpy.data;N=clips[nm]
    bpy.context.preferences.filepaths.save_version=0
    with db.libraries.load(str(bundle/'Rosalia_Base.blend'),link=True) as (a,b):b.collections=['Rosalia_Character','Rosalia_Review']
    col,rev=b.collections
    s.collection.children.link(col);s.collection.children.link(rev);bpy.context.view_layer.update()
    ch=col.override_hierarchy_create(s,bpy.context.view_layer,do_fully_editable=True)
    if col in list(s.collection.children):s.collection.children.unlink(col)
    r=next(o for o in ch.all_objects if o.type=='ARMATURE');s['CharacterRig']=r;s.camera=next(o for o in rev.all_objects if o.type=='CAMERA')
    for n in ['FX.Flash','FX.Case','MaterialFrame']:assert n in r.pose.bones,n
    s.unit_settings.system='METRIC';s.render.resolution_x=1672;s.render.resolution_y=941;s.render.resolution_percentage=100
    s.render.engine='BLENDER_EEVEE';s.render.fps=24;s.render.fps_base=1;s.render.film_transparent=True
    s.eevee.taa_render_samples=8;s.render.filter_size=.62;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.view_settings.view_transform='Standard';s.view_settings.look='None';s.world=db.worlds.new('Rosalia review')
    s.frame_start=1;s.frame_end=N;s.render.filepath=('//../Review/' if bundle!=P else '//../Stage02/Review/')+nm+'_'
    a=db.actions.new(nm);r.animation_data_create();r.animation_data.action=a
    frames=[sample(nm,f) for f in range(1,N+1)]
    # Keep editable keys only on active channels, plus neutral anchors for the shared event channels.
    for bone in sorted(set(n for p,*_ in frames for n in p)):
        pb=r.pose.bones[bone]
        for i in range(3):
            vals=[p.get(bone,(0,0,0,0))[i] for p,*_ in frames]
            if max(map(abs,vals))<1e-10:continue
            for f,val in enumerate(vals,1):
                attr='rotation_euler' if i==2 else 'location';axis=2 if i==2 else i
                getattr(pb,attr)[axis]=val;pb.keyframe_insert(attr,index=axis,frame=f,group=bone)
    for n in sorted(set(n for _,d,*_ in frames for n in d)):
        pb=r.pose.bones[n]
        for f,(_,d,*_) in enumerate(frames,1):
            pb.scale.x=d.get(n,(1,1,1))[0];pb.keyframe_insert('scale',index=0,frame=f,group=n)
    for f,(_,_,view,turn,flash,case) in enumerate(frames,1):
        r['View']=view;r.keyframe_insert(data_path='["View"]',frame=f,group='Angle')
        for n,i,val in [('MaterialFrame',2,view),('MaterialFrame',0,turn),('FX.Flash',1,flash),('FX.Case',1,case)]:
            pb=r.pose.bones[n];pb.location[i]=val;pb.keyframe_insert('location',index=i,frame=f,group=n)
    curves=a.layers[0].strips[0].channelbags[0].fcurves
    for c in curves:
        step=c.data_path=='["View"]' or 'FX.Flash' in c.data_path or ('MaterialFrame' in c.data_path and c.array_index==2)
        for k in c.keyframe_points:
            k.interpolation='CONSTANT' if step else 'LINEAR'
        c.update()
    s.timeline_markers.new('姿势锚点',frame=1);s.timeline_markers.new('归位' if 'Turn' not in nm else '目标锚点',frame=N)
    mark={'Idle':[(16,'重心下沉'),(23,'下缘跟随')],'Fire':[(3,'火花'),(4,'抛壳'),(7,'发梢续摆')],'Settle':[(6,'到位冲出'),(12,'发梢峰值'),(17,'反向回摆')],'Turn':[(26,'踏步换重'),(29,'上身遮挡交换'),(31,'后发归向')]}
    for f,l in mark[nm.split('_')[0]]:s.timeline_markers.new(l,frame=f)
    s.frame_set(1);bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active=r;r.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=10;sp.overlay.show_overlays=False;sp.shading.type='MATERIAL'
    assert list(a.frame_range)==[1,N] and len(db.actions)==1
    db.libraries[0].filepath='//../Rosalia_Base.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(bundle/'Animations'/(nm+'.blend')),relative_remap=False,compress=True)
    print('CLIP',nm,N,len(curves),flush=True)
