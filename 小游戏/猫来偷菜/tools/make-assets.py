# 猫来偷菜 · 手绘风摊位素材
# 生成透明底菜品、客人半身像和摊位背景，给 canvas 直接摆上摊子。

from PIL import Image, ImageDraw, ImageFilter
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOOD = os.path.join(ROOT, "assets", "food")
PEOPLE = os.path.join(ROOT, "assets", "people")
STALL = os.path.join(ROOT, "assets", "stall")


def ensure():
    for path in (FOOD, PEOPLE, STALL):
        os.makedirs(path, exist_ok=True)


def new_canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def ellipse(draw, box, fill, outline=None, width=3):
    draw.ellipse(box, fill=fill, outline=outline, width=width if outline else 1)


def rounded(draw, box, r, fill, outline=None, width=3):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width if outline else 1)


def save(img, folder, name):
    img.save(os.path.join(folder, name), "PNG")


def food_chuan():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    sticks = [(58, 46, 86, 214), (112, 34, 140, 222), (168, 50, 196, 210)]
    meats = [
        [(52, 62, 96, 104), (50, 108, 98, 150), (54, 154, 94, 196)],
        [(106, 52, 150, 96), (104, 100, 152, 144), (108, 148, 148, 192)],
        [(162, 68, 206, 110), (160, 114, 208, 156), (164, 160, 204, 200)],
    ]
    for x0, y0, x1, y1 in sticks:
        d.rounded_rectangle((x0, y0, x1, y1), radius=8, fill=(196, 150, 78, 255))
    colors = [(176, 78, 36, 255), (158, 64, 30, 255), (188, 92, 42, 255)]
    for group, color in zip(meats, colors):
        for box in group:
            rounded(d, box, 12, color, (92, 40, 18, 255), 3)
            d.ellipse((box[0] + 8, box[1] + 8, box[0] + 20, box[1] + 18), fill=(230, 160, 90, 180))
    return im


def food_fen():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    ellipse(d, (28, 78, 228, 214), (214, 168, 92, 255), (120, 78, 36, 255), 4)
    ellipse(d, (46, 96, 210, 198), (236, 196, 112, 255))
    for i, y in enumerate(range(108, 186, 10)):
        d.arc((58 + (i % 3) * 6, y, 198 - (i % 2) * 8, y + 28), 200, 350, fill=(196, 132, 48, 255), width=5)
    d.ellipse((92, 118, 128, 146), fill=(244, 232, 196, 255), outline=(180, 140, 70, 255), width=2)
    d.polygon([(150, 112), (168, 96), (176, 120), (158, 128)], fill=(86, 150, 62, 255))
    d.polygon([(118, 156), (138, 142), (146, 164), (126, 172)], fill=(72, 138, 54, 255))
    return im


def food_tofu():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    cubes = [(46, 78, 118, 150), (112, 64, 188, 140), (78, 128, 156, 204), (148, 120, 214, 196)]
    for i, box in enumerate(cubes):
        rounded(d, box, 10, (62, 42, 28, 255) if i % 2 == 0 else (78, 52, 32, 255), (32, 20, 12, 255), 3)
        d.rectangle((box[0] + 10, box[1] + 10, box[2] - 18, box[1] + 22), fill=(120, 78, 46, 160))
    d.ellipse((96, 96, 118, 112), fill=(196, 48, 36, 255))
    d.ellipse((150, 150, 174, 168), fill=(176, 40, 32, 255))
    d.polygon([(70, 168), (86, 150), (98, 172)], fill=(70, 130, 52, 255))
    return im


def food_hulu():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    d.line((128, 28, 128, 230), fill=(168, 112, 52, 255), width=10)
    berries = [(128, 58), (128, 100), (128, 142), (128, 184)]
    for i, (x, y) in enumerate(berries):
        ellipse(d, (x - 34, y - 28, x + 34, y + 28), (196, 36, 42, 255), (120, 18, 24, 255), 3)
        ellipse(d, (x - 16, y - 16, x + 2, y - 2), (255, 150, 140, 180))
        if i < 3:
            d.polygon([(x - 8, y + 24), (x + 8, y + 24), (x, y + 36)], fill=(176, 28, 34, 255))
    return im


