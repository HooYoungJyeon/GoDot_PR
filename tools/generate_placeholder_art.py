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
import os
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("ART_OUT", ROOT / "art" / "parts"))
# 화풍: rich(풍부한 색, 고밀도 픽셀, 기본) 또는 contrast(검정/흰색/강조색 고대비, 비교용)
STYLE = os.environ.get("ART_STYLE", "rich")
RICH = STYLE == "rich"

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
    """기본색 하나로 5단계 팔레트를 만듭니다. (color_ramp.gd 와 같은 계산)

    고대비 스타일: 외곽선은 어떤 색이든 같은 거의-검정, 그림자는 단단하게 어둡게,
    하이라이트는 흰색 쪽으로. 화면 전체가 "검정 + 흰색 + 강조색" 위주로 보이게 합니다.
    """
    def lerp(a, b, t):
        return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    if RICH:
        return [
            lerp(base, (31, 18, 41), 0.72),   # 외곽선: 재질색이 섞인 어두운 색 (selective outline)
            lerp(base, (51, 26, 90), 0.48),   # 깊은 그림자: 차가운 보라 쪽
            lerp(base, (89, 51, 130), 0.26),  # 그림자
            base,
            lerp(base, (255, 248, 220), 0.5), # 하이라이트: 따뜻한 쪽
        ]
    return [
        INK,                              # 외곽선: 모든 재질 공통 거의-검정
        lerp(base, (28, 16, 30), 0.55),   # 깊은 그림자
        lerp(base, (60, 30, 60), 0.32),   # 그림자
        base,                             # 기본
        lerp(base, (255, 255, 255), 0.45), # 하이라이트
    ]


# 고대비 제한 팔레트의 기준색
INK = (18, 12, 20)        # 외곽선, 검은 옷
PAPER = (245, 242, 245)   # 흰색
ACCENT = (232, 40, 60)    # 강조색 (빨강) — 캐릭터마다 하나만
if RICH:  # 풍부한 색 버전: 같은 자리에 다른 색을 씁니다
    INK = (38, 24, 48)
    PAPER = (250, 240, 215)
    ACCENT = (240, 185, 60)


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
    print("wrote", path)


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
    mask = ellipse(*HEAD) if RICH else head_mask()
    c.fill(mask, SKIN, shade="sphere", sphere=HEAD)


def head_mask():
    """위는 둥글고 아래는 뾰족한 턱 (모던 애니풍 얼굴형)."""
    cx, cy, rx, ry = HEAD
    mask = set()
    for (x, y) in ellipse(cx, cy, rx, ry):
        if y + 0.5 <= cy:
            mask.add((x, y))
    bottom = cy + ry + 1
    for y in range(int(cy), int(bottom)):
        t = (y + 0.5 - cy) / (bottom - cy)
        half = rx * (1 - t ** 1.6) + 1.0 * t
        for x in range(int(cx - half - 1), int(cx + half + 2)):
            if abs(x + 0.5 - cx) <= half:
                mask.add((x, y))
    return mask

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
    return {"k": INK, "d": r[D], "m": r[S], "i": r[B], "n": r[L],
            "w": (255, 255, 255), "q": (120, 20, 35), "t": PAPER}


# 모던 애니풍 눈: 굵은 윗속눈썹(바깥쪽 꼬리), 세로로 긴 홍채, 작은 하이라이트, 아랫속눈썹 없음
EYES_SHARP = [  # 왼쪽 눈 (오른쪽은 좌우 반전), 6칸 폭
    "...kkk",
    "kkkkkk",
    ".kdwdd",
    "..ddmi",
    "..imni",
    "...nn.",
]
EYES_SMUG = [  # 반쯤 감은 눈 (여유로운 표정)
    "......",
    "...kkk",
    "kkkkkk",
    ".kddmi",
    "..imni",
    "......",
]
EYES_COLD = [  # 눈썹 + 가늘고 차가운 눈
    "kkk...",
    "......",
    "..kkkk",
    "kkkkkk",
    ".kdwmi",
    "..kkk.",
]


def draw_face(c, dy, eyes, mouth, iris):
    pal = eye_palette(iris)
    y = 15 + dy
    c.grid(eyes, 17, y, pal)
    c.grid([r[::-1] for r in eyes], 25, y, pal)
    c.grid(mouth, 22, 22 + dy, pal)


MOUTH_SMIRK = ["...q", "qqq."]
MOUTH_FANG = [".qqq", ".qt."]
MOUTH_FLAT = ["....", ".qq."]

EYES_BIG = [  # rich: 크고 둥근 눈, 홍채 4단계 + 하이라이트 2개
    ".kkkk.",
    "kddddk",
    ".dwwd.",
    ".dwmi.",
    ".imnt.",
    ".kiik.",
]


def draw_face_rich(c, eyes, mouth, iris):
    draw_face(c, 0, eyes, mouth, iris)
    for x in (16, 18, 29, 31):  # 볼 터치
        c.put(x, 21, (255, 150, 160))


