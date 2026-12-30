# 猫来偷菜 · 更接近真实夜市的摊位、菜品和客人素材。
# 透明底，游戏里直接叠在摊面上。
from __future__ import annotations

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FOOD = os.path.join(ROOT, "assets", "food")
PEOPLE = os.path.join(ROOT, "assets", "people")
STALL = os.path.join(ROOT, "assets", "stall")

for folder in (FOOD, PEOPLE, STALL):
    os.makedirs(folder, exist_ok=True)


def save(img: Image.Image, path: str) -> None:
    img.save(path, "PNG")


def rgba(size, color=(0, 0, 0, 0)):
    return Image.new("RGBA", size, color)


def noise(img: Image.Image, amount: int = 18, seed: int = 1) -> Image.Image:
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            n = rng.randint(-amount, amount)
            px[x, y] = (
                max(0, min(255, r + n)),
                max(0, min(255, g + n)),
                max(0, min(255, b + n)),
                a,
            )
    return img


def wood(size, base=(122, 74, 42), seed=3):
    w, h = size
    img = rgba(size, (*base, 255))
    draw = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for y in range(0, h, 3):
        shade = rng.randint(-16, 14)
        col = tuple(max(0, min(255, c + shade)) for c in base) + (255,)
        draw.line((0, y, w, y + rng.randint(-2, 2)), fill=col, width=2)
    for _ in range(18):
        x = rng.randint(0, w)
        y0 = rng.randint(0, max(0, h - 40))
        draw.arc((x - 40, y0, x + 80, y0 + 30), 200, 340, fill=(90, 52, 28, 70), width=1)
    return noise(img, 8, seed)


def ellipse(draw, box, fill, outline=None, width=1):
    draw.ellipse(box, fill=fill, outline=outline, width=width)


def food_chuan():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    sticks = [(78, 28), (128, 18), (176, 30)]
    meats = [
        [(54, 58, 104, 96), (50, 104, 106, 144), (56, 150, 102, 190)],
        [(100, 46, 156, 90), (98, 98, 158, 142), (102, 150, 154, 194)],
        [(150, 62, 204, 100), (148, 108, 206, 150), (152, 156, 202, 196)],
    ]
    colors = [(168, 72, 38), (146, 58, 30), (186, 86, 42), (132, 50, 28)]
    for i, (x, y) in enumerate(sticks):
        d.line((x, y, x, 228), fill=(186, 142, 78, 255), width=6)
        d.line((x - 1, y, x - 1, 228), fill=(214, 176, 112, 255), width=2)
        for j, box in enumerate(meats[i]):
            col = colors[(i + j) % len(colors)]
            d.rounded_rectangle(box, radius=10, fill=(*col, 255))
            d.rounded_rectangle((box[0] + 6, box[1] + 5, box[2] - 10, box[1] + 16), radius=4, fill=(214, 120, 70, 180))
            d.line((box[0] + 8, box[3] - 8, box[2] - 8, box[3] - 10), fill=(70, 28, 16, 160), width=2)
    # chili flakes
    rng = random.Random(4)
    for _ in range(28):
        x, y = rng.randint(58, 196), rng.randint(54, 188)
        d.ellipse((x, y, x + 4, y + 3), fill=(176, 32, 24, 230))
    return img.filter(ImageFilter.SMOOTH)


def food_fen():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    d.ellipse((28, 78, 228, 214), fill=(214, 168, 96, 255))
    d.ellipse((40, 88, 216, 200), fill=(232, 196, 120, 255))
    rng = random.Random(8)
    for i in range(16):
        y = 108 + i * 5
        pts = []
        for x in range(52, 210, 8):
            pts.append((x, y + int(6 * math.sin(x / 14 + i))))
        d.line(pts, fill=(196, 142, 64, 255), width=4)
    d.ellipse((92, 118, 128, 146), fill=(244, 236, 214, 255))
    d.ellipse((140, 132, 158, 148), fill=(78, 140, 62, 255))
    d.ellipse((118, 156, 134, 170), fill=(64, 122, 54, 255))
    d.polygon([(150, 112), (168, 108), (160, 124)], fill=(196, 64, 42, 255))
    return img


