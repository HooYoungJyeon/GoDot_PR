# 캐릭터 파츠 조합 시스템 (고해상도 컷아웃 · 3/4 측면 · 무기 장착)

베이스 몸 하나에 머리카락, 얼굴, 옷, 장신구를 갈아 끼우고 — **손에 쥔 무기까지 갈아 끼워** 캐릭터를 만드는 시스템이에요.
부위 그림을 **뼈(Skeleton2D)에 붙여 움직이는** 컷아웃 방식이고, 무기는 `WeaponBone` 하나만 바꾸면 모든 캐릭터·모든 애니메이션에 그대로 적용돼요.

> **표시 규칙**: ✅ 지금 코드에 있음 · 🔜 이 문서의 설계(다음 구현)
> 지금 저장소의 리그는 아직 **정면·2등신**이고, 그림은 `tools/generate_placeholder_art.py`가 만든 임시 도트예요.
> 이 문서는 그 리그를 **3/4 측면 고해상도 리그**로 바꾸고 **무기 장착 시스템**을 얹는 설계예요.

![걷기 미리보기](images/walk_preview.gif)

## 1. 왜 뼈대(컷아웃) 방식인가

| | 프레임 스프라이트 | 뼈대 컷아웃 (지금 방식) |
|---|---|---|
| 움직임 만드는 법 | 동작마다 모든 프레임을 그림 | 부위 그림 한 장씩 + 뼈를 움직이는 애니메이션 |
| 파츠 교체 | 모든 파츠를 모든 프레임마다 그려야 함 | 파츠는 한 장만 그리면 모든 애니메이션에 그대로 적용 |
| **무기 교체** | 무기마다 모든 프레임을 다시 그림 | **무기 그림 1장 + `WeaponData` 1개**면 끝 |
| 애니메이션 추가 | 그림 작업량이 파츠 수만큼 늘어남 | 뼈 애니메이션 하나만 만들면 모든 캐릭터가 공유 |
| 잘 맞는 그림체 | 픽셀아트, 고해상도 모두 가능 | 고해상도 일러스트 (회전이 자유로워요) |

캐릭터도 많고 **무기도 계속 늘어나는** 게임이라 컷아웃이 훨씬 유리해요.
무기를 100종 늘려도 캐릭터 애니메이션은 하나도 안 늘어나요.

## 2. 전체 흐름

```
[CharacterAppearance (.tres)] --changed--> [PaperDollCharacter 씬]
  머리=1, 옷=0, 머리색=분홍                    부위별 Sprite2D에 그림과 색을 입힘
  장착무기=sword_01, 장착=true                            ↑
         ↑                                    PartCatalog: (레이어, 번호, 부위) → 그림 파일
  조합 화면이 값을 바꿈

[WeaponRig] --equip/unequip/swap--> [WeaponBone]에 무기 그림 + 손 파츠 교체 + 애니메이션 세트
      ↑                                   ↑
  WeaponData (.tres)                 equip_anim_set → AnimationLibrary

[AnimationPlayer] --> 뼈(Hip, Torso, ArmFront ...)를 움직임 --> 붙어 있는 그림이 따라감
[SpringBone2D]    --> 뒷머리·망토·무기 뼈가 몸보다 한 박자 늦게 따라옴 (2차 움직임)
```

| 파일 | 역할 | 상태 |
|---|---|---|
| `scripts/character/character_appearance.gd` | 외형 데이터 (Resource). 파츠 번호·색·장착 무기 | ✅ |
| `scripts/character/part_catalog.gd` | 레이어 목록, 레이어별 부위(슬롯), 변형 목록 | ✅ |
| `scenes/character/paper_doll_character.tscn` / `.gd` | 뼈대와 부위별 Sprite2D, 대기/걷기 애니메이션, 피격 번쩍임 | ✅ |
| `scripts/character/spring_bone_2d.gd` | 머리카락, 옷자락, 무기용 2차 움직임 뼈 | ✅ |
| `scripts/character/color_ramp.gd`, `shaders/ramp_tint.gdshader` | 기본색 하나로 5단계 팔레트를 만들어 회색 파츠를 칠함 | ✅ |
| `scenes/customizer/customizer.tscn` / `.gd` | 조합 화면 (파츠, 색, 무기, 애니메이션 확인, 저장/불러오기) | ✅ |
| `scripts/autoload/game_state.gd` | 플레이어 외형 저장/불러오기 (전역) | ✅ |
| `scripts/character/weapon_data.gd` | 무기 데이터 (Resource): 그림·타입·그립·손 포즈·애니메이션 세트 | 🔜 |
| `scripts/character/weapon_rig.gd` | 장착/해제/교체 상태와 연출 실행 | 🔜 |
| `resources/weapons/*.tres` | 무기 데이터 파일 | 🔜 |
| `shaders/line_boil.gdshader` | 광기·긴장 연출용 선 흔들림 | 🔜 |