if RICH:
    part("face", 1, "head", lambda c: draw_face_rich(c, EYES_BIG, MOUTH_FANG, (80, 140, 235)))
    part("face", 2, "head", lambda c: draw_face_rich(c, EYES_SMUG, MOUTH_SMIRK, (90, 180, 110)))
    part("face", 3, "head", lambda c: draw_face_rich(c, EYES_COLD, MOUTH_FLAT, (200, 80, 160)))
else:
    part("face", 1, "head", lambda c: draw_face(c, 0, EYES_SHARP, MOUTH_FANG, ACCENT))
    part("face", 2, "head", lambda c: draw_face(c, 0, EYES_SMUG, MOUTH_SMIRK, (235, 180, 60)))
    part("face", 3, "head", lambda c: draw_face(c, 0, EYES_COLD, MOUTH_FLAT, (120, 190, 235)))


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
    ".....obblllbb",
    "....obllbbbbb",
    "...obbbbbbbbb",
    "..obbbbbbbsbb",
    "..obbbbsbbsbb",
    ".obbbbsbbbsbb",
    ".obbbsobbsobb",
    ".obbso.obo.ob",
    ".obso..oo..ob",
    "obso.......oo",
    "obo..........",
    "oso..........",
    "oso..........",
    "obo..........",
    "o............",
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


BLACK = ramp_from((60, 95, 200) if RICH else (44, 36, 48))   # rich: 로열 블루
WHITE = ramp_from(PAPER)
RED = ramp_from(ACCENT)                                        # rich: 금색


