// 회색 5단계로 그린 파츠(머리카락, 피부, 손)를 고른 색의 5단계 팔레트로 바꿔 칠하는 셰이더입니다.
//
// 그림의 회색 값이 "몇 번째 명암인지"를 뜻합니다.
//   40 → 외곽선, 95 → 깊은 그림자, 140 → 그림자, 195 → 기본, 250 → 하이라이트
// 색은 scripts/character/color_ramp.gd 가 기본색 하나로 계산해서 넣어 줍니다.
// 그림자는 보라 쪽, 하이라이트는 따뜻한 흰색 쪽으로 색조를 옮겨서 단순히 어둡게/밝게 한 것보다
// 손맛이 살아 보입니다.
//
// **기본값은 꺼짐(use_ramp = false)** 입니다. 지금 파츠(art/source/character_sheet_sd.png 에서 잘라 낸
// 일러스트)는 이미 풀컬러라서, 켜 두면 그림이 단색으로 뭉개집니다. 회색 파츠를 쓸 때만 켜세요.
//
// 공식 문서: https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/canvas_item_shader.html
shader_type canvas_item;

uniform bool use_ramp = false;
uniform vec4 outline_color : source_color = vec4(0.16, 0.1, 0.2, 1.0);
uniform vec4 deep_shadow_color : source_color = vec4(0.4, 0.3, 0.45, 1.0);
uniform vec4 shadow_color : source_color = vec4(0.6, 0.5, 0.6, 1.0);
uniform vec4 base_color : source_color = vec4(0.8, 0.8, 0.8, 1.0);
uniform vec4 light_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);

void fragment() {
	// use_ramp 가 꺼져 있으면 아무것도 하지 않습니다 → COLOR(텍스처 × modulate) 그대로 = 원본색
	if (use_ramp) {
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
}