def food_leng():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    rounded(d, (36, 70, 220, 196), 18, (232, 176, 72, 255), (150, 96, 36, 255), 4)
    rounded(d, (52, 86, 204, 180), 14, (244, 198, 96, 255))
    d.arc((64, 100, 190, 168), 20, 200, fill=(196, 92, 36, 255), width=8)
    d.ellipse((88, 112, 112, 132), fill=(70, 130, 52, 255))
    d.ellipse((140, 128, 168, 150), fill=(196, 48, 36, 255))
    d.rectangle((70, 150, 186, 162), fill=(214, 120, 48, 180))
    return im


def food_mei():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    d.polygon([(78, 58), (178, 58), (166, 214), (90, 214)], fill=(92, 28, 42, 255), outline=(48, 14, 22, 255))
    d.polygon([(86, 70), (170, 70), (162, 120), (94, 120)], fill=(140, 42, 58, 255))
    ellipse(d, (80, 48, 176, 78), (168, 56, 72, 255), (70, 20, 30, 255), 3)
    d.rectangle((124, 28, 136, 70), fill=(230, 230, 220, 255))
    ellipse(d, (104, 86, 128, 110), (220, 230, 236, 200))
    ellipse(d, (136, 100, 158, 122), (220, 230, 236, 180))
    return im


def food_jian():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    ellipse(d, (28, 78, 228, 196), (214, 164, 78, 255), (140, 90, 36, 255), 4)
    ellipse(d, (48, 94, 208, 180), (236, 196, 110, 255))
    d.pieslice((70, 104, 186, 172), 200, 20, fill=(244, 214, 140, 255))
    d.ellipse((108, 118, 148, 150), fill=(86, 150, 62, 255))
    d.rectangle((92, 136, 168, 150), fill=(176, 64, 36, 220))
    return im


def food_yu():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    rounded(d, (78, 36, 178, 220), 40, (236, 188, 48, 255), (150, 104, 24, 255), 4)
    for y in range(56, 204, 16):
        d.arc((86, y, 170, y + 22), 200, 340, fill=(196, 140, 28, 255), width=3)
    d.polygon([(118, 28), (138, 28), (128, 48)], fill=(86, 140, 52, 255))
    d.ellipse((108, 96, 124, 110), fill=(255, 230, 140, 180))
    return im


def food_xia():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    bodies = [(48, 78, 150, 150), (96, 108, 206, 186), (70, 140, 176, 214)]
    for box in bodies:
        ellipse(d, box, (206, 52, 42, 255), (120, 24, 20, 255), 3)
        d.arc((box[0] + 10, box[1] + 8, box[2] - 10, box[3] - 8), 200, 340, fill=(240, 120, 80, 255), width=4)
    d.polygon([(40, 96), (18, 70), (52, 88)], fill=(186, 40, 34, 255))
    d.polygon([(214, 150), (240, 128), (206, 146)], fill=(186, 40, 34, 255))
    d.line((70, 70, 46, 40), fill=(160, 36, 30, 255), width=4)
    d.line((120, 96, 108, 58), fill=(160, 36, 30, 255), width=4)
    return im


def food_bing():
    im = new_canvas(256, 256)
    d = ImageDraw.Draw(im)
    ellipse(d, (36, 70, 220, 214), (92, 150, 186, 255), (48, 90, 120, 255), 4)
    ellipse(d, (54, 88, 202, 196), (186, 226, 236, 230))
    for box in ((78, 108, 118, 142), (120, 124, 164, 160), (96, 146, 140, 180)):
        rounded(d, box, 8, (210, 236, 242, 220), (140, 190, 206, 255), 2)
    d.arc((70, 100, 186, 170), 200, 20, fill=(150, 86, 42, 255), width=7)
    d.ellipse((150, 108, 168, 124), fill=(120, 64, 32, 255))
    return im