# 1: 검은 정장 + 흰 셔츠 + 빨간 넥타이
def suit_torso(c):
    c.fill(rrect(18, 25, 29, 38, 1), BLACK)
    v = {(x, y) for y in range(25, 31) for x in range(21 + (y - 25) // 2, 27 - (y - 25) // 2)}
    c.fill(v, WHITE, shade="flat", outline=False)          # 셔츠 V
    details(c, [(23, 26), (24, 26), (23, 27), (24, 27), (23, 28), (24, 28), (23, 29)], RED[B])  # 넥타이
    details(c, [(24, 29), (23, 30)], RED[S])
    details(c, [(20, 26), (21, 27), (27, 26), (26, 27)], BLACK[L])  # 깃 하이라이트
    details(c, [(24, 33), (24, 35)], WHITE[S])                       # 단추
    if RICH:  # 금색 테두리와 벨트로 디테일 밀도 올리기
        details(c, [(x, 38) for x in range(18, 30)], RED[B])
        details(c, [(x, 34) for x in range(18, 30)], (110, 70, 45))
        details(c, [(23, 34), (24, 34)], RED[L])
        details(c, [(19, y) for y in range(28, 38)], BLACK[L])


def suit_arm(c):
    c.fill(rrect(2, 1, 4, 8, 1), BLACK)
    details(c, [(x, 8) for x in range(2, 5)], WHITE[B])  # 셔츠 소맷부리


def suit_leg(c):
    c.fill(rect(2, 0, 5, 7), BLACK)
    c.fill(SHOE_W, BLACK)
    details(c, [(2, 8), (3, 8)], BLACK[L])


outfit(1, suit_torso, suit_arm, suit_leg)


# 2: 흰 셔츠 + 조끼 + 완장 (rich: 초록 조끼, contrast: 검은 조끼)
VEST = ramp_from((70, 150, 100)) if RICH else BLACK
BAND = ramp_from((220, 70, 80)) if RICH else RED

def vest_torso(c):
    c.fill(rrect(18, 25, 29, 37, 1), WHITE)
    vest = rrect(18, 28, 29, 37, 1) - {(x, y) for y in range(28, 33) for x in range(22 + 0, 26)}
    c.fill(vest, VEST, outline=False)
    details(c, [(x, 37) for x in range(18, 30)], INK)
    details(c, [(22, 25), (25, 25), (23, 26), (24, 26)], INK)  # 깃


def vest_arm(c):
    c.fill(rrect(2, 1, 4, 8, 1), WHITE)
    c.fill(rect(2, 3, 4, 4), BAND, shade="flat", outline=False)  # 완장


def vest_leg(c):
    c.fill(rect(2, 0, 5, 7), BLACK)
    c.fill(SHOE_W, BAND)


outfit(2, vest_torso, vest_arm, vest_leg)


# 3: 원피스 + 흰 깃 + 리본 (rich: 장미색, contrast: 검정)
DRESS = ramp_from((205, 85, 125)) if RICH else BLACK

def dress_torso(c):
    skirt = set()
    for y in range(33, 42):
        spread = (y - 33) // 2 + (1 if y > 38 else 0)
        skirt |= rect(18 - spread, y, 29 + spread, y)
    c.fill(skirt | rrect(18, 25, 29, 33, 1), DRESS)
    c.fill({(21, 25), (22, 25), (22, 26), (25, 25), (26, 25), (25, 26)}, WHITE, shade="flat", outline=False)
    details(c, [(23, 26), (24, 26), (22, 27), (25, 27)], RED[B])  # 리본
    details(c, [(x, y) for x in (20, 24, 27) for y in range(36, 41)], DRESS[S])  # 주름
    details(c, [(x, 33) for x in range(18, 30)], DRESS[L])


def dress_arm(c):
    c.fill(rrect(2, 1, 4, 8, 1), DRESS)
    details(c, [(x, 8) for x in range(2, 5)], WHITE[B])


def dress_leg(c):
    c.fill(rect(2, 0, 5, 7), WHITE if RICH else BLACK)  # 스타킹
    c.fill(SHOE_W, RED)


outfit(3, dress_torso, dress_arm, dress_leg)


# ================================================================ accessory (색 고정)
def acc_horns(c, dy):
    """작은 뿔 한 쌍 (강조색)."""
    for side in (-1, 1):
        horn = set()
        for i in range(6):
            w = 2 if i < 3 else 1
            for k in range(w):
                horn.add((24 + side * (7 + i // 2 + k) - (1 if side < 0 else 0), 4 + dy - i))
        c.fill(horn, RED)


def acc_glasses(c, dy):
    """검은 선글라스."""
    lens = ramp_from((40, 30, 45))
    c.fill(rrect(16, 16 + dy, 22, 19 + dy, 1) | rrect(25, 16 + dy, 31, 19 + dy, 1) | rect(23, 16 + dy, 24, 16 + dy), lens)
    c.put(17, 17 + dy, (200, 200, 210))
    c.put(26, 17 + dy, (200, 200, 210))


def acc_headphones(c, dy):
    band = ramp_from((44, 36, 48))
    pad = ramp_from(ACCENT)
    arc = set()
    for t in range(0, 181, 3):
        a = math.radians(180 + t)
        for r in (13.5, 14.5):
            arc.add((round(23.5 + r * math.cos(a)), round(15 + dy + r * math.sin(a) * 0.95)))
    c.fill(arc, band)
    c.fill(rrect(8, 12 + dy, 11, 20 + dy, 1), pad)
    c.fill(rrect(36, 12 + dy, 39, 20 + dy, 1), pad)


part("accessory", 1, "head", lambda c: acc_horns(c, 0))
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
    ({"hair_back": 1, "body": 1, "outfit": 3, "face": 1, "hair_front": 1, "accessory": 1}, (240, 236, 240), (255, 232, 222)),
    ({"body": 1, "outfit": 1, "face": 2, "hair_front": 3, "accessory": 2}, (50, 42, 54), (250, 222, 205)),
    ({"hair_back": 2, "body": 2, "outfit": 2, "face": 3, "hair_front": 2}, (200, 40, 55), (255, 236, 228)),
    ({"hair_back": 1, "body": 1, "outfit": 1, "face": 1, "hair_front": 2, "accessory": 3}, (250, 215, 160), (240, 205, 185)),
]


def walk_pose(t):
    """정면 걷기: 다리는 번갈아 들어 올리고, 팔은 살짝 흔들고, 몸은 위아래로."""
    s = math.sin(t * 2 * math.pi)
    return {"leg_l_dy": -round(2 * max(0.0, s)), "leg_r_dy": -round(2 * max(0.0, -s)),
            "arm_l": -0.15 * s, "arm_r": -0.15 * s,
            # 머리카락은 몸보다 한 박자 늦게 따라옴 (2차 움직임). 픽셀아트라 회전 대신 1px 이동
            "hair_dy": round(abs(math.sin(t * 2 * math.pi - 0.9))), "hip_y": -abs(s)}


def preview(dest, gif=None):
    out = Image.new("RGBA", (64 * len(COMBOS), 72), ((43, 38, 61, 255) if RICH else (16, 10, 14, 255)))
    for i, (parts, hair, skin) in enumerate(COMBOS):
        out.alpha_composite(render(parts, hair, skin), (64 * i, 0))
    out.resize((out.width * 4, out.height * 4), Image.NEAREST).save(dest)
    print("preview", dest)
    if gif:
        frames = []
        for f in range(16):
            pose = walk_pose(f / 16)
            BONES["hip"] = (None, (0, -11 + round(pose["hip_y"])))
            frame = Image.new("RGBA", (64 * 2, 72), ((43, 38, 61, 255) if RICH else (16, 10, 14, 255)))
            for i, (parts, hair, skin) in enumerate(COMBOS[:2]):
                frame.alpha_composite(render(parts, hair, skin, pose), (64 * i, 0))
            frames.append(frame.resize((frame.width * 4, frame.height * 4), Image.NEAREST).convert("P"))
        BONES["hip"] = (None, (0, -11))
        frames[0].save(gif, save_all=True, append_images=frames[1:], duration=60, loop=0)
        print("gif", gif)


if len(sys.argv) > 1:
    preview(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