def food_tofu():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    cubes = [
        (46, 70, 118, 138, (62, 42, 30)),
        (116, 54, 198, 132, (74, 50, 34)),
        (62, 124, 142, 204, (54, 36, 26)),
        (136, 118, 214, 198, (68, 46, 32)),
    ]
    for x1, y1, x2, y2, col in cubes:
        d.rounded_rectangle((x1, y1, x2, y2), radius=8, fill=(*col, 255))
        d.rounded_rectangle((x1 + 8, y1 + 8, x2 - 16, y1 + 22), radius=4, fill=(110, 78, 52, 160))
        d.ellipse((x1 + 18, y1 + 28, x1 + 28, y1 + 38), fill=(168, 36, 28, 255))
        d.ellipse((x2 - 28, y2 - 30, x2 - 18, y2 - 20), fill=(72, 120, 48, 255))
    return img


def food_hulu():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((120, 18, 136, 236), radius=6, fill=(176, 132, 70, 255))
    balls = [(128, 62, 34), (128, 114, 34), (128, 166, 34), (128, 210, 28)]
    for x, y, r in balls:
        d.ellipse((x - r, y - r, x + r, y + r), fill=(176, 28, 36, 255))
        d.ellipse((x - r + 8, y - r + 8, x - 4, y - 6), fill=(232, 92, 78, 180))
        d.arc((x - r + 4, y - r + 2, x + r - 6, y + 4), 200, 340, fill=(255, 230, 190, 160), width=3)
    return img


def food_leng():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((36, 70, 220, 196), radius=16, fill=(214, 164, 78, 255))
    d.rounded_rectangle((48, 82, 208, 184), radius=12, fill=(232, 196, 110, 255))
    d.polygon([(58, 96), (198, 90), (190, 128), (66, 136)], fill=(236, 206, 120, 255))
    d.polygon([(64, 128), (192, 120), (184, 168), (72, 174)], fill=(214, 168, 82, 255))
    d.arc((70, 118, 190, 168), 200, 350, fill=(176, 64, 36, 255), width=8)
    d.ellipse((96, 108, 118, 126), fill=(86, 140, 58, 255))
    d.ellipse((148, 140, 168, 158), fill=(188, 52, 36, 255))
    return img


def food_mei():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    d.polygon([(78, 58), (178, 58), (164, 214), (92, 214)], fill=(168, 42, 62, 230))
    d.polygon([(88, 78), (168, 78), (160, 128), (96, 128)], fill=(196, 72, 88, 160))
    d.ellipse((74, 46, 182, 74), fill=(214, 86, 102, 255))
    d.ellipse((86, 52, 170, 68), fill=(120, 28, 42, 255))
    d.rounded_rectangle((120, 16, 136, 70), radius=6, fill=(236, 236, 232, 255))
    d.ellipse((104, 118, 124, 138), fill=(255, 220, 220, 90))
    d.ellipse((132, 146, 148, 162), fill=(255, 220, 220, 70))
    return img


def food_jian():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    d.ellipse((28, 86, 228, 206), fill=(196, 138, 62, 255))
    d.ellipse((42, 96, 214, 194), fill=(222, 176, 92, 255))
    d.pieslice((58, 108, 198, 186), 200, 340, fill=(236, 214, 150, 255))
    d.ellipse((108, 124, 148, 160), fill=(232, 196, 72, 255))
    d.ellipse((118, 132, 138, 150), fill=(244, 220, 110, 255))
    d.rectangle((86, 150, 170, 164), fill=(176, 64, 36, 255))
    d.ellipse((150, 136, 168, 152), fill=(72, 128, 54, 255))
    return img


def food_yu():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((86, 36, 170, 220), radius=36, fill=(214, 168, 48, 255))
    rng = random.Random(11)
    for y in range(58, 200, 12):
        for x in range(98, 160, 12):
            shade = rng.randint(-18, 12)
            col = (max(0, 214 + shade), max(0, 168 + shade), 48, 255)
            d.ellipse((x, y, x + 10, y + 9), fill=col)
            if rng.random() < 0.18:
                d.ellipse((x + 2, y + 2, x + 7, y + 6), fill=(92, 52, 24, 220))
    d.polygon([(116, 18), (140, 18), (128, 42)], fill=(86, 132, 52, 255))
    d.ellipse((104, 88, 118, 112), fill=(244, 214, 110, 90))
    return img


