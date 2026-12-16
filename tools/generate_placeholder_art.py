"""임시(placeholder) SD 파츠 생성기 v4 — 3/4 측면 · 고해상도 컷아웃 리그용.

※ 지금 기본 파츠는 이 스크립트가 아니라 **일러스트 시트에서 잘라 낸 세트**입니다.
   (art/source/character_sheet_sd.png → tools/build_illustration_parts.py → art/parts/)
   이 스크립트를 실행하면 art/parts/ 가 **도형 견본으로 덮어써지니** 규격 확인용으로만 쓰세요.

진짜 그림이 준비되기 전까지 캐릭터 조합 시스템을 테스트하려고 만드는 견본입니다.
캐릭터를 부위(슬롯)별 그림으로 나눠 그리고, Godot의 Skeleton2D 뼈에 붙여 움직입니다.
docs/03_art_direction.md §2~§5 의 캔버스 크기·기준점과 docs/02_character_parts_system.md §3~§5 의
뼈 배치를 그대로 따르므로, 이 스크립트의 숫자를 바꾸면 씬(scenes/character/character_rig.tscn)도
같이 맞춰야 합니다.

부위 캔버스와 기준점 (기준점 = 뼈의 관절 위치)
  head        340x340  (170,300)  목
  torso       280x320  (140,160)  골반
  arm_front   120x240  ( 60, 28)  어깨
  arm_back    120x240  ( 60, 28)  어깨
  hand_front   96x 96  ( 48, 48)  손목
  hand_back    96x 96  ( 48, 48)  손목
  leg_front   140x280  ( 70, 26)  고관절
  leg_back    140x280  ( 70, 26)  고관절
  cloak       360x400  (180, 30)  목·어깨
  hair_back   320x380  (160, 40)  정수리

그리는 규칙
  - 시점은 3/4 측면(오른쪽을 봄). 앞/뒤 팔다리를 각각 그리므로 좌우 반전(flip_h)은 쓰지 않습니다.
  - 명암 5단계: 외곽선 / 깊은 그림자 / 그림자 / 기본 / 하이라이트. 빛은 왼쪽 위.
  - 머리카락과 피부(손 포함)는 "회색 단계"로 그리고, Godot의 ramp_tint 셰이더가 색을 입힙니다.
  - 나머지(얼굴·옷·망토·장신구)는 고정색으로 그립니다.
  - 3배로 그린 뒤 줄여서(LANCZOS) 외곽선이 부드럽게 떨어지게 합니다. (Linear 필터와 같은 방향)

실행
  python3 tools/generate_placeholder_art.py                  # art/parts 갱신 + 미리보기 PNG/GIF
  python3 tools/generate_placeholder_art.py --no-preview     # 파츠만
"""
import math
import os
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("ART_OUT", ROOT / "art" / "parts"))
IMAGES = ROOT / "docs" / "images"

# 슈퍼샘플 배율. 3배로 그리고 마지막에 LANCZOS로 줄입니다.
SS = 3

# 부위별 캔버스 (가로, 세로, pivot x, pivot y). docs/03_art_direction.md §3 과 같습니다.
SPEC = {
    "head": (340, 340, 170, 300),
    "torso": (280, 320, 140, 160),
    "arm_front": (120, 240, 60, 28),
    "arm_back": (120, 240, 60, 28),
    "hand_front": (96, 96, 48, 48),
    "hand_back": (96, 96, 48, 48),
    "leg_front": (140, 280, 70, 26),
    "leg_back": (140, 280, 70, 26),
    "cloak": (360, 400, 180, 30),
    "hair_back": (320, 380, 160, 40),
}

# 씬(character_rig.tscn)과 같은 뼈 배치. (부모, 부모 기준 위치)
BONES = {
    "hip": (None, (0, -186)),
    "torso": ("hip", (0, 0)),
    "head": ("torso", (0, -94)),
    "hair_back": ("head", (0, -210)),
    "hair_side": ("head", (0, -170)),
    "cloak": ("torso", (0, -70)),
    "arm_back": ("torso", (-34, -76)),
    "hand_back": ("arm_back", (0, 150)),
    "arm_front": ("torso", (44, -76)),
    "hand_front": ("arm_front", (0, 150)),
    "leg_front": ("hip", (22, 0)),
    "leg_back": ("hip", (-22, 0)),
}