## 3. 뼈대 구조 (3/4 측면)

```
Skeleton2D
└ Hip (골반)
  ├ Torso (몸통)                    ← body_torso, outfit_torso
  │ ├ Head (목)                     ← body_head, face_head, hair_front_head, accessory_head
  │ │ ├ HairBack (SpringBone2D)     ← hair_back_head
  │ │ └ HairSide (SpringBone2D)     ← 옆머리 (선택)
  │ ├ Cloak (SpringBone2D)          ← cloak_torso
  │ ├ ArmBack (뒷어깨)              ← body_arm_back, outfit_arm_back
  │ │ └ HandBack (뒷손목)           ← hand_back
  │ │   └ WeaponBoneBack            ← 양손 무기의 보조 그립 (선택)
  │ ├ ArmFront (앞어깨)             ← body_arm_front, outfit_arm_front
  │ │ └ HandFront (앞손목)          ← hand_front
  │ │   └ WeaponBone                ← 장착 무기 (WeaponRig가 관리)
  │ └ HolsterBone (거치점)          ← 비전투 상태에서 무기를 두는 곳 (등·허리)
  ├ LegFront (앞고관절)             ← body_leg_front, outfit_leg_front
  └ LegBack (뒷고관절)              ← body_leg_back, outfit_leg_back
```

✅ 지금과 🔜 앞으로의 차이:

| | 지금 (정면) | 3/4 측면 (설계) |
|---|---|---|
| 팔 | `ArmL` / `ArmR`, 오른팔은 `flip_h` | `ArmFront` / `ArmBack` + `HandFront` / `HandBack` |
| 다리 | `LegL` / `LegR` | `LegFront` / `LegBack` |
| 무기 | 없음 | `WeaponBone` (앞손 아래), `WeaponBoneBack` (보조), `HolsterBone` (거치) |
| 망토 | 없음 | `Cloak` (SpringBone2D) |
| 반전 | `flip_h`로 오른쪽 생성 | **반전 금지** — 앞/뒤를 각각 그려요 |

- 그림은 뼈의 **자식**이라, 뼈가 움직이면 따라 움직여요.
- `WeaponBone`은 `HandFront`의 자식이에요. 손목을 돌리면 무기도 같이 돌아요. 무기 자체의 각도 보정은 `grip_offset`과 `WeaponBone` 회전으로 해요.
- `HolsterBone`은 `Torso`의 자식이에요. 등을 거치면 목 뒤쪽, 허리를 거치면 골반 옆에 둬요. 위치는 씬에서 조절하고, 무기별 미세 보정은 `WeaponData.holster_offset`으로 해요.

## 4. 그리는 순서 (z_index)

노드 순서가 아니라 `z_index`로 정해요. **3/4 시점에서는 앞/뒤 순서가 곧 깊이**예요.

| z | 레이어 | 비고 |
|---|---|---|
| 0 | `hair_back` | 뒷머리 — 가장 뒤 |
| 1 | `cloak` | 망토 (몸 뒤) |
| 2 | `arm_back` | 뒷팔 |
| 3 | `leg_back` | 뒷다리 |
| 4 | 거치 무기 | 등 거치. `WeaponData.holster_z`로 조정 (허리 거치는 6) |
| 5 | `torso` | 몸통 + 옷 |
| 6 | `leg_front` | 앞다리 |
| 7 | `head` | 머리 |
| 8 | `face` | 얼굴 |
| 9 | `hair_front` | 앞머리 |
| 10 | `accessory` | 장신구 |
| 11 | `arm_front` | 앞팔 |
| 12 | `hand_front` | 앞손 |
| 13 | 장착 무기 | 손에 든 무기 — 가장 앞 |

- `leg_front`(6)가 `torso`(5)보다 위인 이유: 3/4에서는 앞다리가 몸통 앞으로 나와요. 겹치는 허리·코트 밑단은 옷 파츠에 그려서 가려요. 코트 자락을 따로 흔들고 싶어지면 그때 `leg_front`를 몸통 아래로 내리고 자락 레이어를 하나 더 둬요.

