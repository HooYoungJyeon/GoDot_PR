"""임시(placeholder) SD 도트 파츠 생성기 v2.

진짜 그림이 준비되기 전까지 캐릭터 조합 시스템을 테스트하려고 만든 스크립트입니다.
"픽셀아트답게" 보이도록 다음 규칙을 따릅니다.
  - 모든 면은 5단계 명암(외곽선 / 깊은 그림자 / 그림자 / 기본 / 하이라이트)
  - 빛은 왼쪽 위에서 온다고 가정 → 오른쪽 아래 가장자리가 그림자
  - 외곽선은 순수 검정이 아니라 그 재질의 가장 어두운 색
  - 눈, 앞머리 같은 중요한 부분은 손으로 찍은 도트(문자 격자)를 사용

규격 (모든 파츠 공통)
  - 한 프레임: 48x48 픽셀, 시트는 가로 4프레임 (192x48)
  - 프레임 0,1은 기본 자세, 2,3은 상체가 1px 내려간 자세(숨쉬기)

머리카락과 피부는 "회색 단계"로 그립니다. 각 회색 값이 명암 단계 번호 역할을 하고,
Godot의 ramp_tint 셰이더가 고른 색으로 5단계 팔레트를 만들어 바꿔 칠합니다.
(tools 밖의 shaders/ramp_tint.gdshader, scripts/character/color_ramp.gd 참고)

실행: python3 tools/generate_placeholder_art.py [미리보기.png]   (Pillow 필요)
"""
import math
import sys
from pathlib import Path

from PIL import Image

