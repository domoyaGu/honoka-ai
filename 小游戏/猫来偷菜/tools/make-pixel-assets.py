# 猫来偷菜 · 像素风素材。对齐参考图：深色底、粗像素、暖色小人。
from __future__ import annotations

import os

from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FOOD = os.path.join(ROOT, "assets", "food")
PEOPLE = os.path.join(ROOT, "assets", "people")
STALL = os.path.join(ROOT, "assets", "stall")

for folder in (FOOD, PEOPLE, STALL):
    os.makedirs(folder, exist_ok=True)

# 参考图那套暗底暖色
INK = (28, 24, 42, 255)
SKIN = (240, 196, 164, 255)
SKIN_D = (214, 160, 128, 255)
HAIR = (58, 42, 38, 255)
WHITE = (244, 236, 226, 255)
EYE = (42, 32, 36, 255)


def save(img: Image.Image, path: str) -> None:
    img.save(path, "PNG")


def canvas(w: int, h: int) -> Image.Image:
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def up(img: Image.Image, scale: int = 4) -> Image.Image:
    return img.resize((img.size[0] * scale, img.size[1] * scale), Image.NEAREST)


def pset(img: Image.Image, pts, color) -> None:
    px = img.load()
    w, h = img.size
    for x, y in pts:
        if 0 <= x < w and 0 <= y < h:
            px[x, y] = color


def rect(img: Image.Image, x, y, w, h, color) -> None:
    ImageDraw.Draw(img).rectangle([x, y, x + w - 1, y + h - 1], fill=color)


def oval(img: Image.Image, x, y, w, h, color) -> None:
    ImageDraw.Draw(img).ellipse([x, y, x + w - 1, y + h - 1], fill=color)


def food_chuan() -> Image.Image:
    img = canvas(48, 48)
    for i, x in enumerate((10, 22, 34)):
        rect(img, x, 6, 2, 36, (196, 154, 92, 255))
        for k, y in enumerate((10, 18, 26, 34)):
            meat = (168, 72, 42, 255) if (i + k) % 2 == 0 else (196, 92, 52, 255)
            rect(img, x - 4, y, 10, 6, meat)
            rect(img, x - 3, y + 1, 3, 2, (232, 168, 96, 255))
    return up(img)


def food_fen() -> Image.Image:
    img = canvas(48, 48)
    oval(img, 6, 22, 36, 18, (232, 224, 210, 255))
    oval(img, 10, 18, 28, 16, (214, 164, 78, 255))
    for x, y in ((14, 20), (20, 18), (26, 21), (18, 24), (24, 25), (30, 22)):
        rect(img, x, y, 6, 2, (232, 196, 96, 255))
    rect(img, 16, 16, 4, 3, (86, 148, 72, 255))
    rect(img, 28, 17, 3, 3, (196, 64, 52, 255))
    return up(img)


def food_tofu() -> Image.Image:
    img = canvas(48, 48)
    spots = ((8, 14), (24, 12), (14, 26), (28, 28))
    for i, (x, y) in enumerate(spots):
        rect(img, x, y, 14, 12, (92, 58, 36, 255))
        rect(img, x + 1, y + 1, 12, 4, (132, 84, 48, 255))
        rect(img, x + 8, y + 3, 2, 2, (196, 64, 48, 255) if i % 2 == 0 else (86, 140, 64, 255))
    return up(img)


def food_hulu() -> Image.Image:
    img = canvas(48, 48)
    rect(img, 23, 6, 2, 38, (196, 154, 92, 255))
    for y in (8, 16, 24, 32):
        oval(img, 16, y, 16, 12, (196, 42, 52, 255))
        oval(img, 19, y + 2, 5, 4, (244, 176, 168, 255))
    return up(img)


def food_leng() -> Image.Image:
    img = canvas(48, 48)
    rect(img, 8, 16, 32, 20, (214, 154, 64, 255))
    rect(img, 10, 12, 28, 10, (232, 184, 86, 255))
    rect(img, 14, 22, 18, 3, (196, 72, 48, 255))
    rect(img, 18, 18, 10, 4, (236, 196, 72, 255))
    rect(img, 28, 26, 6, 3, (86, 148, 72, 255))
    return up(img)