def food_xia():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    # cooked crawfish from above: claws, segmented body, tail fan
    d.polygon([(46, 78), (18, 58), (28, 96), (62, 104)], fill=(168, 40, 34, 255))
    d.polygon([(210, 78), (238, 58), (228, 96), (194, 104)], fill=(168, 40, 34, 255))
    d.ellipse((70, 62, 118, 112), fill=(186, 48, 38, 255))
    d.ellipse((138, 62, 186, 112), fill=(186, 48, 38, 255))
    d.ellipse((96, 78, 160, 132), fill=(176, 42, 36, 255))
    d.ellipse((100, 118, 156, 162), fill=(164, 36, 32, 255))
    d.ellipse((104, 150, 152, 190), fill=(152, 32, 30, 255))
    d.polygon([(108, 184), (128, 228), (148, 184)], fill=(140, 30, 28, 255))
    d.polygon([(96, 188), (78, 220), (116, 200)], fill=(150, 34, 30, 255))
    d.polygon([(160, 188), (178, 220), (140, 200)], fill=(150, 34, 30, 255))
    d.arc((112, 36, 128, 78), 200, 20, fill=(140, 32, 28, 255), width=3)
    d.arc((128, 36, 146, 78), 160, 340, fill=(140, 32, 28, 255), width=3)
    d.line((108, 128, 148, 128), fill=(110, 22, 20, 180), width=2)
    d.line((110, 156, 146, 156), fill=(110, 22, 20, 180), width=2)
    return img


def food_bing():
    img = rgba((256, 256))
    d = ImageDraw.Draw(img)
    d.ellipse((30, 92, 226, 214), fill=(120, 168, 186, 255))
    d.ellipse((44, 102, 212, 200), fill=(214, 232, 236, 255))
    d.rounded_rectangle((78, 124, 124, 158), radius=8, fill=(236, 246, 248, 255))
    d.rounded_rectangle((118, 138, 168, 174), radius=8, fill=(228, 240, 244, 255))
    d.rounded_rectangle((96, 154, 142, 186), radius=8, fill=(242, 250, 252, 255))
    d.arc((78, 112, 180, 156), 200, 340, fill=(168, 112, 64, 255), width=7)
    d.ellipse((150, 118, 164, 132), fill=(140, 86, 48, 255))
    return img


FOODS = {
    "chuan": food_chuan,
    "fen": food_fen,
    "tofu": food_tofu,
    "hulu": food_hulu,
    "leng": food_leng,
    "mei": food_mei,
    "jian": food_jian,
    "yu": food_yu,
    "xia": food_xia,
    "bing": food_bing,
}


