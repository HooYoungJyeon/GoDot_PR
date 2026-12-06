"""임시(placeholder) 도트 파츠 그림 생성기.

진짜 그림이 준비되기 전까지 캐릭터 조합 시스템을 테스트하려고 만든 스크립트입니다.
모든 파츠는 같은 규격을 따릅니다.
  - 한 프레임: 48x48 픽셀
  - 시트: 가로로 4프레임 (idle 애니메이션), 즉 192x48
  - 프레임 0,1은 기본 자세, 2,3은 상체가 1px 내려간 자세(숨쉬기)
머리카락과 피부는 밝은 회색/흰색으로 그려서 Godot에서 색을 곱해(modulate) 칠합니다.

실행: python3 tools/generate_placeholder_art.py  (Pillow 필요)
"""
from pathlib import Path
from PIL import Image, ImageDraw

FRAME = 48
FRAMES = 4
BOB = [0, 0, 1, 1]
OUT = Path(__file__).resolve().parent.parent / "art" / "parts"
OUTLINE = (40, 32, 48, 255)


def outlined(draw_fn, dy):
    """draw_fn으로 그린 모양 바깥에 1px 외곽선을 붙인 프레임을 돌려줍니다."""
    img = Image.new("RGBA", (FRAME, FRAME), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(img), dy)
    px = img.load()
    out = img.copy()
    opx = out.load()
    for y in range(FRAME):
        for x in range(FRAME):
            if px[x, y][3] != 0:
                continue
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < FRAME and 0 <= ny < FRAME and px[nx, ny][3] != 0:
                    opx[x, y] = OUTLINE
                    break
    return out


def sheet(name, draw_fn, use_outline=True):
    img = Image.new("RGBA", (FRAME * FRAMES, FRAME), (0, 0, 0, 0))
    for i, dy in enumerate(BOB):
        if use_outline:
            frame = outlined(draw_fn, dy)
        else:
            frame = Image.new("RGBA", (FRAME, FRAME), (0, 0, 0, 0))
            draw_fn(ImageDraw.Draw(frame), dy)
        img.paste(frame, (i * FRAME, 0))
    layer = name.rsplit("_", 1)[0]
    path = OUT / layer / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    print("wrote", path.relative_to(OUT.parent.parent))


SKIN = (255, 255, 255, 255)
SKIN_SHADE = (225, 220, 225, 255)
HAIR = (235, 235, 235, 255)
HAIR_SHADE = (190, 190, 195, 255)


# ---------- body (피부색으로 칠해짐) ----------
def body_base(d, dy, ears=False):
    # 다리는 고정, 상체와 머리만 숨쉬기
    d.rectangle((19, 37, 22, 44), fill=SKIN)
    d.rectangle((25, 37, 28, 44), fill=SKIN)
    d.rectangle((18, 26 + dy, 29, 37), fill=SKIN)
    d.rectangle((15, 27 + dy, 17, 35 + dy), fill=SKIN)
    d.rectangle((30, 27 + dy, 32, 35 + dy), fill=SKIN)
    d.ellipse((13, 4 + dy, 34, 26 + dy), fill=SKIN)
    d.rectangle((15, 21 + dy, 32, 25 + dy), fill=SKIN_SHADE)
    d.ellipse((14, 3 + dy, 33, 23 + dy), fill=SKIN)
    if ears:
        d.polygon([(13, 13 + dy), (8, 9 + dy), (13, 17 + dy)], fill=SKIN)
        d.polygon([(34, 13 + dy), (39, 9 + dy), (34, 17 + dy)], fill=SKIN)


sheet("body_01", lambda d, dy: body_base(d, dy))
sheet("body_02", lambda d, dy: body_base(d, dy, ears=True))


# ---------- hair_back (머리색으로 칠해짐) ----------
def hair_back_long(d, dy):
    d.rounded_rectangle((11, 8 + dy, 36, 34 + dy), radius=6, fill=HAIR)
    d.rectangle((13, 28 + dy, 34, 34 + dy), fill=HAIR_SHADE)


def hair_back_ponytail(d, dy):
    d.ellipse((12, 3 + dy, 35, 20 + dy), fill=HAIR)
    d.ellipse((31, 8 + dy, 41, 30 + dy), fill=HAIR)
    d.ellipse((33, 22 + dy, 40, 30 + dy), fill=HAIR_SHADE)


sheet("hair_back_01", hair_back_long)
sheet("hair_back_02", hair_back_ponytail)


# ---------- hair_front (머리색으로 칠해짐) ----------
def hair_front_bangs(d, dy):
    d.chord((12, 2 + dy, 35, 24 + dy), 180, 360, fill=HAIR)
    for x in (15, 20, 25, 30):
        d.polygon([(x - 3, 12 + dy), (x + 3, 12 + dy), (x, 16 + dy)], fill=HAIR)
    d.rectangle((12, 12 + dy, 14, 20 + dy), fill=HAIR)
    d.rectangle((33, 12 + dy, 35, 20 + dy), fill=HAIR)


def hair_front_side(d, dy):
    d.chord((12, 2 + dy, 35, 24 + dy), 180, 360, fill=HAIR)
    d.polygon([(12, 12 + dy), (26, 12 + dy), (14, 15 + dy)], fill=HAIR)
    d.rectangle((12, 12 + dy, 15, 23 + dy), fill=HAIR)
    d.line((26, 4 + dy, 22, 11 + dy), fill=HAIR_SHADE)


