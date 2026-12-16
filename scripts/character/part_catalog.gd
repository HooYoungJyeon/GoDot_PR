@tool
class_name PartCatalog
extends RefCounted
## 사용할 수 있는 파츠 목록과, 파츠가 캐릭터의 어느 부위(슬롯)에 붙는지를 한곳에 모아둡니다.
##
## Spring에 빗대면: 상수와 static 메서드만 있는 유틸리티 클래스입니다. 인스턴스를 만들지 않고
## PartCatalog.get_texture("body", 0, "head") 처럼 바로 호출합니다.
##
## 3/4 측면 리그라서 부위(슬롯)가 앞/뒤로 나뉘어 있습니다. 정면 리그처럼 "_l"/"_r" 을 떼어
## 같은 그림을 좌우 반전해 쓰지 않습니다. 슬롯 이름이 곧 파일 이름의 부위입니다.
##
## 그림 파일 이름 규칙:  res://art/parts/<레이어>/<변형 이름>_<부위>.png
##   예) art/parts/outfit/outfit_01_arm_front.png
##
## 새 파츠를 추가하는 방법:
##   1. docs/03_art_direction.md §2~§5 규격대로 PNG를 넣습니다.
##      (Aseprite를 쓰면 tools/export_aseprite.sh 가 이름과 폴더를 맞춰 내보내 줍니다)
##   2. 아래 VARIANTS 의 해당 레이어 배열 끝에 변형 이름을 추가합니다.
## 빈 문자열 "" 은 "없음"을 뜻합니다. (예: 뒷머리 없음, 망토 없음, 손 포즈 없음)

## 조합 화면에 나오는 레이어 순서 (뒤에 그려지는 것부터)
const LAYERS := ["hair_back", "body", "outfit", "cloak", "face", "hair_front", "accessory", "hand"]

## 레이어별로 그림이 붙는 부위. 노드 이름은 "<레이어>_<부위>" 입니다. (예: outfit_arm_front)
const SLOTS := {
	"hair_back": ["head"],
	# 지금 일러스트 세트의 body 레이어에는 머리(얼굴 포함)만 있습니다.
	# 맨살 몸통·팔·다리 파츠를 넣을 때 아래처럼 슬롯을 늘리면 됩니다.
	#   ["head", "torso", "arm_front", "arm_back", "hand_front", "hand_back", "leg_front", "leg_back"]
	"body": ["head"],
	"outfit": ["torso", "arm_front", "arm_back", "leg_front", "leg_back"],
	"cloak": ["torso"],
	"face": ["head"],
	"hair_front": ["head"],
	"accessory": ["head"],
	"hand": ["hand_front", "hand_back"],   # 손 포즈 (편 손/쥐는 손) — P1의 무기 장착에서 씁니다
}

## 레이어별 선택지 (0번부터. "" 는 "없음")
## 지금 파츠는 `art/source/character_sheet_sd.png` 에서 잘라 낸 **일러스트 파츠 한 세트**입니다.
## (도형 임시 파츠는 PR #3에서 걷어냈습니다. tools/build_illustration_parts.py 참고)
## 머리(얼굴 포함)는 body 레이어에, 장갑은 hand 레이어에 있어요.
const VARIANTS := {
	"hair_back": ["", "hair_back_01"],
	"body": ["body_01"],
	"outfit": ["outfit_01"],
	"cloak": ["", "cloak_01"],
	"face": [""],                 # 얼굴이 머리 그림에 함께 그려져 있어 별도 레이어는 비어 있습니다
	"hair_front": ["hair_front_01"],
	"accessory": [""],            # 일러스트 파츠에는 아직 장신구가 없습니다
	"hand": ["", "hand_01"],      # 장갑 (무기를 쥔 손/편 손은 P1에서)
}

## (레이어, 부위) → z_index. 3/4 시점에서는 앞/뒤 순서가 곧 깊이입니다. (docs/02 §4)
##   0 뒷머리 · 1 망토 · 2 뒷팔/뒷손 · 3 뒷다리 · 4 거치 무기 · 5 몸통 · 6 앞다리 ·
##   7 머리 · 8 얼굴 · 9 앞머리 · 10 장신구 · 11 앞팔 · 12 앞손 · 13 장착 무기
const Z_INDEX := {
	"hair_back": {"head": 0},
	"cloak": {"torso": 1},
	"body": {
		"head": 7, "torso": 5, "arm_back": 2, "hand_back": 2,
		"leg_back": 3, "leg_front": 6, "arm_front": 11, "hand_front": 12,
	},
	"outfit": {"torso": 5, "arm_back": 2, "leg_back": 3, "leg_front": 6, "arm_front": 11},
	"face": {"head": 8},
	"hair_front": {"head": 9},
	"accessory": {"head": 10},
	"hand": {"hand_back": 2, "hand_front": 12},
}

## 장착 무기(z 13)·거치 무기(z 4/6)·펫(z 4/6/12/13)는 WeaponRig/PetWeaponRig가 상태에 따라 정합니다.
const Z_WEAPON_EQUIPPED := 13
const Z_HOLSTER_BACK := 4
const Z_HOLSTER_HIP := 6

## 머리색 팔레트로 칠할 레이어들
## 지금 파츠는 **풀컬러 일러스트**라 ramp_tint 셰이더를 끄고(use_ramp = false) 그림 색을 그대로 씁니다.
## 회색 5단계로 그린 파츠를 넣을 때만 셰이더의 use_ramp 를 켜면 아래 팔레트가 적용됩니다.
const HAIR_LAYERS := ["hair_back", "hair_front"]
## 피부색 팔레트로 칠할 레이어들 (손 파츠도 같은 회색 규칙을 씁니다 — docs/02 §6)
const SKIN_LAYERS := ["body", "hand"]

const PARTS_DIR := "res://art/parts"


## 레이어에 있는 선택지 개수 ("없음" 포함)
static func count(layer: String) -> int:
	return VARIANTS[layer].size()


## index번째 변형 이름. 범위를 넘으면 처음/끝으로 감아 돌립니다. "없음"이면 "".
static func variant_name(layer: String, index: int) -> String:
	var options: Array = VARIANTS[layer]
	return options[wrapi(index, 0, options.size())]


## (레이어, 부위)의 z_index. 표에 없으면 5(몸통)로 둡니다.
static func z_index_for(layer: String, slot: String) -> int:
	var layer_z: Dictionary = Z_INDEX.get(layer, {})
	return layer_z.get(slot, 5)


## 부위(slot)에 붙일 그림. 없으면 null.
## 슬롯 이름이 곧 파일 이름의 부위라서, 정면 리그처럼 접미사를 떼지 않습니다.
static func get_texture(layer: String, index: int, slot: String) -> Texture2D:
	var variant := variant_name(layer, index)
	if variant.is_empty():
		return null
	var path := "%s/%s/%s_%s.png" % [PARTS_DIR, layer, variant, slot]
	if not ResourceLoader.exists(path):
		return null
	return load(path) as Texture2D


## 이 레이어를 칠할 기본색을 외형 데이터에서 골라 줍니다. (팔레트는 ColorRamp가 만듭니다)
static func tint_for(layer: String, appearance: CharacterAppearance) -> Color:
	if layer in HAIR_LAYERS:
		return appearance.hair_color
	if layer in SKIN_LAYERS:
		return appearance.skin_color
	return Color.WHITE
