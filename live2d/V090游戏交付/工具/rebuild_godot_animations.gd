extends SceneTree
var folder: String
func _init():
 var args=OS.get_cmdline_user_args()
 folder=(args[0] if args.size()>0 else "res://").trim_suffix("/")+"/"
func decode(path: String):
 var doc=GLTFDocument.new()
 var state=GLTFState.new()
 assert(doc.append_from_file(path,state)==OK)
 return doc.generate_scene(state)
func _initialize():
 call_deferred("build")
func build():
 DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder+"Godot/动作"))
 var base=decode(folder+"模型/Maid.glb")
 var sk: Skeleton3D=base.find_children("*","Skeleton3D",true,false)[0]
 for file in DirAccess.get_files_at(folder+"动画"):
  if not file.ends_with(".glb"):continue
  var name=file.get_basename()
  var source=decode(folder+"动画/"+file)
  var player: AnimationPlayer=source.find_children("*","AnimationPlayer",true,false)[0]
  var anim: Animation=player.get_animation(name).duplicate(true)
  if name.begins_with("Idle_") or name.begins_with("Fire_"):anim.loop_mode=Animation.LOOP_LINEAR
  if name.begins_with("Fire_"):anim.length = 0.5
  # Reinstate constant visibility tracks removed by the GLB importer when the clip is loaded alone.
  var meshes={}
  for mesh in source.find_children("*","MeshInstance3D",true,false):meshes[str(mesh.name)]=true
  for i in range(sk.get_bone_count()):
   var bone=str(sk.get_bone_name(i))
   if not bone.begins_with("B_G"):continue
   var nodepath=NodePath(str(base.get_path_to(sk))+":"+bone)
   if anim.find_track(nodepath,Animation.TYPE_SCALE_3D)<0:
    var tr=anim.add_track(Animation.TYPE_SCALE_3D);anim.track_set_path(tr,nodepath)
    anim.scale_track_insert_key(tr,0,Vector3.ONE if meshes.has(bone.substr(2)) else Vector3.ONE*.001)
  anim.resource_name=name
  assert(ResourceSaver.save(anim,folder+"Godot/动作/"+name+".res",ResourceSaver.FLAG_COMPRESS)==OK)
  source.free()
 base.free()
 quit()
