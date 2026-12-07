"""임시(placeholder) SD 도트 파츠 생성기 v3 (컷아웃/뼈대 애니메이션용).

진짜 그림이 준비되기 전까지 캐릭터 조합 시스템을 테스트하려고 만든 스크립트입니다.
캐릭터를 부위(슬롯)별 그림으로 나눠 그리고, Godot의 Skeleton2D 뼈에 붙여 움직입니다.
그래서 프레임마다 그릴 필요가 없고, 파츠를 바꿔도 같은 애니메이션을 그대로 씁니다.

슬롯별 캔버스 크기와 기준점(pivot, 뼈에 붙는 점) — docs/03_art_direction.md 와 같아야 합니다.
  head  44x44, pivot (22, 28)  목
  torso 24x26, pivot (12, 14)  골반
  arm    8x12, pivot ( 4,  1)  어깨   (오른팔은 Godot에서 좌우 반전해서 재사용)
  leg    8x12, pivot ( 4,  0)  고관절 (오른다리도 반전해서 재사용)

픽셀아트 규칙
  - 모든 면은 5단계 명암(외곽선 / 깊은 그림자 / 그림자 / 기본 / 하이라이트), 빛은 왼쪽 위
  - 외곽선은 순수 검정이 아니라 그 재질의 가장 어두운 색
  - 머리카락과 피부는 "회색 단계"로 그리고, Godot의 ramp_tint 셰이더가 색을 입힘

실행: python3 tools/generate_placeholder_art.py [미리보기.png] [걷기.gif]   (Pillow 필요)
"""
import math
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "art" / "parts"

# 슬롯: (가로, 세로, pivot x, pivot y, 예전 48x48 좌표 → 슬롯 좌표 이동량)
SLOTS = {
    "head": (44, 44, 22, 28, (-2, 3)),
    "torso": (24, 26, 12, 14, (-12, -24)),
    "arm": (8, 12, 4, 1, (0, 0)),
    "leg": (8, 12, 4, 0, (0, 0)),
}

# 명암 단계 0~4: 외곽선, 깊은 그림자, 그림자, 기본, 하이라이트
O, D, S, B, L = range(5)
# 색칠용(틴트) 파츠의 회색 값. 셰이더가 이 값으로 단계를 구분합니다.
GRAY = [(40, 40, 40), (95, 95, 95), (140, 140, 140), (195, 195, 195), (250, 250, 250)]


def ramp_from(base):
    """기본색 하나로 5단계 팔레트를 만듭니다. (color_ramp.gd 와 같은 계산)"""
    def lerp(a, b, t):
        return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return [
        lerp(base, (31, 18, 41), 0.75),   # 외곽선: 짙은 보라 쪽으로
        lerp(base, (51, 26, 77), 0.5),    # 깊은 그림자: 보라 쪽으로 (차가운 그림자)
        lerp(base, (89, 51, 115), 0.3),   # 그림자
        base,                             # 기본
        lerp(base, (255, 250, 230), 0.5), # 하이라이트: 따뜻한 흰색 쪽으로
    ]