# 그리는 순서 = z_index 순서 (docs/02 §4). (레이어, 부위, 붙는 뼈)
DRAW = [
    ("hair_back", "head", "hair_back"),        # z 0
    ("cloak", "torso", "cloak"),               # z 1
    ("body", "arm_back", "arm_back"),          # z 2
    ("outfit", "arm_back", "arm_back"),
    ("body", "leg_back", "leg_back"),          # z 3
    ("outfit", "leg_back", "leg_back"),
    ("body", "torso", "torso"),                # z 5
    ("outfit", "torso", "torso"),
    ("body", "leg_front", "leg_front"),        # z 6
    ("outfit", "leg_front", "leg_front"),
    ("body", "head", "head"),                  # z 7
    ("face", "head", "head"),                  # z 8
    ("hair_front", "head", "head"),            # z 9
    ("accessory", "head", "head"),             # z 10
    ("body", "arm_front", "arm_front"),        # z 11
    ("outfit", "arm_front", "arm_front"),
    ("body", "hand_front", "hand_front"),      # z 12
    ("hand", "hand_front", "hand_front"),
]

# 회색 단계 (ramp_tint 셰이더가 이 값을 5단계 팔레트로 바꿔 칠합니다)
GRAY = [(40, 40, 40), (95, 95, 95), (140, 140, 140), (195, 195, 195), (250, 250, 250)]


def ramp(base, outline=(34, 20, 46), deep=(60, 32, 90), mid=(96, 62, 130), light=(255, 248, 224)):
    """기본색 하나로 5단계 팔레트를 만듭니다. (color_ramp.gd 와 같은 방향: 그림자는 보라, 빛은 따뜻하게)"""

    def lerp(a, b, t):
        return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))

    return [lerp(base, outline, 0.76), lerp(base, deep, 0.5), lerp(base, mid, 0.28), base, lerp(base, light, 0.45)]


# ================================================================ 캔버스 / 셰이딩 도우미
class Shape:
    """좌표를 캔버스 픽셀 단위로 쓰고, 내부에서 SS배로 키워 그립니다."""

    def __init__(self, size):
        self._mask = Image.new("L", size, 0)
        self._draw = ImageDraw.Draw(self._mask)

    def _p(self, pts):
        return [(x * SS, y * SS) for (x, y) in pts]

    def poly(self, pts):
        self._draw.polygon(self._p(pts), fill=255)
        return self

    def ellipse(self, box):
        self._draw.ellipse([v * SS for v in box], fill=255)
        return self

    def rrect(self, box, r):
        self._draw.rounded_rectangle([v * SS for v in box], radius=r * SS, fill=255)
        return self

    def line(self, pts, width):
        self._draw.line(self._p(pts), fill=255, width=max(1, int(width * SS)), joint="curve")
        return self

    def arc(self, box, start, end, width):
        self._draw.arc([v * SS for v in box], start=start, end=end, fill=255, width=max(1, int(width * SS)))
        return self

    def pieslice(self, box, start, end):
        self._draw.pieslice([v * SS for v in box], start=start, end=end, fill=255)
        return self

    def mask(self):
        return self._mask


def shifted(mask, dx, dy):
    """mask 내용을 (dx, dy)만큼 옮긴 그림. 모서리는 투명."""
    return mask.transform(mask.size, Image.AFFINE, (1, 0, -dx * SS, 0, 1, -dy * SS), resample=Image.NEAREST)


def dilate(mask, radius_px):
    """mask를 radius_px(캔버스 픽셀)만큼 바깥으로 부풉니다. 큰 커널을 피하려고 나눠서 적용."""
    remaining = max(0, int(radius_px * SS))
    out = mask
    while remaining > 0:
        step = min(remaining, 6)
        out = out.filter(ImageFilter.MaxFilter(step * 2 + 1))
        remaining -= step
    return out


