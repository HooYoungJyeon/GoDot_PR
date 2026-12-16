"""일러스트 파츠 빌더 — 컨셉 시트(림버스식 SD)에서 3/4 측면 컷아웃 파츠를 잘라 냅니다.

`tools/generate_placeholder_art.py` 가 도형으로 그리던 임시 파츠를, 실제 일러스트(컨셉 시트)에서
잘라 낸 파츠로 바꾸는 스크립트입니다. 결과는 같은 `art/parts/<레이어>/<변형>_<부위>.png` 규칙으로
저장되므로, 조합 화면·리그·`PartCatalog` 는 파일 이름만 보고 그대로 씁니다.

입력 (art/source)
  character_sheet_sd.png   컨셉 시트 원본 (파츠가 부위별로 나뉘어 그려져 있음, 평평한 회색 배경)
  coat_sleeveless.png      시트의 코트에서 양팔을 지운 그림 (몸통 파츠용, 같은 그림을 3.714배로 다시 그림)

하는 일
  1. 시트에 그려진 관절 안내 원(회색 링)을 찾아 지웁니다.  (관절 위치를 알려 주는 가이드일 뿐, 그림이 아님)
  2. 평평한 배경색을 알파로 바꿔 RGBA 로 잘라 냅니다.        (컷아웃 리그는 투명 배경이 필요)
  3. 팔 파츠에서 손(장갑)을 잘라 `hand` 레이어로 분리합니다. (손목에서 반원으로 잘라 관절 틈이 안 벌어지게)
  4. 부위 캔버스 규격(아래 SPEC)에 맞춰 축소·배치하고 저장합니다.
  5. 씬과 같은 뼈 배치(BONES)로 조립 미리보기를 그립니다. → docs/images/placeholder_preview.png

좌표 규칙
  - 시트 좌표(px)로 기준점(anchor)을 적어 두고, 그 점을 그 부위의 뼈(관절) 자리에 놓습니다.
  - 캔버스 규격(SPEC)의 pivot 이 곧 기준점입니다.  Sprite2D offset = -pivot.
  - 배율은 시트 → 림(512px 캐릭터) 한 값(SCALE)만 씁니다. 부위마다 다른 배율을 쓰면 이음매가 어긋납니다.

실행
  python3 tools/build_illustration_parts.py                # 파츠 + 미리보기
  python3 tools/build_illustration_parts.py --no-preview   # 파츠만
"""
import json
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "art" / "source"
OUT = Path(os.environ.get("ART_OUT", ROOT / "art" / "parts"))
WEAPONS = Path(os.environ.get("ART_OUT_WEAPONS", ROOT / "art" / "weapons"))
IMAGES = ROOT / "docs" / "images"

# ================================================================ 시트 좌표 (원본에서 읽은 값)

# 관절 안내 원의 대략 위치 (x, y). 정확한 중심·반지름은 아래 detect_rings() 가 다시 맞춥니다.
GUIDE_SEEDS = [
    (775, 250),   # head 목
    (775, 313),   # torso 목 구멍
    (700, 446),   # torso 뒷팔꿈치
    (858, 448),   # torso 앞팔꿈치
    (876, 520),   # torso 앞손목
    (1054, 333),  # 뒷팔 어깨
    (1181, 500),  # 앞팔 손목
    (720, 691),   # 뒷다리 고관절
    (868, 697),   # 앞다리 고관절
    (872, 804),   # 앞다리 무릎
    # 망토의 두 원은 지우지 않습니다 — 걸이 고리(장식)로 보여서 그대로 둡니다.
]

# 부위별 시트 영역 (잘라 낼 사각형) — 넉넉히 잡고 알파로 다시 조입니다.
PART_BOXES = {
    "head": (650, 60, 840, 290),
    "hair_front": (855, 30, 1150, 275),
    "hair_back": (1150, 30, 1430, 295),
    "arm_front": (1120, 285, 1255, 560),
    "arm_back": (945, 290, 1090, 560),
    "leg_front": (800, 660, 915, 925),
    "leg_back": (600, 655, 760, 915),
    "cloak": (1005, 545, 1490, 850),
    "sword": (930, 815, 1495, 960),
}

