# GoDot_PR

SD 캐릭터(3/4 측면 고해상도 컷아웃)로 만드는 스토리형 RPG 프로젝트입니다. Godot 4 (GDScript)로 개발합니다.

지금 들어 있는 것: **캐릭터 베이스 + 파츠 조합 시스템**. 부위별 그림을 뼈대(Skeleton2D)에 붙여 움직이는 컷아웃 방식이에요. 그림은 아직 `tools/generate_placeholder_art.py`가 만든 **임시 3/4 측면 견본**이에요.

![임시 파츠 조합 예시](docs/images/placeholder_preview.png)

![걷기 미리보기](docs/images/walk_preview.gif)

## 실행하기

1. Godot 4.5 이상을 엽니다. (Mac에서 brew로 설치했다면 `godot` 명령 또는 응용 프로그램 폴더의 Godot)
2. 프로젝트 매니저에서 **Import** → 이 폴더의 `project.godot` 선택
3. 처음 열면 그림 임포트가 끝날 때까지 몇 초 기다립니다.
4. 오른쪽 위 ▶ (또는 `F5`/`Cmd+B`)로 실행하면 캐릭터 조합 화면이 뜹니다.

터미널에서 바로 실행: `godot --path . ` (에디터 없이 게임만), `godot -e --path .` (에디터)

## 폴더 구조

| 폴더 | 내용 | Spring에 빗대면 |
|---|---|---|
| `scenes/` | 씬(.tscn)과 그 씬에 붙는 스크립트 | 화면 + 컨트롤러 |
| `scripts/` | 여러 씬이 같이 쓰는 클래스, Autoload | 도메인/서비스 클래스 |
| `resources/` | 데이터 파일(.tres) | 설정/시드 데이터 |
| `art/` | 그림 파일 | static 리소스 |
| `docs/` | 설명 문서 | |
| `shaders/` | 셰이더 (색칠, 연출) | |
| `tools/` | 개발용 보조 스크립트 (임시 그림 생성, Aseprite 내보내기) | 빌드 스크립트 |

## 문서

- [Java/Spring 개발자를 위한 Godot 개념 정리](docs/01_godot_for_spring_devs.md)
- [캐릭터 파츠 조합 시스템 설명 (뼈대 컷아웃)](docs/02_character_parts_system.md)
- [아트 방향과 Aseprite 작업 흐름](docs/03_art_direction.md)

## 공식 문서 시작점

- [Your first 2D game](https://docs.godotengine.org/en/stable/getting_started/first_2d_game/index.html): 공식 2D 튜토리얼. 처음이라면 이것부터.
- [Nodes and Scenes](https://docs.godotengine.org/en/stable/getting_started/step_by_step/nodes_and_scenes.html)
- [GDScript reference](https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_basics.html)