class Part:
    def __init__(self, part_name):
        if part_name not in SPEC:
            raise ValueError(f"unknown part: {part_name}")
        self.w, self.h, self.px, self.py = SPEC[part_name]
        self.size = (self.w * SS, self.h * SS)
        self.img = Image.new("RGBA", self.size, (0, 0, 0, 0))

    def shape(self):
        return Shape(self.size)

    def paint(self, shapes, colors, outline=6, deep=15, shadow=7, light=4, detail=None):
        """도형(mask)을 5단계로 칠해 캔버스에 얹습니다.

        shapes: Shape 또는 Shape 목록 (여러 도형의 합집합을 한 덩어리로 칠합니다)
        colors: 5단계 팔레트 [외곽선, 깊은 그림자, 그림자, 기본, 하이라이트]
        """
        if not isinstance(shapes, (list, tuple)):
            shapes = [shapes]
        mask = Image.new("L", self.size, 0)
        for sh in shapes:
            mask = ImageChops.lighter(mask, sh.mask())
        if mask.getbbox() is None:
            return
        layer = Image.new("RGBA", self.size, (0, 0, 0, 0))
        # 1) 외곽선: 도형을 바깥으로 부풀린 판
        rim = dilate(mask, outline) if outline > 0 else mask
        layer.paste(Image.new("RGBA", self.size, colors[0] + (255,)), (0, 0), rim)
        # 2) 기본색
        layer.paste(Image.new("RGBA", self.size, colors[3] + (255,)), (0, 0), mask)
        # 3) 오른쪽 아래 깊은 그림자 / 그림자
        for d, color in ((deep, colors[1]), (shadow, colors[2])):
            band = ImageChops.subtract(mask, shifted(mask, -d, -d))
            layer.paste(Image.new("RGBA", self.size, color + (255,)), (0, 0), band)
        # 4) 왼쪽 위 하이라이트
        band = ImageChops.subtract(mask, shifted(mask, light, light))
        layer.paste(Image.new("RGBA", self.size, colors[4] + (255,)), (0, 0), band)
        # 5) 내부 경계선(디테일)이 있으면 그 위에
        if detail is not None:
            for sh, color in detail:
                dm = ImageChops.multiply(sh.mask(), mask)
                layer.paste(Image.new("RGBA", self.size, color + (255,)), (0, 0), dm)
        self.img.alpha_composite(layer)

    def overlay(self, shapes, color):
        """칠하지 않고 한 색으로만 얹습니다 (눈동자, 단추, 무늬 등)."""
        if not isinstance(shapes, (list, tuple)):
            shapes = [shapes]
        layer = Image.new("RGBA", self.size, (0, 0, 0, 0))
        for sh in shapes:
            layer.paste(Image.new("RGBA", self.size, color + (255,)), (0, 0), sh.mask())
        self.img.alpha_composite(layer)

    def save(self, layer, variant, part_name):
        path = OUT / layer / f"{layer}_{variant:02d}_{part_name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        self.img.resize((self.w, self.h), Image.LANCZOS).save(path)
        print("wrote", path.relative_to(ROOT))


def part(layer, variant, part_name):
    """캔버스를 만들고 그리는 함수를 받아 저장하는 작은 도우미."""
    canvas = Part(part_name)

    def register(fn):
        fn(canvas)
        canvas.save(layer, variant, part_name)

    return register


# ================================================================ body (피부 — 회색 단계)
def head_shapes(c, wide=0, tall=0):
    """3/4 얼굴: 오른쪽으로 반쯤 돌아간 머리.

    캔버스 340x340, 기준점 (170,300) = 목. 정수리 y=96, 턱 y=298 → 머리 높이 약 200px.
    """
    skull = c.shape()
    skull.ellipse((88 - wide, 96 - tall, 262 + wide, 272 + tall))
    jaw = c.shape()
    jaw.poly([(104, 196), (126, 262), (172, 300), (222, 288), (250, 218)])
    ear = c.shape()
    ear.ellipse((100, 186, 132, 224))
    neck = c.shape()
    neck.rrect((152, 258, 196, 302), 13)
    return [skull, jaw, ear, neck]


def draw_body_head(c, wide=0, tall=0):
    c.paint(head_shapes(c, wide, tall), GRAY)


def torso_shapes(c, wide=0):
    """캔버스 280x320, 기준점 (140,160) = 골반. 어깨 y=60, 허리 y=130, 골반 y=176."""
    chest = c.shape()
    chest.poly([
        (66 - wide, 94), (96, 74), (156, 64), (208, 86), (216, 138),
        (206, 158), (84, 160), (66, 128),
    ])
    hip = c.shape()
    hip.rrect((86 - wide, 146, 202 + wide, 204), 24)
    return [chest, hip]


