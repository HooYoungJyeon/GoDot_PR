extends Control
## 캐릭터 조합 화면입니다. 왼쪽에 캐릭터 미리보기, 오른쪽에 파츠 선택 패널이 있습니다.
##
## Spring에 빗대면: 화면(View)과 컨트롤러가 한 파일에 있는 형태입니다.
## 버튼 클릭 같은 "이벤트"는 시그널로 들어오고, 여기서 외형 데이터(CharacterAppearance)를 바꿉니다.
## 데이터가 바뀌면 캐릭터 노드가 changed 시그널을 듣고 스스로 다시 그립니다.
## 즉 이 화면은 "캐릭터를 직접 그리지 않고 데이터만 바꾼다"는 점이 핵심입니다.

const LAYER_LABELS := {
	"hair_back": "뒷머리",
	"body": "몸",
	"outfit": "옷",
	"cloak": "망토",
	"face": "얼굴",
	"hair_front": "앞머리",
	"accessory": "장신구",
	"hand": "손 포즈",
}

## 랜덤 버튼이 고를 머리색 후보
const HAIR_COLORS := [
	Color(0.94, 0.55, 0.7), Color(0.47, 0.35, 0.24), Color(0.25, 0.22, 0.3),
	Color(0.98, 0.85, 0.45), Color(0.55, 0.75, 0.95), Color(0.8, 0.18, 0.25),
	Color(0.95, 0.93, 0.95), Color(0.45, 0.8, 0.6),
]
## 랜덤 버튼이 고를 피부색 후보
const SKIN_COLORS := [
	Color(1.0, 0.86, 0.78), Color(0.95, 0.75, 0.6), Color(0.75, 0.55, 0.4), Color(0.5, 0.35, 0.25),
]

var _appearance: CharacterAppearance
## 레이어 이름 → "2 / 3" 같은 번호를 보여주는 Label
var _value_labels: Dictionary = {}

# %이름 은 씬에서 "Access as Unique Name"을 켠 노드를 경로와 상관없이 찾아옵니다.
# @onready 는 _ready() 직전에 값을 채웁니다. (Spring의 @Autowired와 비슷하지만, 컨테이너가 아니라 씬 트리에서 찾습니다)
@onready var _character: CharacterRig = %Character
@onready var _part_rows: VBoxContainer = %PartRows
@onready var _name_edit: LineEdit = %NameEdit
@onready var _hair_color: ColorPickerButton = %HairColor
@onready var _skin_color: ColorPickerButton = %SkinColor
@onready var _status: Label = %Status


func _ready() -> void:
	_build_part_rows()

	# 시그널 연결: "이 버튼이 눌리면(pressed) 이 함수를 불러줘" (Spring의 @EventListener 등록과 비슷)
	%RandomButton.pressed.connect(_on_random_pressed)
	%LoadButton.pressed.connect(_on_load_pressed)
	%SaveButton.pressed.connect(_on_save_pressed)
	# 애니메이션 확인용 버튼: 같은 뼈 애니메이션이 어떤 파츠 조합에도 그대로 쓰입니다.
	%IdleButton.pressed.connect(func() -> void: _character.play("idle"))
	%WalkButton.pressed.connect(func() -> void: _character.play("walk"))
	%FlashButton.pressed.connect(func() -> void: _character.flash())
	_name_edit.text_changed.connect(func(text: String) -> void: _appearance.display_name = text)
	_hair_color.color_changed.connect(func(color: Color) -> void: _appearance.hair_color = color)
	_skin_color.color_changed.connect(func(color: Color) -> void: _appearance.skin_color = color)

	# 전역 GameState(Autoload)에서 저장된 외형을 가져와 복사본을 편집합니다.
	_set_appearance(GameState.player_appearance.duplicate())


## 레이어마다 [이름] [◀] [번호] [▶] 한 줄을 코드로 만듭니다.
## 레이어가 늘어나도 PartCatalog.LAYERS 만 고치면 화면이 따라 늘어납니다.
func _build_part_rows() -> void:
	for layer in PartCatalog.LAYERS:
		var row := HBoxContainer.new()

		var name_label := Label.new()
		name_label.text = LAYER_LABELS.get(layer, layer)
		name_label.custom_minimum_size.x = 90
		row.add_child(name_label)

		var prev_button := Button.new()
		prev_button.text = "◀"
		# bind(): 연결할 때 인자를 미리 붙여 둡니다. 눌리면 _step_part(layer, -1) 이 호출됩니다.
		prev_button.pressed.connect(_step_part.bind(layer, -1))
		row.add_child(prev_button)

		var value_label := Label.new()
		value_label.custom_minimum_size.x = 80
		value_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		row.add_child(value_label)
		_value_labels[layer] = value_label

		var next_button := Button.new()
		next_button.text = "▶"
		next_button.pressed.connect(_step_part.bind(layer, 1))
		row.add_child(next_button)

		_part_rows.add_child(row)


func _set_appearance(appearance: CharacterAppearance) -> void:
	if _appearance and _appearance.changed.is_connected(_update_value_labels):
		_appearance.changed.disconnect(_update_value_labels)
	_appearance = appearance
	_appearance.changed.connect(_update_value_labels)

	_character.appearance = _appearance
	# 코드에서 .text / .color 를 바꿀 때는 text_changed / color_changed 시그널이 나오지 않습니다. (사용자 입력일 때만 나옴)
	_name_edit.text = _appearance.display_name
	_hair_color.color = _appearance.hair_color
	_skin_color.color = _appearance.skin_color
	_update_value_labels()


func _step_part(layer: String, direction: int) -> void:
	var current: int = _appearance.get(layer)
	_appearance.set(layer, wrapi(current + direction, 0, PartCatalog.count(layer)))


func _update_value_labels() -> void:
	for layer in PartCatalog.LAYERS:
		var index: int = _appearance.get(layer)
		var label: Label = _value_labels[layer]
		if PartCatalog.variant_name(layer, index).is_empty():
			label.text = "없음"
		else:
			label.text = "%d / %d" % [index + 1, PartCatalog.count(layer)]


func _on_random_pressed() -> void:
	for layer in PartCatalog.LAYERS:
		_appearance.set(layer, randi_range(0, PartCatalog.count(layer) - 1))
	_appearance.hair_color = HAIR_COLORS.pick_random()
	_appearance.skin_color = SKIN_COLORS.pick_random()
	_hair_color.color = _appearance.hair_color
	_skin_color.color = _appearance.skin_color
	_status.text = "랜덤 조합!"


func _on_save_pressed() -> void:
	var error := GameState.save_player_appearance(_appearance.duplicate())
	if error == OK:
		_status.text = "저장했어요: " + ProjectSettings.globalize_path(GameState.SAVE_PATH)
	else:
		_status.text = "저장 실패 (오류 코드 %d)" % error


func _on_load_pressed() -> void:
	_set_appearance(GameState.load_player_appearance())
	_status.text = "불러왔어요: " + _appearance.display_name
