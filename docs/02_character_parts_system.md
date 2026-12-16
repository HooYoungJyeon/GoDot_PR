# 캐릭터 파츠 조합 시스템 (고해상도 컷아웃 · 3/4 측면 · 무기 장착 · 펫 변신)

베이스 몸 하나에 머리카락, 얼굴, 옷, 장신구를 갈아 끼우고 — **손에 쥔 무기까지 갈아 끼워** 캐릭터를 만드는 시스템이에요.
그 무기가 **평상시엔 캐릭터를 따라다니는 펫**일 수도 있어요. 펫이 무기로 변해 손에 붙는 이중 베이스 틀은 §8에 있어요.
부위 그림을 **뼈(Skeleton2D)에 붙여 움직이는** 컷아웃 방식이고, 무기는 `WeaponBone` 하나만 바꾸면 모든 캐릭터·모든 애니메이션에 그대로 적용돼요.

> **표시 규칙**: ✅ 지금 코드에 있음 · 🔜 이 문서의 설계(다음 구현)
> **P0 완료 + 일러스트 파츠 적용(PR #3)**: 리그는 **3/4 측면 고해상도**(`character_rig.tscn`)이고,
> 그림은 이제 도형 견본이 아니라 **일러스트 시트에서 잘라 낸 파츠**입니다
> (`art/source/character_sheet_sd.png` → `tools/build_illustration_parts.py` → `art/parts/`, `art/weapons/`).
> 파츠가 풀컬러라 `ramp_tint` 셰이더는 기본 **꺼져** 있습니다(`use_ramp = false`).
> 남은 것은 **무기 장착 시스템**(§7)과 **펫↔무기 변신 베이스**(§8)이고, P1부터 이어서 얹어요.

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
[CharacterAppearance (.tres)] --changed--> [CharacterRig 씬]
  머리=1, 옷=0, 머리색=분홍                    부위별 Sprite2D에 그림과 색을 입힘
  장착무기=sword_01, 장착=true                            ↑
         ↑                                    PartCatalog: (레이어, 번호, 부위) → 그림 파일
  조합 화면이 값을 바꿈

[WeaponRig] --equip/unequip/swap--> [WeaponBone]에 무기 그림 + 손 파츠 교체 + 애니메이션 세트
      ↑                                   ↑
  WeaponData (.tres)                 equip_anim_set → AnimationLibrary

[WeaponPetRig] --PET_FORM ↔ WEAPON_FORM--> 펫은 PetFollowAnchor를 따라 부유하다가,
      ↑                                   장착하면 WeaponBone으로 날아가 무기가 됨 (자체 Skeleton2D)
  PetWeaponData (.tres) = WeaponData + 펫 형태·따라오기·변신 연출 데이터

[AnimationPlayer] --> 뼈(Hip, Torso, ArmFront ...)를 움직임 --> 붙어 있는 그림이 따라감
[SpringBone2D]    --> 뒷머리·망토·무기 뼈가 몸보다 한 박자 늦게 따라옴 (2차 움직임)
```

| 파일 | 역할 | 상태 |
|---|---|---|
| `scripts/character/character_appearance.gd` | 외형 데이터 (Resource). 파츠 번호·색·장착 무기 | ✅ |
| `scripts/character/part_catalog.gd` | 레이어 목록, 레이어별 부위(슬롯), 변형 목록 | ✅ |
| `scenes/character/character_rig.tscn` / `.gd` | 3/4 측면 뼈대와 부위별 Sprite2D, `PetFollowAnchor` 표지 5종, 대기/걷기 애니메이션, 피격 번쩍임 | ✅ |
| `scripts/character/spring_bone_2d.gd` | 머리카락, 옷자락, 무기용 2차 움직임 뼈 | ✅ |
| `scripts/character/color_ramp.gd`, `shaders/ramp_tint.gdshader` | 기본색 하나로 5단계 팔레트를 만들어 회색 파츠를 칠함 | ✅ |
| `scenes/customizer/customizer.tscn` / `.gd` | 조합 화면 (파츠, 색, 무기, 애니메이션 확인, 저장/불러오기) | ✅ |
| `scripts/autoload/game_state.gd` | 플레이어 외형 저장/불러오기 (전역) | ✅ |
| `scripts/character/weapon_data.gd` | 무기 데이터 (Resource): 그림·타입·그립·손 포즈·애니메이션 세트 | 🔜 |
| `scripts/character/weapon_rig.gd` | 장착/해제/교체 상태와 연출 실행 | 🔜 |
| `resources/weapons/*.tres` | 무기 데이터 파일 | 🔜 |
| `scripts/character/pet_weapon_data.gd` | 펫-무기 데이터 (Resource): `WeaponData` + 펫 형태·앵커·변신 연출 | 🔜 |
| `scenes/pet/weapon_pet_rig.tscn` / `scripts/character/weapon_pet_rig.gd` | 펫 한 마리의 독립 리그: 자체 `Skeleton2D`, 두 형태, 따라오기 | 🔜 |
| `resources/pets/*.tres` | 펫-무기 데이터 파일 (`PetWeaponData`) | 🔜 |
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
  │ ├ PetFollowAnchor (표지)          ← 펫이 따라다니는 목표점 (그림 없는 마커, §8.2)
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

펫이 있는 캐릭터는 씬 뿌리가 두 리그를 거느려요. **펫은 `Skeleton2D`의 자식이 아니에요** — 자기 뼈대를 가진 독립 씬이라 밖에 둡니다(§8.2).

```
CharacterRig (씬 루트, Node2D)      ← character_rig.tscn (P0에서 paper_doll_character 에서 이름 변경)
├ Skeleton2D                       ← 위 트리 (Hip·Torso·WeaponBone·PetFollowAnchor)
├ WeaponRig                        ← 장착/해제/교체 상태 (§7.4)
├ WeaponPetRig                     ← 펫 한 마리. 자체 Skeleton2D를 가진 독립 씬 (§8.2)
└ AnimationPlayer                  ← 애니메이션은 리그별로 따로 (캐릭터 ↔ 펫)
```

정면 리그에서 3/4 리그로 바뀐 것 (P0):

| | 정면 (이전) | 3/4 측면 (지금) |
|---|---|---|
| 팔 | `ArmL` / `ArmR`, 오른팔은 `flip_h` | ✅ `ArmFront` / `ArmBack` + `HandFront` / `HandBack` |
| 다리 | `LegL` / `LegR` | ✅ `LegFront` / `LegBack` |
| 무기 | 없음 | ✅ 뼈만: `WeaponBone` (앞손 아래), `WeaponBoneBack` (보조), `HolsterBone` (거치) — 동작은 P1~P4 |
| 망토 | 없음 | ✅ `Cloak` (SpringBone2D) |
| 펫(동행체) | 없음 | ✅ 표지만: `PetFollowAnchor` 5종 — 리그는 P6 (§8) |
| 반전 | `flip_h`로 오른쪽 생성 | ✅ **반전 금지** — 앞/뒤를 각각 그려요 |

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
| 4 | 거치 무기 · 펫(어깨·등 뒤) | 등 거치 무기는 `WeaponData.holster_z`로 조정 (허리 거치는 6). 펫은 `follow_z` (기본 4) |
| 5 | `torso` | 몸통 + 옷 |
| 6 | `leg_front` · 펫(허리 옆) | 앞다리, 땅에 붙어 걷는 펫 |
| 7 | `head` | 머리 |
| 8 | `face` | 얼굴 |
| 9 | `hair_front` | 앞머리 |
| 10 | `accessory` | 장신구 |
| 11 | `arm_front` | 앞팔 |
| 12 | `hand_front` · 펫(앞 부유) | 앞손, 화면 앞에서 뜨는 연출형 펫 |
| 13 | 장착 무기 · 비행 중인 펫 | 손에 든 무기 · 무기로 변하는 중인 펫 — 가장 앞 |

- `leg_front`(6)가 `torso`(5)보다 위인 이유: 3/4에서는 앞다리가 몸통 앞으로 나와요. 겹치는 허리·코트 밑단은 옷 파츠에 그려서 가려요. 코트 자락을 따로 흔들고 싶어지면 그때 `leg_front`를 몸통 아래로 내리고 자락 레이어를 하나 더 둬요.
- **펫의 z는 앵커로 골라요**: 어깨·등 뒤 4, 허리 옆 6, 앞 12, 비행·무기 형태 13. `PetWeaponData.follow_z`가 0이면 §8.2의 앵커 기본값을 써요. 같은 z끼리 겹치면 노드 순서로 그려져 층이 바뀌는 순간이 튀므로, 펫이 캐릭터와 실제로 겹치는 자리(어깨)는 비어 있는 값(4)을 써요.

**무기의 z는 상태에 따라 바뀌어요.** 이게 "전투/비전투가 한눈에 구분되는" 핵심이에요.
- 장착: `z = 13` (손 앞)
- 등 거치: `z = 4`, 허리 거치: `z = 6` (`WeaponData.holster_z`)
- 부유형 대기: `z = 13`이지만 손에서 떨어져 캐릭터 옆에 있어요

## 5. 부위(슬롯)와 기준점

모든 파츠는 아래 캔버스 크기와 기준점을 지켜야 뼈에 정확히 붙어요. 기준점은 **뼈의 관절 위치**예요.
자세한 아트 규격(선 두께, 겹침 여유)은 `docs/03_art_direction.md` §2~§5에 있어요.

| 부위 (슬롯) | 캔버스 | 기준점 (x, y) | 기준점 의미 |
|---|---|---|---|
| `head` | 186 × 208 | (115, 204) | 목 |
| `torso` | 281 × 348 | (142, 226) | 골반 |
| `arm_front` | 139 × 260 | (69, 61) | 어깨 |
| `arm_back` | 153 × 247 | (103, 52) | 어깨 |
| `hand_front` | 86 × 90 | (37, 34) | 손목 |
| `hand_back` | 93 × 119 | (44, 32) | 손목 |
| `leg_front` | 133 × 257 | (76, 56) | 고관절 |
| `leg_back` | 169 × 253 | (108, 54) | 고관절 |
| `cloak` | 310 × 217 | (126, 49) | 목·어깨 |
| `hair_front` | 181 × 149 | (114, 200) | 목 (Head 뼈 기준) |
| `hair_back` | 176 × 169 | (85, 41) | 정수리 |
| `weapon` (sword_01) | 572 × 263 | (113, 109) | 그립 |

조립할 때 뼈만 옮기는 미세 보정(`RETOUCH`, `tools/build_illustration_parts.py`)이 하나 있어요.
`Head` 는 코트 깃 안쪽으로 28px, `ArmFront`/`ArmBack` 은 어깨 구멍 쪽으로 14px(아래로 6px),
`Cloak` 은 왼쪽 18px·위 8px 입니다. (목이 떠 보이고 어깨가 벌어져 보이던 것 보정)

파일 이름: `art/parts/<레이어>/<레이어>_<번호>_<부위>.png` (예: `outfit_02_arm_front.png`, `hand_01_hand_front.png`)

**슬롯이 앞/뒤로 나뉘었으니 `part_catalog.gd`도 바뀌어요.** 지금 코드의 `slot.trim_suffix("_l").trim_suffix("_r")` 규칙은 없어지고, 슬롯 이름이 곧 파일 이름의 부위가 돼요.

```gdscript
# ✅ part_catalog.gd 의 SLOTS (3/4 리그)
const SLOTS := {
	"hair_back": ["head"],
	"body": ["head"],   # 지금 세트는 머리(얼굴 포함)만. 맨살 팔·다리 파츠를 넣으면 슬롯을 늘립니다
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
  셰이더의 `use_ramp` 유니폼을 **켜야** 동작해요 (기본값은 꺼짐).
- 얼굴, 옷, 장신구, 손, 무기는 원래 색 그대로 그려요.
- **지금 파츠(일러스트 시트에서 잘라 낸 한 세트)는 전부 풀컬러**라 `use_ramp = false` 로 둡니다.
  머리 그림에 얼굴이 함께 들어 있어 `face` 레이어는 비어 있어요(표정은 §9의 방식으로 나중에 추가).
- **손 파츠도 같은 회색 규칙**을 써요. 그래야 피부색을 바꿔도 손 색이 같이 따라와요. (지금 손은 장갑이라 풀컬러)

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
| `idle_mode` | `enum` | `HIDDEN`, `HOLSTER_BACK`, `HOLSTER_HIP`, `FLOATING`, `PET_FOLLOW` (선택, 확장용). `PET_FOLLOW`는 펫 형태로 돌아간다는 뜻이고 `PetWeaponData` 기본값이에요 (§8) |

```gdscript
class_name WeaponData
extends Resource
## 무기 한 자루의 데이터. 그림·그립·손 포즈·연출 세트 이름만 들고 있어요.
## 동작(장착·해제·교체)은 WeaponRig가 합니다. Spring에 빗대면 DTO/엔티티예요.

enum WeaponType { SWORD, GREATSWORD, GUN, GAUNTLET, SPEAR }
enum IdleMode { HIDDEN, HOLSTER_BACK, HOLSTER_HIP, FLOATING, PET_FOLLOW }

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
| `UNARMED` | `false` | `idle_unarmed` | `rest` (편 손) | 숨김 / `HolsterBone` 거치 / 부유 / **펫 형태로 따라다님** (§8) |
| `EQUIPPING` | `true` (전환 시작 시) | `equip_<set>` | `rest` → `grip` | `WeaponBone`에 나타남 |
| `ARMED` | `true` | `idle_armed` | `grip` (쥐는 손) | `WeaponBone`, z 최상 |
| `UNEQUIPPING` | `false` (전환 시작 시) | `unequip_<set>` | `grip` → `rest` | 사라짐 / 거치로 이동 |

전환은 **한 방향으로만** 이어져요. `EQUIPPING` 중에 다시 장착을 눌러도 무시하고, `UNEQUIPPING` 중 교체 요청은 1회만 버퍼에 담아 전환이 끝난 뒤 실행해요. (연타로 손 파츠와 무기가 어긋나는 사고를 막아요)

### 7.4 `WeaponRig` (노드)

`CharacterRig` 아래에 붙는 노드예요. 무기 그림은 `WeaponBone`의 자식 Sprite2D로 두고, `HolsterBone` 쪽에 거치용 Sprite2D를 하나 더 둬요.

```gdscript
class_name WeaponRig
extends Node2D
## 무기 장착/해제/교체를 담당합니다. CharacterRig 아래 WeaponRig 노드로 붙입니다.
## 손 파츠 교체와 애니메이션 재생은 CharacterRig에게 요청합니다.
## 공식 문서: Resource https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html

signal weapon_equipped(weapon: WeaponData)
signal weapon_unequipped(weapon: WeaponData)
signal weapon_swapped(from_weapon: WeaponData, to_weapon: WeaponData)

enum State { UNARMED, EQUIPPING, ARMED, UNEQUIPPING }

@export var weapon: WeaponData                  ## 현재 들고 있는(또는 들 예정인) 무기
@export var is_weapon_equipped: bool = false    ## 이 값이 전투/비전투의 기준
@export var pet_rig: WeaponPetRig               ## 펫 형태가 있는 무기일 때만 (없으면 null, §8.6)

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

`CharacterRig`에 붙는 연결은 세 줄이에요.

```gdscript
# character_rig.gd (P1에서 추가)
@onready var weapon_rig: WeaponRig = $WeaponRig

func _ready() -> void:
	weapon_rig.weapon_equipped.connect(_on_weapon_equipped)
	weapon_rig.weapon_unequipped.connect(_on_weapon_unequipped)
	# 손 파츠 교체: weapon_rig가 요청하면 appearance.hand 값을 바꿔 _refresh()를 다시 돌립니다.
```

### 7.5 장착 시퀀스 (무기 꺼내기)

> 펫 형태가 있는 무기(`PetWeaponData`)는 이 시퀀스 대신 **§8.4의 "펫이 날아와 무기가 되는" 시퀀스**를 써요. 아래 숫자는 펫 없는 순수 무기 기준이에요.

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

> 펫 형태가 있는 무기는 **§8.4의 "무기가 풀려 펫으로 돌아가는" 시퀀스**를 써요. 납도 팔 그림이 필요 없어서 오히려 제작비가 즐어요.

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
- **펫-무기(`PetWeaponData`)도 같은 값 하나로 복원돼요.** 찾을 때 `resources/weapons/` 다음에 `resources/pets/`를 봐요. `weapon_equipped == false`면 펫 형태로 앵커에 즉시 붙이고, `true`면 무기 형태로 즉시 세팅해요 (§8.4 "연출 없이"). 저장 항목을 늘리지 않아도 두 형태가 다 복원돼요.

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
| 펫-무기 (펫 형태가 있는 무기) | 위 표 대신 §8.8의 펫 전용 엣지 케이스를 봐요 |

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
| **부유형 대기** (고스트X 펫 모드) | `idle_mode = FLOATING`이면 `WeaponBone`을 손에서 떼어 캐릭터 옆 오프셋으로 두고 `SpringBone2D`로 따라다니게 해요. 장착하면 손으로 날아와 붙어요 (0.2초 트윈). 이 표의 `FLOATING`은 **그림 한 장이 떠 있는 간단한 버전**이고, 살아 있는 펫(꼬리·날개·두 형태)은 §8이에요 |
| 등 거치 / 허리 거치 / 납도 | `idle_mode` + `holster_offset` + `holster_z`. 납도는 검 계열 전용 팔 그림 1장 |
| 무기 내구도·파괴 | `WeaponData`에 `durability`. 부서지면 `unequip()` 후 무기를 지우고 `idle_unarmed` |
| 무기 강화·이펙트 | `WeaponData`에 `overlay_texture`(잔광), `trail`(공격 궤적). 그림 위에 한 장 더 |
| 양손 IK | `WeaponBoneBack`을 목표점으로 `HandBack` IK. 7.8의 고정 방식에서 교체 |

## 8. 펫↔무기 변신 (무기 전환 가능한 동행체) 베이스

### 8.1 목표와 레퍼런스

고스트X의 요괴병기, 데몬프론트의 정령처럼 **평상시엔 캐릭터를 따라다니는 펫, 전투에 들어가면 그 펫이 무기로 변해 손에 붙는** 구조예요. §7이 "무기를 꺼내 든다"였다면, 이 절은 그 무기의 **평상시 모습이 살아 있는 펫**인 경우예요.

- 펫 모습과 무기 모습은 **같은 존재의 두 형태**예요. 색·문양·실루엣 모티프를 공유해 "변신했다"고 읽혀야 해요 → `docs/03_art_direction.md` §12.
- 두 형태를 리소스 하나(`PetWeaponData`)에 담아, 조합 화면·저장/불러오기·교체가 §7의 흐름을 그대로 써요. 펫을 늘리는 비용이 캐릭터 애니메이션 쪽으로 번지지 않아요.
- 펫 형태가 없는 순수 무기는 §7 그대로 동작해요. **상위 호환**이에요.

### 8.2 이중 베이스 틀: `CharacterRig` + `WeaponPetRig`

두 리그가 역할을 나눠 가져요. **캐릭터는 캐릭터대로, 펫은 펫대로 자기 `Skeleton2D`를 가져요.** 한 리그에 다 넣으면 펫이 팔 뼈의 회전과 애니메이션 세트를 물려받아, 펫만의 부유·꼬리 흔들림을 따로 만들 수 없어요.

| 리그 | 무엇인가 | 반드시 가진 것 |
|---|---|---|
| **`CharacterRig`** (씬 루트) | 3/4 측면 SD 캐릭터 뼈대 (§3) | `PetFollowAnchor`(펫이 따라다닐 목표점), `WeaponBone`(무기가 붙는 손), `WeaponRig` |
| **`WeaponPetRig`** (독립 씬) | 펫 한 마리의 뼈대와 두 형태 | 자체 `Skeleton2D`(몸통·머리/코어·꼬리·날개 `SpringBone2D`), 자체 `AnimationPlayer`, 두 형태 그룹, 변신 VFX |

```
CharacterRig (Node2D)
├ Skeleton2D                  ← §3의 캐릭터 뼈대. 여기에 PetFollowAnchor·WeaponBone이 있어요
├ WeaponRig                   ← 장착/해제/교체 상태 (§7.4)
├ WeaponPetRig                ← 펫 한 마리. 자체 Skeleton2D를 가진 독립 씬
└ AnimationPlayer             ← 캐릭터 애니메이션 (펫 애니메이션은 펫 씬 안에 따로)
```

- `WeaponPetRig`는 **`Skeleton2D`의 자식이 아니에요.** 루트의 자식으로 두고, `PetFollowAnchor`·`WeaponBone`의 전역 위치를 읽어 스스로 따라가요. 그래야 팔을 휘두를 때 펫이 같이 휘둘리지 않고, 펫의 `SpringBone2D`도 자기 기준으로 흔들려요.
- `CharacterRig`는 P0에서 `paper_doll_character.tscn/.gd`를 `character_rig.tscn/.gd`로 바꾼 이름이에요(`.uid`는 그대로 유지돼 참조가 안 깨져요). `PetFollowAnchor` 표지도 P0에서 함께 넣었어요.
- 두 리그의 애니메이션은 섞이지 않아요. 전환 타이밍만 `WeaponRig`가 두 리그에 같은 시각으로 명령해서 맞춰요 (§8.4).
- 그리는 순서는 `z_index`로만 정해요 (§4).

**`PetFollowAnchor` (캐릭터 쪽 표지)**

`Torso`의 자식으로 두는 것이 기본이에요. 캐릭터가 숨쉴 때 어깨가 1~2px 오르면 펫도 같이 살짝 따라 올라가서 "같이 숨쉬는" 느낌이 나요.

| 표지 | 위치 | 기본 z | 쓰는 곳 |
|---|---|---|---|
| `AnchorShoulderBack` (기본) | 어깨 뒤·등 위 | 4 | 등 뒤에서 따라다니는 기본형 |
| `AnchorBackCenter` | 등 한가운데 | 4 | 큰 펫 (날개·망토형) |
| `AnchorHeadTop` | 머리 위 | 10 | 작은 정령형 (겹침이 없어 z가 자유로워요) |
| `AnchorHipSide` | 골반 옆 | 6 | 땅에 붙어 걷는 펫 |
| `AnchorShoulderFront` | 앞어깨 옆 | 12 | 화면 앞에서 떠 있는 연출형 |

- 다섯 개 이상은 처음부터 만들지 않아요. 위치는 씬에서 눈으로 맞추고, **캐릭터별 미세 보정만 `follow_offset`** 으로 해요. 표지는 `Node2D`라 그림이 없어요 (에디터에서만 보이는 십자 표시).
- 무기를 쥔 손이 바뀌면(`WeaponBone`이 `HandBack`으로) 앞/뒤 앵커를 맞바꿔 써요. 앵커를 뼈에 직접 매달지 않고 **표지로 둔 이유**예요.

**`WeaponPetRig` 뼈대**

```
WeaponPetRig (Node2D)
├ Skeleton2D
│ └ PetRoot (부유 기준점)         ← 부유 사인파·따라오기 지연은 이 뼈의 위치로
│   ├ PetBody                     ← pet_body
│   │ ├ PetHead (코어)            ← pet_head / pet_core
│   │ ├ PetTail (SpringBone2D)    ← pet_tail (2차 움직임)
│   │ └ PetWing (SpringBone2D)    ← pet_wing (선택)
│   ├ PetForm                     ← 펫 형태 그림 (몸통·머리·꼬리·날개)
│   └ WeaponForm                  ← 무기 형태 그림 1장 (= PetWeaponData.texture)
├ AnimationPlayer                 ← pet/idle, pet/alert, pet/transform_out, pet/transform_in
└ TransformVfx (GPUParticles2D 또는 Sprite2D 원샷)
```

- **두 형태는 뼈를 공유해요.** `PetForm`과 `WeaponForm`을 `PetRoot` 아래 형제로 두고 `visible`만 바꿔요. 전환 중에 둘이 같이 보이는 프레임이 있으면 안 돼요 — **같은 프레임에 있고 그걸 끄고 켜요.**
- `WeaponForm`은 `PetWeaponData.texture`와 **같은 파일**을 써요(그립 기준점도 같은 자리). 그래서 펫이 무기로 바뀐 뒤 `WeaponBone`으로 넘겨도 그림이 튀지 않아요.
- 펫 뼈는 6~8개면 충분해요. 관절 처리(§5)는 펫에도 그대로 적용돼요 — 꼬리·날개는 `SpringBone2D`로 흔들고, 목은 ±25° 안에서만 돌려요.

### 8.3 `PetWeaponData` (Resource) — `WeaponData` 확장

**`WeaponData`를 상속해요.** 새 타입을 따로 만들면 `WeaponRig`·조합 화면·저장/불러오기가 두 가닥으로 갈라져요. `PetWeaponData`는 `WeaponData`를 그대로 쓰고 **펫 형태 데이터만 더해요.**

| 필드 | 타입 | 설명 |
|---|---|---|
| *(상속)* `id`, `weapon_type`, `texture`, `grip_offset`, `hand_pose_texture`, `equip_anim_set` | | §7.2와 같아요. `texture`가 곧 **무기 형태 그림**이에요 (발주서의 `weapon_texture`) |
| `pet_rig_scene` | `PackedScene` | 펫 한 마리의 씬. 비어 있으면 순수 무기(§7)로 동작해요 |
| `pet_parts` | `Dictionary` | `pet_rig_scene` 대신 쓸 때: 공용 펫 파츠 조합 `{"body": 1, "head": 2, "tail": 0}` |
| `pet_idle_anim` | `StringName` | 펫 대기 애니메이션 이름 (기본 `&"pet/idle"`) |
| `pet_alert_anim` | `StringName` | 피격·발견 반응 (선택, 기본 `&"pet/alert"`) |
| `follow_anchor` | `enum` | `SHOULDER_BACK`, `BACK_CENTER`, `HEAD_TOP`, `HIP_SIDE`, `SHOULDER_FRONT` |
| `follow_offset` | `Vector2` | 앵커에서의 미세 보정. 캐릭터마다 어깨 높이가 달라서 필요해요 |
| `follow_z` | `int` | 펫 형태일 때 z_index. 0이면 앵커 기본값 (§8.2 표) |
| `follow_smoothing` | `float` | 따라오는 지연. 8~12 (높을수록 빨리 붙어요) |
| `float_amplitude` | `float` | 부유 진폭(px). 4~10 |
| `float_speed` | `float` | 부유 주기(Hz). 0.3~0.6 |
| `float_rotation` | `float` | 부유하거나 방향을 바꿀 때 기우는 각도(도). 2~4 |
| `pet_scale` | `float` | 펫 그림 배율. 기본 1.0 (아트 규격이 캐릭터 키의 35~45%) |
| `transform_vfx` | `PackedScene` | 변신 순간 1회 재생할 이펙트 |
| `transform_duration` | `float` | 장착 변신 길이(초). 기본 0.28 |
| `return_duration` | `float` | 펫으로 돌아오는 길이(초). 기본 0.24 |
| `transform_sfx` | `StringName` | 변신 효과음 키 (선택) |
| `can_equip` | `bool` | `false`면 동행 전용 펫 — 장착 요청을 무시하고 조합 화면에서 장착 버튼을 숨겨요 |

```gdscript
class_name PetWeaponData
extends WeaponData
## 펫 형태와 무기 형태를 함께 가진 무기 데이터.
## 무기 쪽은 WeaponData 그대로 쓰고, 펫 쪽(씬·앵커·부유·변신 연출)만 더해요.
## 동작은 WeaponPetRig가 해요. WeaponData와 마찬가지로 값만 든 DTO예요.

enum FollowAnchor { SHOULDER_BACK, BACK_CENTER, HEAD_TOP, HIP_SIDE, SHOULDER_FRONT }

@export_group("펫 형태")
@export var pet_rig_scene: PackedScene                 ## 펫 씬. 비우면 순수 무기(§7)
@export var pet_parts: Dictionary = {}                 ## 씬 대신 공용 파츠 조합
@export var pet_idle_anim: StringName = &"pet/idle"
@export var pet_alert_anim: StringName = &"pet/alert"
@export var pet_scale: float = 1.0
@export var can_equip: bool = true                     ## false면 동행 전용

@export_group("따라오기")
@export var follow_anchor: FollowAnchor = FollowAnchor.SHOULDER_BACK
@export var follow_offset: Vector2 = Vector2.ZERO
@export var follow_smoothing: float = 10.0             ## 높을수록 빨리 붙어요
@export var follow_z: int = 0                          ## 0이면 앵커 기본 z
@export var float_amplitude: float = 7.0               ## px
@export var float_speed: float = 0.45                  ## Hz
@export var float_rotation: float = 3.0                ## 도

@export_group("변신 연출")
@export var transform_vfx: PackedScene
@export var transform_duration: float = 0.28
@export var return_duration: float = 0.24
@export var transform_sfx: StringName = &""
```

- **왜 상속인가**: `WeaponRig`의 `equip()`/`swap()`이 `WeaponData`를 받아요. `PetWeaponData`는 그 타입을 만족하므로 §7의 상태 기계·시그널·저장/불러오기를 한 줄도 안 고치고 그대로 써요. 펫이 없는 무기는 `pet_rig_scene`만 비면 되는 거죠.
- `idle_mode`에는 `PET_FOLLOW`를 넣어요. `PetWeaponData`의 기본값이 `PET_FOLLOW`예요(장착해제 = 펫 형태).

### 8.4 상태 전환 흐름

상태는 **두 리그가 나눠 가져요.** 캐릭터 쪽은 §7.3의 `UNARMED / EQUIPPING / ARMED / UNEQUIPPING` 그대로이고, 펫 쪽만 형태를 가져요.

| `WeaponRig.State` | `WeaponPetRig.State` | 보이는 것 |
|---|---|---|
| `UNARMED` | `PET_FORM` | `WeaponBone` 비어 있음, 펫이 `PetFollowAnchor`를 따라 부유 |
| `EQUIPPING` | `TRANSFORMING_TO_WEAPON` | 펫이 `WeaponBone`으로 날아가는 중 (`PetForm` → `WeaponForm`) |
| `ARMED` | `WEAPON_FORM` | 펫 리그 숨김, `WeaponBone`에 무기 그림 + `HandFront` 그립 손 |
| `UNEQUIPPING` | `TRANSFORMING_TO_PET` | 무기가 펫 그림으로 바뀜 뒤 앵커로 돌아가는 중 |
| `UNARMED` (교체 직후) | `PET_FORM` | 다른 펫이 앵커에서 나타남 |

```
        equip()                        도착
PET_FORM ──────────► TRANSFORMING_TO_WEAPON ──────────► WEAPON_FORM
   ▲                    (transform_duration)                 │
   │                                                         │ unequip()
   └──── TRANSFORMING_TO_PET ◄─────────────────────────────┘
                (return_duration)
```

- 전환 중 입력 규칙은 §7.3과 같아요. `TRANSFORMING_*` 중에는 새 요청을 무시하고 **마지막 1회만 버퍼**에 담아 전환이 끝나면 실행해요.
- **연출 없이 즉시** 바꾸는 경로가 따로 있어요: 저장 복원(§7.10), 조합 화면 미리보기, 씬 로드. 이때는 트윈·VFX 없이 형태와 위치를 바로 세팅해요.

**장착: `PET_FORM → WEAPON_FORM` (0.25~0.35초)**

| 시각 | 펫 | 캐릭터 | 연출 |
|---|---|---|---|
| 0.00 | 제자리에서 웅크림(`pet/transform_out`), 앵커에서 살짝 뒤로 | `HandFront` 파츠 `rest`→`grip`, `ArmFront`가 `WeaponBone` 쪽으로 | — |
| 0.06 | `WeaponBone` 전역 위치로 비행 시작 (곡선 트윈, `EASE_IN`), scale 1.0→0.75, z 4→13 | — | 잔상 1장 |
| 0.12 | 비행 중간에 `PetForm` 끄고 `WeaponForm` 켬 (같은 프레임) | — | `transform_vfx` 1회, `transform_sfx` |
| 0.18 | 도착. `WeaponBone` 그림을 켜고 **같은 프레임에 펫 리그를 숨김** | 무기 alpha 0→1, scale 0.9→1.0 | 잔상 끔 |
| 0.28 | (숨김) | `idle_armed` 시작, `weapon_equipped` 시그널 | — |

- **0.18초의 핸드오프가 이 설계의 핵심이에요.** 무기 그림은 이미 `WeaponBone`의 자식이고, 펫의 `WeaponForm`도 같은 텍스처·같은 그립 기준점을 써요. 그래서 "펫을 끄고 무기를 켜는" 한 프레임이 눈에 안 보여요. 둘 다 켜져 있으면 무기가 두 자루로 보여요.
- 펫은 **팔을 따라가지 않아요.** `WeaponBone`의 전역 위치만 목표로 삼고, 도착한 뒤에도 `WeaponBone`의 자식으로 붙이지 않아요(그림만 켜요). 그림이 뼈의 자식으로 들어가 있어서 팔을 움직여도 그림이 손을 놓치지 않아요.

**해제: `WEAPON_FORM → PET_FORM` (0.20~0.30초)**

| 시각 | 펫 | 캐릭터 | 연출 |
|---|---|---|---|
| 0.00 | `WeaponBone` 위치에서 `WeaponForm` 상태로 나타남 (펫 리그 표시) | 무기 그림을 **같은 프레임에 끔**, `unequip` 연출 시작 | — |
| 0.06 | 앵커 쪽으로 비행 시작 (`EASE_OUT`), scale 0.8→1.0, z 13→`follow_z` | `HandFront` `grip`→`rest` | — |
| 0.12 | 비행 중간에 `WeaponForm`→`PetForm` | — | `transform_vfx`, `transform_sfx` |
| 0.20 | 앵커 도착, `pet/idle` 재생 | `idle_unarmed` 시작, `weapon_unequipped` 시그널 | — |

- §7.6의 "무기를 아래로 내리며 사라지게"를 펫-무기에서는 **"무기가 펫으로 풀리며 날아간다"** 로 바꿔요. 납도 전용 팔 그림이 필요 없어서 제작비가 줄어요.
- 해제 도중 피격되면? 펫은 비행을 계속하고, 캐릭터만 피격 애니메이션을 재생해요. 두 리그가 분리돼 있어 서로를 막지 않아요.

**교체: `swap()`**

| 지금 상태 | 동작 | 길이 |
|---|---|---|
| `UNARMED`(펫 형태) | 새 펫 그림으로 그 자리에서 번쩍 교체 (`transform_vfx` 1회, 비행 없음) | 0.15초 |
| `ARMED`(무기 형태) | §7.7 그대로 — 손은 `grip` 유지, 무기 그림만 펀치 교체. 펫 리그는 숨김 유지 | 0.20초 |
| `TRANSFORMING_*` | 1회 버퍼, 전환 종료 후 실행 | — |

- **교체는 "지금 펫을 다른 펫으로 바꾼다"** 는 뜻이에요. 펫 형태일 때는 지금 펫이 사라지고 새 펫이 나타나고, 무기 형태일 때는 손에 든 무기의 그림·자세가 바뀌어요. 펫이 두 마리 동시에 나오는 경우는 없어요 (무기 슬롯 하나 = 펫 한 마리).
- `weapon_type`이 바뀌면 자세가 바뀌어요(§7.7). 펫-무기에서도 같아요 — 검펫 → 총펫은 `idle_gun`으로 들어가요.

### 8.5 `WeaponPetRig` (노드)

```gdscript
class_name WeaponPetRig
extends Node2D
## 펫 한 마리를 맡는 리그. 두 형태(PET_FORM ↔ WEAPON_FORM)와 따라오기를 담당합니다.
## WeaponRig가 장착/해제/교체를 지시하고, 이 노드는 "어떻게 보일지"만 책임져요.
## 자기 Skeleton2D·AnimationPlayer를 가져서 캐릭터 애니메이션과 섞이지 않습니다.

signal transform_started(to_form: State)
signal transform_finished(form: State)

enum State { PET_FORM, TRANSFORMING_TO_WEAPON, WEAPON_FORM, TRANSFORMING_TO_PET }

@export var data: PetWeaponData                       ## 현재 펫-무기 데이터
@export var follow_anchor_path: NodePath              ## CharacterRig의 PetFollowAnchor
@export var weapon_bone_path: NodePath                ## CharacterRig의 WeaponBone

var state: State = State.PET_FORM
var _follow_target: Node2D
var _weapon_bone: Node2D
var _velocity := Vector2.ZERO
var _float_time := 0.0

## 펫 형태로 앵커를 따라다닙니다. instant면 그 자리에 바로 놓습니다.
func follow_anchor(instant: bool = false) -> void: ...
## 펫 → 무기: 웅크림 → 비행 → 형태 교체 → 도착. 끝나면 transform_finished(WEAPON_FORM)
func transform_to_weapon() -> void: ...
## 무기 → 펫: 제자리에서 형태 교체 → 비행 → 앵커 복귀. 끝나면 transform_finished(PET_FORM)
func transform_to_pet() -> void: ...
## 지금 펫을 지우고 새 데이터로 갈아 끼칩니다 (swap). 같은 자리에서 번쩍 교체
func replace_with(new_data: PetWeaponData) -> void: ...

func _process(delta: float) -> void:
	if state != State.PET_FORM or _follow_target == null:
		return
	# 1) 앵커(전역) + follow_offset으로 목표를 잡고, smoothing으로 지연 추적
	# 2) float_amplitude * sin(TAU * float_speed * t)를 PetRoot.y에 더함
	# 3) 이동 속도에 비례해 PetRoot.rotation을 float_rotation 안에서 기울임
	# 4) 꼬리·날개는 SpringBone2D가 알아서 따라옴 (여기서 건드리지 않음)
```

**따라오기 규칙 (숫자)**

| 항목 | 값 | 이유 |
|---|---|---|
| 목표점 | `PetFollowAnchor.global_position + follow_offset` | 앵커가 `Torso`의 자식이라 숨쉬기에 같이 반응해요 |
| 지연 | `lerp` 계수 `1 - exp(-follow_smoothing * delta)` | 프레임률과 무관하게 같은 느낌. 8~12 |
| 부유 | `float_amplitude` 4~10px, `float_speed` 0.3~0.6Hz, 사인 | 캐릭터 숨쉬기(2.4~3.2초)보다 **빠르게** 해서 살아 있게 |
| 기울기 | 속도 비례, 최대 `float_rotation`(2~4°) | 방향을 바꿀 때 몸을 기울여요 |
| 최대 속도 | 900px/s (순간이동 방지) | 씬 이동·리스폰 때 펫이 화면을 가로지르지 않게 |
| 도착 판정 | 남은 거리 < 2px 또는 `return_duration` 경과 | — |

- 걷기·달리기 중에는 지연이 그대로 **뒤처짐**으로 보여요. 별도 애니메이션 없이 "따라온다"가 표현돼요.
- 순간이동(씬 이동, 부활) 뒤에는 `follow_anchor(true)`로 즉시 붙여요. 안 하면 펫이 화면 밖에서 날아와요.

### 8.6 `WeaponRig`와의 연결

`WeaponRig`가 펫 리그를 하나 들고, 상태에 따라 위임해요. **캐릭터 쪽 코드는 §7.4에서 몇 줄만 늘어나요.**

```gdscript
# 🔜 weapon_rig.gd (추가분)
@export var pet_rig: WeaponPetRig          ## 펫 형태가 있는 무기일 때만 채워져요 (없으면 null)
@export var character_rig: CharacterRig    ## 앵커·WeaponBone 경로를 넘겨주려고

func _ready() -> void:
	if pet_rig != null:
		pet_rig.transform_finished.connect(_on_pet_transform_finished)

## 펫 형태가 있는 무기인지. 있으면 §8.4 시퀀스, 없으면 §7.5·7.6 시퀀스를 써요.
func _has_pet_form(target: WeaponData) -> bool:
	return target is PetWeaponData and (target as PetWeaponData).pet_rig_scene != null
```

- `equip()` 안에서 분기: `_has_pet_form()`이 참이면 `pet_rig.transform_to_weapon()`을 부르고, `transform_finished`에서 `state = ARMED`로 넘어가요. 거짓이면 §7.5 그대로예요.
- `unequip()`도 같은 방식으로 `transform_to_pet()`. **펫 리그가 없는데 `idle_mode == PET_FOLLOW`인 데이터는 잘못된 조합**이에요 — 임포트 검사에서 경고를 띄우고 `HOLSTER_BACK`으로 대체해요.
- `is_weapon_equipped`는 §7.3과 똑같이 써요. 펫 상태를 따로 저장하지 않아요 (파생 상태예요).

### 8.7 펫-무기 추가하기

1. 펫 씬(`scenes/pets/<id>.tscn`)을 만들어요. `WeaponPetRig`를 루트로, `PetForm`·`WeaponForm` 그룹과 펫 뼈를 채워요.
2. `docs/03_art_direction.md` §12 규격으로 그림을 그려요 — 캐릭터 키의 35~45%, 무기 형태와 색·문양·실루엣 모티프를 공유해요.
3. 무기 그림(`texture`)은 §3의 `weapon` 규격대로. **펫 형태와 무기 형태의 주색을 같게** 해요.
4. `resources/pets/<id>.tres`에 `PetWeaponData`를 채워요: 무기 필드(§7.2) + 펫 필드(§8.3). `pet_rig_scene`을 꼭 넣어요.
5. 앵커와 `follow_offset`은 씬에서 눈으로 맞춰요. 헤드리스 검증에서는 펫이 캐릭터와 겹치지 않는지만 봐요.
6. 조합 화면 "무기" 줄에 자동으로 생겨요. 펫-무기는 줄 앞에 발자국 아이콘을 붙이고 **"펫 형태로 보기"** 토글을 둬요 (장착 없이 펫 모습·`pet/idle`을 확인).

### 8.8 엣지 케이스

| 상황 | 처리 |
|---|---|
| 전환 중 연타 | `TRANSFORMING_*` 중 요청 무시, 마지막 1회만 버퍼 (§7.3과 동일) |
| 펫이 없을 때 `PET_FOLLOW` | 잘못된 데이터 — 경고 후 `HOLSTER_BACK`으로 대체 |
| `can_equip == false` (동행 전용 펫) | `equip()` 무시, 조합 화면에서 장착 버튼 숨김. 펫 형태만 존재 |
| 피격 중 장착 | 펫은 계속 비행, 캐릭터만 피격 애니메이션 (§8.4) |
| 이동 중 장착 | 이동은 유지, 상체만 장착 연출. 펫 비행은 전역 좌표라 캐릭터가 움직여도 목표를 놓치지 않아요 |
| 망토·펫 겹침 | 펫 z 4(망토 1보다 앞), 앞 부유는 12 (§4) |
| 씬 이동·리스폰 | `follow_anchor(true)`로 즉시 배치, VFX 없음 |
| 저장 복원 | `weapon_equipped=false`면 펫 형태로 앵커에 즉시, `true`면 무기 형태로 즉시 (§8.4 "연출 없이") |
| 같은 펫-무기 재장착 | 아무 것도 안 함 (§7.11과 동일) |
| 펫 그림만 있고 무기 그림이 없음 | `texture == null`이면 `can_equip = false`로 강제 — 동행 전용 |
| 캐릭터를 좌우 반전해야 할 때 | 두 리그를 **부모에서 함께** `scale.x = -1`. `SpringBone2D`의 `_rest_rotation` 부호도 같이 뒤집어요 |
| 펫이 화면 밖으로 | 최대 속도 제한 + `follow_anchor(true)` 대체 |
| 두 마리 동시 | 지원하지 않아요. 무기 슬롯 하나 = 펫 한 마리. 여러 마리는 파티 시스템에서 따로 다뤄요 |

## 9. 새 파츠 추가하기

1. `docs/03_art_direction.md` §2~§5의 규격대로 PNG를 넣어요. (Aseprite를 쓰면 `tools/export_aseprite.sh` 가 이름과 폴더를 맞춰 내보내 줘요)
2. `scripts/character/part_catalog.gd`의 `VARIANTS`에서 해당 레이어 배열 끝에 변형 이름을 추가해요. 예: `"outfit_04"`
3. 실행하면 조합 화면의 "옷" 줄에 4번째가 생겨요. 애니메이션은 아무것도 안 해도 그대로 적용돼요.
4. **앞/뒤 슬롯을 둘 다 채워야 해요.** `outfit_04`를 추가했다면 `outfit_04_torso`, `outfit_04_arm_front`, `outfit_04_arm_back`, `outfit_04_leg_front`, `outfit_04_leg_back` 다섯 장이 필요해요. 하나가 없으면 그 부위만 빈 채로 나와요.

## 10. 새 무기 추가하기

1. 무기 그림을 그려요. 캔버스 기준점이 **그립**이에요.
2. 손 포즈 두 장(쥐는 손 / 편 손)을 그려요. 무기마다 손 모양이 달라서 무기 폴더에 같이 둬요.
3. `resources/weapons/<id>.tres`를 만들어 `WeaponData`를 채워요: `id`, `weapon_type`, `texture`, `grip_offset`, `hand_pose_texture`, `equip_anim_set`, `idle_mode`.
4. `equip_anim_set`에 해당하는 `AnimationLibrary`가 없으면 공용 `default`를 써요. 타입별 자세를 만들고 싶으면 라이브러리를 추가해요.
5. 조합 화면의 "무기" 줄에 자동으로 생겨요 (`WeaponData`를 스캔해서 목록을 만들어요).
6. **펫-무기**로 만들려면 `.tres`를 `PetWeaponData`로 저장하고 `pet_rig_scene`을 넣어요 — §8.7과 `docs/03_art_direction.md` §12.

## 11. 새 애니메이션 추가하기

1. `character_rig.tscn`을 열고 아래 패널에서 **Animation** 탭 → Animation ▸ New.
2. 뼈(`Hip`, `Torso`, `ArmFront` ...)를 선택하고 Inspector에서 position/rotation 옆 열쇠 아이콘으로 키를 찍어요.
3. 키 사이 곡선(Easing)을 바꾸면 움직임이 부드러워져요. 걷기의 팔 흔들기가 그 예예요.
4. 스크립트에서 `character.play("이름")`으로 재생해요.

**고해상도 주의:** 회전이 자유로워졌지만, **관절이 벌어지는 각도**는 여전히 한계예요. §5의 회전 한계표를 넘기면 틈이 보여요. 큰 동작은 그 자세 전용 팔·다리 그림을 한 장 더 그리는 게 깔끔해요.

## 12. 다음 단계 (구현 순서)

| 단계 | 내용 |
|---|---|
| **P0 리그 교체** ✅ | 뼈대를 3/4로 (`ArmFront/Back`, `HandFront/Back`, `LegFront/Back`, `Cloak`, `HolsterBone`), `PetFollowAnchor` 표지 5종, z 표 적용, `PartCatalog.SLOTS` 갱신, `flip_h` 제거, 텍스처 필터 Linear·픽셀 스냅 끔, `paper_doll_character` → `character_rig` 이름 변경, 임시 3/4 파츠·`idle`/`walk` 재작성 |
| **P1 무기 데이터** | `WeaponData` + `resources/weapons/*.tres` + 조합 화면 "무기" 줄 + 저장/불러오기 |
| **P2 장착/해제** | `WeaponRig` 상태 전환, 손 파츠 교체, `WeaponBone` 표시, `idle_armed`/`idle_unarmed`, 연출 없이 즉시 전환부터 |
| **P3 연출** | `equip`/`unequip` 애니메이션 세트, 잔상, 교체(swap) 연출, 타입별 자세(검·총·건틀릿) |
| **P4 대기 확장** | 등 거치/납도, 부유형 대기(`FLOATING`), 양손 무기 보조 그립 |
| **P5 생동감** | 눈 깜빡임 타이머, `SpringBone2D` 튜닝, 보일링 라인 셰이더 |
| **P6 펫 베이스** | `PetWeaponData` + `WeaponPetRig`(자체 `Skeleton2D`, 두 형태) + `PetFollowAnchor` 추적·부유 + **연출 없이 형태 전환** (P1·P2 이후) |
| **P7 펫 변신 연출** | 펫 비행·핸드오프 시퀀스(§8.4), `transform_vfx`, 교체 연출, 조합 화면 "펫 형태로 보기" (P3 이후) |

- P6의 "연출 없이 형태 전환"은 P2의 "연출 없이 장착"과 같은 방식이에요. **먼저 딱 붙고 떨어지게 만들고, P7에서 날아가게** 해야 손이 꼬이지 않아요.
- `pet_rig_scene`이 없는 캐릭터는 `WeaponPetRig` 자리를 비워 둬요. 빈 펫 리그를 켜 두면 애니메이션만 돌고 아무것도 안 보여요.

## 13. 알려진 제약

- 지금 그림은 `art/source/character_sheet_sd.png` 에서 `tools/build_illustration_parts.py` 가 잘라 낸 **일러스트 파츠**예요. 실루엣·표정의 완성도는 아티스트가 PSD 로 다시 그려 올려야 하고, 스크립트는 "규격과 흐름을 맞추는" 역할을 해요. `tools/generate_placeholder_art.py`(도형 견본)는 더 이상 기본 세트가 아니에요.
- `HairSide`(옆머리) 뼈는 P0에서 `SpringBone2D`로 넣었지만 아직 그림·슬롯이 없어요 (`PartCatalog.SLOTS`에 `hair_side` 가 없습니다). 생동감(P5)에서 슬롯을 추가해요.
- `hand` 레이어(손 포즈 grip/rest)는 슬롯·파일만 있고, 기본값이 "없음"이라 지금은 `body` 레이어의 손 그림이 보여요. P1의 무기 장착에서 값이 바뀝니다.
- `WeaponBone`·`WeaponBoneBack`·`HolsterBone`·`PetFollowAnchor`는 P0에서 **자리(뼈)만** 만들어 두었어요. 동작(장착·거치·펫 추적)은 P1~P7이에요.
- 펫 그림도 아직 없어요. §8은 구조와 규격만 정한 것이라, `pet_rig_scene`이 비면 전부 순수 무기로 동작해요 — 펫 기능을 나중에 넣어도 저장/불러오기는 깨지지 않아요.

공식 문서: [Cutout animation](https://docs.godotengine.org/en/stable/tutorials/animation/cutout_animation.html), [2D skeletons](https://docs.godotengine.org/en/stable/tutorials/animation/2d_skeletons.html), [Introduction to the animation features](https://docs.godotengine.org/en/stable/tutorials/animation/introduction.html), [Resources](https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html)