def person(opts):
    img = rgba((320, 384))
    d = ImageDraw.Draw(img)
    skin = opts.get("skin", (232, 190, 162))
    hair = opts["hair"]
    shirt = opts["shirt"]
    # shadow
    d.ellipse((70, 348, 250, 376), fill=(40, 24, 16, 50))
    # body
    d.rounded_rectangle((48, 248, 272, 360), radius=36, fill=(*shirt, 255))
    d.rectangle((48, 310, 272, 360), fill=(*shirt, 255))
    # neck
    d.rounded_rectangle((138, 214, 182, 262), radius=12, fill=(*skin, 255))
    # hair back
    style = opts.get("style", "short")
    if style == "long":
        d.ellipse((70, 86, 250, 292), fill=(*hair, 255))
    elif style == "bun":
        d.ellipse((198, 42, 268, 112), fill=(*hair, 255))
    # head
    d.ellipse((92, 78, 228, 236), fill=(*skin, 255))
    d.ellipse((78, 138, 108, 178), fill=(*skin, 255))
    d.ellipse((212, 138, 242, 178), fill=(*skin, 255))
    # hair front
    if style == "helmet":
        d.pieslice((78, 58, 242, 190), 180, 360, fill=(70, 96, 138, 255))
        d.rectangle((96, 108, 224, 132), fill=(120, 150, 190, 255))
    elif style == "cap":
        d.pieslice((84, 62, 236, 180), 180, 360, fill=(*hair, 255))
        d.rectangle((70, 108, 250, 132), fill=(46, 110, 104, 255))
        d.pieslice((78, 70, 242, 150), 180, 360, fill=(62, 132, 124, 255))
    elif style == "nurse":
        d.pieslice((86, 64, 234, 190), 190, 350, fill=(*hair, 255))
        d.rounded_rectangle((118, 52, 202, 92), radius=8, fill=(244, 246, 248, 255))
        d.rectangle((150, 62, 170, 82), fill=(196, 48, 62, 255))
    elif style == "kid":
        d.pieslice((86, 62, 234, 190), 190, 350, fill=(*hair, 255))
        d.ellipse((78, 120, 112, 162), fill=(*hair, 255))
        d.ellipse((208, 120, 242, 162), fill=(*hair, 255))
    else:
        d.pieslice((88, 60, 232, 188), 190, 350, fill=(*hair, 255))
        if style == "bun":
            d.rectangle((96, 118, 224, 138), fill=(*hair, 255))
        if style == "long":
            d.rectangle((78, 140, 104, 250), fill=(*hair, 255))
            d.rectangle((216, 140, 242, 250), fill=(*hair, 255))
            d.pieslice((90, 62, 230, 168), 200, 340, fill=(*hair, 255))
    # brows / eyes
    eye_y = 148
    if opts.get("angry"):
        d.line((118, 138, 146, 146), fill=(70, 42, 32, 255), width=4)
        d.line((202, 138, 174, 146), fill=(70, 42, 32, 255), width=4)
    else:
        d.arc((116, 132, 148, 150), 200, 340, fill=(70, 42, 32, 255), width=3)
        d.arc((172, 132, 204, 150), 200, 340, fill=(70, 42, 32, 255), width=3)
    d.ellipse((124, eye_y + 2, 142, eye_y + 14), fill=(250, 250, 248, 255))
    d.ellipse((178, eye_y + 2, 196, eye_y + 14), fill=(250, 250, 248, 255))
    d.ellipse((129, eye_y + 4, 139, eye_y + 13), fill=(48, 32, 26, 255))
    d.ellipse((183, eye_y + 4, 193, eye_y + 13), fill=(48, 32, 26, 255))
    d.ellipse((132, eye_y + 5, 136, eye_y + 9), fill=(255, 255, 255, 255))
    d.ellipse((186, eye_y + 5, 190, eye_y + 9), fill=(255, 255, 255, 255))
    if opts.get("glasses"):
        d.rounded_rectangle((114, 144, 152, 170), radius=6, outline=(50, 42, 40, 255), width=3)
        d.rounded_rectangle((168, 144, 206, 170), radius=6, outline=(50, 42, 40, 255), width=3)
        d.line((152, 156, 168, 156), fill=(50, 42, 40, 255), width=3)
    # nose and mouth
    d.line((160, 164, 154, 184), fill=(196, 140, 118, 255), width=2)
    d.arc((148, 176, 172, 194), 10, 170, fill=(196, 140, 118, 255), width=2)
    mouth = (150, 196, 176, 214) if not opts.get("angry") else (150, 200, 176, 212)
    d.arc(mouth, 20, 160, fill=(150, 78, 74, 255), width=3)
    # blush light
    if opts.get("blush"):
        d.ellipse((108, 176, 132, 192), fill=opts["blush"])
        d.ellipse((188, 176, 212, 192), fill=opts["blush"])
    if opts.get("earring"):
        d.ellipse((86, 176, 96, 186), fill=(212, 176, 72, 255))
        d.ellipse((224, 176, 234, 186), fill=(212, 176, 72, 255))
    return img.filter(ImageFilter.SMOOTH_MORE)


PEOPLE_SPEC = {
    "student": dict(hair=(42, 34, 30), shirt=(58, 98, 158), style="short"),
    "auntie": dict(hair=(92, 58, 46), shirt=(168, 72, 78), style="bun", earring=True, skin=(226, 180, 152)),
    "kid": dict(hair=(62, 42, 32), shirt=(214, 168, 64), style="kid", skin=(236, 196, 168)),
    "rush": dict(hair=(40, 32, 28), shirt=(168, 58, 48), style="short", angry=True),
    "girl": dict(hair=(78, 46, 42), shirt=(176, 86, 118), style="long"),
    "worker": dict(hair=(48, 42, 38), shirt=(72, 84, 104), style="short", glasses=True),
    "regular": dict(hair=(64, 48, 38), shirt=(62, 112, 86), style="short", skin=(220, 176, 148)),
    "runner": dict(hair=(44, 36, 32), shirt=(48, 120, 128), style="cap"),
    "cutkid": dict(hair=(70, 46, 34), shirt=(196, 112, 52), style="kid", skin=(236, 196, 168)),
    "rider": dict(hair=(40, 34, 30), shirt=(196, 164, 64), style="helmet"),
    "streamer": dict(hair=(148, 64, 92), shirt=(112, 78, 150), style="long"),
    "family": dict(hair=(58, 44, 36), shirt=(78, 96, 148), style="short", skin=(214, 170, 142)),
    "nurse": dict(hair=(52, 42, 38), shirt=(232, 236, 240), style="nurse"),
    "drunk": dict(hair=(70, 52, 42), shirt=(140, 104, 92), style="short", blush=(196, 86, 78, 110), skin=(224, 168, 142)),
}