def food_mei() -> Image.Image:
    img = canvas(48, 48)
    rect(img, 16, 12, 16, 28, (122, 36, 52, 255))
    rect(img, 18, 16, 12, 20, (156, 48, 64, 255))
    rect(img, 15, 10, 18, 4, (236, 228, 220, 255))
    rect(img, 28, 4, 2, 16, (236, 228, 220, 255))
    rect(img, 20, 20, 4, 4, (220, 232, 236, 255))
    return up(img)


def food_jian() -> Image.Image:
    img = canvas(48, 48)
    oval(img, 6, 10, 36, 28, (206, 150, 62, 255))
    oval(img, 10, 14, 28, 20, (228, 184, 92, 255))
    oval(img, 18, 18, 10, 8, (236, 196, 72, 255))
    rect(img, 14, 26, 16, 2, (196, 72, 48, 255))
    rect(img, 22, 22, 2, 4, (86, 148, 72, 255))
    return up(img)


def food_yu() -> Image.Image:
    img = canvas(48, 48)
    rect(img, 8, 18, 32, 14, (220, 176, 56, 255))
    for x in range(10, 38, 4):
        for y in (20, 24, 28):
            rect(img, x, y, 3, 3, (236, 200, 72, 255))
    rect(img, 6, 28, 8, 8, (92, 140, 64, 255))
    rect(img, 34, 28, 8, 8, (78, 124, 56, 255))
    return up(img)


def food_xia() -> Image.Image:
    img = canvas(48, 48)
    red = (196, 56, 48, 255)
    dark = (148, 36, 36, 255)
    oval(img, 16, 16, 16, 14, red)
    rect(img, 18, 28, 12, 8, red)
    rect(img, 20, 34, 8, 6, dark)
    rect(img, 14, 38, 8, 4, red)
    rect(img, 26, 38, 8, 4, red)
    oval(img, 6, 14, 12, 8, red)
    oval(img, 30, 14, 12, 8, red)
    rect(img, 4, 12, 6, 3, dark)
    rect(img, 38, 12, 6, 3, dark)
    rect(img, 14, 8, 2, 8, dark)
    rect(img, 32, 8, 2, 8, dark)
    pset(img, [(20, 20), (27, 20)], EYE)
    return up(img)


def food_bing() -> Image.Image:
    img = canvas(48, 48)
    oval(img, 8, 16, 32, 24, (168, 206, 214, 255))
    oval(img, 12, 18, 24, 16, (232, 244, 246, 255))
    rect(img, 16, 20, 6, 6, (244, 250, 252, 255))
    rect(img, 26, 24, 6, 6, (244, 250, 252, 255))
    rect(img, 20, 28, 8, 2, (168, 112, 64, 255))
    rect(img, 22, 22, 2, 2, (196, 56, 48, 255))
    return up(img)


