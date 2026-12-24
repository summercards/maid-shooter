"""Verify that the two primary Blender files reopen together from a temporary directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,bpy,shutil,tempfile
P=Path(__file__).resolve().parents[1];D=P/'Review/Checks'
with TemporaryDirectory() as tmp:
    root=Path(tmp);car=root/'Review/Car';car.mkdir(parents=True)
    base=root/'Stage01/Rosalia_Base.blend';base.parent.mkdir();shot=car/'V107_Rosalia.blend'
    shutil.copyfile(P/'Stage01'/base.name,base);shutil.copyfile(P/'Review/Car'/shot.name,shot)
    bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False,use_scripts=False)
    imgs=[im for im in bpy.data.images if im.source=='FILE'];assert all(im.packed_file for im in imgs) and not bpy.data.libraries
    report=dict(base_only=dict(actions=len(bpy.data.actions),meshes=len(bpy.data.meshes),packed_file_images=len(imgs),external_libraries=len(bpy.data.libraries)))
    bpy.ops.wm.open_mainfile(filepath=str(shot),load_ui=False,use_scripts=False)
    libs=[Path(bpy.path.abspath(w.filepath)).resolve() for w in bpy.data.libraries]
    assert libs==[base.resolve()]
    s=bpy.context.scene;s.frame_set(217);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    vis=[o for o in s.objects if o.get('part') and not o.hide_render and len(o.evaluated_get(dg).data.vertices)]
    assert len(vis)==19 and all(o['view']=='B' for o in vis)
    external=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file]
    assert not external
    report['shot_and_base']=dict(relative_library=bpy.data.libraries[0].filepath,missing_external_images=external,frame=217,active_meshes=len(vis))
    s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    s.render.filepath=str(root/'B.png');bpy.ops.render.render(write_still=True)
    # Compare actual decoded RGBA samples, ignoring PNG container metadata.
    import numpy as np
    def decoded(p):
        im=bpy.data.images.load(str(p),check_existing=False);a=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(a);bpy.data.images.remove(im);return a
    base_pixels=decoded(P/'Review/Car/B_Rosalia.png');new=decoded(root/'B.png')
    difference=np.abs(base_pixels-new)
    report['shot_and_base']['comparison_to_review']={'max_linear_rgba':float(difference.max()),'mean_linear_rgba':float(difference.mean()),'fraction_channels_over_one_percent':float((difference>.01).mean())}
    shutil.copyfile(root/'B.png',Path(tempfile.gettempdir())/'rosalia_moved_B.png')
    # Cold-start the original paired files with the identical first frame sampled.
    bpy.ops.wm.open_mainfile(filepath=str(P/'Review/Car/V107_Rosalia.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.frame_set(217);bpy.context.view_layer.update()
    s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    s.render.filepath=str(root/'B_local_cold.png');bpy.ops.render.render(write_still=True)
    cold=decoded(root/'B_local_cold.png');err=np.abs(cold-new)
    report['shot_and_base']['same_cold_start']={'max_linear_rgba':float(err.max()),'mean_linear_rgba':float(err.mean()),'fraction_channels_over_one_percent':float((err>.01).mean())}
    print('RELOCATION PIXELS',report,flush=True)
(D/'迁移重开.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(report)