# ---------------------------------------------------------------- 캔버스
class Canvas:
    """슬롯 하나의 그림. 좌표는 shift 만큼 옮겨서 찍습니다."""

    def __init__(self, slot):
        self.w, self.h, _, _, self.shift = SLOTS[slot]
        self.px = {}  # (x, y) -> (r, g, b)

    def put(self, x, y, color):
        x, y = x + self.shift[0], y + self.shift[1]
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[(x, y)] = color

    def fill(self, mask, ramp, shade="rim", outline=True, sphere=None):
        """mask 영역을 명암 넣어 칠하고, 바깥 1px에 외곽선을 둘러줍니다."""
        mask = set(mask)
        if outline:
            for (x, y) in mask:
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if (nx, ny) not in mask:
                        self.put(nx, ny, ramp[O])
        for (x, y) in mask:
            self.put(x, y, ramp[level(mask, x, y, shade, sphere)])

    def grid(self, rows, x0, y0, palette, mirror=False):
        """문자 격자로 손으로 찍은 도트를 그립니다. '.'은 투명."""
        for j, row in enumerate(rows):
            line = row + row[::-1] if mirror else row
            for i, ch in enumerate(line):
                if ch != ".":
                    self.put(x0 + i, y0 + j, palette[ch])

    def image(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        for (x, y), c in self.px.items():
            img.putpixel((x, y), c + (255,))
        return img


def level(mask, x, y, shade, sphere):
    if shade == "flat":
        return B
    if shade == "sphere":
        cx, cy, rx, ry = sphere
        nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
        nz = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
        lit = -0.45 * nx - 0.55 * ny + 0.70 * nz
        if lit > 0.93:
            return L
        if lit > -0.15:
            return B
        if lit > -0.5:
            return S
        return D
    # rim: 오른쪽 아래 가장자리는 그림자, 왼쪽 위 가장자리는 하이라이트
    if (x + 1, y + 1) not in mask or (x + 1, y) not in mask:
        return S if (x, y + 1) in mask else D
    if (x, y + 1) not in mask:
        return S
    if (x - 1, y - 1) not in mask and (x - 1, y) not in mask:
        return L
    return B


# ---------------------------------------------------------------- 모양 도우미
def rect(x0, y0, x1, y1):
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


def ellipse(cx, cy, rx, ry):
    return {(x, y) for x in range(-20, 70) for y in range(-20, 70)
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0}


def rrect(x0, y0, x1, y1, r):
    out = set()
    for (x, y) in rect(x0, y0, x1, y1):
        dx = max(x0 + r - x, 0, x - (x1 - r))
        dy = max(y0 + r - y, 0, y - (y1 - r))
        if dx * dx + dy * dy <= r * r + 1:
            out.add((x, y))
    return out


def shift(mask, dx=0, dy=0):
    return {(x + dx, y + dy) for (x, y) in mask}


# ---------------------------------------------------------------- 저장
def part(layer, variant, slot, draw_fn):
    """art/parts/<layer>/<layer>_<번호>_<slot>.png 로 저장합니다."""
    c = Canvas(slot)
    draw_fn(c)
    path = OUT / layer / f"{layer}_{variant:02d}_{slot}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    c.image().save(path)
    print("wrote", path.relative_to(ROOT))


SKIN = list(GRAY)
HAIR = list(GRAY)

# 머리(얼굴) 기준 위치 (예전 48x48 좌표): 중심 (24, 15.5)
HEAD = (24, 15.5, 11.2, 10.5)


# ================================================================ body (피부색으로 칠해짐)
def body_head(c, ears=False):
    if ears:
        for side in (-1, 1):
            ear = set()
            for i in range(5):
                for j in range(3 - i // 2):
                    ear.add((24 + side * (10 + i) - (1 if side < 0 else 0), 15 + j - i))
            c.fill(ear, SKIN)
    cx, cy, rx, ry = HEAD
    c.fill(ellipse(cx, cy, rx, ry), SKIN, shade="sphere", sphere=(cx, cy, rx, ry))


def body_torso(c):
    c.fill(rrect(18, 25, 29, 37, 2), SKIN)
    for x in range(21, 27):  # 목 아래 그림자
        c.put(x, 25, SKIN[D])


def body_arm(c):
    c.fill(rrect(2, 1, 4, 9, 1), SKIN)


def body_leg(c):
    c.fill(rect(2, 0, 5, 9), SKIN)


for n, ears in ((1, False), (2, True)):
    part("body", n, "head", lambda c, e=ears: body_head(c, e))
    part("body", n, "torso", body_torso)
    part("body", n, "arm", body_arm)
    part("body", n, "leg", body_leg)


# ================================================================ face (색 고정)
def eye_palette(iris):
    r = ramp_from(iris)
    return {"k": (38, 24, 48), "d": r[D], "m": r[S], "i": r[B], "n": r[L],
            "w": (255, 255, 255), "e": (236, 230, 240), "b": (255, 160, 170),
            "p": (200, 90, 110), "q": (150, 60, 80), "t": (255, 255, 255)}


EYES_ROUND = [  # 왼쪽 눈 (오른쪽은 좌우 반전), 6x6
    ".kkkk.",
    "kddddk",
    ".dwwd.",
    ".dwmi.",
    ".imni.",
    ".kiik.",
]
EYES_SMILE = [
    "......",
    "......",
    ".kkkk.",
    "k....k",
    "......",
    "......",
]
EYES_SHARP = [
    "kk....",
    ".kkkkk",
    ".dwwdk",
    ".dwmi.",
    ".imni.",
    "..kkk.",
]


def draw_face(c, dy, eyes, mouth, iris, blush=False):
    pal = eye_palette(iris)
    y = 16 + dy
    c.grid(eyes, 17, y, pal)
    c.grid([r[::-1] for r in eyes], 25, y, pal)
    c.grid(mouth, 22, 21 + dy, pal)
    if blush:
        for x in (16, 18, 29, 31):
            c.put(x, 22 + dy, pal["b"])


MOUTH_SMALL = ["....", ".pp.", "...."]
MOUTH_OPEN = [".pp.", "pqqp", ".pp."]
MOUTH_FLAT = ["....", "pppp", "...."]

part("face", 1, "head", lambda c: draw_face(c, 0, EYES_ROUND, MOUTH_SMALL, (110, 150, 230), blush=True))
part("face", 2, "head", lambda c: draw_face(c, 0, EYES_SMILE, MOUTH_OPEN, (230, 120, 150), blush=True))
part("face", 3, "head", lambda c: draw_face(c, 0, EYES_SHARP, MOUTH_FLAT, (220, 70, 80)))


# ================================================================ hair_back (색칠용)
def strands(c, x0, x1, y0, y1, step=3):
    """세로 머리결: 일정 간격으로 그림자 선을 넣습니다."""
    for x in range(x0, x1 + 1, step):
        for y in range(y0, y1 + 1):
            if (x, y) in c.px and c.px[(x, y)] in (HAIR[B], HAIR[L]):
                c.put(x, y, HAIR[S])


def hair_back_long(c, dy):
    m = rrect(10, 5 + dy, 37, 37 + dy, 7) | ellipse(24, 14 + dy, 14, 11)
    # 끝을 들쭉날쭉하게
    for x in range(10, 38):
        if x % 4 == 1:
            m -= {(x, 37 + dy), (x, 36 + dy)}
    c.fill(m, HAIR)
    strands(c, 12, 36, 24 + dy, 36 + dy, step=4)


def hair_back_ponytail(c, dy):
    c.fill(ellipse(24, 13 + dy, 13, 10.5), HAIR)
    tail = ellipse(36, 16 + dy, 5, 9) | ellipse(38, 26 + dy, 4, 7) | ellipse(37.5, 33 + dy, 2.5, 3)
    c.fill(tail, HAIR)
    for y in range(9 + dy, 36 + dy, 1):
        if (37, y) in c.px and y % 5 < 3:
            c.put(37, y, HAIR[S])
    # 묶은 끈
    c.fill(rect(33, 9 + dy, 35, 11 + dy), ramp_from((90, 200, 210)), shade="flat")


part("hair_back", 1, "head", lambda c: hair_back_long(c, 0))
part("hair_back", 2, "head", lambda c: hair_back_ponytail(c, 0))


# ================================================================ hair_front (색칠용, 손으로 찍은 도트)
HP = {"o": HAIR[O], "D": HAIR[D], "s": HAIR[S], "b": HAIR[B], "l": HAIR[L]}

# 일자 앞머리. 왼쪽 절반(13칸)만 그리고 좌우 반전으로 완성 → x 11..36
BANGS = [
    "........ooooo",
    "......oobbbbb",
    ".....obbbbbbb",
    "....obbllllbb",
    "...obbllbblll",
    "..obbbbbbbbbb",
    "..obsbbbbsbbb",
    ".obsbbbsbbsbb",
    ".obsbbsbbbsbs",
    ".obsbbsbbsobs",
    ".osbsosbbo.os",
    ".osbo.osbo..o",
    ".osbo..oo....",
    ".osso........",
    ".osso........",
    ".oDso........",
    "..oo.........",
]

# 가르마 + 옆으로 넘긴 앞머리 (좌우 비대칭, 26칸) → x 11..36
SIDE = [
    "........oooooooooo........",
    "......oobbbbbbbbbboo......",
    ".....obbllllbbbbbbbbo.....",
    "....obllbbbbbbbbbbbbbo....",
    "...obbbbbbbbbsoobbbbbbo...",
    "..obbbbbbbbbso..obbbbbbo..",
    "..obbbbbbbbbo....osbbbbo..",
    ".obbbbbbbbbso.....osbbbbo.",
    ".obbbbbbbsso.......osbbbo.",
    ".obsbbbsso.........osbbbo.",
    ".obsbsso............osbso.",
    ".osbso..............osbso.",
    ".osbo................oso..",
    ".osbo................oso..",
    ".osso.................o...",
    ".oDso.....................",
    "..oo......................",
]

# 삐죽 머리. 왼쪽 절반 → x 11..36
SPIKY = [
    "......o......",
    ".....obo..o..",
    "..o..obbooboo",
    ".obooobbbbbbb",
    ".obbbbbbllllb",
    "..obbbllllbbb",
    "..obbbbbbbbbb",
    ".obbbsbbbbsbb",
    "obbbsobbbsobb",
    "obbso.obso.ob",
    ".obo..oso..os",
    ".oso...o....o",
    ".oso.........",
    "..o..........",
]


def hair_front(rows, mirror, y0=2):
    def draw(c, dy):
        c.grid(rows, 11, y0 + dy, HP, mirror=mirror)
    return draw


part("hair_front", 1, "head", lambda c: hair_front(BANGS, True)(c, 0))
part("hair_front", 2, "head", lambda c: hair_front(SIDE, False)(c, 0))
part("hair_front", 3, "head", lambda c: hair_front(SPIKY, True, y0=1)(c, 0))


# ================================================================ outfit (색 고정)
def details(c, points, color):
    for p in points:
        c.put(p[0], p[1], color)


SHOE_W = rect(1, 8, 6, 9)


def outfit(n, torso, arm, leg):
    part("outfit", n, "torso", torso)
    part("outfit", n, "arm", arm)
    part("outfit", n, "leg", leg)


# 1: 후드티 + 반바지 + 흰 운동화
BLUE = ramp_from((80, 130, 220))
NAVY = ramp_from((55, 60, 85))
SNEAKER = ramp_from((240, 240, 240))


def hoodie_torso(c):
    c.fill(rrect(18, 25, 29, 37, 2), BLUE)
    details(c, [(22, y) for y in range(26, 30)], BLUE[L])  # 후드 끈
    details(c, [(25, y) for y in range(26, 30)], BLUE[L])
    c.fill(rect(21, 32, 26, 34), BLUE, shade="flat", outline=False)  # 주머니
    details(c, [(x, 31) for x in range(21, 27)], BLUE[S])


def hoodie_arm(c):
    c.fill(rrect(2, 1, 4, 7, 1), BLUE)
    details(c, [(x, 7) for x in range(2, 5)], BLUE[S])  # 소매 끝


def hoodie_leg(c):
    c.fill(rect(2, 0, 5, 2), NAVY)
    c.fill(SHOE_W, SNEAKER)


outfit(1, hoodie_torso, hoodie_arm, hoodie_leg)

# 2: 빨간 재킷 + 검은 바지
RED = ramp_from((210, 65, 75))
WHITE = ramp_from((240, 238, 235))
DARK = ramp_from((45, 45, 60))
BOOT = ramp_from((60, 50, 70))


def jacket_torso(c):
    c.fill(rrect(18, 25, 29, 38, 2), RED)
    c.fill(rect(22, 25, 25, 38), WHITE, outline=False)
    details(c, [(21, 26), (21, 27), (26, 26), (26, 27), (20, 25), (27, 25)], RED[L])  # 깃
    details(c, [(21, y) for y in range(28, 39)], RED[O])
    details(c, [(26, y) for y in range(28, 39)], RED[O])


def jacket_arm(c):
    c.fill(rrect(2, 1, 4, 8, 1), RED)
    details(c, [(x, 8) for x in range(2, 5)], RED[D])


def jacket_leg(c):
    c.fill(rect(2, 0, 5, 7), DARK)
    c.fill(SHOE_W, BOOT)


outfit(2, jacket_torso, jacket_arm, jacket_leg)

# 3: 보라 원피스 + 구두
PURPLE = ramp_from((150, 95, 205))
LACE = ramp_from((245, 235, 250))
PUMP = ramp_from((90, 60, 80))


def dress_torso(c):
    skirt = set()
    for y in range(33, 42):
        spread = (y - 33) // 2
        skirt |= rect(18 - spread, y, 29 + spread, y)
    c.fill(skirt | rrect(18, 25, 29, 33, 2), PURPLE)
    details(c, [(x, y) for x in (20, 24, 27) for y in range(36, 41)], PURPLE[S])  # 주름
    c.fill(rect(15, 41, 32, 41), LACE, shade="flat")
    details(c, [(x, 42) for x in range(15, 33, 2)], LACE[S])
    details(c, [(x, 32) for x in range(19, 29)], PURPLE[D])  # 허리 리본


def dress_arm(c):
    c.fill(rrect(1, 1, 5, 3, 1), PURPLE)  # 퍼프 소매


def dress_leg(c):
    c.fill(SHOE_W, PUMP)


outfit(3, dress_torso, dress_arm, dress_leg)


# ================================================================ accessory (색 고정)
def acc_ribbon(c, dy):
    pink = ramp_from((255, 120, 165))
    c.fill(ellipse(29.5, 4 + dy, 3, 2.5), pink)
    c.fill(ellipse(36.5, 4 + dy, 3, 2.5), pink)
    c.fill(rect(32, 3 + dy, 33, 5 + dy), pink, shade="flat")
    c.put(32, 4 + dy, pink[S])


def acc_glasses(c, dy):
    frame = (45, 35, 55)
    glass = (220, 235, 255)
    for x0 in (16, 25):
        for x in range(x0, x0 + 7):
            c.put(x, 16 + dy, frame)
            c.put(x, 22 + dy, frame)
        for y in range(16 + dy, 23 + dy):
            c.put(x0, y, frame)
            c.put(x0 + 6, y, frame)
        c.put(x0 + 1, 17 + dy, glass)
        c.put(x0 + 2, 17 + dy, glass)
    c.put(23, 18 + dy, frame)
    c.put(24, 18 + dy, frame)


def acc_headphones(c, dy):
    band = ramp_from((70, 70, 85))
    pad = ramp_from((80, 215, 195))
    arc = set()
    for t in range(0, 181, 3):
        a = math.radians(180 + t)
        for r in (13.5, 14.5):
            arc.add((round(23.5 + r * math.cos(a)), round(15 + dy + r * math.sin(a) * 0.95)))
    c.fill(arc, band)
    c.fill(rrect(8, 12 + dy, 11, 20 + dy, 1), pad)
    c.fill(rrect(36, 12 + dy, 39, 20 + dy, 1), pad)


part("accessory", 1, "head", lambda c: acc_ribbon(c, 0))
part("accessory", 2, "head", lambda c: acc_glasses(c, 0))
part("accessory", 3, "head", lambda c: acc_headphones(c, 0))


# ================================================================ 미리보기
# Godot 씬(paper_doll_character.tscn)과 같은 뼈 배치를 흉내 내서 조립합니다. (발끝 = 원점)
BONES = {  # 이름: (부모, 부모 기준 위치)
    "hip": (None, (0, -11)),
    "torso": ("hip", (0, 0)),
    "head": ("torso", (0, -13)),
    "hair": ("head", (0, -18)),
    "arm_l": ("torso", (-7, -12)),
    "arm_r": ("torso", (7, -12)),
    "leg_l": ("hip", (-3, 0)),
    "leg_r": ("hip", (3, 0)),
}
# 그리는 순서 (Godot에서는 z_index): (레이어, 슬롯, 붙는 뼈, 그림 기준점 보정)
DRAW = [
    ("hair_back", "head", "hair", (0, 18)),
    ("body", "leg", "leg_l", None), ("body", "leg", "leg_r", None),
    ("outfit", "leg", "leg_l", None), ("outfit", "leg", "leg_r", None),
    ("body", "torso", "torso", None), ("outfit", "torso", "torso", None),
    ("body", "arm", "arm_l", None), ("body", "arm", "arm_r", None),
    ("outfit", "arm", "arm_l", None), ("outfit", "arm", "arm_r", None),
    ("body", "head", "head", None), ("face", "head", "head", None),
    ("hair_front", "head", "head", None), ("accessory", "head", "head", None),
]


def tinted(img, base):
    """회색 단계 그림을 ramp_tint 셰이더처럼 바꿔 칠합니다."""
    if base is None:
        return img
    ramp = ramp_from(base)
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = img.getpixel((x, y))
            if a and r == g == b:
                v = r / 255
                idx = 0 if v < 0.27 else 1 if v < 0.46 else 2 if v < 0.65 else 3 if v < 0.87 else 4
                out.putpixel((x, y), ramp[idx] + (255,))
    return out


def pose_bones(rot):
    world = {}
    for name, (parent, (lx, ly)) in BONES.items():
        if parent is None:
            world[name] = (lx, ly, rot.get(name, 0.0))
            continue
        px, py, pr = world[parent]
        ly += rot.get(name + "_dy", 0)
        x = px + lx * math.cos(pr) - ly * math.sin(pr)
        y = py + lx * math.sin(pr) + ly * math.cos(pr)
        world[name] = (x, y, pr + rot.get(name, 0.0))
    return world


def render(parts, hair, skin, rot=None, size=(64, 72)):
    rot = rot or {}
    world = pose_bones(rot)
    ox, oy = size[0] // 2, size[1] - 4
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    for layer, slot, bone, fix in DRAW:
        n = parts.get(layer, 0)
        path = OUT / layer / f"{layer}_{n:02d}_{slot}.png"
        if n == 0 or not path.exists():
            continue
        tint = hair if layer.startswith("hair") else skin if layer == "body" else None
        img = tinted(Image.open(path).convert("RGBA"), tint)
        if bone.endswith("_r"):
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        _, _, px, py, _ = SLOTS[slot]
        if fix:
            py -= fix[1]
        bx, by, br = world[bone]
        R = 48
        pad = Image.new("RGBA", (R * 2, R * 2), (0, 0, 0, 0))
        pad.paste(img, (R - px, R - py))
        pad = pad.rotate(-math.degrees(br), resample=Image.NEAREST, center=(R, R))
        canvas.paste(pad, (round(ox + bx) - R, round(oy + by) - R), pad)
    return canvas


COMBOS = [
    ({"hair_back": 1, "body": 1, "outfit": 1, "face": 1, "hair_front": 1}, (240, 140, 180), (255, 220, 200)),
    ({"hair_back": 2, "body": 2, "outfit": 3, "face": 2, "hair_front": 2, "accessory": 1}, (150, 105, 70), (255, 215, 190)),
    ({"body": 1, "outfit": 2, "face": 3, "hair_front": 3, "accessory": 3}, (70, 70, 105), (225, 175, 140)),
    ({"hair_back": 1, "body": 1, "outfit": 3, "face": 1, "hair_front": 2, "accessory": 2}, (250, 215, 120), (255, 225, 210)),
]


def walk_pose(t):
    """정면 걷기: 다리는 번갈아 들어 올리고, 팔은 살짝 흔들고, 몸은 위아래로."""
    s = math.sin(t * 2 * math.pi)
    return {"leg_l_dy": -round(2 * max(0.0, s)), "leg_r_dy": -round(2 * max(0.0, -s)),
            "arm_l": -0.15 * s, "arm_r": -0.15 * s,
            # 머리카락은 몸보다 한 박자 늦게 따라옴 (2차 움직임). 픽셀아트라 회전 대신 1px 이동
            "hair_dy": round(abs(math.sin(t * 2 * math.pi - 0.9))), "hip_y": -abs(s)}


def preview(dest, gif=None):
    out = Image.new("RGBA", (64 * len(COMBOS), 72), (43, 38, 61, 255))
    for i, (parts, hair, skin) in enumerate(COMBOS):
        out.alpha_composite(render(parts, hair, skin), (64 * i, 0))
    out.resize((out.width * 4, out.height * 4), Image.NEAREST).save(dest)
    print("preview", dest)
    if gif:
        frames = []
        for f in range(16):
            pose = walk_pose(f / 16)
            BONES["hip"] = (None, (0, -11 + round(pose["hip_y"])))
            frame = Image.new("RGBA", (64 * 2, 72), (43, 38, 61, 255))
            for i, (parts, hair, skin) in enumerate(COMBOS[:2]):
                frame.alpha_composite(render(parts, hair, skin, pose), (64 * i, 0))
            frames.append(frame.resize((frame.width * 4, frame.height * 4), Image.NEAREST).convert("P"))
        BONES["hip"] = (None, (0, -11))
        frames[0].save(gif, save_all=True, append_images=frames[1:], duration=60, loop=0)
        print("gif", gif)


if len(sys.argv) > 1:
    preview(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