def person(skin, hair, shirt, hair_style="short", extra=None):
    im = new_canvas(320, 360)
    d = ImageDraw.Draw(im)
    # shoulders
    d.pieslice((36, 210, 284, 390), 200, 340, fill=shirt)
    d.rectangle((70, 250, 250, 340), fill=shirt)
    # neck
    rounded(d, (138, 196, 182, 236), 12, skin)
    # head
    ellipse(d, (86, 58, 234, 220), skin, (90, 58, 40, 255), 3)
    # ears
    ellipse(d, (74, 120, 98, 156), skin, (90, 58, 40, 255), 2)
    ellipse(d, (222, 120, 246, 156), skin, (90, 58, 40, 255), 2)
    # hair
    if hair_style == "short":
        d.pieslice((84, 46, 236, 170), 180, 360, fill=hair)
        d.rectangle((86, 100, 108, 150), fill=hair)
        d.rectangle((212, 100, 234, 150), fill=hair)
    elif hair_style == "bun":
        d.pieslice((84, 50, 236, 168), 180, 360, fill=hair)
        ellipse(d, (196, 36, 246, 86), hair)
        d.rectangle((86, 104, 110, 168), fill=hair)
    elif hair_style == "long":
        d.pieslice((78, 46, 242, 176), 180, 360, fill=hair)
        d.rectangle((78, 110, 108, 230), fill=hair)
        d.rectangle((212, 110, 242, 230), fill=hair)
    elif hair_style == "kid":
        d.pieslice((90, 54, 230, 160), 180, 360, fill=hair)
        ellipse(d, (78, 96, 112, 140), hair)
        ellipse(d, (208, 96, 242, 140), hair)
    elif hair_style == "helmet":
        d.pieslice((78, 40, 242, 168), 180, 360, fill=(48, 56, 72, 255))
        rounded(d, (92, 78, 228, 118), 10, (70, 84, 110, 255))
        d.rectangle((86, 108, 108, 150), fill=hair)
    elif hair_style == "cap":
        d.pieslice((84, 58, 236, 160), 180, 360, fill=hair)
        rounded(d, (78, 70, 242, 112), 16, (56, 92, 140, 255))
        d.rectangle((70, 96, 250, 114), fill=(40, 70, 110, 255))
    # face
    ellipse(d, (118, 118, 142, 142), (40, 28, 22, 255))
    ellipse(d, (178, 118, 202, 142), (40, 28, 22, 255))
    ellipse(d, (124, 122, 134, 132), (255, 255, 255, 220))
    ellipse(d, (184, 122, 194, 132), (255, 255, 255, 220))
    d.arc((132, 150, 188, 186), 20, 160, fill=(150, 70, 60, 255), width=4)
    if extra == "glasses":
        d.rounded_rectangle((110, 114, 150, 146), radius=8, outline=(40, 40, 48, 255), width=3)
        d.rounded_rectangle((170, 114, 210, 146), radius=8, outline=(40, 40, 48, 255), width=3)
        d.line((150, 128, 170, 128), fill=(40, 40, 48, 255), width=3)
    if extra == "blush":
        ellipse(d, (104, 148, 128, 164), (230, 120, 110, 90))
        ellipse(d, (192, 148, 216, 164), (230, 120, 110, 90))
    return im


def stall_bg():
    im = Image.new("RGBA", (750, 1334), (18, 22, 42, 255))
    d = ImageDraw.Draw(im)
    # night sky
    for y in range(0, 430):
        t = y / 430
        col = (
            int(16 + 28 * t),
            int(20 + 18 * t),
            int(42 + 10 * t),
            255,
        )
        d.line((0, y, 750, y), fill=col)
    ellipse(d, (560, 46, 640, 126), (244, 226, 170, 255))
    # distant stalls
    for x, w, h, col in (
        (20, 150, 90, (92, 42, 36, 255)),
        (190, 170, 110, (78, 36, 48, 255)),
        (400, 140, 84, (86, 48, 32, 255)),
        (560, 160, 100, (70, 38, 44, 255)),
    ):
        d.rectangle((x, 250 - h, x + w, 268), fill=col)
        d.polygon([(x - 8, 250 - h), (x + w + 8, 250 - h), (x + w - 10, 228 - h), (x + 10, 228 - h)], fill=(160, 62, 42, 255))
    # lantern string
    d.arc((30, 36, 720, 150), 200, 340, fill=(232, 176, 74, 255), width=4)
    for x in (90, 200, 310, 420, 530, 640):
        d.line((x, 78, x, 96), fill=(232, 176, 74, 255), width=2)
        rounded(d, (x - 16, 96, x + 16, 138), 10, (214, 72, 42, 255))
        d.rectangle((x - 8, 136, x + 8, 144), fill=(232, 176, 74, 255))
    # counter
    d.polygon([(0, 430), (750, 430), (750, 1334), (0, 1334)], fill=(122, 74, 40, 255))
    d.polygon([(0, 430), (750, 430), (750, 470), (0, 486)], fill=(168, 108, 58, 255))
    for y in range(500, 1320, 28):
        d.line((0, y, 750, y + 8), fill=(104, 60, 32, 70), width=2)
    # front lip
    d.rectangle((0, 1248, 750, 1334), fill=(92, 52, 28, 255))
    d.rectangle((0, 1248, 750, 1264), fill=(150, 92, 48, 255))
    return im.filter(ImageFilter.SMOOTH)


