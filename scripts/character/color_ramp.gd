@tool
class_name ColorRamp
extends RefCounted
## 기본색 하나로 픽셀아트용 5단계 팔레트(외곽선, 깊은 그림자, 그림자, 기본, 하이라이트)를 만듭니다.
## tools/generate_placeholder_art.py 의 ramp_from() (rich 화풍)과 같은 계산입니다. 한쪽을 바꾸면 다른 쪽도 맞춰 주세요.

## ramp_tint.gdshader 의 uniform 이름들 (팔레트 순서와 같음)
const SHADER_PARAMS := ["outline_color", "deep_shadow_color", "shadow_color", "base_color", "light_color"]


static func from_base(base: Color) -> PackedColorArray:
	return PackedColorArray([
		base.lerp(Color8(31, 18, 41), 0.72),   # 외곽선: 재질색이 섞인 어두운 색 (selective outline)
		base.lerp(Color8(51, 26, 90), 0.48),   # 깊은 그림자: 차가운 보라 쪽으로
		base.lerp(Color8(89, 51, 130), 0.26),  # 그림자
		base,                                   # 기본
		base.lerp(Color8(255, 248, 220), 0.5), # 하이라이트: 따뜻한 쪽으로
	])


## 셰이더 머티리얼에 팔레트를 넣습니다.
static func apply(material: ShaderMaterial, base: Color) -> void:
	var ramp := from_base(base)
	for i in SHADER_PARAMS.size():
		material.set_shader_parameter(SHADER_PARAMS[i], ramp[i])
