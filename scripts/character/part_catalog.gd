@tool
class_name PartCatalog
extends RefCounted
## 사용할 수 있는 파츠 목록과, 파츠가 캐릭터의 어느 부위(슬롯)에 붙는지를 한곳에 모아둡니다.
##
## Spring에 빗대면: 상수와 static 메서드만 있는 유틸리티 클래스입니다. 인스턴스를 만들지 않고
## PartCatalog.get_texture("body", 0, "head") 처럼 바로 호출합니다.
##
## 그림 파일 이름 규칙:  res://art/parts/<레이어>/<변형 이름>_<부위>.png
##   예) art/parts/outfit/outfit_02_torso.png
## 오른팔/오른다리(arm_r, leg_r)는 왼쪽 그림(arm, leg)을 좌우 반전해서 씁니다.
##
## 새 파츠를 추가하는 방법:
##   1. 위 규칙대로 PNG를 넣습니다. (Aseprite를 쓰면 tools/export_aseprite.sh 가 대신 해 줌)
##   2. 아래 VARIANTS 의 해당 레이어 배열 끝에 변형 이름을 추가합니다.
## 빈 문자열 "" 은 "없음"을 뜻합니다. (예: 뒷머리 없음, 장신구 없음)

## 조합 화면에 나오는 레이어 순서
const LAYERS := ["hair_back", "body", "outfit", "face", "hair_front", "accessory"]

## 레이어별로 그림이 붙는 부위. 노드 이름은 "<레이어>_<부위>" 입니다. (예: outfit_arm_l)
const SLOTS := {
	"hair_back": ["head"],
	"body": ["head", "torso", "arm_l", "arm_r", "leg_l", "leg_r"],
	"outfit": ["torso", "arm_l", "arm_r", "leg_l", "leg_r"],
	"face": ["head"],
	"hair_front": ["head"],
	"accessory": ["head"],
}

## 레이어별 선택지
const VARIANTS := {
	"hair_back": ["", "hair_back_01", "hair_back_02"],
	"body": ["body_01", "body_02"],
	"outfit": ["outfit_01", "outfit_02", "outfit_03"],
	"face": ["face_01", "face_02", "face_03"],
	"hair_front": ["hair_front_01", "hair_front_02", "hair_front_03"],
	"accessory": ["", "accessory_01", "accessory_02", "accessory_03"],
}

## 머리색 팔레트로 칠할 레이어들
const HAIR_LAYERS := ["hair_back", "hair_front"]
## 피부색 팔레트로 칠할 레이어들
const SKIN_LAYERS := ["body"]

const PARTS_DIR := "res://art/parts"


## 레이어에 있는 선택지 개수 ("없음" 포함)
static func count(layer: String) -> int:
	return VARIANTS[layer].size()


## index번째 변형 이름. 범위를 넘으면 처음/끝으로 감아 돌립니다. "없음"이면 "".
static func variant_name(layer: String, index: int) -> String:
	var options: Array = VARIANTS[layer]
	return options[wrapi(index, 0, options.size())]


## 부위(slot)에 붙일 그림. 없으면 null.
static func get_texture(layer: String, index: int, slot: String) -> Texture2D:
	var variant := variant_name(layer, index)
	if variant.is_empty():
		return null
	var image := slot.trim_suffix("_l").trim_suffix("_r")
	var path := "%s/%s/%s_%s.png" % [PARTS_DIR, layer, variant, image]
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
