#!/usr/bin/env bash
# Aseprite 원본(.aseprite)에서 파츠 PNG를 한 번에 내보냅니다.
#
# 원본 규칙 (부위마다 파일 하나, 캔버스 크기는 docs/03_art_direction.md 의 표와 같게)
#   art/source/head.aseprite   44x44  — 머리에 붙는 모든 것 (피부 머리, 얼굴, 앞머리, 뒷머리, 장신구)
#   art/source/torso.aseprite  24x26  — 몸통 (피부, 옷)
#   art/source/arm.aseprite     8x12  — 왼팔 (오른팔은 게임에서 좌우 반전)
#   art/source/leg.aseprite     8x12  — 왼다리 (오른다리도 반전)
#
#   - 파츠 하나 = 레이어 하나. 레이어 이름 = 파일 이름: <레이어>_<번호>_<부위>
#       예) head.aseprite 안의 레이어 "hair_front_02_head" → art/parts/hair_front/hair_front_02_head.png
#   - 이름이 "_"로 시작하는 레이어는 내보내지 않음
#       _ref   : 베이스 몸을 깔아두고 맞춰 그리는 참고용
#       _pivot : 뼈에 붙는 점(기준점)을 1px로 표시해 두는 용도
#   - 프레임은 1개 (움직임은 Godot의 뼈 애니메이션이 담당)
#
# 사용법
#   ./tools/export_aseprite.sh            # art/source 의 모든 파일
#   ./tools/export_aseprite.sh head arm   # 일부만
#
# Aseprite 실행 파일 위치는 ASEPRITE 환경 변수로 바꿀 수 있어요. 없으면 Steam(Mac) 기본 위치부터 찾아봅니다.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/art/source"
OUT="$ROOT/art/parts"

if [[ -z "${ASEPRITE:-}" ]]; then
  for candidate in \
    "$HOME/Library/Application Support/Steam/steamapps/common/Aseprite/Aseprite.app/Contents/MacOS/aseprite" \
    "/Applications/Aseprite.app/Contents/MacOS/aseprite" \
    "$(command -v aseprite || true)"; do
    if [[ -n "$candidate" && -x "$candidate" ]]; then ASEPRITE="$candidate"; break; fi
  done
fi
if [[ -z "${ASEPRITE:-}" ]]; then
  echo "Aseprite를 찾지 못했어요. ASEPRITE=/경로/aseprite 로 지정해 주세요." >&2
  exit 1
fi

files=()
if [[ $# -gt 0 ]]; then
  for name in "$@"; do files+=("$SRC/$name.aseprite"); done
else
  shopt -s nullglob
  files=("$SRC"/*.aseprite)
fi

for file in "${files[@]}"; do
  # --list-layers: 레이어 이름을 한 줄에 하나씩 출력
  while IFS= read -r layer; do
    [[ -z "$layer" || "$layer" == _* ]] && continue
    without_slot="${layer%_*}"          # hair_front_02_head → hair_front_02
    category="${without_slot%_*}"       # hair_front_02      → hair_front
    mkdir -p "$OUT/$category"
    "$ASEPRITE" -b "$file" --layer "$layer" --save-as "$OUT/$category/$layer.png"
    echo "exported $category/$layer.png"
  done < <("$ASEPRITE" -b --list-layers "$file")
done
