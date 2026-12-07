@tool
class_name PaperDollCharacter
extends Node2D
## 부위별 파츠 그림을 뼈(Skeleton2D)에 붙여 움직이는 "컷아웃" 캐릭터입니다.
##
## 구조 (paper_doll_character.tscn):
##   PaperDollCharacter (이 스크립트)
##   ├ Skeleton2D
##   │ └ Hip (골반 뼈)
##   │   ├ Torso (몸통 뼈) ── body_torso, outfit_torso
##   │   │ ├ Head (머리 뼈) ── body_head, face_head, hair_front_head, accessory_head
##   │   │ │ └ HairBack (SpringBone2D, 2차 움직임) ── hair_back_head
##   │   │ ├ ArmL / ArmR ── body_arm_l, outfit_arm_l ...
##   │   ├ LegL / LegR ── body_leg_l, outfit_leg_l ...
##   └ AnimationPlayer (idle, walk)
##
## 핵심 아이디어: 애니메이션은 "뼈"를 움직이고, 그림은 뼈에 붙어 따라갈 뿐입니다.
## 그래서 머리나 옷 그림을 바꿔 끼워도 같은 애니메이션을 그대로 씁니다.
## 그리는 순서는 노드 순서가 아니라 각 Sprite2D의 z_index 로 정했습니다. (뒷머리 0 ~ 장신구 10)
##
## 공식 문서:
##   컷아웃 애니메이션 https://docs.godotengine.org/en/stable/tutorials/animation/cutout_animation.html
##   2D 스켈레톤     https://docs.godotengine.org/en/stable/tutorials/animation/2d_skeletons.html
##   에디터에서 실행  https://docs.godotengine.org/en/stable/tutorials/plugins/running_code_in_the_editor.html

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

## 재생할 애니메이션 이름 (AnimationPlayer 안의 애니메이션)
@export_enum("idle", "walk") var animation: String = "idle":
	set(value):
		animation = value
		_play()

## "<레이어>_<부위>" → Sprite2D
var _sprites: Dictionary = {}

@onready var _player: AnimationPlayer = $AnimationPlayer


func _ready() -> void:
	for node in find_children("*", "Sprite2D"):
		_sprites[node.name] = node
	_refresh()
	_play()


## 다른 애니메이션으로 바꿉니다. 예) character.play("walk")
func play(animation_name: String) -> void:
	animation = animation_name


## 맞았을 때처럼 하얗게 번쩍였다가 돌아옵니다.
## modulate 를 1보다 큰 값으로 올렸다가 Tween 으로 부드럽게 되돌립니다.
## 공식 문서: https://docs.godotengine.org/en/stable/classes/class_tween.html
func flash(duration: float = 0.25) -> void:
	modulate = Color(3.0, 3.0, 3.0)
	var tween := create_tween()
	tween.tween_property(self, "modulate", Color.WHITE, duration) \
		.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


## 외형 데이터를 읽어서 모든 부위의 그림과 색을 다시 맞춥니다.
func _refresh() -> void:
	# setter는 노드가 트리에 붙기 전에도 불릴 수 있어서, 준비 전이면 건너뜁니다.
	if not is_node_ready():
		return
	for layer in PartCatalog.LAYERS:
		var index: int = appearance.get(layer) if appearance else 0
		for slot in PartCatalog.SLOTS[layer]:
			var sprite := _sprites.get("%s_%s" % [layer, slot]) as Sprite2D
			if sprite == null:
				push_warning("Sprite2D '%s_%s' 가 씬에 없어요." % [layer, slot])
				continue
			sprite.texture = PartCatalog.get_texture(layer, index, slot) if appearance else null
			# 머리카락/피부 Sprite2D에는 ramp_tint 셰이더 머티리얼이 붙어 있습니다.
			# 회색 단계로 그린 그림을 고른 색의 5단계 팔레트로 바꿔 칠합니다.
			var ramp_material := sprite.material as ShaderMaterial
			if ramp_material and appearance:
				ColorRamp.apply(ramp_material, PartCatalog.tint_for(layer, appearance))


func _play() -> void:
	# 에디터에서 재생하면 뼈 위치가 씬 파일에 저장돼 버리므로, 게임 실행 중에만 재생합니다.
	if not is_node_ready() or Engine.is_editor_hint():
		return
	if _player.has_animation(animation):
		_player.play(animation)
