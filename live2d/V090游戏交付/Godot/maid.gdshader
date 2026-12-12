shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha, diffuse_lambert, specular_disabled;
uniform sampler2D color_page : source_color, filter_linear, repeat_disable;
uniform sampler2D normal_page : hint_normal, filter_linear, repeat_disable;
uniform sampler2D coverage_table : filter_nearest, repeat_disable;
uniform int clip_frame = 0;
uniform int frames_total = 327;
uniform int coverage_blocks = 7;
uniform int material_id = 0;
varying float coverage;
void vertex() {
 ivec2 size = textureSize(coverage_table, 0);
 int x = clamp(int(UV2.x * float(size.x)), 0, size.x - 1);
 int block = clamp(int(UV2.y * float(coverage_blocks)), 0, coverage_blocks - 1);
 coverage = texelFetch(coverage_table, ivec2(x, block * frames_total + clip_frame), 0).r;
}
void fragment() {
 vec4 paint = texture(color_page, UV);
 ALPHA = paint.a * coverage;
 if (material_id == 2) {
  ALBEDO = vec3(0.0);
  EMISSION = paint.rgb;
 } else {
  ALBEDO = paint.rgb * 0.53;
  EMISSION = paint.rgb * 0.47;
  NORMAL_MAP = texture(normal_page, vec2((UV.x + float(material_id)) * 0.5, UV.y)).rgb;
  NORMAL_MAP_DEPTH = 0.96;
 }
 ROUGHNESS = 1.0;
}