**무기의 z는 상태에 따라 바뀌어요.** 이게 "전투/비전투가 한눈에 구분되는" 핵심이에요.
- 장착: `z = 13` (손 앞)
- 등 거치: `z = 4`, 허리 거치: `z = 6` (`WeaponData.holster_z`)
- 부유형 대기: `z = 13`이지만 손에서 떨어져 캐릭터 옆에 있어요

## 5. 부위(슬롯)와 기준점

모든 파츠는 아래 캔버스 크기와 기준점을 지켜야 뼈에 정확히 붙어요. 기준점은 **뼈의 관절 위치**예요.
자세한 아트 규격(선 두께, 겹침 여유)은 `docs/03_art_direction.md` §2~§5에 있어요.

| 부위 (슬롯) | 캔버스 | 기준점 (x, y) | 기준점 의미 |
|---|---|---|---|
| `head` | 340 × 340 | (170, 300) | 목 |
| `torso` | 280 × 320 | (140, 160) | 골반 |
| `arm_front` / `arm_back` | 120 × 240 | (60, 28) | 어깨 |
| `hand_front` / `hand_back` | 96 × 96 | (48, 48) | 손목 |
| `leg_front` / `leg_back` | 140 × 280 | (70, 26) | 고관절 |
| `cloak` | 360 × 400 | (180, 30) | 목·어깨 |
| `hair_back` | 320 × 380 | (160, 40) | 정수리 |

파일 이름: `art/parts/<레이어>/<레이어>_<번호>_<부위>.png` (예: `outfit_02_arm_front.png`, `hand_01_hand_front.png`)

**슬롯이 앞/뒤로 나뉘었으니 `part_catalog.gd`도 바뀌어요.** 지금 코드의 `slot.trim_suffix("_l").trim_suffix("_r")` 규칙은 없어지고, 슬롯 이름이 곧 파일 이름의 부위가 돼요.

```gdscript
# 🔜 part_catalog.gd 의 SLOTS (3/4 리그)
const SLOTS := {
	"hair_back": ["head"],
	"body": ["head", "torso", "arm_front", "arm_back", "hand_front", "hand_back", "leg_front", "leg_back"],
	"outfit": ["torso", "arm_front", "arm_back", "leg_front", "leg_back"],
	"cloak": ["torso"],
	"face": ["head"],
	"hair_front": ["head"],
	"accessory": ["head"],
	"hand": ["hand_front", "hand_back"],   # 손 포즈 (편 손/쥐는 손)
}
```

## 6. 색칠 규칙

- 명암 5단계: 외곽선, 깊은 그림자, 그림자, 기본, 하이라이트. 빛은 왼쪽 위. (🔜 고해상도에서는 7단계로 늘릴 수 있게 셰이더 uniform을 하나 더 두는 걸 검토)
- **머리카락과 피부는 회색 5단계**로 그려요. 회색 값이 곧 명암 단계 번호예요.

  | 단계 | 회색 값 (R=G=B) |
  |---|---|
  | 외곽선 | 40 |
  | 깊은 그림자 | 95 |
  | 그림자 | 140 |
  | 기본 | 195 |
  | 하이라이트 | 250 |

  `ramp_tint` 셰이더가 이 회색을 고른 머리색/피부색의 5단계 팔레트로 바꿔 칠해요. 그림자는 보라 쪽, 하이라이트는 따뜻한 흰색 쪽으로 색조를 옮겨요(hue shift).
- 얼굴, 옷, 장신구, 손, 무기는 원래 색 그대로 그려요.
- **손 파츠도 같은 회색 규칙**을 써요. 그래야 피부색을 바꿔도 손 색이 같이 따라와요.

## 7. 무기 치환 및 장착/장착해제 시스템

### 7.1 목표

- 무기를 **계속 교체할 수 있어야** 해요. 전투 중에도, 조합 화면에서도.
- **비전투(장착해제)와 전투(장착)** 상태가 시각·모션으로 분명히 드러나야 해요. (레퍼런스: 고스트X의 펫 모드↔전투 모드, 데몬프론트의 정령 대기↔방패)
- 무기를 늘려도 **캐릭터 애니메이션은 안 늘어나야** 해요. → 무기별 그림·그립·손 포즈·연출 세트를 데이터로 분리.

### 7.2 `WeaponData` (Resource)

무기 한 자루가 들고 있는 건 **그림과 숫자 몇 개**뿐이에요. 동작은 `WeaponRig`가 해요.