def stall_bg():
    w, h = 750, 1334
    img = rgba((w, h), (18, 16, 28, 255))
    d = ImageDraw.Draw(img)
    # night sky
    for y in range(0, 280):
        t = y / 280
        col = (
            int(18 + 28 * t),
            int(16 + 18 * t),
            int(36 + 10 * t),
            255,
        )
        d.line((0, y, w, y), fill=col)
    rng = random.Random(2)
    for _ in range(40):
        x, y = rng.randint(0, w), rng.randint(8, 90)
        d.ellipse((x, y, x + 2, y + 2), fill=(255, 236, 196, 180))
    # distant stalls
    stalls = [(20, 168, 170, (92, 36, 28)), (190, 150, 180, (78, 32, 26)), (390, 176, 150, (86, 34, 28)), (560, 158, 170, (70, 30, 24))]
    for x, y, ww, col in stalls:
        d.rectangle((x, y, x + ww, 268), fill=(*col, 255))
        d.polygon([(x - 8, y), (x + ww + 8, y), (x + ww - 10, y - 28), (x + 10, y - 28)], fill=(120, 42, 32, 255))
        d.rectangle((x + 24, y + 36, x + ww - 24, y + 78), fill=(255, 186, 92, 70))
    # string lights
    d.arc((10, 40, 740, 150), 200, 340, fill=(255, 214, 140, 180), width=3)
    for i, x in enumerate(range(70, 700, 90)):
        y = 78 + int(18 * math.sin(i))
        glow = rgba((w, h))
        gd = ImageDraw.Draw(glow)
        gd.ellipse((x - 18, y - 18, x + 18, y + 18), fill=(255, 170, 70, 50))
        img = Image.alpha_composite(img, glow)
        d = ImageDraw.Draw(img)
        d.ellipse((x - 8, y - 10, x + 8, y + 12), fill=(255, 196, 92, 255) if i % 2 == 0 else (255, 120, 78, 255))
    # awning
    d.rectangle((0, 268, w, 312), fill=(122, 32, 28, 255))
    for x in range(0, w, 46):
        d.polygon([(x, 312), (x + 23, 338), (x + 46, 312)], fill=(168, 48, 36, 255) if (x // 46) % 2 == 0 else (214, 196, 168, 255))
    # counter
    counter = wood((w, h - 338), (118, 72, 40), seed=9)
    img.paste(counter, (0, 338))
    # warm light from above
    light = rgba((w, h))
    ld = ImageDraw.Draw(light)
    ld.rectangle((0, 338, w, 520), fill=(255, 186, 96, 28))
    img = Image.alpha_composite(img, light)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 338, w, 352), fill=(168, 112, 64, 255))
    d.rectangle((0, 1288, w, h), fill=(78, 46, 26, 255))
    return img.convert("RGBA")


def stall_bin():
    img = rgba((180, 150))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 16, 172, 138), radius=10, fill=(92, 96, 102, 255))
    d.rounded_rectangle((16, 26, 164, 128), radius=8, fill=(168, 172, 176, 255))
    d.rounded_rectangle((24, 36, 156, 118), radius=6, fill=(58, 60, 64, 255))
    d.rectangle((28, 40, 152, 52), fill=(210, 214, 218, 70))
    return img


def stall_tray():
    img = wood((680, 150), (132, 82, 46), seed=5)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((6, 8, 674, 142), radius=16, outline=(86, 50, 28, 255), width=6)
    d.rounded_rectangle((18, 20, 662, 130), radius=12, outline=(168, 112, 68, 180), width=2)
    return img