def bin_tray():
    im = new_canvas(180, 150)
    d = ImageDraw.Draw(im)
    rounded(d, (6, 10, 174, 140), 18, (92, 108, 122, 255), (58, 70, 82, 255), 4)
    rounded(d, (18, 22, 162, 128), 14, (48, 58, 70, 255))
    d.rectangle((18, 22, 162, 40), fill=(120, 136, 150, 90))
    return im


def serve_tray():
    im = new_canvas(680, 150)
    d = ImageDraw.Draw(im)
    rounded(d, (8, 16, 672, 140), 28, (168, 112, 58, 255), (96, 58, 28, 255), 5)
    rounded(d, (24, 30, 656, 126), 22, (196, 138, 74, 255))
    return im


def main():
    ensure()
    foods = {
        "chuan.png": food_chuan,
        "fen.png": food_fen,
        "tofu.png": food_tofu,
        "hulu.png": food_hulu,
        "leng.png": food_leng,
        "mei.png": food_mei,
        "jian.png": food_jian,
        "yu.png": food_yu,
        "xia.png": food_xia,
        "bing.png": food_bing,
    }
    for name, fn in foods.items():
        save(fn(), FOOD, name)

    people = {
        "student.png": person((236, 196, 160, 255), (42, 36, 34, 255), (62, 110, 168, 255), "short"),
        "auntie.png": person((232, 186, 150, 255), (70, 48, 36, 255), (168, 72, 78, 255), "bun"),
        "kid.png": person((244, 206, 170, 255), (48, 36, 30, 255), (232, 168, 64, 255), "kid", "blush"),
        "rush.png": person((226, 176, 140, 255), (36, 30, 28, 255), (176, 64, 48, 255), "short"),
        "girl.png": person((240, 198, 168, 255), (56, 36, 32, 255), (196, 96, 130, 255), "long"),
        "worker.png": person((230, 188, 152, 255), (40, 36, 34, 255), (70, 78, 96, 255), "short", "glasses"),
        "regular.png": person((234, 190, 154, 255), (64, 46, 34, 255), (72, 128, 96, 255), "short"),
        "runner.png": person((228, 180, 146, 255), (34, 30, 28, 255), (48, 140, 150, 255), "cap"),
        "cutkid.png": person((244, 206, 170, 255), (52, 38, 30, 255), (220, 120, 56, 255), "kid", "blush"),
        "rider.png": person((226, 178, 142, 255), (36, 32, 30, 255), (214, 168, 48, 255), "helmet"),
        "streamer.png": person((242, 200, 170, 255), (88, 48, 56, 255), (120, 72, 168, 255), "long"),
        "family.png": person((234, 192, 156, 255), (58, 42, 34, 255), (88, 120, 168, 255), "short"),
        "nurse.png": person((238, 196, 164, 255), (46, 38, 36, 255), (220, 228, 232, 255), "bun"),
        "drunk.png": person((226, 170, 140, 255), (50, 40, 34, 255), (96, 72, 64, 255), "short", "blush"),
    }
    for name, img in people.items():
        save(img, PEOPLE, name)

    save(stall_bg(), STALL, "bg.png")
    save(bin_tray(), STALL, "bin.png")
    save(serve_tray(), STALL, "tray.png")
    print("assets ready")


if __name__ == "__main__":
    main()