| 필드 | 타입 | 설명 |
|---|---|---|
| `id` | `String` | 고유 키. 저장/불러오기와 조합 화면에서 이걸로 찾아요 (예: `sword_01`) |
| `weapon_type` | `enum` | `SWORD`, `GREATSWORD`, `GUN`, `GAUNTLET`, `SPEAR` — 장착 방식과 대기 자세를 결정 |
| `texture` | `Texture2D` | 무기 그림. 캔버스 기준점 = 그립(손이 쥐는 지점) |
| `grip_offset` | `Vector2` | `WeaponBone` 원점에서 그립까지의 미세 보정(px). 손 파츠마다 손 모양이 달라서 필요해요 |
| `hand_pose_texture` | `Dictionary` | `{"grip": 쥐는 손 그림, "rest": 편 손 그림}`. 장착하면 `grip`, 해제하면 `rest`로 손 파츠를 바꿔요 |
| `equip_anim_set` | `StringName` | 장착 연출 세트 이름. `AnimationLibrary` 이름과 같아요 (예: `&"sword"`) |
| `display_name` | `String` | UI 표시용 (선택) |
| `holster_offset` | `Vector2` | `HolsterBone`에서의 미세 보정 (선택) |
| `holster_z` | `int` | 거치 시 z_index. 등 거치 4, 허리 거치 6 (선택) |
| `idle_mode` | `enum` | `HIDDEN`, `HOLSTER_BACK`, `HOLSTER_HIP`, `FLOATING` (선택, 확장용) |

```gdscript
class_name WeaponData
extends Resource
## 무기 한 자루의 데이터. 그림·그립·손 포즈·연출 세트 이름만 들고 있어요.
## 동작(장착·해제·교체)은 WeaponRig가 합니다. Spring에 빗대면 DTO/엔티티예요.

enum WeaponType { SWORD, GREATSWORD, GUN, GAUNTLET, SPEAR }
enum IdleMode { HIDDEN, HOLSTER_BACK, HOLSTER_HIP, FLOATING }

@export var id: String = "sword_01"                       ## 저장/불러오기용 고유 키
@export var display_name: String = "기본 검"
@export var weapon_type: WeaponType = WeaponType.SWORD
@export var texture: Texture2D                            ## 기준점 = 그립
@export var grip_offset: Vector2 = Vector2.ZERO           ## 손 기준점 → 그립 보정(px)
@export var hand_pose_texture: Dictionary = {}            ## {"grip": Texture2D, "rest": Texture2D}
@export var equip_anim_set: StringName = &"sword"         ## AnimationLibrary 이름

@export_group("거치/대기 (선택)")
@export var idle_mode: IdleMode = IdleMode.HOLSTER_BACK
@export var holster_offset: Vector2 = Vector2.ZERO
@export var holster_z: int = 4
```

### 7.3 상태: `is_weapon_equipped`

무기 상태는 **불리언 하나 + 전환 중 상태**로 관리해요. 상태를 여러 개 두면 저장·복구가 지저분해져요.

| 상태 | `is_weapon_equipped` | 애니메이션 | 앞손 파츠 | 무기 |
|---|---|---|---|---|
| `UNARMED` | `false` | `idle_unarmed` | `rest` (편 손) | 숨김 / `HolsterBone` 거치 / 부유 |
| `EQUIPPING` | `true` (전환 시작 시) | `equip_<set>` | `rest` → `grip` | `WeaponBone`에 나타남 |
| `ARMED` | `true` | `idle_armed` | `grip` (쥐는 손) | `WeaponBone`, z 최상 |
| `UNEQUIPPING` | `false` (전환 시작 시) | `unequip_<set>` | `grip` → `rest` | 사라짐 / 거치로 이동 |

전환은 **한 방향으로만** 이어져요. `EQUIPPING` 중에 다시 장착을 눌러도 무시하고, `UNEQUIPPING` 중 교체 요청은 1회만 버퍼에 담아 전환이 끝난 뒤 실행해요. (연타로 손 파츠와 무기가 어긋나는 사고를 막아요)

### 7.4 `WeaponRig` (노드)

`PaperDollCharacter` 아래에 붙는 노드예요. 무기 그림은 `WeaponBone`의 자식 Sprite2D로 두고, `HolsterBone` 쪽에 거치용 Sprite2D를 하나 더 둬요.

