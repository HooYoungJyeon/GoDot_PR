# 캐릭터 파츠 조합 시스템

베이스 인체 하나에 머리카락, 얼굴, 옷, 장신구를 갈아 끼워서 캐릭터를 여러 명 만드는 시스템이에요.
지금 그림은 `tools/generate_placeholder_art.py`로 만든 **임시 도트**예요. 진짜 그림으로 바꿔도 코드는 그대로 써요.

## 전체 흐름

```
[CharacterAppearance (.tres)]  --changed 시그널-->  [PaperDollCharacter 씬]
  머리=1, 옷=0, 머리색=분홍                            Sprite2D 6장에 그림과 색을 입힘
          ↑                                                ↑
   조합 화면이 값을 바꿈                          PartCatalog에서 번호 → 그림 찾기
```

| 파일 | 역할 |
|---|---|
| `scripts/character/character_appearance.gd` | 외형 데이터 (Resource). 파츠 번호와 색만 들고 있어요 |
| `scripts/character/part_catalog.gd` | 레이어 목록과 레이어별 그림 목록 |
| `scenes/character/paper_doll_character.tscn/.gd` | 데이터를 받아 그림을 겹쳐 그리는 캐릭터 |
| `scenes/customizer/customizer.tscn/.gd` | ◀ ▶ 버튼으로 파츠를 고르고 저장하는 화면 |
| `scripts/character/color_ramp.gd`, `shaders/ramp_tint.gdshader` | 기본색 하나로 5단계 팔레트를 만들어 회색 파츠를 칠함 |
| `scripts/autoload/game_state.gd` | 플레이어 외형 저장/불러오기 (전역) |
| `resources/characters/default_hero.tres` | 기본 주인공 외형 |

## 그림 규칙 (진짜 그림을 그릴 때 지킬 것)

모든 파츠는 **같은 격자**를 써야 서로 맞물려요.

- 한 프레임은 **48 × 48 픽셀**
- 한 장에 **가로로 4프레임** (그래서 PNG 크기는 192 × 48)
- 4프레임은 대기(idle) 애니메이션: 0, 1번은 기본, 2, 3번은 상체가 1px 내려감 (숨쉬기)
- 캐릭터 발끝이 프레임 아래쪽 가운데에 오도록 (모든 파츠가 같은 위치 기준)
- **명암은 5단계**로 그려요: 외곽선, 깊은 그림자, 그림자, 기본, 하이라이트. 빛은 왼쪽 위에서 온다고 정해 두고 오른쪽 아래를 어둡게 해요.
- 외곽선은 순수 검정 대신 그 재질의 가장 어두운 색을 써요. 픽셀아트가 훨씬 부드러워 보여요.
- **머리카락과 피부는 회색 5단계**로 그려요. 회색 값이 곧 명암 단계 번호예요.

  | 단계 | 회색 값 (R=G=B) |
  |---|---|
  | 외곽선 | 40 |
  | 깊은 그림자 | 95 |
  | 그림자 | 140 |
  | 기본 | 195 |
  | 하이라이트 | 250 |

  Godot의 `shaders/ramp_tint.gdshader`가 이 회색을 고른 머리색/피부색의 5단계 팔레트로 바꿔 칠해요. 팔레트는 `ColorRamp`가 기본색 하나로 계산하는데, 그림자는 보라 쪽으로, 하이라이트는 따뜻한 흰색 쪽으로 색조를 옮겨요(hue shift). 그래서 그림 한 장으로 머리색을 무한히 바꿔도 픽셀아트다운 명암이 유지돼요.
- 얼굴, 옷, 장신구는 원래 색 그대로 그려요.

그리는 도구는 [Aseprite](https://www.aseprite.org/)를 추천해요. 레이어를 파츠별로 나눠 그린 다음 레이어마다 PNG 시트로 내보내면 이 규칙과 딱 맞아요.

### 나만의 그림체 규칙 정하기

캐릭터가 많아져도 "같은 작가 그림"처럼 보이게 하려면, 베이스를 그리기 전에 규칙을 몇 개 정해 두면 좋아요.

- 머리 : 몸 비율 (지금 임시 그림은 약 1 : 0.9인 SD 비율)
- 눈 모양과 크기, 하이라이트 위치
- 외곽선 색 (지금 임시 그림은 순수 검정 대신 짙은 보라색을 써서 부드러워 보여요)
- 시그니처 특징 하나: 모든 캐릭터에 공통으로 들어가는 hoo님만의 표시

## 새 파츠 추가하기

1. `art/parts/<레이어>/` 에 PNG를 넣어요. 예: `art/parts/outfit/outfit_04.png`
2. `scripts/character/part_catalog.gd`의 `PARTS`에서 해당 레이어 배열 끝에 한 줄 추가해요.
   ```gdscript
   preload("res://art/parts/outfit/outfit_04.png"),
   ```
3. 실행하면 조합 화면의 "옷" 줄에 4번째가 생겨요.

## 새 레이어 추가하기 (예: 모자)

1. `PartCatalog.LAYERS`에 `"hat"`을 원하는 순서에 넣고, `PARTS`에 `"hat": [null, ...]` 추가
2. `CharacterAppearance`에 `@export var hat: int` 추가 (이름을 레이어와 똑같이)
3. `paper_doll_character.tscn`의 `Layers` 아래에 `hat`이라는 `Sprite2D`를 추가 (Offset y = -24, Hframes = 4). 트리 순서 = 그리는 순서예요.
4. 조합 화면 `LAYER_LABELS`에 한글 이름 추가

## 에디터에서 미리보기

`paper_doll_character.gd`와 `character_appearance.gd`는 `@tool` 스크립트라서 **에디터에서도 실행돼요**.
`resources/characters/default_hero.tres`를 열고 Inspector에서 숫자를 바꾸면, 열려 있는 캐릭터 씬이 바로 바뀌어요.

- 공식 문서: [Running code in the editor](https://docs.godotengine.org/en/stable/tutorials/plugins/running_code_in_the_editor.html)

## 다음 단계 아이디어

- 외곽선/카툰 느낌 셰이더 (굵은 외곽선, 2~3단 명암)
- 옷도 회색 단계로 그려서 옷 색을 바꿀 수 있게 하기 (재질이 2개 이상이면 채널을 나눠야 해요)
- 걷기, 공격 애니메이션 시트 추가 (프레임 격자를 세로로 늘리는 방식)
- 대화창에서 이 캐릭터를 초상화로 재사용