def animal(kind):
    img = rgba((320, 240))
    d = ImageDraw.Draw(img)
    ink = (42, 24, 16, 255)
    if kind == "cat":
        fur = (232, 132, 42, 255)
        dark = (168, 78, 24, 255)
        cream = (255, 236, 206, 255)
        # tail
        d.arc((18, 78, 118, 188), 200, 40, fill=ink, width=22)
        d.arc((22, 82, 114, 184), 200, 40, fill=fur, width=14)
        # body and head with outline
        d.ellipse((58, 92, 214, 196), fill=ink)
        d.ellipse((66, 100, 206, 188), fill=fur)
        d.ellipse((168, 46, 286, 164), fill=ink)
        d.ellipse((176, 54, 278, 156), fill=fur)
        d.polygon([(188, 70), (196, 8), (228, 62)], fill=ink)
        d.polygon([(196, 66), (202, 22), (222, 62)], fill=fur)
        d.polygon([(236, 62), (268, 6), (274, 72)], fill=ink)
        d.polygon([(242, 62), (264, 22), (268, 70)], fill=fur)
        d.polygon([(204, 58), (208, 34), (218, 58)], fill=(244, 164, 150, 255))
        d.polygon([(248, 56), (260, 32), (262, 60)], fill=(244, 164, 150, 255))
        # stripes, belly, face
        d.arc((92, 112, 150, 176), 200, 340, fill=dark, width=6)
        d.arc((118, 108, 176, 172), 200, 340, fill=dark, width=6)
        d.ellipse((108, 142, 176, 186), fill=cream)
        d.ellipse((198, 96, 260, 150), fill=cream)
        d.ellipse((204, 88, 226, 112), fill=(255, 214, 72, 255))
        d.ellipse((238, 88, 260, 112), fill=(255, 214, 72, 255))
        d.ellipse((212, 94, 222, 110), fill=(28, 20, 16, 255))
        d.ellipse((246, 94, 256, 110), fill=(28, 20, 16, 255))
        d.polygon([(226, 114), (236, 114), (231, 122)], fill=(214, 92, 86, 255))
        d.arc((214, 118, 248, 140), 20, 160, fill=ink, width=3)
        d.line((176, 112, 208, 118), fill=ink, width=2)
        d.line((174, 122, 208, 124), fill=ink, width=2)
        d.line((252, 118, 292, 112), fill=ink, width=2)
        d.line((252, 126, 294, 130), fill=ink, width=2)
        # paws
        d.ellipse((86, 172, 122, 204), fill=ink)
        d.ellipse((90, 176, 118, 200), fill=fur)
        d.ellipse((150, 174, 186, 206), fill=ink)
        d.ellipse((154, 178, 182, 202), fill=fur)
    else:
        fur = (176, 118, 58, 255)
        dark = (120, 72, 32, 255)
        d.arc((16, 86, 110, 190), 200, 30, fill=ink, width=20)
        d.arc((20, 90, 106, 186), 200, 30, fill=fur, width=12)
        d.ellipse((52, 96, 214, 198), fill=ink)
        d.ellipse((60, 104, 206, 190), fill=fur)
        d.ellipse((168, 52, 286, 168), fill=ink)
        d.ellipse((176, 60, 278, 160), fill=fur)
        d.ellipse((168, 58, 206, 118), fill=ink)
        d.ellipse((174, 64, 202, 112), fill=dark)
        d.ellipse((248, 62, 286, 122), fill=ink)
        d.ellipse((252, 68, 280, 116), fill=dark)
        d.ellipse((198, 92, 220, 114), fill=(255, 255, 255, 255))
        d.ellipse((232, 92, 254, 114), fill=(255, 255, 255, 255))
        d.ellipse((206, 98, 216, 112), fill=(28, 20, 16, 255))
        d.ellipse((240, 98, 250, 112), fill=(28, 20, 16, 255))
        d.ellipse((214, 118, 248, 142), fill=(92, 52, 36, 255))
        d.ellipse((86, 176, 124, 206), fill=fur)
        d.ellipse((150, 178, 188, 208), fill=fur)
    return img


def main():
    for name, fn in FOODS.items():
        save(fn(), os.path.join(FOOD, name + ".png"))
    for name, spec in PEOPLE_SPEC.items():
        save(person(spec), os.path.join(PEOPLE, name + ".png"))
    save(stall_bg(), os.path.join(STALL, "bg.png"))
    save(stall_bin(), os.path.join(STALL, "bin.png"))
    save(stall_tray(), os.path.join(STALL, "tray.png"))
    save(animal("cat"), os.path.join(STALL, "cat.png"))
    save(animal("dog"), os.path.join(STALL, "dog.png"))
    print("real assets ready")


if __name__ == "__main__":
    main()