def hair_front_spiky(d, dy):
    d.chord((12, 3 + dy, 35, 24 + dy), 180, 360, fill=HAIR)
    for x in (13, 19, 25, 31):
        d.polygon([(x, 6 + dy), (x + 5, 6 + dy), (x + 2, 0 + dy)], fill=HAIR)
    d.polygon([(13, 12 + dy), (35, 12 + dy), (24, 16 + dy)], fill=HAIR)


sheet("hair_front_01", hair_front_bangs)
sheet("hair_front_02", hair_front_side)
sheet("hair_front_03", hair_front_spiky)


# ---------- face (색 고정, 외곽선 없음) ----------
EYE = (45, 35, 60, 255)
WHITE = (255, 255, 255, 255)
MOUTH = (170, 70, 80, 255)
BLUSH = (255, 150, 160, 255)


def face_round(d, dy):
    for x in (18, 27):
        d.rectangle((x, 15 + dy, x + 2, 19 + dy), fill=EYE)
        d.point((x + 1, 16 + dy), fill=WHITE)
    d.line((23, 22 + dy, 24, 22 + dy), fill=MOUTH)


def face_smile(d, dy):
    for x in (18, 27):
        d.line((x, 18 + dy, x + 1, 17 + dy), fill=EYE)
        d.line((x + 1, 17 + dy, x + 2, 18 + dy), fill=EYE)
    d.line((22, 21 + dy, 25, 21 + dy), fill=MOUTH)
    d.point((23, 22 + dy), fill=MOUTH)
    d.point((24, 22 + dy), fill=MOUTH)
    d.rectangle((16, 20 + dy, 17, 20 + dy), fill=BLUSH)
    d.rectangle((30, 20 + dy, 31, 20 + dy), fill=BLUSH)


def face_sharp(d, dy):
    for x in (18, 27):
        d.rectangle((x, 16 + dy, x + 2, 19 + dy), fill=EYE)
        d.point((x + 1, 17 + dy), fill=WHITE)
    d.line((17, 14 + dy, 21, 15 + dy), fill=EYE)
    d.line((26, 15 + dy, 30, 14 + dy), fill=EYE)
    d.line((22, 22 + dy, 25, 22 + dy), fill=MOUTH)


sheet("face_01", face_round, use_outline=False)
sheet("face_02", face_smile, use_outline=False)
sheet("face_03", face_sharp, use_outline=False)


# ---------- outfit (색 고정) ----------
def outfit_hoodie(d, dy):
    blue, dark = (70, 120, 220, 255), (45, 80, 160, 255)
    d.rectangle((18, 26 + dy, 29, 37), fill=blue)
    d.rectangle((15, 27 + dy, 17, 33 + dy), fill=blue)
    d.rectangle((30, 27 + dy, 32, 33 + dy), fill=blue)
    d.rectangle((21, 31 + dy, 26, 34 + dy), fill=dark)
    d.rectangle((19, 37, 28, 39), fill=(50, 50, 70, 255))


def outfit_jacket(d, dy):
    red, white = (210, 60, 70, 255), (240, 240, 240, 255)
    d.rectangle((18, 26 + dy, 29, 38), fill=red)
    d.rectangle((15, 27 + dy, 17, 34 + dy), fill=red)
    d.rectangle((30, 27 + dy, 32, 34 + dy), fill=red)
    d.rectangle((22, 26 + dy, 25, 38), fill=white)
    d.rectangle((19, 39, 28, 40), fill=(40, 40, 50, 255))


def outfit_dress(d, dy):
    purple, light = (150, 90, 200, 255), (200, 160, 235, 255)
    d.rectangle((18, 26 + dy, 29, 33 + dy), fill=purple)
    d.polygon([(18, 33 + dy), (29, 33 + dy), (32, 41), (15, 41)], fill=purple)
    d.rectangle((15, 27 + dy, 17, 29 + dy), fill=purple)
    d.rectangle((30, 27 + dy, 32, 29 + dy), fill=purple)
    d.line((15, 40, 32, 40), fill=light)


sheet("outfit_01", outfit_hoodie)
sheet("outfit_02", outfit_jacket)
sheet("outfit_03", outfit_dress)


# ---------- accessory (색 고정) ----------
def acc_ribbon(d, dy):
    pink = (255, 110, 160, 255)
    d.polygon([(27, 3 + dy), (32, 0 + dy), (32, 7 + dy)], fill=pink)
    d.polygon([(37, 3 + dy), (32, 0 + dy), (32, 7 + dy)], fill=pink)
    d.rectangle((31, 2 + dy, 33, 4 + dy), fill=(220, 70, 120, 255))


def acc_glasses(d, dy):
    frame = (30, 30, 40, 255)
    d.rectangle((16, 14 + dy, 22, 20 + dy), outline=frame)
    d.rectangle((25, 14 + dy, 31, 20 + dy), outline=frame)
    d.line((23, 16 + dy, 24, 16 + dy), fill=frame)


def acc_headphones(d, dy):
    band, pad = (60, 60, 70, 255), (90, 220, 200, 255)
    d.arc((11, 1 + dy, 36, 26 + dy), 180, 360, fill=band, width=2)
    d.rectangle((10, 12 + dy, 13, 19 + dy), fill=pad)
    d.rectangle((34, 12 + dy, 37, 19 + dy), fill=pad)


sheet("accessory_01", acc_ribbon)
sheet("accessory_02", acc_glasses, use_outline=False)
sheet("accessory_03", acc_headphones)