# 부위 안 기준점(시트 좌표) — 이 점이 뼈의 관절 자리로 갑니다.
ANCHOR = {
    "head": (775, 307),        # 목 (안내 원 250 을 코트 깃 안으로 57px 내린 값)
    "torso": (782, 545),       # 골반 (코트 허리 아래)
    "hair_front": (1000, 190),  # 앞머리 안쪽(얼굴이 드러나는 구멍) 중심
    "hair_back": (1290, 90),    # 정수리
    "arm_front": (1197, 335),   # 어깨 (소매 위쪽 반원 중심)
    "arm_back": (1054, 333),    # 어깨
    "leg_front": (876, 696),    # 고관절 (안내 원)
    "leg_back": (720, 691),     # 고관절 (안내 원)
    "cloak": (1192, 585),       # 목·어깨 걸이 (두 안내 원의 중점)
    "sword": (990, 888),        # 그립
}

# 손(장갑)을 자르는 손목 높이 (시트 y) — 팔 끝의 커프와 장갑 경계
WRIST_CUT = {"arm_front": (1181, 500), "arm_back": (1000, 452)}
WRIST_RADIUS = {"arm_front": 24, "arm_back": 22}

# ================================================================ 조립 자리 (시트 좌표, 3/4 측면)

PELVIS = (782, 545)          # 골반 기준점 (torso 기준점)
# 부위 기준점이 실제로 놓이는 자리. (x, y) 는 시트 좌표.
WORLD = {
    "head": (775, 340),        # 목 뼈를 시트 자리보다 20px 내려 코트 깃에 붙입니다
    "hair_front": (742, 196),
    "hair_back": (752, 112),
    "torso": PELVIS,
    "arm_front": (864, 358),    # 코트 앞어깨 (견장 중심)
    "arm_back": (695, 350),     # 코트 뒤어깨
    "hand_front": (848, 523),   # 앞손목 = 앞어깨 + (손목 - 어깨)
    "hand_back": (641, 469),
    "leg_front": (840, 553),    # 고관절 (앞다리)
    "leg_back": (735, 553),     # 고관절 (뒷다리)
    "cloak": (828, 352),
    "sword": (858, 556),        # 앞손 그립
}

# 뼈대: (부모, 부위) — 값은 WORLD 의 기준점 차이로 계산합니다.
BONE_OF = {
    "hip": None,
    "torso": "hip",
    "head": "torso",
    "hair_back": "head",
    "hair_front": "head",
    "cloak": "torso",
    "arm_front": "torso",
    "hand_front": "arm_front",
    "arm_back": "torso",
    "hand_back": "arm_back",
    "leg_front": "hip",
    "leg_back": "hip",
}

# 부위가 붙는 뼈 (씬의 노드 이름). 뼈가 다르면 캔버스 피벗도 뼈 기준으로 잡습니다.
PART_BONE = {
    "head": "head",
    "hair_front": "head",       # Head 뼈의 Sprite2D
    "hair_back": "hair_back",   # SpringBone2D
    "torso": "torso",
    "arm_front": "arm_front",
    "hand_front": "hand_front",
    "arm_back": "arm_back",
    "hand_back": "hand_back",
    "leg_front": "leg_front",
    "leg_back": "leg_back",
    "cloak": "cloak",           # SpringBone2D
    "sword": "hand_front",      # WeaponBone 은 HandFront 아래
}

# 시트에서 부위마다 그린 크기가 조금씩 다릅니다. 머리카락은 머리보다 크게 그려져 있어 줄입니다.
PART_SCALE = {
    "hair_front": 0.74,
    "hair_back": 0.70,
    "cloak": 0.70,
}

