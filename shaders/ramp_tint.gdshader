// 회색 단계로 그린 파츠(머리카락, 피부)를 5단계 팔레트로 바꿔 칠하는 셰이더입니다.
//
// 그림의 회색 값이 "몇 번째 명암인지"를 뜻합니다.
//   40 → 외곽선, 95 → 깊은 그림자, 140 → 그림자, 195 → 기본, 250 → 하이라이트
// 색은 scripts/character/color_ramp.gd 가 기본색 하나로 계산해서 넣어 줍니다.
// 그림자는 보라 쪽, 하이라이트는 따뜻한 흰색 쪽으로 색조를 옮겨서 단순히 어둡게/밝게 한 것보다 픽셀아트답게 보입니다.
//
// 공식 문서: https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/canvas_item_shader.html
shader_type canvas_item;

uniform vec4 outline_color : source_color = vec4(0.16, 0.1, 0.2, 1.0);
uniform vec4 deep_shadow_color : source_color = vec4(0.4, 0.3, 0.45, 1.0);
uniform vec4 shadow_color : source_color = vec4(0.6, 0.5, 0.6, 1.0);
uniform vec4 base_color : source_color = vec4(0.8, 0.8, 0.8, 1.0);
uniform vec4 light_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);

void fragment() {
	vec4 tex = texture(TEXTURE, UV);
	float v = tex.r;
	vec3 c = light_color.rgb;
	if (v < 0.27) {
		c = outline_color.rgb;
	} else if (v < 0.46) {
		c = deep_shadow_color.rgb;
	} else if (v < 0.65) {
		c = shadow_color.rgb;
	} else if (v < 0.87) {
		c = base_color.rgb;
	}
	COLOR = vec4(c, tex.a);
}
