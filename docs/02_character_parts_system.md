# 캐릭터 파츠 조합 시스템 (뼈대 컷아웃 방식)

베이스 몸 하나에 머리카락, 얼굴, 옷, 장신구를 갈아 끼워 캐릭터를 여러 명 만들고,
**뼈(Skeleton2D)에 붙여 움직이는** 시스템이에요. 지금 그림은 `tools/generate_placeholder_art.py`로 만든 임시 도트예요.

![걷기 미리보기](images/walk_preview.gif)

## 왜 뼈대(컷아웃) 방식인가

| | 프레임 스프라이트 | 뼈대 컷아웃 (지금 방식) |
|---|---|---|
| 움직임 만드는 법 | 동작마다 모든 프레임을 그림 | 부위 그림 한 장씩 + 뼈를 움직이는 애니메이션 |
| 파츠 교체 | 모든 파츠를 모든 프레임마다 그려야 함 | 파츠는 한 장만 그리면 모든 애니메이션에 그대로 적용 |
| 애니메이션 추가 | 그림 작업량이 파츠 수만큼 늘어남 | 뼈 애니메이션 하나만 만들면 모든 캐릭터가 공유 |
| 잘 맞는 그림체 | 픽셀아트 | 고해상도 일러스트 (픽셀아트도 가능하지만 회전은 조심) |

캐릭터를 많이 만드는 게임이라 컷아웃이 훨씬 유리해요.

## 전체 흐름

```
[CharacterAppearance (.tres)] --changed--> [PaperDollCharacter 씬]
  머리=1, 옷=0, 머리색=분홍                   부위별 Sprite2D 15장에 그림과 색을 입힘
         ↑                                         ↑
  조합 화면이 값을 바꿈                  PartCatalog: (레이어, 번호, 부위) → 그림 파일

[AnimationPlayer] --> 뼈(Hip, Torso, Head, Arm, Leg)를 움직임 --> 붙어 있는 그림이 따라감
[SpringBone2D]    --> 뒷머리 뼈가 몸보다 한 박자 늦게 따라옴 (2차 움직임)
```

| 파일 | 역할 |
|---|---|
| `scripts/character/character_appearance.gd` | 외형 데이터 (Resource). 파츠 번호와 색만 들고 있어요 |
| `scripts/character/part_catalog.gd` | 레이어 목록, 레이어별 부위(슬롯), 변형 목록 |
| `scenes/character/paper_doll_character.tscn/.gd` | 뼈대와 부위별 Sprite2D, 대기/걷기 애니메이션, 피격 번쩍임 |
| `scripts/character/spring_bone_2d.gd` | 머리카락, 옷자락용 2차 움직임 뼈 |
| `scripts/character/color_ramp.gd`, `shaders/ramp_tint.gdshader` | 기본색 하나로 5단계 팔레트를 만들어 회색 파츠를 칠함 |
| `scenes/customizer/customizer.tscn/.gd` | 조합 화면 (파츠, 색, 애니메이션 확인, 저장/불러오기) |
| `scripts/autoload/game_state.gd` | 플레이어 외형 저장/불러오기 (전역) |

## 뼈대 구조

```
Skeleton2D
└ Hip (골반, 발끝에서 11px 위)
  ├ Torso (몸통)              ← body_torso, outfit_torso
  │ ├ Head (목, 몸통 위 13px)   ← body_head, face_head, hair_front_head, accessory_head
  │ │ └ HairBack (SpringBone2D) ← hair_back_head
  │ ├ ArmL / ArmR (어깨)        ← body_arm_*, outfit_arm_*
  └ LegL / LegR (고관절)        ← body_leg_*, outfit_leg_*
```

- 그림은 뼈의 **자식**이라, 뼈가 움직이면 따라 움직여요.
- 그리는 순서는 노드 순서가 아니라 `z_index`로 정했어요: 뒷머리 0, 다리 1~2, 몸통 3~4, 팔 5~6, 머리 7, 얼굴 8, 앞머리 9, 장신구 10.
- 오른팔, 오른다리는 왼쪽 그림을 `flip_h`로 뒤집어 써요. 그릴 양이 줄어요.

