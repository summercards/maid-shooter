extends Node
## Attach under the instantiated Maid model. root_path points to its root.
@export var root_path: NodePath = NodePath("..")
var skeleton: Skeleton3D
var clock_bone: int
var materials: Array[ShaderMaterial] = []
var previous_frame := -1
func _ready() -> void:
 var model := get_node(root_path)
 skeleton = model.find_children("*", "Skeleton3D", true, false)[0]
 clock_bone = skeleton.find_bone("MaterialFrame")
 var directory := (get_script() as Script).resource_path.get_base_dir()
 var shader_resource: Shader = load(directory.path_join("maid.gdshader"))
 var coverage: Texture2D = load(directory.path_join("../贴图/Maid_Coverage.png"))
 var normal: Texture2D = load(directory.path_join("../贴图/maid_v081_lighting_normal_2048x1024.png"))
 var names := ["M00_LeftBack", "M01_Right", "M02_Flash"]
 var textures := ["maid_v080_left_rear_basecolor_1024.png","maid_v080_right_basecolor_1024.png","maid_v080_muzzle_flash_256x128.png"]
 for i in range(names.size()):
  var mat := ShaderMaterial.new()
  mat.shader = shader_resource
  mat.set_shader_parameter("color_page",load(directory.path_join("../贴图/"+textures[i])))
  mat.set_shader_parameter("normal_page",normal)
  mat.set_shader_parameter("coverage_table",coverage)
  mat.set_shader_parameter("coverage_blocks",coverage.get_height()/327)
  mat.set_shader_parameter("material_id",i)
  materials.append(mat)
 for node in model.find_children("*","MeshInstance3D",true,false):
  var mesh_instance := node as MeshInstance3D
  for surface in range(mesh_instance.mesh.get_surface_count()):
   var source := mesh_instance.mesh.surface_get_material(surface)
   if source:
    var id := names.find(source.resource_name)
    if id >= 0:mesh_instance.set_surface_override_material(surface,materials[id])
 process_priority = 100
 _process(0.0)
func _process(_delta: float) -> void:
 var frame := clampi(roundi(skeleton.get_bone_pose_position(clock_bone).x * 1000.0),0,326)
 if frame == previous_frame:return
 for mat in materials:mat.set_shader_parameter("clip_frame",frame)
 previous_frame = frame
