extends Node
## 게임 전체에서 하나만 존재하는 전역 상태입니다. project.godot 의 [autoload]에 "GameState"로 등록되어 있습니다.
##
## Spring에 빗대면: 싱글톤 @Service 빈입니다. 게임이 시작될 때 자동으로 만들어져 씬 트리 맨 위에 붙고,
## 어느 스크립트에서든 GameState.player_appearance 처럼 이름으로 바로 접근합니다. (주입 없이 전역 이름으로 찾는 방식)
## 공식 문서: https://docs.godotengine.org/en/stable/tutorials/scripting/singletons_autoload.html
##
## 남용하면 전역 변수 덩어리가 되기 쉬우니, 정말 "게임 전체에서 공유해야 하는 것"만 둡니다.

## 플레이어 외형이 저장되었을 때 알립니다. (Spring의 ApplicationEvent 발행과 비슷합니다)
signal player_appearance_changed(appearance: CharacterAppearance)

## user:// 는 OS별 사용자 데이터 폴더입니다.
## Mac: ~/Library/Application Support/Godot/app_userdata/GoDot_PR/
const SAVE_PATH := "user://player_appearance.tres"
const DEFAULT_APPEARANCE: CharacterAppearance = preload("res://resources/characters/default_hero.tres")

var player_appearance: CharacterAppearance


func _ready() -> void:
	player_appearance = load_player_appearance()


## 외형을 디스크에 저장합니다. 성공하면 OK를 돌려줍니다.
func save_player_appearance(appearance: CharacterAppearance) -> Error:
	var error := ResourceSaver.save(appearance, SAVE_PATH)
	if error == OK:
		player_appearance = appearance
		player_appearance_changed.emit(appearance)
	return error


## 저장된 외형을 불러옵니다. 저장된 게 없으면 기본 주인공 외형의 복사본을 돌려줍니다.
func load_player_appearance() -> CharacterAppearance:
	if ResourceLoader.exists(SAVE_PATH):
		# CACHE_MODE_IGNORE: 예전에 읽어 둔 캐시 말고 파일을 새로 읽습니다.
		var loaded := (
			ResourceLoader.load(SAVE_PATH, "", ResourceLoader.CACHE_MODE_IGNORE) as CharacterAppearance
		)
		if loaded:
			return loaded
	# duplicate(): 원본 .tres 를 건드리지 않도록 복사본을 씁니다.
	return DEFAULT_APPEARANCE.duplicate()