def person(spec: dict) -> Image.Image:
    img = canvas(48, 56)
    skin = spec.get("skin", SKIN)
    hair = spec.get("hair", HAIR)
    shirt = spec["shirt"]
    # 身子
    rect(img, 10, 36, 28, 18, shirt)
    rect(img, 8, 40, 6, 12, shirt)
    rect(img, 34, 40, 6, 12, shirt)
    # 头，脸露出来，头发只压在头顶
    oval(img, 11, 12, 26, 24, skin)
    rect(img, 14, 28, 20, 8, skin)
    style = spec.get("style", "short")
    if style == "long":
        oval(img, 10, 8, 28, 14, hair)
        rect(img, 9, 16, 5, 22, hair)
        rect(img, 34, 16, 5, 22, hair)
        rect(img, 16, 12, 16, 4, hair)
    elif style == "bun":
        oval(img, 12, 8, 24, 12, hair)
        oval(img, 20, 3, 10, 8, hair)
        rect(img, 16, 12, 16, 3, hair)
    elif style == "kid":
        oval(img, 12, 8, 24, 12, hair)
        rect(img, 11, 14, 4, 8, hair)
        rect(img, 33, 14, 4, 8, hair)
    elif style == "cap":
        rect(img, 10, 10, 28, 7, spec.get("cap", (56, 112, 108, 255)))
        rect(img, 28, 15, 12, 3, spec.get("cap", (56, 112, 108, 255)))
        rect(img, 14, 16, 20, 3, hair)
    elif style == "helmet":
        oval(img, 10, 7, 28, 16, (48, 56, 72, 255))
        rect(img, 13, 16, 22, 3, (212, 164, 56, 255))
        rect(img, 15, 19, 18, 8, skin)
    elif style == "nurse":
        oval(img, 12, 10, 24, 12, hair)
        rect(img, 14, 7, 20, 6, (236, 240, 242, 255))
        rect(img, 22, 8, 4, 4, (196, 64, 72, 255))
    else:
        oval(img, 12, 8, 24, 12, hair)
        rect(img, 15, 14, 18, 3, hair)
    # 脸：眼睛做大一点，才像参考图里的小人
    eye_y = 22
    rect(img, 17, eye_y, 4, 4, WHITE)
    rect(img, 27, eye_y, 4, 4, WHITE)
    rect(img, 18, eye_y + 1, 2, 2, EYE)
    rect(img, 28, eye_y + 1, 2, 2, EYE)
    if spec.get("angry"):
        rect(img, 17, eye_y - 3, 5, 1, hair)
        rect(img, 26, eye_y - 3, 5, 1, hair)
    else:
        rect(img, 17, eye_y - 2, 5, 1, hair)
        rect(img, 26, eye_y - 2, 5, 1, hair)
    if spec.get("glasses"):
        rect(img, 16, eye_y - 1, 7, 5, (48, 42, 40, 255))
        rect(img, 25, eye_y - 1, 7, 5, (48, 42, 40, 255))
        rect(img, 17, eye_y, 5, 3, (210, 226, 232, 180))
        rect(img, 26, eye_y, 5, 3, (210, 226, 232, 180))
        rect(img, 18, eye_y, 3, 3, EYE)
        rect(img, 27, eye_y, 3, 3, EYE)
    rect(img, 23, 28, 2, 2, SKIN_D)
    if spec.get("open"):
        rect(img, 21, 31, 6, 3, (168, 72, 72, 255))
    else:
        rect(img, 21, 32, 6, 1, (168, 92, 88, 255))
    if spec.get("flush"):
        rect(img, 15, 28, 3, 2, (220, 120, 112, 255))
        rect(img, 30, 28, 3, 2, (220, 120, 112, 255))
    return up(img)