## 부위(슬롯)와 기준점

모든 파츠는 아래 캔버스 크기와 기준점을 지켜야 뼈에 정확히 붙어요. 기준점은 뼈의 관절 위치예요.

| 부위 | 캔버스 | 기준점 (x, y) | 기준점 의미 |
|---|---|---|---|
| head | 44 × 44 | (22, 28) | 목 |
| torso | 24 × 26 | (12, 14) | 골반 (치마는 기준점 아래로 그려도 됨) |
| arm | 8 × 12 | (4, 1) | 어깨 (왼팔만 그림) |
| leg | 8 × 12 | (4, 0) | 고관절 (왼다리만 그림, 신발 포함) |

파일 이름: `art/parts/<레이어>/<레이어>_<번호>_<부위>.png` (예: `outfit_02_torso.png`)

## 색칠 규칙

- 명암 5단계: 외곽선, 깊은 그림자, 그림자, 기본, 하이라이트. 빛은 왼쪽 위.
- **머리카락과 피부는 회색 5단계**로 그려요. 회색 값이 곧 명암 단계 번호예요.

  | 단계 | 회색 값 (R=G=B) |
  |---|---|
  | 외곽선 | 40 |
  | 깊은 그림자 | 95 |
  | 그림자 | 140 |
  | 기본 | 195 |
  | 하이라이트 | 250 |

  `ramp_tint` 셰이더가 이 회색을 고른 머리색/피부색의 5단계 팔레트로 바꿔 칠해요. 그림자는 보라 쪽, 하이라이트는 따뜻한 흰색 쪽으로 색조를 옮겨요(hue shift).
- 얼굴, 옷, 장신구는 원래 색 그대로 그려요.

## 새 파츠 추가하기

1. 위 규칙대로 PNG를 넣어요. Aseprite를 쓰면 `tools/export_aseprite.sh`가 이름과 폴더를 맞춰 내보내 줘요.
2. `scripts/character/part_catalog.gd`의 `VARIANTS`에서 해당 레이어 배열 끝에 변형 이름을 추가해요. 예: `"outfit_04"`
3. 실행하면 조합 화면의 "옷" 줄에 4번째가 생겨요. 애니메이션은 아무것도 안 해도 그대로 적용돼요.

## 새 애니메이션 추가하기

1. `paper_doll_character.tscn`을 열고 아래 패널에서 **Animation** 탭 → Animation ▸ New.
2. 뼈(Hip, Torso, ArmL ...)를 선택하고 Inspector에서 position/rotation 옆 열쇠 아이콘으로 키를 찍어요.
3. 키 사이 곡선(Easing)을 바꾸면 움직임이 부드러워져요. 걷기의 팔 흔들기가 그 예예요.
4. 스크립트에서 `character.play("이름")`으로 재생해요.

**픽셀아트 주의:** 픽셀 그림을 회전시키면 도트가 깨져 보여요. 그래서 지금 애니메이션은 대부분 1px 단위 이동으로 만들고, 회전은 팔에만 아주 작게 썼어요.

## 다음 단계 아이디어

- 눈 깜빡임: face 레이어에 "감은 눈" 그림을 하나 더 두고 애니메이션에서 텍스처를 바꾸기
- 표정 세트: face 변형을 표정별로 추가해서 대화창과 연동
- 옷자락, 앞머리 옆머리에도 SpringBone2D 추가 (부위를 더 잘게 나눠야 함)
- 피격 흔들림(카메라 셰이크), 등장 연출용 디졸브 셰이더

공식 문서: [Cutout animation](https://docs.godotengine.org/en/stable/tutorials/animation/cutout_animation.html), [2D skeletons](https://docs.godotengine.org/en/stable/tutorials/animation/2d_skeletons.html), [Introduction to the animation features](https://docs.godotengine.org/en/stable/tutorials/animation/introduction.html)
