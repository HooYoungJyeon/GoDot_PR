# Java/Spring 개발자를 위한 Godot 개념 정리

Spring에 익숙하다면 Godot에서 가장 크게 다른 점은 이거예요.

> **Spring은 "컨테이너가 객체를 만들어 주입"하고, Godot는 "트리에 노드를 붙이고, 이름으로 찾고, 시그널로 알린다".**

아래 표는 "대략 이런 느낌"으로 연결한 거예요. 1:1로 똑같지는 않으니 감을 잡는 용도로 봐 주세요.

| Godot | Spring/Java에서 비슷한 것 | 다른 점 |
|---|---|---|
| 노드(Node) | 객체 하나, 컴포넌트 | 반드시 트리 안에 붙어서 살아요 |
| 씬(Scene, .tscn) | 여러 객체를 조립해 둔 설계도 (빈 구성 파일) | 씬 하나를 다른 씬 안에 "인스턴스"로 넣을 수 있어요 |
| 씬 트리(SceneTree) | ApplicationContext | 객체들이 Map이 아니라 부모-자식 트리로 묶여요 |
| 스크립트(.gd) | 클래스 | 스크립트는 노드 하나에 "붙어서" 그 노드를 확장해요 (`extends Node2D`) |
| `class_name` | public 클래스 이름 등록 | 어디서든 타입 이름으로 쓸 수 있게 돼요 |
| 시그널(Signal) | ApplicationEvent + @EventListener, 옵저버 패턴 | 보내는 쪽은 누가 듣는지 몰라요 |
| Resource (.tres) | DTO/엔티티 + 직렬화 | 에디터에서 바로 편집, 파일로 저장/로드 |
| Autoload | 싱글톤 @Service 빈 | 주입이 아니라 전역 이름(`GameState`)으로 접근 |
| `@export` | @Value, 설정 주입 | 에디터 Inspector에 칸이 생겨서 손으로 값을 넣어요 |
| `@onready var x = $Child` | @Autowired 필드 | 컨테이너가 아니라 씬 트리에서 경로로 찾아와요 |
| `_ready()` | @PostConstruct | 자식들이 다 준비된 뒤에 불려요 |
| `_process(delta)` | (없음) | 매 프레임(초당 60번쯤) 불리는 게임 루프 |
| `project.godot` | application.properties | 에디터 Project Settings와 같은 내용이에요 |
| Skeleton2D / Bone2D | (없음) Composite 패턴의 트리 | 부모 뼈가 움직이면 자식 뼈와 붙은 그림이 같이 움직여요 |
| AnimationPlayer | 시간축 위의 "속성 변경 스케줄" | 0.2초에 이 값, 0.4초에 저 값처럼 키를 찍어요 |
| Tween | 코드로 만드는 일회성 애니메이션 | `create_tween()` 한 줄로 값을 부드럽게 바꿔요 |

---

## 1. 노드와 씬: "객체 + 조립 설계도"

노드는 기능 하나를 가진 부품이에요. `Sprite2D`는 그림 한 장 그리기, `Button`은 버튼, `Label`은 글자.
노드를 트리로 조립해서 저장한 파일이 **씬(.tscn)**이에요.

이 프로젝트의 캐릭터 씬은 이렇게 생겼어요.

```
PaperDollCharacter (Node2D)    ← paper_doll_character.gd 가 붙어 있음
├ Skeleton2D
│ └ Hip (Bone2D)
│   ├ Torso (Bone2D)
│   │ ├ body_torso (Sprite2D)
│   │ ├ Head (Bone2D)
│   │ │ ├ body_head (Sprite2D)
│   │ │ └ ...
│   └ ...
└ AnimationPlayer
```

Spring에서 여러 빈을 조합해 하나의 기능을 만드는 것처럼, 작은 노드를 조합해 "캐릭터"라는 씬을 만들어요.
그리고 이 캐릭터 씬을 조합 화면(customizer.tscn) 안에 **인스턴스로 끼워 넣어요**. 클래스로 객체를 `new` 하는 것과 비슷해요.

