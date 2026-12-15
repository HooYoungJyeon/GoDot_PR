class_name SpringBone2D
extends Bone2D
## 부모 뼈가 움직이면 한 박자 늦게, 출렁이며 따라오는 뼈입니다. 머리카락이나 옷자락의 "2차 움직임"에 씁니다.
##
## 애니메이션을 직접 만들지 않아도, 몸이 움직이면 머리카락이 알아서 따라 흔들립니다.
## 원리는 용수철(스프링): 원래 자리에서 밀려난 만큼 되돌아가려는 힘(stiffness)과,
## 계속 흔들리지 않게 잡아주는 힘(damping)으로 매 프레임 위치를 계산합니다.
##
## pixel_snap 을 켜면 이동량을 1px 단위로 반올림합니다. 픽셀아트는 회전시키면 도트가 깨지기 때문에
## 기본은 "회전 없이 위치만" 흔듭니다. 고해상도 그림이라면 sway_rotation 을 켜서 회전으로 흔들 수 있어요.
## 공식 문서: https://docs.godotengine.org/en/stable/classes/class_bone2d.html

## 되돌아가려는 힘. 클수록 빨리 제자리로 돌아옵니다.
@export var stiffness: float = 120.0
## 흔들림을 잡아주는 힘. 클수록 덜 출렁입니다.
@export var damping: float = 10.0
## 부모 움직임을 얼마나 따라 늦게 반응할지 (0이면 2차 움직임 없음)
@export_range(0.0, 2.0) var follow_lag: float = 1.0
## 최대로 밀려날 수 있는 거리(px)
@export var max_offset: float = 2.0
## 위치를 1px 단위로 반올림 (픽셀아트용)
@export var pixel_snap: bool = true
## true면 위치 대신 회전으로 흔듭니다 (고해상도 그림용)
@export var sway_rotation: bool = false

var _rest_position: Vector2
var _rest_rotation: float
var _offset: Vector2 = Vector2.ZERO
var _velocity: Vector2 = Vector2.ZERO
var _last_parent_position: Vector2


func _ready() -> void:
	_rest_position = position
	_rest_rotation = rotation
	_last_parent_position = _parent_position()


func _physics_process(delta: float) -> void:
	if Engine.is_editor_hint():
		return
	# 부모가 이번 프레임에 움직인 만큼 반대로 밀려납니다. (관성)
	var parent_position := _parent_position()
	# 캐릭터를 8배로 키워 보여주므로, 화면 좌표 이동량을 그림 픽셀 단위로 되돌립니다.
	var moved := (parent_position - _last_parent_position) / get_global_transform().get_scale()
	_last_parent_position = parent_position
	_offset -= moved * follow_lag

	# 용수철 힘 = -(되돌아가려는 힘) - (흔들림 억제)
	var force := -_offset * stiffness - _velocity * damping
	_velocity += force * delta
	_offset += _velocity * delta
	_offset = _offset.limit_length(max_offset)

	if sway_rotation:
		rotation = _rest_rotation + _offset.x * 0.08
	else:
		var shown := _offset.round() if pixel_snap else _offset
		position = _rest_position + shown


func _parent_position() -> Vector2:
	var parent := get_parent() as Node2D
	return parent.global_position if parent else Vector2.ZERO