```gdscript
class_name WeaponRig
extends Node2D
## 무기 장착/해제/교체를 담당합니다. PaperDollCharacter 아래 WeaponRig 노드로 붙입니다.
## 손 파츠 교체와 애니메이션 재생은 PaperDollCharacter에게 요청합니다.
## 공식 문서: Resource https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html

signal weapon_equipped(weapon: WeaponData)
signal weapon_unequipped(weapon: WeaponData)
signal weapon_swapped(from_weapon: WeaponData, to_weapon: WeaponData)

enum State { UNARMED, EQUIPPING, ARMED, UNEQUIPPING }

@export var weapon: WeaponData                  ## 현재 들고 있는(또는 들 예정인) 무기
@export var is_weapon_equipped: bool = false    ## 이 값이 전투/비전투의 기준

var state: State = State.UNARMED

## 무기를 꺼내 듭니다: 연출 재생 → 손은 쥐는 손 → 무기 표시 → idle_armed
func equip(target: WeaponData = weapon) -> void:
	if target == null or state == State.EQUIPPING or state == State.ARMED:
		return
	weapon = target
	is_weapon_equipped = true
	state = State.EQUIPPING
	# 1) 손 파츠를 grip으로, 2) WeaponBone 표시, 3) equip_anim_set 연출 재생
	# 4) 연출 종료 콜백에서 state = ARMED, idle_armed 재생

## 무기를 놓습니다: 연출 재생 → 무기 숨김/거치 → 손은 편 손 → idle_unarmed
func unequip() -> void:
	if state == State.UNARMED or state == State.UNEQUIPPING:
		return
	is_weapon_equipped = false
	state = State.UNEQUIPPING
	# 위의 역순. 연출 종료 콜백에서 state = UNARMED, idle_unarmed 재생

## 들고 있는 무기를 다른 무기로 바꿉니다. 전투 중에도 호출할 수 있어요.
func swap(target: WeaponData) -> bool:
	if target == null or target == weapon:
		return false
	# UNARMED면 그냥 weapon만 바꿔요. ARMED면 짧은 swap 연출 후 교체.
	return true
```

`PaperDollCharacter`에 붙는 연결은 세 줄이에요.

```gdscript
# 🔜 paper_doll_character.gd
@onready var weapon_rig: WeaponRig = $WeaponRig

func _ready() -> void:
	weapon_rig.weapon_equipped.connect(_on_weapon_equipped)
	weapon_rig.weapon_unequipped.connect(_on_weapon_unequipped)
	# 손 파츠 교체: weapon_rig가 요청하면 appearance.hand 값을 바꿔 _refresh()를 다시 돌립니다.
```

### 7.5 장착 시퀀스 (무기 꺼내기)

`is_weapon_equipped`를 `true`로 바꾸는 순간부터 `idle_armed`가 시작될 때까지 **0.25~0.35초**. 전투 중에 눌러도 답답하지 않은 길이예요.

| 시각 | 뼈 / 노드 | 그림 | 연출 |
|---|---|---|---|
| 0.00 | `ArmFront`가 허리·등 쪽으로 (또는 `HolsterBone` 방향) | 손 파츠를 `grip`으로 교체 | — |
| 0.05 | `WeaponBone` 표시, scale 0.85 → 1.0, rotation −30° → 0° | 무기 텍스처 | 잔상 1장, 작은 먼지 |
| 0.15 | `ArmFront`가 전투 대기 위치로 회귀, `Torso` 살짝 앞으로 | — | — |
| 0.30 | `idle_armed` 시작 | — | `weapon_equipped` 시그널 |

- 무기 z는 0.05초에 바로 13으로 올려요. 손 뒤로 가려지면 "나왔다"는 느낌이 안 살아요.
- 거치 상태였다면: `HolsterBone`의 그림을 끄고 `WeaponBone` 그림을 켜요. 두 그림이 동시에 보이면 무기가 두 자루로 보여요.
- `EQUIPPING` 동안 이동·공격 입력은 막고, 장착 완료 후 1회만 버퍼에서 꺼내 실행해요.

### 7.6 장착해제 시퀀스 (납도 · 등 거치)

**0.20~0.30초.** `idle_unarmed`로 돌아가는 게 목적이에요.

| 시각 | 뼈 / 노드 | 그림 | 연출 |
|---|---|---|---|
| 0.00 | `ArmFront`가 거치 위치로 이동 | — | — |
| 0.08 | `WeaponBone` scale 1.0 → 0.6, rotation 0° → −60°, alpha 1 → 0 | 무기 사라짐 (또는 `HolsterBone`으로 이동) | 잔상 1장 |
| 0.15 | `HolsterBone` 그림 표시 (등 거치·허리 거치일 때만), z 하향 | 거치 무기 | — |
| 0.22 | 손 파츠 `grip` → `rest` (편 손) | 편 손 | — |
| 0.30 | `idle_unarmed` 시작 | — | `weapon_unequipped` 시그널 |

