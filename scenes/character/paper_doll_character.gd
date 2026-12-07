@tool
class_name PaperDollCharacter
extends Node2D
## 파츠 그림을 여러 장 겹쳐서 캐릭터 한 명을 그리는 "종이인형" 노드입니다.
##
## 구조 (paper_doll_character.tscn):
##   PaperDollCharacter (Node2D, 이 스크립트)
##   └ Layers (Node2D)
##     ├ hair_back  (Sprite2D)   ← 맨 뒤
##     ├ body       (Sprite2D)
##     ├ outfit     (Sprite2D)
##     ├ face       (Sprite2D)
##     ├ hair_front (Sprite2D)
##     └ accessory  (Sprite2D)   ← 맨 앞
## Godot는 같은 부모 아래 자식 노드를 위에서부터 차례로 그리므로, 트리 순서가 곧 레이어 순서입니다.
##
## 모든 파츠 시트는 같은 프레임 격자(48x48 x 4프레임)를 쓰기 때문에,
## 모든 Sprite2D의 frame 값을 똑같이 맞추기만 하면 파츠가 어긋나지 않고 함께 움직입니다.
##
## @tool 이 붙어 있어서 에디터에서도 이 스크립트가 실행됩니다.
## 그래서 Inspector에서 appearance 값을 바꾸면 게임을 실행하지 않아도 바로 미리보기가 바뀝니다.
## 공식 문서: https://docs.godotengine.org/en/stable/tutorials/plugins/running_code_in_the_editor.html

## 이 캐릭터가 보여줄 외형 데이터. 다른 Resource로 바꿔 끼우면 다른 캐릭터가 됩니다.
@export var appearance: CharacterAppearance:
	set(value):
		# 예전 데이터의 "changed" 시그널 구독을 끊고, 새 데이터에 다시 연결합니다.
		if appearance and appearance.changed.is_connected(_refresh):
			appearance.changed.disconnect(_refresh)
		appearance = value
		if appearance and not appearance.changed.is_connected(_refresh):
			appearance.changed.connect(_refresh)
		_refresh()

## 초당 애니메이션 프레임 수
@export_range(1.0, 30.0) var fps: float = 6.0
## false면 애니메이션을 멈춥니다.
@export var playing: bool = true

var _frame: int = 0
var _elapsed: float = 0.0


func _ready() -> void:
	_refresh()


## 매 프레임 호출됩니다. (게임 루프. Spring에는 없는 개념이라 처음엔 낯설 수 있어요)
## delta는 지난 호출 이후 흐른 시간(초)입니다.
func _process(delta: float) -> void:
	if not playing:
		return
	_elapsed += delta
	var step := 1.0 / fps
	while _elapsed >= step:
		_elapsed -= step
		_frame = (_frame + 1) % PartCatalog.FRAME_COUNT
		_apply_frame()


## 외형 데이터를 읽어서 각 레이어의 그림과 색을 다시 맞춥니다.
func _refresh() -> void:
	# setter는 노드가 트리에 붙기 전에도 불릴 수 있어서, 준비 전이면 건너뜁니다.
	if not is_node_ready():
		return
	for layer in PartCatalog.LAYERS:
		var sprite := _sprite(layer)
		if appearance == null:
			sprite.texture = null
			continue
		sprite.texture = PartCatalog.get_texture(layer, appearance.get(layer))
		# 머리카락/피부 레이어에는 씬에서 ramp_tint 셰이더 머티리얼을 붙여 두었습니다.
		# 회색 단계로 그린 그림을 고른 색의 5단계 팔레트로 바꿔 칠합니다.
		var ramp_material := sprite.material as ShaderMaterial
		if ramp_material:
			ColorRamp.apply(ramp_material, PartCatalog.tint_for(layer, appearance))
	_apply_frame()


func _apply_frame() -> void:
	if not is_node_ready():
		return
	for layer in PartCatalog.LAYERS:
		_sprite(layer).frame = _frame


func _sprite(layer: String) -> Sprite2D:
	return get_node("Layers/" + layer) as Sprite2D