# 기본 자세에서 검을 드는 각도 (그립을 축으로. WeaponBone 회전과 같은 값)
SWORD_ANGLE = -118

# WeaponBone 위치 (HandFront 기준, 림 px) — 손바닥 안쪽 그립
SWORD_GRIP_OFFSET = (7, 22)

# 캐릭터 키 목표 (docs/03_art_direction.md §2)
CHARACTER_HEIGHT = 512

# ================================================================ 배경 제거 / 관절 원 제거


def remove_guide_circles(rgb, seeds):
    """시트의 관절 안내 원을 회색 링 성질(저채도·중간 밝기)로 찾아 메웁니다."""
    gray = rgb.mean(axis=2)
    mask = np.zeros(gray.shape, np.uint8)
    ang = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    cos, sin = np.cos(ang), np.sin(ang)
    found = []
    h, w = gray.shape
    for seed in seeds:
        x0, y0 = seed
        y1, y2 = max(0, y0 - 44), min(h, y0 + 44)
        x1, x2 = max(0, x0 - 44), min(w, x0 + 44)
        win = gray[y1:y2, x1:x2]
        rgbw = rgb[y1:y2, x1:x2]
        ys, xs = np.mgrid[y1:y2, x1:x2]
        d = np.hypot(xs - x0, ys - y0)
        mx = rgbw.max(axis=2)
        mn = rgbw.min(axis=2)
        sat = (mx - mn) / np.maximum(mx, 1)
        cand = (win >= 78) & (win <= 165) & (sat < 0.20) & (d >= 9) & (d <= 34)
        pts = np.stack([xs[cand], ys[cand]], axis=1).astype(float)
        if len(pts) < 8:
            continue
        best = _ransac_circle(pts, seed)
        if best is None:
            continue
        _, cx, cy, r = best
        found.append((cx, cy, r))
        cv2.circle(mask, (int(round(cx)), int(round(cy))), int(round(r)), 255, 12)
    bgr = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2BGR)
    fixed = cv2.inpaint(bgr, mask, 4, cv2.INPAINT_TELEA)
    fixed = cv2.cvtColor(fixed, cv2.COLOR_BGR2RGB).astype(np.float32)
    # 메운 자리는 Telea 보간이라 매끈합니다. 주변 결(노이즈)을 조금 얹어 이질감을 없앱니다.
    fixed = _add_grain(fixed, mask)
    return fixed, found


def _ransac_circle(pts, seed, iters=500):
    rng = np.random.default_rng(7)
    best = None
    for _ in range(iters):
        pick = rng.choice(len(pts), 3, replace=False)
        c = _circle_from3(pts[pick[0]], pts[pick[1]], pts[pick[2]])
        if c is None:
            continue
        cx, cy, r = c
        if not (9 <= r <= 30):
            continue
        if math.hypot(cx - seed[0], cy - seed[1]) > 26:
            continue
        inliers = int((np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r) < 1.6).sum())
        if best is None or inliers > best[0]:
            best = (inliers, cx, cy, r)
    return best


def _circle_from3(p1, p2, p3):
    ax, ay = p1
    bx, by = p2
    cx, cy = p3
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-6:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return ux, uy, math.hypot(ax - ux, ay - uy)


def _add_grain(rgb, mask, strength=1.0):
    """mask 안쪽에 주변의 고주파 잔차를 무작위로 얹습니다 (보간 자국의 매끈함 제거)."""
    if not mask.any():
        return rgb
    gray = rgb.mean(axis=2)
    low = cv2.GaussianBlur(gray, (0, 0), 2.0)
    resid = gray - low
    ys, xs = np.nonzero(mask)
    h, w = gray.shape
    rng = np.random.default_rng(11)
    dy = rng.integers(-20, 21, size=len(ys))
    dx = rng.integers(-20, 21, size=len(ys))
    sy = np.clip(ys + dy, 0, h - 1)
    sx = np.clip(xs + dx, 0, w - 1)
    out = rgb.copy()
    out[ys, xs] += (resid[sy, sx] * strength)[:, None]
    return np.clip(out, 0, 255)