- 공식 문서: [Nodes and Scenes](https://docs.godotengine.org/en/stable/getting_started/step_by_step/nodes_and_scenes.html), [Creating instances](https://docs.godotengine.org/en/stable/getting_started/step_by_step/instancing.html)

## 2. 스크립트: 노드에 붙는 클래스

GDScript는 문법이 Python에 가깝고, 들여쓰기(탭)로 블록을 나눠요. 세미콜론과 중괄호가 없어요.

```gdscript
class_name PaperDollCharacter   # 이 이름으로 어디서든 타입으로 쓸 수 있음
extends Node2D                  # Node2D 노드의 기능을 상속

@export var fps: float = 6.0    # Inspector에 "Fps" 칸이 생김

func _ready() -> void:          # 노드가 트리에 붙고 준비되면 한 번
    pass

func _process(delta: float) -> void:  # 매 프레임
    pass
```

타입은 생략할 수 있지만, Java에 익숙하다면 **타입을 적는 걸 추천해요** (`var x: int`, `-> void`). 이 프로젝트 코드도 그렇게 썼어요. 자동완성과 오류 검사가 좋아져요.

- 공식 문서: [Creating your first script](https://docs.godotengine.org/en/stable/getting_started/step_by_step/scripting_first_script.html), [GDScript reference](https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_basics.html), [Static typing](https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/static_typing.html)

## 3. 시그널: 이벤트 발행/구독

시그널은 "무슨 일이 일어났다"는 알림이에요. 버튼은 눌리면 `pressed` 시그널을 보내요.
듣고 싶은 쪽이 `connect`로 구독해요.

```gdscript
# customizer.gd
%SaveButton.pressed.connect(_on_save_pressed)
```

Spring의 `ApplicationEventPublisher.publishEvent()` + `@EventListener`와 같은 발상이에요. 보내는 버튼은 누가 듣는지 몰라도 돼서 서로 느슨하게 연결돼요.

직접 시그널을 만들 수도 있어요.

```gdscript
# game_state.gd
signal player_appearance_changed(appearance: CharacterAppearance)
...
player_appearance_changed.emit(appearance)
```

에디터의 **Node 탭 → Signals**에서 마우스로 연결할 수도 있어요. 이 프로젝트는 흐름을 코드에서 보기 쉽게 하려고 코드로 연결했어요.

**Godot의 관례:** "부모는 자식을 직접 부르고(메서드 호출), 자식은 부모에게 시그널로 알린다" (call down, signal up).

- 공식 문서: [Using signals](https://docs.godotengine.org/en/stable/getting_started/step_by_step/signals.html)

## 4. Resource: 데이터 객체 + 파일

Resource는 **데이터를 담는 객체**고, `.tres` 파일로 저장할 수 있어요.
이 프로젝트의 `CharacterAppearance`가 Resource예요. "머리=1번, 옷=0번, 머리색=분홍" 같은 값만 들고 있어요.

- `resources/characters/default_hero.tres`를 에디터에서 더블클릭하면 Inspector에서 값을 바꿀 수 있어요.
- 코드에서는 `ResourceSaver.save()` / `ResourceLoader.load()`로 저장/로드해요. JPA로 엔티티 저장하는 것보다 훨씬 단순해요.
- 같은 .tres를 여러 곳에서 `load`하면 **같은 객체를 공유**해요 (캐시). 고칠 거라면 `duplicate()`로 복사해서 쓰세요. 조합 화면이 그렇게 해요.

"데이터(Resource)와 그걸 보여주는 노드를 나눈다"는 게 이 프로젝트의 캐릭터 시스템 핵심이에요. 엔티티와 뷰를 나누는 것과 같은 발상이에요.

- 공식 문서: [Resources](https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html)

## 5. Autoload: 전역 싱글톤

`project.godot`의 `[autoload]`에 등록한 스크립트는 게임이 시작될 때 자동으로 만들어지고, 어디서든 이름으로 접근해요.

```gdscript
GameState.save_player_appearance(appearance)
```

싱글톤 `@Service`와 비슷해요. 다만 DI처럼 주입되는 게 아니라 전역 이름으로 직접 불러요.
편해서 남용하기 쉬우니, 저장 데이터나 현재 진행 상황처럼 **정말 게임 전체가 공유하는 것만** 두세요.

에디터에서는 **Project → Project Settings → Globals(Autoload) 탭**에서 볼 수 있어요.

- 공식 문서: [Singletons (Autoload)](https://docs.godotengine.org/en/stable/tutorials/scripting/singletons_autoload.html)

## 6. 노드 찾기: `$`, `%`, `@onready`

```gdscript
@onready var _character: PaperDollCharacter = %Character
```

- `$AnimationPlayer`, `$Skeleton2D/Hip`: 경로로 자식 노드 찾기
- `%Character`: 씬에서 "Access as Unique Name"을 켠 노드는 경로가 바뀌어도 이름으로 찾을 수 있어요
- `@onready`: `_ready()` 직전에 값을 채워요. 그 전에는 자식 노드가 아직 없을 수 있거든요.

- 공식 문서: [Scene unique nodes](https://docs.godotengine.org/en/stable/tutorials/scripting/scene_unique_nodes.html)

## 7. `_process`: Spring에는 없는 게임 루프

웹 서버는 요청이 올 때만 일하지만, 게임은 초당 60번쯤 화면을 다시 그려요. `_process(delta)`가 매 프레임 불리고, `delta`는 지난 프레임 이후 흐른 초예요.
이 프로젝트에서는 머리카락 흔들림(`SpringBone2D`)이 매 물리 프레임(`_physics_process`)마다 용수철 계산을 해요. 정해진 동작은 AnimationPlayer에 맡기고, 상황에 따라 계속 변하는 계산만 여기서 하는 게 좋아요.

- 공식 문서: [Idle and Physics Processing](https://docs.godotengine.org/en/stable/tutorials/scripting/idle_and_physics_processing.html)

## 8. 경로: `res://` 와 `user://`

- `res://` = 프로젝트 폴더 (classpath 리소스처럼 읽기 전용으로 생각하세요. 내보낸 게임에서는 쓸 수 없어요)
- `user://` = 사용자 데이터 폴더. 저장 파일은 여기에. Mac에서는 `~/Library/Application Support/Godot/app_userdata/GoDot_PR/`

- 공식 문서: [File paths in Godot projects](https://docs.godotengine.org/en/stable/tutorials/io/data_paths.html)

## 9. Skeleton2D와 Bone2D: 뼈대

캐릭터를 부위별 그림으로 나누고, 그림을 **뼈(Bone2D)의 자식**으로 붙여요. 뼈는 트리 구조라서 골반(Hip)을 움직이면 몸통, 머리, 팔이 다 따라와요.
Java로 치면 Composite 패턴의 트리에서 부모 좌표가 바뀌면 자식 좌표가 자동으로 같이 바뀌는 것과 같아요.

이 프로젝트에서는 `paper_doll_character.tscn`이 뼈대를 갖고 있고, 머리나 옷 그림은 뼈에 붙은 Sprite2D의 `texture`만 바꿔 끼워요.
그래서 **애니메이션은 뼈에만 만들고, 모든 파츠 조합이 같은 애니메이션을 공유**해요. 인터페이스(뼈) 하나에 구현(그림)을 바꿔 끼우는 것과 비슷한 발상이에요.

- 공식 문서: [2D skeletons](https://docs.godotengine.org/en/stable/tutorials/animation/2d_skeletons.html), [Cutout animation](https://docs.godotengine.org/en/stable/tutorials/animation/cutout_animation.html)

## 10. AnimationPlayer와 Tween: 움직임 만들기

**AnimationPlayer**는 "몇 초에 어떤 노드의 어떤 속성을 어떤 값으로" 라는 키들의 묶음이에요. 스케줄러에 시간별 작업을 등록해 두는 것과 비슷해요.
에디터 아래쪽 Animation 패널에서 키를 찍고, 키 사이의 곡선(Easing)으로 부드러움을 조절해요.

```gdscript
$AnimationPlayer.play("walk")
```

**Tween**은 코드로 즉석에서 만드는 짧은 애니메이션이에요. 피격 번쩍임이 그 예예요.

```gdscript
modulate = Color(3, 3, 3)                       # 하얗게 번쩍
var tween := create_tween()
tween.tween_property(self, "modulate", Color.WHITE, 0.25)  # 0.25초 동안 원래대로
```

미리 정해진 반복 동작(대기, 걷기)은 AnimationPlayer, 상황에 따라 그때그때 생기는 효과는 Tween으로 나누면 깔끔해요.

- 공식 문서: [Introduction to the animation features](https://docs.godotengine.org/en/stable/tutorials/animation/introduction.html), [Tween](https://docs.godotengine.org/en/stable/classes/class_tween.html)

---

## 다음에 읽으면 좋은 것

1. [Your first 2D game](https://docs.godotengine.org/en/stable/getting_started/first_2d_game/index.html): 공식 튜토리얼을 한 번 따라 해 보면 위 개념이 다 나와요.
2. [Scene organization](https://docs.godotengine.org/en/stable/tutorials/best_practices/scene_organization.html): 씬을 어떻게 나눌지에 대한 공식 권장 사항이에요. 아키텍처 감각을 잡는 데 좋아요.
