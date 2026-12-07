@tool
class_name PartCatalog
extends RefCounted
## 사용할 수 있는 파츠 그림 목록입니다. "어떤 레이어에 어떤 그림들이 있는가"를 한곳에 모아둡니다.
##
## Spring에 빗대면: 상수와 static 메서드만 있는 유틸리티 클래스입니다. 인스턴스를 만들지 않고
## PartCatalog.get_texture("body", 0) 처럼 바로 호출합니다.
##
## 새 파츠를 추가하는 방법:
##   1. art/parts/<레이어>/ 폴더에 48x48 프레임 4개짜리(192x48) PNG를 넣습니다.
##   2. 아래 PARTS의 해당 레이어 배열 끝에 preload(...) 한 줄을 추가합니다.
## null 은 "없음"을 뜻합니다. (예: 뒷머리 없음, 액세서리 없음)

## 아래에서 위로 그려지는 순서입니다. 앞에 있을수록 뒤에 깔립니다.
const LAYERS := ["hair_back", "body", "outfit", "face", "hair_front", "accessory"]

## 머리색 팔레트로 칠할 레이어들
const HAIR_LAYERS := ["hair_back", "hair_front"]
## 피부색 팔레트로 칠할 레이어들
const SKIN_LAYERS := ["body"]

## 한 시트에 들어 있는 애니메이션 프레임 수 (가로 방향)
const FRAME_COUNT := 4

const PARTS := {
	"hair_back": [
		null,
		preload("res://art/parts/hair_back/hair_back_01.png"),
		preload("res://art/parts/hair_back/hair_back_02.png"),
	],
	"body": [
		preload("res://art/parts/body/body_01.png"),
		preload("res://art/parts/body/body_02.png"),
	],
	"outfit": [
		preload("res://art/parts/outfit/outfit_01.png"),
		preload("res://art/parts/outfit/outfit_02.png"),
		preload("res://art/parts/outfit/outfit_03.png"),
	],
	"face": [
		preload("res://art/parts/face/face_01.png"),
		preload("res://art/parts/face/face_02.png"),
		preload("res://art/parts/face/face_03.png"),
	],
	"hair_front": [
		preload("res://art/parts/hair_front/hair_front_01.png"),
		preload("res://art/parts/hair_front/hair_front_02.png"),
		preload("res://art/parts/hair_front/hair_front_03.png"),
	],
	"accessory": [
		null,
		preload("res://art/parts/accessory/accessory_01.png"),
		preload("res://art/parts/accessory/accessory_02.png"),
		preload("res://art/parts/accessory/accessory_03.png"),
	],
}


## 레이어에 있는 선택지 개수 ("없음" 포함)
static func count(layer: String) -> int:
	return PARTS[layer].size()


## index번째 그림을 돌려줍니다. 범위를 넘으면 처음/끝으로 감아 돌립니다. "없음"이면 null.
static func get_texture(layer: String, index: int) -> Texture2D:
	var options: Array = PARTS[layer]
	if options.is_empty():
		return null
	return options[wrapi(index, 0, options.size())]


## 이 레이어를 칠할 기본색을 외형 데이터에서 골라 줍니다. (팔레트는 ColorRamp가 만듭니다)
static func tint_for(layer: String, appearance: CharacterAppearance) -> Color:
	if layer in HAIR_LAYERS:
		return appearance.hair_color
	if layer in SKIN_LAYERS:
		return appearance.skin_color
	return Color.WHITE