> **납도(draw-and-sheathe)를 넣을지 정해야 해요.** 검을 등에 꽂는 동작은 팔이 등 뒤로 크게 돌아가서, 팔 그림을 한 장 더 그려야 해요(또는 팔을 몸 뒤로 보내는 z 스왑). 지금은 **"무기를 아래로 내리며 사라지게"** 하는 1단계로 시작하고, 검 계열만 납도 연출을 2단계에서 붙이는 걸 권해요.

### 7.7 무기 교체 (swap)

`ARMED` 상태에서 다른 무기로 바꾸는 건 **0.15~0.25초**. 이 사이에 손 포즈는 `grip` 그대로 두고 무기 그림만 바꿔요.

| 시각 | 내용 |
|---|---|
| 0.00 | 기존 무기 alpha 1 → 0 (0.06초), `WeaponBone` scale 0.9 |
| 0.06 | 새 무기 그림 alpha 0 → 1, scale 0.9 → 1.0 (펀치) |
| 0.20 | `idle_armed` 계속, `weapon_swapped` 시그널 |

- `weapon_type`이 바뀌면 **자세가 바뀌어요.** 검 → 총은 `ArmFront` 각도와 `idle_armed` 자체가 달라요. 그래서 교체 후에는 `equip_anim_set`이 아니라 **`idle_<타입>`** 으로 들어가요.
- 교체 연출 중 `SpringBone2D`(무기)의 `_rest_rotation`을 새 무기 기준으로 다시 잡아줘야 해요. 안 하면 무기가 기울어진 채로 흔들려요.

### 7.8 무기 타입별 차이

| 타입 | 붙는 곳 | 손 포즈 | 대기 자세 |
|---|---|---|---|
| `SWORD` | `WeaponBone` | `grip` | 검끝이 바닥에서 15~20° 위, 팔꿈치 살짝 굽힘 |
| `GREATSWORD` | `WeaponBone` + `WeaponBoneBack` (보조) | `grip` (양손) | 어깨에 걸치거나 바닥에 세움. `HandBack`을 보조 그립 근처에 고정 |
| `GUN` | `WeaponBone` | `grip` (방아쇠 손) | 팔을 들고 조준 방향 고정. `WeaponBone` 회전으로 총구 각도 보정 |
| `GAUNTLET` | `HandFront`에 직접 (또는 `WeaponBone`을 손 중심에) | `hand_pose_texture` 대신 **무기 그림이 손 역할** | 주먹을 든 낮은 자세. 편 손 상태에서는 건틀릿이 사라져 맨손 |
| `SPEAR` | `WeaponBone` | `grip` | 세로로 세워 바닥에 짚음. `HolsterBone`은 등 대각선 |

- **건틀릿이 예외예요.** 손을 가리는 무기라서 손 파츠를 교체하는 대신 무기 그림으로 손을 덮어요. `hand_pose_texture`가 비어 있으면 이 방식으로 동작하게 해요.
- **양손 무기**는 두 손이 하나의 무기에 붙어야 해요. IK를 넣기 전까지는 `HandBack`을 `WeaponBoneBack` 위치에 고정하는 방식으로 시작해요.

### 7.9 대기 모션 차이 (`idle_unarmed` / `idle_armed`)

| | `idle_unarmed` | `idle_armed` |
|---|---|---|
| 숨쉬기 | `Torso` y ±2px, 주기 3.0초 | `Torso` y ±1px, 주기 2.2초 (긴장) |
| 팔 | 팔을 내리고 어깨 힘 빠짐 | 팔을 들고 무기 무게를 버팀 |
| 망토 | `sway_rotation` 진폭 4~5° | 진폭 2~3° (몸이 굳어 있음) |
| 무기 | 없음 / 거치 (정지) | `WeaponBone` 1~2° 미세 흔들림 (`stiffness` 높게) |
| 눈 | 편하게 깜빡임 | 깜빡임 간격 길어짐 (긴장) |

두 애니메이션은 **뼈 이름이 같아서** 하나를 복제해 값만 바꾸면 돼요. 새로 만들 필요 없어요.

### 7.10 저장과 불러오기

`CharacterAppearance`에 두 값을 더해요. 그래야 게임을 껐다 켜도 손에 든 무기가 유지돼요.