def stall_bg() -> Image.Image:
    # 先画小像素夜市，再放大，保持参考图那种块面。
    w, h = 250, 445
    img = Image.new("RGBA", (w, h), (22, 18, 36, 255))
    draw = ImageDraw.Draw(img)
    # 灯串
    draw.line([(8, 18), (242, 18)], fill=(92, 72, 64, 255), width=1)
    for i, x in enumerate(range(16, 236, 18)):
        color = (232, 168, 72, 255) if i % 2 == 0 else (220, 96, 72, 255)
        draw.ellipse([x, 16, x + 6, 24], fill=color)
    # 远处摊子
    for i, x in enumerate((8, 68, 128, 188)):
        draw.rectangle([x, 48, x + 52, 92], fill=(62, 42, 48, 255))
        draw.rectangle([x - 2, 40, x + 54, 50], fill=(122, 48, 48, 255))
        draw.rectangle([x + 10, 60, x + 42, 78], fill=(214, 150, 72, 255))
    # 雨棚
    draw.rectangle([0, 104, 250, 128], fill=(132, 46, 52, 255))
    draw.rectangle([0, 124, 250, 132], fill=(96, 34, 40, 255))
    for x in range(0, 250, 16):
        draw.polygon([(x, 132), (x + 8, 142), (x + 16, 132)], fill=(214, 196, 176, 255) if (x // 16) % 2 == 0 else (132, 46, 52, 255))
    # 柜台木面
    draw.rectangle([0, 142, 250, 445], fill=(92, 62, 48, 255))
    for y in range(146, 445, 8):
        shade = (104, 70, 52, 255) if (y // 8) % 2 == 0 else (84, 56, 44, 255)
        draw.rectangle([0, y, 250, y + 6], fill=shade)
    return img.resize((750, 1335), Image.NEAREST).crop((0, 0, 750, 1334))


def stall_bin() -> Image.Image:
    img = canvas(40, 32)
    rect(img, 1, 2, 38, 28, (42, 38, 58, 255))
    rect(img, 3, 4, 34, 22, (28, 24, 40, 255))
    rect(img, 1, 2, 38, 3, (78, 70, 98, 255))
    return up(img, 4)


def stall_tray() -> Image.Image:
    img = canvas(174, 28)
    rect(img, 0, 2, 174, 24, (58, 42, 48, 255))
    rect(img, 3, 5, 168, 18, (42, 32, 40, 255))
    rect(img, 0, 2, 174, 3, (96, 74, 68, 255))
    return up(img, 4)


def animal(kind: str) -> Image.Image:
    img = canvas(48, 36)
    if kind == "cat":
        fur = (224, 138, 58, 255)
        dark = (176, 96, 36, 255)
        oval(img, 8, 14, 26, 16, fur)
        oval(img, 26, 8, 16, 16, fur)
        rect(img, 28, 4, 4, 6, fur)
        rect(img, 36, 4, 4, 6, fur)
        rect(img, 29, 13, 3, 3, (240, 196, 72, 255))
        rect(img, 36, 13, 3, 3, (240, 196, 72, 255))
        rect(img, 30, 14, 1, 1, EYE)
        rect(img, 37, 14, 1, 1, EYE)
        rect(img, 33, 18, 2, 2, (220, 120, 112, 255))
        rect(img, 12, 16, 10, 2, dark)
        rect(img, 4, 16, 6, 3, fur)
    else:
        fur = (168, 116, 64, 255)
        dark = (120, 78, 42, 255)
        oval(img, 8, 14, 26, 16, fur)
        oval(img, 26, 10, 16, 14, fur)
        oval(img, 24, 8, 6, 8, dark)
        oval(img, 36, 8, 6, 8, dark)
        rect(img, 30, 15, 2, 2, EYE)
        rect(img, 36, 15, 2, 2, EYE)
        rect(img, 38, 18, 3, 2, dark)
        rect(img, 4, 12, 6, 3, fur)
    return up(img, 4)


def main() -> None:
    foods = {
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
    people = {
        "student": {"shirt": (72, 118, 168, 255), "style": "short"},
        "auntie": {"shirt": (168, 72, 78, 255), "style": "bun", "hair": (106, 64, 52, 255)},
        "kid": {"shirt": (214, 168, 64, 255), "style": "kid", "open": True},
        "rush": {"shirt": (168, 58, 50, 255), "style": "short", "angry": True},
        "girl": {"shirt": (176, 86, 120, 255), "style": "long", "hair": (74, 44, 40, 255)},
        "worker": {"shirt": (62, 76, 100, 255), "style": "short", "glasses": True},
        "regular": {"shirt": (58, 106, 84, 255), "style": "short"},
        "runner": {"shirt": (42, 114, 120, 255), "style": "cap"},
        "cutkid": {"shirt": (196, 108, 48, 255), "style": "kid", "open": True},
        "rider": {"shirt": (212, 164, 56, 255), "style": "helmet"},
        "streamer": {"shirt": (106, 76, 144, 255), "style": "long", "hair": (140, 60, 88, 255)},
        "family": {"shirt": (74, 92, 144, 255), "style": "short", "hair": (58, 44, 36, 255)},
        "nurse": {"shirt": (214, 226, 232, 255), "style": "nurse"},
        "drunk": {"shirt": (138, 100, 88, 255), "style": "short", "flush": True, "hair": (70, 52, 40, 255)},
    }
    for name, fn in foods.items():
        save(fn(), os.path.join(FOOD, name + ".png"))
    for name, spec in people.items():
        save(person(spec), os.path.join(PEOPLE, name + ".png"))
    save(stall_bg(), os.path.join(STALL, "bg.png"))
    save(stall_bin(), os.path.join(STALL, "bin.png"))
    save(stall_tray(), os.path.join(STALL, "tray.png"))
    save(animal("cat"), os.path.join(STALL, "cat.png"))
    save(animal("dog"), os.path.join(STALL, "dog.png"))
    print("pixel assets ready")


if __name__ == "__main__":
    main()
