@tool
class_name CharacterAppearance
extends Resource
## 캐릭터 한 명의 "외형 데이터"입니다. 그림은 들고 있지 않고, 어떤 파츠를 몇 번째로 쓸지와 색만 기억합니다.
##
## Spring에 빗대면: 로직 없는 DTO/엔티티에 가깝습니다.
## Resource는 .tres 파일로 저장/불러오기가 되고, 에디터 Inspector에서 바로 편집할 수 있습니다.
## 공식 문서: https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html
##
## 각 파츠 속성 이름은 PartCatalog.LAYERS 의 레이어 이름과 똑같이 맞춰야 합니다.
## (그래야 get("body") 처럼 문자열로 꺼내 쓸 수 있습니다.)
##
## 값이 바뀔 때마다 emit_changed()를 호출해서 "changed" 시그널을 보냅니다.
## 이 Resource를 보여주는 캐릭터 노드가 그 시그널을 듣고 화면을 다시 그립니다.

@export var display_name: String = "새 캐릭터":
	set(value):
		display_name = value
		emit_changed()

@export_group("Parts")
@export_range(0, 99) var hair_back: int = 0:
	set(value):
		hair_back = value
		emit_changed()
@export_range(0, 99) var body: int = 0:
	set(value):
		body = value
		emit_changed()
@export_range(0, 99) var outfit: int = 0:
	set(value):
		outfit = value
		emit_changed()
@export_range(0, 99) var cloak: int = 0:
	set(value):
		cloak = value
		emit_changed()
@export_range(0, 99) var face: int = 0:
	set(value):
		face = value
		emit_changed()
@export_range(0, 99) var hair_front: int = 0:
	set(value):
		hair_front = value
		emit_changed()
@export_range(0, 99) var accessory: int = 0:
	set(value):
		accessory = value
		emit_changed()
## 손 포즈 (0 = 없음 → body 레이어의 손 그림, 1 = hand_01). P1의 무기 장착에서 grip/rest로 바꿉니다.
@export_range(0, 99) var hand: int = 0:
	set(value):
		hand = value
		emit_changed()

@export_group("Colors")
@export var hair_color: Color = Color(0.94, 0.55, 0.7):
	set(value):
		hair_color = value
		emit_changed()
@export var skin_color: Color = Color(1.0, 0.86, 0.78):
	set(value):
		skin_color = value
		emit_changed()