```gdscript
# 🔜 character_appearance.gd
@export_group("Weapon")
@export var equipped_weapon_id: String = "":        ## 무기 id. 빈 문자열이면 맨손
@export var weapon_equipped: bool = false:          ## 전투 상태였는지

@export_group("Hand")
@export_range(0, 99) var hand: int = 0:             ## 편 손 기본값
	set(value):
		hand = value
		emit_changed()
```

- 불러올 때: `equipped_weapon_id`로 `resources/weapons/` 에서 `WeaponData`를 찾고(`load("res://resources/weapons/%s.tres" % id)`), `weapon_equipped`가 `true`면 **연출 없이 즉시** `ARMED`로 복원해요. 게임을 켤 때 무기를 뽑는 연출이 나오면 안 돼요.
- 씬 진입 시 "전투 시작" 연출이 필요하면, 복원 후 `equip()`을 한 번 더 부르는 게 아니라 `play("equip_<set>")`만 재생해요.

### 7.11 엣지 케이스

| 상황 | 처리 |
|---|---|
| 장착/해제 중 연타 | 전환 중엔 입력 무시, 마지막 요청 1회만 버퍼링 |
| 피격 중 장착 | 피격 애니메이션이 우선. 장착은 피격 종료 후 1회 실행 |
| 이동 중 장착 | 이동은 계속, 상체만 장착 연출 (`ArmFront`만 움직임) |
| 망토와 무기 관통 | 장착 무기 z는 13이라 망토(z 1)를 항상 앞서요. 문제는 등 거치 — `holster_z`를 4로 두고 망토 위에 그려요 |
| 무기 없는 캐릭터 | `equipped_weapon_id`가 빈 문자열이면 `WeaponRig`는 `UNARMED` 고정, 조합 화면에서 무기 줄을 숨김 |
| 조합 화면 미리보기 | 파츠를 바꿀 때마다 `weapon_rig.swap()`을 연출 없이 호출 (즉시 반영) |
| 무기 교체 후 SpringBone | `_rest_rotation` 재설정 필수 (위 7.7) |
| 같은 무기 재장착 | `target == weapon`이고 `ARMED`면 아무 것도 안 함 |

### 7.12 애니메이션 세트 (`equip_anim_set`)

무기 타입마다 **장착 연출과 대기 자세가 달라요.** 그래서 `AnimationPlayer`에 타입별 `AnimationLibrary`를 붙이고, `equip_anim_set`이 그 이름을 가리켜요.

```
AnimationPlayer
├ (기본) idle_unarmed, walk_unarmed, hurt
├ "sword"   : equip, unequip, idle_armed, attack_1, attack_2
├ "gun"     : equip, unequip, idle_armed, aim, fire
└ "gauntlet": equip, unequip, idle_armed, punch_1
```

- 이름 규칙: `<세트>/<동작>` (예: `sword/equip`). 코드에서는 `"%s/equip" % equip_anim_set`로 찾아요.
- 연출 애니메이션은 **뼈만 움직이고, 그림 교체는 코드가 해요.** 그래야 무기가 바뀌어도 같은 연출을 써요.
- 세트에 `equip`이 없으면 공용 `default/equip`을 써요. 무기를 늘릴 때 연출을 안 만들어도 동작하게 하는 안전장치예요.

### 7.13 확장 여지

| 확장 | 방법 |
|---|---|
| **부유형 대기** (고스트X 펫 모드) | `idle_mode = FLOATING`이면 `WeaponBone`을 손에서 떼어 캐릭터 옆 오프셋으로 두고 `SpringBone2D`로 따라다니게 해요. 장착하면 손으로 날아와 붙어요 (0.2초 트윈) |
| 등 거치 / 허리 거치 / 납도 | `idle_mode` + `holster_offset` + `holster_z`. 납도는 검 계열 전용 팔 그림 1장 |
| 무기 내구도·파괴 | `WeaponData`에 `durability`. 부서지면 `unequip()` 후 무기를 지우고 `idle_unarmed` |
| 무기 강화·이펙트 | `WeaponData`에 `overlay_texture`(잔광), `trail`(공격 궤적). 그림 위에 한 장 더 |
| 양손 IK | `WeaponBoneBack`을 목표점으로 `HandBack` IK. 7.8의 고정 방식에서 교체 |

## 8. 새 파츠 추가하기