FRAME = 48
BOB = [0, 0, 1, 1]
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "art" / "parts"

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
    def __init__(self):
        self.px = {}  # (x, y) -> (r, g, b)

    def put(self, x, y, color):
        if 0 <= x < FRAME and 0 <= y < FRAME:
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
        img = Image.new("RGBA", (FRAME, FRAME), (0, 0, 0, 0))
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
    return {(x, y) for x in range(FRAME) for y in range(FRAME)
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


# ---------------------------------------------------------------- 시트 저장
def sheet(name, draw_fn, preview=None):
    img = Image.new("RGBA", (FRAME * len(BOB), FRAME), (0, 0, 0, 0))
    for i, dy in enumerate(BOB):
        c = Canvas()
        draw_fn(c, dy)
        img.paste(c.image(), (i * FRAME, 0))
    layer = name.rsplit("_", 1)[0]
    path = OUT / layer / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    print("wrote", path.relative_to(ROOT))


SKIN = [c for c in GRAY]
HAIR = [c for c in GRAY]

# 머리(얼굴) 기준 위치: 중심 (24, 15), 가로 반지름 11, 세로 반지름 10
HEAD = (24, 15.5, 11.2, 10.5)


# ================================================================ body
def draw_body(c, dy, ears=False):
    # 다리 (숨쉬기 때 움직이지 않음)
    c.fill(rect(19, 37, 22, 44), SKIN)
    c.fill(rect(25, 37, 28, 44), SKIN)
    # 팔
    c.fill(rrect(15, 27 + dy, 17, 35 + dy, 1), SKIN)
    c.fill(rrect(30, 27 + dy, 32, 35 + dy, 1), SKIN)
    # 몸통
    c.fill(rrect(18, 25 + dy, 29, 37, 2), SKIN)
    # 목 그림자
    for x in range(21, 27):
        c.put(x, 25 + dy, SKIN[D])
    if ears:
        for side in (-1, 1):
            ear = set()
            for i in range(5):
                for j in range(3 - i // 2):
                    ear.add((24 + side * (10 + i) - (1 if side < 0 else 0), 15 + dy + j - i))
            c.fill(ear, SKIN)
    # 머리 (구 형태 명암)
    cx, cy, rx, ry = HEAD
    c.fill(ellipse(cx, cy + dy, rx, ry), SKIN, shade="sphere", sphere=(cx, cy + dy, rx, ry))


sheet("body_01", lambda c, dy: draw_body(c, dy))
sheet("body_02", lambda c, dy: draw_body(c, dy, ears=True))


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

sheet("face_01", lambda c, dy: draw_face(c, dy, EYES_ROUND, MOUTH_SMALL, (110, 150, 230), blush=True))
sheet("face_02", lambda c, dy: draw_face(c, dy, EYES_SMILE, MOUTH_OPEN, (230, 120, 150), blush=True))
sheet("face_03", lambda c, dy: draw_face(c, dy, EYES_SHARP, MOUTH_FLAT, (220, 70, 80)))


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


sheet("hair_back_01", hair_back_long)
sheet("hair_back_02", hair_back_ponytail)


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


sheet("hair_front_01", hair_front(BANGS, True))
sheet("hair_front_02", hair_front(SIDE, False))
sheet("hair_front_03", hair_front(SPIKY, True, y0=1))


# ================================================================ outfit (색 고정)
def details(c, points, color):
    for p in points:
        c.put(p[0], p[1], color)


def outfit_hoodie(c, dy):
    cloth = ramp_from((80, 130, 220))
    dark = ramp_from((55, 60, 85))
    c.fill(rect(19, 37, 22, 39), dark)
    c.fill(rect(25, 37, 28, 39), dark)
    c.fill(rrect(15, 27 + dy, 17, 33 + dy, 1), cloth)
    c.fill(rrect(30, 27 + dy, 32, 33 + dy, 1), cloth)
    c.fill(rrect(18, 25 + dy, 29, 37, 2), cloth)
    # 후드 끈, 주머니, 소매 끝
    details(c, [(22, y) for y in range(26 + dy, 30 + dy)], cloth[L])
    details(c, [(25, y) for y in range(26 + dy, 30 + dy)], cloth[L])
    c.fill(rect(21, 32 + dy, 26, 34 + dy), cloth, shade="flat", outline=False)
    details(c, [(x, 31 + dy) for x in range(21, 27)], cloth[S])
    details(c, [(15, 33 + dy), (16, 33 + dy), (31, 33 + dy), (32, 33 + dy)], cloth[S])
    # 신발
    shoe = ramp_from((240, 240, 240))
    c.fill(rect(18, 43, 22, 44), shoe)
    c.fill(rect(25, 43, 29, 44), shoe)


def outfit_jacket(c, dy):
    red = ramp_from((210, 65, 75))
    white = ramp_from((240, 238, 235))
    dark = ramp_from((45, 45, 60))
    c.fill(rect(19, 38, 22, 40), dark)
    c.fill(rect(25, 38, 28, 40), dark)
    c.fill(rrect(15, 27 + dy, 17, 34 + dy, 1), red)
    c.fill(rrect(30, 27 + dy, 32, 34 + dy, 1), red)
    c.fill(rrect(18, 25 + dy, 29, 38, 2), red)
    c.fill(rect(22, 25 + dy, 25, 38), white, outline=False)
    # 깃(라펠)과 지퍼
    details(c, [(21, 26 + dy), (21, 27 + dy), (26, 26 + dy), (26, 27 + dy), (20, 25 + dy), (27, 25 + dy)], red[L])
    details(c, [(21, y) for y in range(28 + dy, 39)], red[O])
    details(c, [(26, y) for y in range(28 + dy, 39)], red[O])
    shoe = ramp_from((60, 50, 70))
    c.fill(rect(18, 43, 22, 44), shoe)
    c.fill(rect(25, 43, 29, 44), shoe)


def outfit_dress(c, dy):
    purple = ramp_from((150, 95, 205))
    lace = ramp_from((245, 235, 250))
    c.fill(rrect(15, 27 + dy, 17, 29 + dy, 1), purple)
    c.fill(rrect(30, 27 + dy, 32, 29 + dy, 1), purple)
    skirt = set()
    for y in range(33, 42):
        spread = (y - 33) // 2
        skirt |= rect(18 - spread, y + (dy if y < 35 else 0), 29 + spread, y + (dy if y < 35 else 0))
    c.fill(skirt | rrect(18, 25 + dy, 29, 33 + dy, 2), purple)
    # 치마 주름과 레이스
    details(c, [(x, y) for x in (20, 24, 27) for y in range(36, 41)], purple[S])
    c.fill(rect(15, 41, 32, 41), lace, shade="flat")
    details(c, [(x, 42) for x in range(15, 33, 2)], lace[S])
    # 리본 벨트
    details(c, [(x, 32 + dy) for x in range(19, 29)], purple[D])
    shoe = ramp_from((90, 60, 80))
    c.fill(rect(18, 43, 22, 44), shoe)
    c.fill(rect(25, 43, 29, 44), shoe)


sheet("outfit_01", outfit_hoodie)
sheet("outfit_02", outfit_jacket)
sheet("outfit_03", outfit_dress)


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


sheet("accessory_01", acc_ribbon)
sheet("accessory_02", acc_glasses)
sheet("accessory_03", acc_headphones)


# ================================================================ 미리보기
def tinted(path, base):
    """색칠용 시트의 첫 프레임을 ramp_tint 셰이더처럼 바꿔 칠합니다."""
    img = Image.open(path).convert("RGBA").crop((0, 0, FRAME, FRAME))
    if base is None:
        return img
    ramp = ramp_from(base)
    out = img.copy()
    for y in range(FRAME):
        for x in range(FRAME):
            r, g, b, a = img.getpixel((x, y))
            if a and r == g == b:
                v = r / 255
                idx = 0 if v < 0.27 else 1 if v < 0.46 else 2 if v < 0.65 else 3 if v < 0.87 else 4
                out.putpixel((x, y), ramp[idx] + (255,))
    return out


def preview(dest):
    combos = [
        ({"hair_back": 1, "body": 1, "outfit": 1, "face": 1, "hair_front": 1, "accessory": 0}, (240, 140, 180), (255, 220, 200)),
        ({"hair_back": 2, "body": 2, "outfit": 3, "face": 2, "hair_front": 2, "accessory": 1}, (150, 105, 70), (255, 215, 190)),
        ({"hair_back": 0, "body": 1, "outfit": 2, "face": 3, "hair_front": 3, "accessory": 3}, (70, 70, 105), (225, 175, 140)),
        ({"hair_back": 1, "body": 1, "outfit": 3, "face": 1, "hair_front": 2, "accessory": 2}, (250, 215, 120), (255, 225, 210)),
    ]
    order = ["hair_back", "body", "outfit", "face", "hair_front", "accessory"]
    out = Image.new("RGBA", (FRAME * len(combos), FRAME), (43, 38, 61, 255))
    for i, (parts, hair, skin) in enumerate(combos):
        canvas = Image.new("RGBA", (FRAME, FRAME), (0, 0, 0, 0))
        for layer in order:
            n = parts[layer]
            if n == 0:
                continue
            tint = hair if layer.startswith("hair") else skin if layer == "body" else None
            canvas = Image.alpha_composite(canvas, tinted(OUT / layer / f"{layer}_{n:02d}.png", tint))
        out.alpha_composite(canvas, (FRAME * i, 0))
    out.resize((out.width * 5, out.height * 5), Image.NEAREST).save(dest)
    print("preview", dest)


if len(sys.argv) > 1:
    preview(sys.argv[1])