def cutout(rgb, t0=6.0, t1=20.0, min_area=80):
    """평평한 배경색을 알파 0 으로, 그림자 경계는 부드럽게."""
    bg = np.median(rgb.reshape(-1, 3), axis=0)
    dist = np.abs(rgb - bg).max(axis=2)
    alpha = np.clip((dist - t0) / (t1 - t0), 0, 1)
    a3 = alpha[..., None]
    col = np.where(a3 > 0.02, (rgb - bg * (1 - a3)) / np.maximum(a3, 0.02), rgb)
    out = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
    solid = (out[..., 3] > 40).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    keep = np.zeros_like(solid)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            keep[lab == i] = 1
    out[..., 3] = out[..., 3] * keep
    return out


def _extrude_neck(piece, center_x, half_width, bottom_y, top_y=250):
    """머리 파츠의 스카프 단면 아래로 목을 채워 넣습니다 (코트 깃 안쪽 틈 메우기)."""
    rgba = piece["rgba"]
    ox, oy = piece["origin"]
    h, w = rgba.shape[:2]
    x_lo = max(0, center_x - half_width - ox)
    x_hi = min(w, center_x + half_width - ox)
    if x_hi <= x_lo:
        return
    new_h = max(h, bottom_y - oy)
    if new_h <= h:
        return
    pad = np.zeros((new_h - h, w, 4), np.uint8)
    rgba = np.vstack([rgba, pad])

    # 스카프 색 표본 (아래쪽 어두운 옷깃 부분의 중앙값)
    y_a = max(0, top_y - oy)
    y_b = min(h, bottom_y - oy - 20)
    band = rgba[y_a:y_b, x_lo:x_hi]
    opaque = band[band[..., 3] > 200]
    base = np.median(opaque[:, :3], axis=0) if len(opaque) else np.array([18, 18, 22], np.float32)

    neck = Image.new("RGBA", (w, new_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(neck)
    y_top = y_a
    y_bottom = bottom_y - oy
    draw.rounded_rectangle([x_lo, y_top, x_hi - 1, y_bottom],
                           radius=max(4, (x_hi - x_lo) // 3),
                           fill=(int(base[0]), int(base[1]), int(base[2]), 255))
    neck_arr = np.array(neck)
    # 아래로 갈수록 살짝 어둡게 (깃 안쪽 그림자)
    grad = np.linspace(1.0, 0.55, max(1, y_bottom - y_top))[:, None]
    neck_arr[y_top:y_bottom, :, :3] = np.clip(
        neck_arr[y_top:y_bottom, :, :3] * grad[..., None], 0, 255).astype(np.uint8)
    under = Image.fromarray(neck_arr, "RGBA")
    head = Image.fromarray(rgba.copy(), "RGBA")
    out = Image.new("RGBA", (w, new_h), (0, 0, 0, 0))
    out.alpha_composite(under)
    out.alpha_composite(head)
    piece["rgba"] = np.array(out)
    piece["sheet_size"] = (w, new_h)


def _drop_fragments(rgba, ratio=0.02):
    """이웃 부위에서 떨어져 나온 작은 파편을 지웁니다 (가장 큰 덩어리 대비 ratio 미만)."""
    solid = (rgba[..., 3] > 40).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    if n <= 2:
        return rgba
    areas = stats[1:, cv2.CC_STAT_AREA]
    biggest = int(areas.max())
    out = rgba.copy()
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < biggest * ratio:
            out[..., 3][lab == i] = 0
    return out


def trim(rgba):
    ys, xs = np.nonzero(rgba[..., 3] > 20)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return rgba[box[1]:box[3], box[0]:box[2]], (int(box[0]), int(box[1]))


# ================================================================ 팔 → 손(장갑) 분리


def split_hand(arm_rgba, wrist, radius):
    """손목을 중심으로 한 원으로 팔과 손을 나눕니다 (관절이 반원으로 맞물림)."""
    h, w = arm_rgba.shape[:2]
    wx, wy = wrist
    yy, xx = np.mgrid[0:h, 0:w]
    disc = ((xx - wx) ** 2 + (yy - wy) ** 2) <= radius ** 2
    above = yy <= wy
    arm_mask = (above | disc).astype(np.uint8)
    hand_mask = ((~above) | disc).astype(np.uint8)

    def fill_mirror(rgba, mask, flip):
        """잘린 단면을 위/아래 행을 뒤집어 메워 반원 캡이 되게 합니다."""
        out = rgba.copy()
        src_y = wy if flip else wy
        for k in range(1, radius * 2):
            dst = src_y - k if flip else src_y + k
            src = src_y + k if flip else src_y - k
            if 0 <= dst < h and 0 <= src < h:
                empty = (out[dst][..., 3] == 0)[..., None]
                out[dst] = np.where(empty, rgba[src], out[dst])
        out[..., 3] = out[..., 3] * mask
        return out

    arm = fill_mirror(arm_rgba, arm_mask, flip=False)
    hand = fill_mirror(arm_rgba, hand_mask, flip=True)
    return arm, hand


# ================================================================ 규격 계산


def build():
    sheet = np.array(Image.open(SOURCE / "character_sheet_sd.png").convert("RGB")).astype(np.float32)
    fixed, rings = remove_guide_circles(sheet, GUIDE_SEEDS)
    print("관절 원:", [(round(cx), round(cy), round(r)) for cx, cy, r in rings])

    pieces = {}
    for name, box in PART_BOXES.items():
        x0, y0, x1, y1 = box
        rgba = cutout(fixed[y0:y1, x0:x1])
        rgba = _drop_fragments(rgba, ratio=0.35 if name == "sword" else 0.02)
        img, origin = trim(rgba)
        origin = (origin[0] + x0, origin[1] + y0)
        pieces[name] = {
            "rgba": img,
            "origin": origin,
            "sheet_size": (img.shape[1], img.shape[0]),
        }

    # 몸통: 팔을 지운 코트 (AI 로 다시 그린 그림). 시트와 같은 그림을 3.714배로 그린 것.
    coat = np.array(Image.open(SOURCE / "coat_sleeveless.png").convert("RGB")).astype(np.float32)
    coat_rgba = cutout(coat, t0=5.0, t1=14.0, min_area=200)
    coat_img, coat_origin = trim(coat_rgba)
    # 시트 좌표로 환산: AI = 3.714*(sheet-(630,285)) + (-6.29, 7.54)
    to_sheet = 1 / TORSO_AI_SCALE
    pieces["torso"] = {
        "rgba": coat_img,
        # 시트 좌표로 환산한 좌상단. 그림 크기도 시트 좌표로 같이 적어 둡니다.
        "origin": ((coat_origin[0] + 6.29) * to_sheet + 630, (coat_origin[1] - 7.54) * to_sheet + 285),
        "sheet_size": (coat_img.shape[1] * to_sheet, coat_img.shape[0] * to_sheet),
    }

    # 머리: 목(스카프)이 코트 깃 안으로 들어가도록 아래로 늘려 줍니다.
    _extrude_neck(pieces["head"], center_x=772, half_width=17, bottom_y=306)

    for name, k in PART_SCALE.items():
        if name not in pieces or k == 1.0:
            continue
        p = pieces[name]
        a = ANCHOR[name]
        ox, oy = p["origin"]
        p["origin"] = (a[0] + (ox - a[0]) * k, a[1] + (oy - a[1]) * k)
        p["sheet_size"] = (p["sheet_size"][0] * k, p["sheet_size"][1] * k)

    # 팔 → 팔/손 분리
    for arm_name, other in (("arm_front", "hand_front"), ("arm_back", "hand_back")):
        p = pieces[arm_name]
        ox, oy = p["origin"]
        wrist = (WRIST_CUT[arm_name][0] - ox, WRIST_CUT[arm_name][1] - oy)
        arm_rgba, hand_rgba = split_hand(p["rgba"], wrist, WRIST_RADIUS[arm_name])
        p["rgba"] = arm_rgba
        h_img, h_origin = trim(hand_rgba)
        pieces[other] = {
            "rgba": h_img,
            "origin": (h_origin[0] + ox, h_origin[1] + oy),
            "sheet_size": (h_img.shape[1], h_img.shape[0]),
        }
        # 손 기준점 = 손목
        ANCHOR[other] = WRIST_CUT[arm_name]

    # ---- 배율: 캐릭터 키 512 에 맞춥니다 -------------------------------------
    top = None
    bottom = None
    BODY = ("head", "hair_back", "hair_front", "leg_front", "leg_back")
    for name, target in WORLD.items():
        if name not in pieces or name not in BODY:
            continue
        p = pieces[name]
        a = ANCHOR[name]
        top_y = target[1] - (a[1] - p["origin"][1])
        bottom_y = top_y + p["sheet_size"][1]
        top = min(top, top_y) if top is not None else top_y
        bottom = max(bottom, bottom_y) if bottom is not None else bottom_y
    global SCALE
    SCALE = CHARACTER_HEIGHT / (bottom - top)
    print(f"시트 → 림 배율: {SCALE:.4f}  (세로 {bottom - top:.0f}px → {CHARACTER_HEIGHT}px)")

    # ---- 뼈 배치 (림 px) ----------------------------------------------------
    feet_y = bottom
    bones = {}
    for bone, parent in BONE_OF.items():
        part = "torso" if bone == "hip" else bone
        if bone == "hip":
            pos = (0.0, -(feet_y - PELVIS[1]) * SCALE)
        elif bone == "torso":
            pos = (0.0, 0.0)
        else:
            base = WORLD[part]
            pref = WORLD[parent] if parent in WORLD else PELVIS
            pos = ((base[0] - pref[0]) * SCALE, (base[1] - pref[1]) * SCALE)
        bones[bone] = pos
    bones["torso"] = (0.0, 0.0)

    # ---- 캔버스 규격 --------------------------------------------------------
    spec = {}
    art_off = {}
    for name, target in WORLD.items():
        if name not in pieces:
            continue
        p = pieces[name]
        a = ANCHOR[name]
        ox, oy = p["origin"]
        sw, sh = p["sheet_size"]
        left = (ox - a[0]) * SCALE
        right = left + sw * SCALE
        top_r = (oy - a[1]) * SCALE
        bottom_r = top_r + sh * SCALE
        reach = max(abs(left), abs(right), abs(top_r), abs(bottom_r))
        margin = max(16, reach * 0.22)
        cw = int(math.ceil(right - left + margin * 2))
        ch = int(math.ceil(bottom_r - top_r + margin * 2))
        # 뼈 원점 → 부위 기준점 오프셋 (림 px). 캔버스 피벗은 뼈 기준이어야 합니다.
        bone = PART_BONE[name]
        if bone == "hand_front" and name == "sword":
            bone_world = WORLD["hand_front"]
            offset = (SWORD_GRIP_OFFSET[0], SWORD_GRIP_OFFSET[1])
        else:
            bone_world = WORLD[bone] if bone in WORLD else PELVIS
            offset = ((target[0] - bone_world[0]) * SCALE, (target[1] - bone_world[1]) * SCALE)
        # 캔버스 피벗 = 뼈 원점의 캔버스 좌표 = (기준점 → 뼈 오프셋을 뺀 자리)
        spec[name] = (cw, ch,
                      int(round(margin - left - offset[0])),
                      int(round(margin - top_r - offset[1])))
        # 그림 자체를 캔버스 어디에 붙일지 (기준점에서 본 좌상단)
        art_off[name] = (int(round(margin)), int(round(margin)))
    return pieces, bones, spec, art_off


TORSO_AI_SCALE = 3.714


def save_parts(pieces, spec, art_off):
    written = []
    for name, (cw, ch, px, py) in spec.items():
        p = pieces[name]
        img = Image.fromarray(p["rgba"], "RGBA")
        new_size = (max(1, int(round(p["sheet_size"][0] * SCALE))),
                    max(1, int(round(p["sheet_size"][1] * SCALE))))
        img = img.resize(new_size, Image.LANCZOS)
        canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        canvas.alpha_composite(img, art_off[name])
        layer, slot = SLOT_OF[name]
        variant = VARIANT_OF[name]
        out = WEAPONS if layer == "weapon" else OUT / layer
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"{variant}_{slot}.png" if layer != "weapon" else out / f"{variant}.png"
        canvas.save(path)
        written.append((name, path.relative_to(ROOT), (cw, ch), (px, py)))
    return written


SLOT_OF = {
    "head": ("body", "head"),
    "hair_front": ("hair_front", "head"),
    "hair_back": ("hair_back", "head"),
    "torso": ("outfit", "torso"),
    "arm_front": ("outfit", "arm_front"),
    "arm_back": ("outfit", "arm_back"),
    "hand_front": ("hand", "hand_front"),
    "hand_back": ("hand", "hand_back"),
    "leg_front": ("outfit", "leg_front"),
    "leg_back": ("outfit", "leg_back"),
    "cloak": ("cloak", "torso"),
    "sword": ("weapon", "sword"),
}
VARIANT_OF = {
    "head": "body_01",
    "torso": "outfit_01",
    "arm_front": "outfit_01",
    "arm_back": "outfit_01",
    "leg_front": "outfit_01",
    "leg_back": "outfit_01",
    "hand_front": "hand_01",
    "hand_back": "hand_01",
    "hair_front": "hair_front_01",
    "hair_back": "hair_back_01",
    "cloak": "cloak_01",
    "sword": "sword_01",
}


# ================================================================ 조립 미리보기 (씬과 같은 계산)

DRAW_ORDER = [
    ("hair_back", 0), ("cloak", 1),
    ("arm_back", 2), ("hand_back", 2),
    ("leg_back", 3),
    ("torso", 5),
    ("leg_front", 6),
    ("head", 7),
    ("hair_front", 9),
    ("arm_front", 11), ("hand_front", 12),
    ("sword", 13),
]


def outline(pieces, bones, spec, shadows=None):
    """BONES 를 부모부터 더해 뼈의 월드 위치(림 px, 발이 y=0)를 구합니다."""
    world = {}

    def pos(bone):
        if bone in world:
            return world[bone]
        parent = BONE_OF.get(bone)
        if parent is None:
            wx, wy = bones[bone]
            world[bone] = (wx, wy)
        else:
            px_, py_ = pos(parent)
            wx, wy = bones[bone]
            world[bone] = (px_ + wx, py_ + wy)
        return world[bone]

    for bone in BONE_OF:
        pos(bone)
    return world


def bone_world(bones, rot=None, hip_dy=0.0):
    """부모부터 더해 뼈의 월드 위치와 월드 회전(라디안)을 구합니다."""
    rot = rot or {}
    world = {}

    def resolve(bone):
        if bone in world:
            return world[bone]
        parent = BONE_OF.get(bone)
        if parent is None:
            wx, wy = bones[bone]
            world[bone] = (wx, wy + hip_dy, rot.get(bone, 0.0))
            return world[bone]
        px_, py_, pr = resolve(parent)
        lx, ly = bones[bone]
        dx = lx * math.cos(pr) - ly * math.sin(pr)
        dy = lx * math.sin(pr) + ly * math.cos(pr)
        world[bone] = (px_ + dx, py_ + dy, pr + rot.get(bone, 0.0))
        return world[bone]

    for bone in BONE_OF:
        resolve(bone)
    return world


def render(pieces, bones, spec, size=(760, 700), feet_y=650, center_x=380,
           bg=(43, 38, 61, 255), rot=None, hip_dy=0.0):
    world = bone_world(bones, rot, hip_dy)
    canvas = Image.new("RGBA", size, bg)
    for name, z in DRAW_ORDER:
        if name not in spec:
            continue
        path = saved_path(name)
        if not path.exists():
            continue
        img = Image.open(path).convert("RGBA")
        cw, ch, px, py = spec[name]
        bone = PART_BONE[name]
        bx, by, br = world[bone]
        if name == "sword":
            img, px, py = rotate_about(img, (px, py), SWORD_ANGLE)
        if br:
            img, px, py = rotate_about(img, (px, py), -math.degrees(br))
        canvas.alpha_composite(img, (round(center_x + bx - px), round(feet_y + by - py)))
    return canvas


def rotate_about(img, pivot, deg):
    """그림을 pivot 점을 축으로 회전하고, 새 그림에서의 pivot 위치를 돌려줍니다."""
    if not deg:
        return img, pivot[0], pivot[1]
    w, h = img.size
    big = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    big.alpha_composite(img, (w, h))
    cx, cy = w + pivot[0], h + pivot[1]
    rot = big.rotate(deg, resample=Image.BICUBIC, center=(cx, cy))
    box = rot.getbbox()
    rot = rot.crop(box)
    return rot, cx - box[0], cy - box[1]


def saved_path(name):
    layer, slot = SLOT_OF[name]
    variant = VARIANT_OF[name]
    if layer == "weapon":
        return WEAPONS / f"{variant}.png"
    return OUT / layer / f"{variant}_{slot}.png"


if __name__ == "__main__":
    pieces, bones, spec, art_off = build()
    for name, path, size, pivot in save_parts(pieces, spec, art_off):
        print(f"  {name:11s} {size[0]}x{size[1]} pivot {pivot}  → {path}")
    if "--no-preview" not in sys.argv:
        IMAGES.mkdir(parents=True, exist_ok=True)
        img = render(pieces, bones, spec)
        img.convert("RGB").save(IMAGES / "placeholder_preview.png")
        print("preview →", (IMAGES / "placeholder_preview.png").relative_to(ROOT))
        # 걷기 GIF: 씬의 walk 애니메이션과 같은 값 (docs/02 §11)
        frames = []
        for f in range(12):
            t = f / 12
            sn = math.sin(t * 2 * math.pi)
            rot = {"leg_front": -0.32 * sn, "leg_back": 0.32 * sn,
                   "arm_front": 0.26 * sn, "arm_back": -0.26 * sn,
                   "torso": 0.03 * sn, "head": -0.03 * sn}
            hip_dy = -2.0 * abs(sn)
            frame = render(pieces, bones, spec, rot=rot, hip_dy=hip_dy)
            frames.append(frame.convert("P", palette=Image.ADAPTIVE, colors=128))
        frames[0].save(IMAGES / "walk_preview.gif", save_all=True,
                       append_images=frames[1:], duration=70, loop=0)
        print("gif →", (IMAGES / "walk_preview.gif").relative_to(ROOT))
    print("\nBONES = {")
    for bone, pos in bones.items():
        print(f'    "{bone}": ({pos[0]:.0f}, {pos[1]:.0f}),')
    print("}")
    Path("/workspace/tmp_parts/rig_spec.json").write_text(
        json.dumps({"bones": bones, "spec": spec, "art_off": art_off, "scale": SCALE}, indent=1)
    )