1. `docs/03_art_direction.md` §2~§5의 규격대로 PNG를 넣어요. (Aseprite를 쓰면 `tools/export_aseprite.sh` 가 이름과 폴더를 맞춰 내보내 줘요)
2. `scripts/character/part_catalog.gd`의 `VARIANTS`에서 해당 레이어 배열 끝에 변형 이름을 추가해요. 예: `"outfit_04"`
3. 실행하면 조합 화면의 "옷" 줄에 4번째가 생겨요. 애니메이션은 아무것도 안 해도 그대로 적용돼요.
4. **앞/뒤 슬롯을 둘 다 채워야 해요.** `outfit_04`를 추가했다면 `outfit_04_torso`, `outfit_04_arm_front`, `outfit_04_arm_back`, `outfit_04_leg_front`, `outfit_04_leg_back` 다섯 장이 필요해요. 하나가 없으면 그 부위만 빈 채로 나와요.

## 9. 새 무기 추가하기

1. 무기 그림을 그려요. 캔버스 기준점이 **그립**이에요.
2. 손 포즈 두 장(쥐는 손 / 편 손)을 그려요. 무기마다 손 모양이 달라서 무기 폴더에 같이 둬요.
3. `resources/weapons/<id>.tres`를 만들어 `WeaponData`를 채워요: `id`, `weapon_type`, `texture`, `grip_offset`, `hand_pose_texture`, `equip_anim_set`, `idle_mode`.
4. `equip_anim_set`에 해당하는 `AnimationLibrary`가 없으면 공용 `default`를 써요. 타입별 자세를 만들고 싶으면 라이브러리를 추가해요.
5. 조합 화면의 "무기" 줄에 자동으로 생겨요 (`WeaponData`를 스캔해서 목록을 만들어요).

## 10. 새 애니메이션 추가하기

1. `paper_doll_character.tscn`을 열고 아래 패널에서 **Animation** 탭 → Animation ▸ New.
2. 뼈(`Hip`, `Torso`, `ArmFront` ...)를 선택하고 Inspector에서 position/rotation 옆 열쇠 아이콘으로 키를 찍어요.
3. 키 사이 곡선(Easing)을 바꾸면 움직임이 부드러워져요. 걷기의 팔 흔들기가 그 예예요.
4. 스크립트에서 `character.play("이름")`으로 재생해요.

**고해상도 주의:** 회전이 자유로워졌지만, **관절이 벌어지는 각도**는 여전히 한계예요. §5의 회전 한계표를 넘기면 틈이 보여요. 큰 동작은 그 자세 전용 팔·다리 그림을 한 장 더 그리는 게 깔끔해요.

## 11. 다음 단계 (구현 순서)

| 단계 | 내용 |
|---|---|
| **P0 리그 교체** | 뼈대를 3/4로 (`ArmFront/Back`, `HandFront/Back`, `LegFront/Back`, `Cloak`, `HolsterBone`), z 표 적용, `PartCatalog.SLOTS` 갱신, `flip_h` 제거, 텍스처 필터 Linear·픽셀 스냅 끔 |
| **P1 무기 데이터** | `WeaponData` + `resources/weapons/*.tres` + 조합 화면 "무기" 줄 + 저장/불러오기 |
| **P2 장착/해제** | `WeaponRig` 상태 전환, 손 파츠 교체, `WeaponBone` 표시, `idle_armed`/`idle_unarmed`, 연출 없이 즉시 전환부터 |
| **P3 연출** | `equip`/`unequip` 애니메이션 세트, 잔상, 교체(swap) 연출, 타입별 자세(검·총·건틀릿) |
| **P4 대기 확장** | 등 거치/납도, 부유형 대기(`FLOATING`), 양손 무기 보조 그립 |
| **P5 생동감** | 눈 깜빡임 타이머, `SpringBone2D` 튜닝, 보일링 라인 셰이더 |

## 12. 알려진 제약

- 지금 임시 그림은 **정면 2등신**이라 3/4 리그에 그대로 못 써요. P0 이후 조합 화면은 새 규격 견본이 들어올 때까지 빈 슬롯이 보여요.
- 리그를 바꾸면 `paper_doll_character.tscn`의 기존 `idle`/`walk` 애니메이션 키가 무효가 돼요. 뼈 이름이 바뀌기 때문이에요. P0에서 애니메이션을 다시 찍어야 해요.
- `README.md`, `project.godot`(`config/description`), `docs/01`에 남은 "도트" 표현은 P0에서 함께 정리해야 해요.

공식 문서: [Cutout animation](https://docs.godotengine.org/en/stable/tutorials/animation/cutout_animation.html), [2D skeletons](https://docs.godotengine.org/en/stable/tutorials/animation/2d_skeletons.html), [Introduction to the animation features](https://docs.godotengine.org/en/stable/tutorials/animation/introduction.html), [Resources](https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html)