def draw_body_torso(c, wide=0):
    c.paint(torso_shapes(c, wide), GRAY)


def arm_shapes(c, thick=0):
    """캔버스 120x240, 기준점 (60,28) = 어깨. 손목 y=156 (HandFront 뼈가 150 아래)."""
    upper = c.shape()
    upper.poly([(42 - thick, 24), (80 + thick, 24), (84 + thick, 92), (46, 98)])
    lower = c.shape()
    lower.poly([(46, 88), (84 + thick, 86), (80 + thick, 150), (50, 156)])
    return [upper, lower]


def draw_body_arm(c, thick=0):
    c.paint(arm_shapes(c, thick), GRAY)


def draw_body_hand(c, open_hand=False):
    palm = c.shape()
    palm.ellipse((26, 26, 70, 74))
    thumb = c.shape()
    thumb.ellipse((22, 34, 42, 58)) if not open_hand else thumb.ellipse((18, 30, 38, 70))
    fingers = c.shape()
    for i in range(4):
        fingers.rrect((34 + i * 9, 58, 42 + i * 9, 78 - i), 4)
    c.paint([palm, thumb, fingers], GRAY)


def leg_shapes(c, thick=0):
    """캔버스 140x280, 기준점 (70,26) = 고관절. 발끝 y=212 (= 땅)."""
    thigh = c.shape()
    thigh.poly([(46 - thick, 22), (94 + thick, 22), (92 + thick, 120), (50, 124)])
    calf = c.shape()
    calf.poly([(50, 112), (92 + thick, 112), (86 + thick, 186), (54, 190)])
    foot = c.shape()
    foot.poly([(54, 180), (88 + thick, 180), (94 + thick, 200), (112, 205), (108, 212), (50, 212), (44, 198)])
    return [thigh, calf, foot]


def draw_body_leg(c, thick=0):
    c.paint(leg_shapes(c, thick), GRAY)


for variant, (wide, thick_head, thick_limb) in {1: (0, 0, 0), 2: (10, 6, 5)}.items():
    part("body", variant, "head")(lambda c, w=wide, t=thick_head: draw_body_head(c, w, t))
    part("body", variant, "torso")(lambda c, w=wide: draw_body_torso(c, w))
    part("body", variant, "arm_front")(lambda c, t=thick_limb: draw_body_arm(c, t))
    part("body", variant, "arm_back")(lambda c, t=thick_limb: draw_body_arm(c, t))
    part("body", variant, "hand_front")(lambda c, o=(variant == 2): draw_body_hand(c, o))
    part("body", variant, "hand_back")(lambda c: draw_body_hand(c, False))
    part("body", variant, "leg_front")(lambda c, t=thick_limb: draw_body_leg(c, t))
    part("body", variant, "leg_back")(lambda c, t=thick_limb: draw_body_leg(c, t))


# ================================================================ face (고정색)
EYE_IRIS = [(78, 138, 232), (96, 176, 118), (204, 92, 150)]
INK = (32, 22, 40)
SKIN_BLUSH = (240, 150, 160)


def draw_face(c, style, iris):
    """3/4 얼굴: 먼 쪽(왼쪽) 눈은 작고, 가까운 쪽(오른쪽) 눈은 큽니다. 눈은 크게."""
    for cx, cy, rx, ry in ((150, 216, 24, 28), (226, 210, 30, 34)):
        if style == "smug":  # 반쯤 감은 눈
            cy += 6
            ry -= 9
        elif style == "cold":
            ry -= 5
            rx += 2
        sclera = c.shape()
        sclera.ellipse((cx - rx, cy - ry, cx + rx, cy + ry))
        c.overlay(sclera, (252, 250, 248))
        iw, ih = int(rx * 0.8), int(ry * 0.9)
        c.overlay(c.shape().ellipse((cx - iw // 2, cy - ih, cx + iw // 2, cy + ih)), iris)
        c.overlay(c.shape().ellipse((cx - 6, cy - 14, cx + 6, cy + 14)), INK)
        c.overlay(c.shape().ellipse((cx - 11, cy - 20, cx + 1, cy - 8)), (255, 255, 255))
        c.overlay(c.shape().ellipse((cx + 3, cy + 3, cx + 10, cy + 10)), (240, 240, 255))
        lash = c.shape()
        if style == "cold":
            lash.line([(cx - rx - 3, cy - ry + 6), (cx + rx + 3, cy - ry + 3)], 7)
        else:
            lash.line([(cx - rx - 3, cy - ry + 2), (cx + rx + 3, cy - ry - 4)], 9)
        c.overlay(lash, INK)
        lower = c.shape()
        lower.line([(cx - rx + 5, cy + ry - 2), (cx + rx - 5, cy + ry - 5)], 3)
        c.overlay(lower, (120, 90, 110))

    brow = c.shape()
    brow.line([(136, 176), (174, 168)], 6)
    brow2 = c.shape()
    brow2.line([(206, 162), (246, 174)], 7)
    c.overlay([brow, brow2], INK)

    nose = c.shape()
    nose.line([(240, 240), (244, 250)], 3)
    c.overlay(nose, (150, 110, 110))

    mouth = c.shape()
    if style == "smile":
        mouth.line([(212, 250), (222, 260), (236, 252)], 5)
        c.overlay(mouth, (150, 62, 74))
    elif style == "smug":
        mouth.line([(214, 258), (238, 252)], 4)
        c.overlay(mouth, (150, 62, 74))
    else:
        mouth.line([(216, 256), (234, 256)], 4)
        c.overlay(mouth, (150, 62, 74))

    blush = c.shape()
    blush.ellipse((132, 244, 162, 260))
    blush.ellipse((236, 240, 264, 256))
    c.overlay(blush, SKIN_BLUSH)


part("face", 1, "head")(lambda c: draw_face(c, "smile", EYE_IRIS[0]))
part("face", 2, "head")(lambda c: draw_face(c, "smug", EYE_IRIS[1]))
part("face", 3, "head")(lambda c: draw_face(c, "cold", EYE_IRIS[2]))


# ================================================================ hair_back (머리색 — 회색 단계)
def draw_hair_back_long(c, sway=0):
    hair = c.shape()
    hair.poly([
        (104, 60), (150, 22), (216, 40), (240, 110), (246, 220), (250, 320),
        (232 + sway, 344), (196, 330), (160, 348), (124, 330), (92, 344),
        (74, 216), (76, 116),
    ])
    cap = c.shape()
    cap.ellipse((78, 26, 246, 190))
    c.paint([hair, cap], GRAY)
    # 머리결
    strands = c.shape()
    for x in (108, 132, 158, 186, 212, 230):
        strands.line([(x, 150), (x + 4, 300)], 3)
    c.paint(strands, [GRAY[0], GRAY[1], GRAY[2], GRAY[2], GRAY[1]], outline=1, deep=2, shadow=1, light=1)


def draw_hair_back_ponytail(c):
    cap = c.shape()
    cap.ellipse((86, 24, 244, 188))
    tail = c.shape()
    tail.poly([(216, 96), (272, 130), (286, 220), (270, 300), (240, 268), (232, 180)])
    tie = c.shape()
    tie.rrect((212, 96, 242, 126), 10)
    c.paint([cap, tail], GRAY)
    c.paint(tie, ramp((90, 200, 210)))


part("hair_back", 1, "head")(lambda c: draw_hair_back_long(c))
part("hair_back", 2, "head")(lambda c: draw_hair_back_ponytail(c))


# ================================================================ hair_front (머리색 — 회색 단계)
def draw_hair_front(c, style):
    if style == "bangs":
        front = c.shape()
        front.poly([
            (86, 130), (104, 66), (168, 40), (238, 58), (262, 120),
            (250, 150), (236, 118), (222, 152), (198, 112), (176, 148),
            (152, 110), (134, 150), (116, 116), (100, 156),
        ])
    elif style == "side":
        front = c.shape()
        front.poly([
            (84, 140), (98, 66), (166, 36), (240, 56), (266, 128),
            (246, 162), (232, 112), (206, 158), (196, 104), (160, 120),
            (130, 170), (104, 176),
        ])
    else:  # spiky
        front = c.shape()
        front.poly([
            (86, 132), (102, 62), (134, 84), (146, 34), (176, 70), (200, 30),
            (218, 68), (248, 52), (262, 126), (240, 132), (222, 108),
            (196, 140), (168, 106), (140, 144), (114, 112), (100, 150),
        ])
    cap = c.shape()
    cap.ellipse((90, 58, 260, 150))
    c.paint([front, cap], GRAY)
    lock = c.shape()
    lock.poly([(96, 132), (128, 128), (124, 208), (108, 226), (92, 190)])
    c.paint(lock, GRAY)


part("hair_front", 1, "head")(lambda c: draw_hair_front(c, "bangs"))
part("hair_front", 2, "head")(lambda c: draw_hair_front(c, "side"))
part("hair_front", 3, "head")(lambda c: draw_hair_front(c, "spiky"))


# ================================================================ accessory (고정색)
def draw_acc_horns(c):
    gold = ramp((228, 176, 64))
    for side, sx in ((1, 1), (-1, -1)):
        horn = c.shape()
        horn.poly([
            (150 + sx * 22, 92), (150 + sx * 52, 40), (150 + sx * 66, 96), (150 + sx * 34, 110),
        ])
        c.paint(horn, gold)


def draw_acc_glasses(c):
    glass = ramp((56, 46, 66))
    for box in ((128, 186, 186, 232), (204, 182, 268, 232)):
        c.paint(c.shape().rrect(box, 12), glass)
    bridge = c.shape()
    bridge.line([(186, 204), (204, 202)], 5)
    c.paint(bridge, glass)


def draw_acc_headphones(c):
    band = ramp((60, 52, 74))
    pad = ramp((226, 88, 104))
    arc = c.shape()
    arc.arc((92, 40, 256, 220), 190, 350, 12)
    c.paint(arc, band)
    c.paint(c.shape().rrect((92, 126, 122, 196), 12), pad)
    c.paint(c.shape().rrect((226, 122, 256, 192), 12), pad)


part("accessory", 1, "head")(draw_acc_horns)
part("accessory", 2, "head")(draw_acc_glasses)
part("accessory", 3, "head")(draw_acc_headphones)


# ================================================================ outfit (고정색)
COAT = (58, 104, 190)
SHIRT = (246, 244, 240)
GOLD = (236, 190, 72)
TROUSER = (54, 52, 74)
BOOT = (74, 56, 52)


def draw_outfit_torso(c, base, accent):
    coat = c.shape()
    coat.poly([
        (64, 94), (96, 74), (156, 64), (210, 86), (218, 138), (240, 208),
        (176, 224), (100, 218), (62, 150), (62, 128),
    ])
    c.paint(coat, ramp(base))
    # 셔츠 V
    shirt = c.shape()
    shirt.poly([(158, 70), (196, 74), (210, 112), (178, 128), (154, 106)])
    c.overlay(shirt, SHIRT)
    # 넥타이
    tie = c.shape()
    tie.poly([(176, 104), (190, 108), (192, 160), (180, 172), (168, 158)])
    c.overlay(tie, accent)
    # 라펠
    lapel = c.shape()
    lapel.line([(152, 78), (170, 140)], 5)
    lapel.line([(212, 82), (198, 142)], 5)
    c.overlay(lapel, ramp(base)[0])
    # 벨트
    belt = c.shape()
    belt.rrect((84, 192, 240, 214), 6)
    c.paint(belt, ramp(BOOT))
    buckle = c.shape()
    buckle.rrect((156, 194, 184, 212), 4)
    c.overlay(buckle, GOLD)
    # 단추
    for y in (146, 170):
        c.overlay(c.shape().ellipse((186, y, 196, y + 10)), GOLD)


def draw_outfit_arm(c, base, accent=None):
    sleeve = c.shape()
    sleeve.poly([(38, 22), (82, 22), (86, 100), (44, 104)])
    c.paint(sleeve, ramp(base))
    lower = c.shape()
    lower.poly([(44, 96), (86, 94), (82, 162), (48, 166)])
    c.paint(lower, ramp(base))
    cuff = c.shape()
    cuff.rrect((44, 148, 86, 166), 6)
    c.paint(cuff, ramp(SHIRT if accent is None else accent))
    if accent:
        band = c.shape()
        band.rrect((38, 56, 86, 76), 6)
        c.paint(band, ramp(accent))


def draw_outfit_leg(c, base, shoe):
    trouser = c.shape()
    trouser.poly([(44, 20), (96, 20), (94, 150), (50, 152)])
    c.paint(trouser, ramp(base))
    calf = c.shape()
    calf.poly([(50, 142), (94, 142), (88, 198), (54, 200)])
    c.paint(calf, ramp(base))
    boot = c.shape()
    boot.poly([(52, 186), (90, 186), (98, 210), (118, 216), (114, 226), (46, 226), (40, 208)])
    c.paint(boot, ramp(shoe))
    sole = c.shape()
    sole.rrect((40, 218, 116, 230), 5)
    c.paint(sole, ramp((30, 26, 34)))


OUTFITS = {
    1: (COAT, (196, 60, 76), TROUSER, BOOT),           # 파란 코트 + 빨간 넥타이
    2: ((70, 150, 104), (236, 190, 72), (48, 44, 60), (60, 48, 44)),   # 초록 조끼
    3: ((206, 92, 132), (246, 244, 240), (58, 42, 56), (96, 44, 58)),  # 장미색 원피스
}

for variant, (base, accent, trouser, shoe) in OUTFITS.items():
    part("outfit", variant, "torso")(lambda c, b=base, a=accent: draw_outfit_torso(c, b, a))
    part("outfit", variant, "arm_front")(lambda c, b=base, a=accent: draw_outfit_arm(c, b, a))
    part("outfit", variant, "arm_back")(lambda c, b=base: draw_outfit_arm(c, b))
    part("outfit", variant, "leg_front")(lambda c, t=trouser, s=shoe: draw_outfit_leg(c, t, s))
    part("outfit", variant, "leg_back")(lambda c, t=trouser, s=shoe: draw_outfit_leg(c, t, s))


# ================================================================ cloak (고정색)
def draw_cloak(c):
    cloth = c.shape()
    cloth.poly([
        (128, 18), (238, 30), (272, 120), (300, 246), (276, 292), (232, 264),
        (196, 300), (156, 268), (112, 296), (86, 244), (108, 120),
    ])
    c.paint(cloth, ramp((92, 62, 140)))
    # 안감이 보이는 앞자락
    lining = c.shape()
    lining.poly([(200, 60), (242, 96), (258, 240), (226, 256), (214, 150)])
    c.overlay(lining, (140, 96, 170))
    # 걸쇠
    clasp = c.shape()
    clasp.ellipse((150, 34, 186, 70))
    c.paint(clasp, ramp(GOLD))
    # 주름
    folds = c.shape()
    for x in (130, 164, 226):
        folds.line([(x, 90), (x - 6, 250)], 4)
    c.overlay(folds, (64, 40, 104))


part("cloak", 1, "torso")(draw_cloak)


# ================================================================ hand (손 포즈 — 피부 회색)
def draw_hand_pose(c):
    palm = c.shape()
    palm.ellipse((24, 24, 70, 76))
    fingers = c.shape()
    for i in range(4):
        fingers.rrect((32 + i * 9, 60, 40 + i * 9, 84 - i), 5)
    thumb = c.shape()
    thumb.ellipse((18, 30, 40, 58))
    c.paint([palm, thumb, fingers], GRAY)


part("hand", 1, "hand_front")(draw_hand_pose)
part("hand", 1, "hand_back")(draw_hand_pose)


# ================================================================ 미리보기 (씬과 같은 조립)
def bone_world(rot=None, hip_dy=0):
    rot = rot or {}
    world = {}
    for name, (parent, (lx, ly)) in BONES.items():
        if name == "hip":
            lx, ly = lx, ly + hip_dy
        if parent is None:
            world[name] = (lx, ly, rot.get(name, 0.0))
            continue
        px, py, pr = world[parent]
        dx = lx * math.cos(pr) - ly * math.sin(pr)
        dy = lx * math.sin(pr) + ly * math.cos(pr)
        world[name] = (px + dx, py + dy, pr + rot.get(name, 0.0))
    return world


def render(appearance, hair, skin, rot=None, size=(440, 620), feet_y=596, center_x=220, bg=None, hip_dy=0):
    world = bone_world(rot, hip_dy)
    canvas = Image.new("RGBA", size, bg if bg else (0, 0, 0, 0))
    for layer, slot, bone in DRAW:
        index = appearance.get(layer, 0)
        variant = CATALOG[layer][index] if index < len(CATALOG[layer]) else ""
        if not variant:
            continue
        path = OUT / layer / f"{variant}_{slot}.png"
        if not path.exists():
            continue
        img = Image.open(path).convert("RGBA")
        if layer.startswith("hair") or layer in ("body", "hand"):
            img = tinted(img, hair if layer.startswith("hair") else skin)
        px, py = SPEC[slot][2], SPEC[slot][3]
        bx, by, br = world[bone]
        pad = 320
        big = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
        big.paste(img, (pad - px, pad - py))
        if br:
            big = big.rotate(-math.degrees(br), resample=Image.BICUBIC, center=(pad, pad))
        canvas.alpha_composite(big, (round(center_x + bx) - pad, round(feet_y + by) - pad))
    return canvas


CATALOG = {
    "hair_back": ["", "hair_back_01", "hair_back_02"],
    "body": ["body_01", "body_02"],
    "outfit": ["outfit_01", "outfit_02", "outfit_03"],
    "cloak": ["", "cloak_01"],
    "face": ["face_01", "face_02", "face_03"],
    "hair_front": ["hair_front_01", "hair_front_02", "hair_front_03"],
    "accessory": ["", "accessory_01", "accessory_02", "accessory_03"],
    "hand": ["", "hand_01"],
}


def tinted(img, base):
    """회색 단계 그림을 ramp_tint 셰이더처럼 바꿔 칠합니다."""
    pal = ramp(base)
    out = img.copy()
    src = img.load()
    dst = out.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = src[x, y]
            if a and max(r, g, b) - min(r, g, b) < 6:  # 회색 픽셀만
                v = r / 255
                idx = 0 if v < 0.27 else 1 if v < 0.46 else 2 if v < 0.65 else 3 if v < 0.87 else 4
                dst[x, y] = pal[idx] + (a,)
    return out


COMBOS = [
    # CharacterAppearance 의 값은 0부터 시작합니다 (0 = _01).
    ({"hair_back": 1, "body": 0, "outfit": 0, "cloak": 1, "face": 0, "hair_front": 0, "accessory": 1},
     (240, 236, 240), (255, 232, 222)),
    ({"hair_back": 0, "body": 0, "outfit": 1, "cloak": 0, "face": 1, "hair_front": 2, "accessory": 2},
     (58, 46, 60), (250, 222, 205)),
    ({"hair_back": 2, "body": 1, "outfit": 2, "cloak": 0, "face": 2, "hair_front": 1, "accessory": 0},
     (206, 46, 60), (255, 236, 228)),
]


def walk_pose(t):
    """씬의 walk 애니메이션과 같은 값. 정면이 아니라 3/4 측이라 다리를 앞뒤로 흔듭니다."""
    s = math.sin(t * 2 * math.pi)
    return {
        "leg_front": -0.32 * s,
        "leg_back": 0.32 * s,
        "arm_front": 0.26 * s,
        "arm_back": -0.26 * s,
        "torso": 0.03 * s,
        "head": -0.03 * s,
    }, -2.0 * abs(math.sin(t * 2 * math.pi))  # 골반 상하


def previews():
    bg = (43, 38, 61, 255)
    sheet = Image.new("RGBA", (440 * len(COMBOS), 620), bg)
    for i, (appearance, hair, skin) in enumerate(COMBOS):
        sheet.alpha_composite(render(appearance, hair, skin, bg=bg), (440 * i, 0))
    IMAGES.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(IMAGES / "placeholder_preview.png")
    print("preview", (IMAGES / "placeholder_preview.png").relative_to(ROOT))

    frames = []
    for f in range(12):
        rot, hip_dy = walk_pose(f / 12)
        frame = Image.new("RGBA", (440 * 2, 620), bg)
        for i, (appearance, hair, skin) in enumerate(COMBOS[:2]):
            frame.alpha_composite(render(appearance, hair, skin, rot, bg=bg, hip_dy=hip_dy), (440 * i, 0))
        frames.append(frame.convert("P", palette=Image.ADAPTIVE, colors=128))
    frames[0].save(IMAGES / "walk_preview.gif", save_all=True, append_images=frames[1:], duration=70, loop=0)
    print("gif", (IMAGES / "walk_preview.gif").relative_to(ROOT))


if "--no-preview" not in sys.argv:
    previews()
