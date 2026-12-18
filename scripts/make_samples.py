"""Generate synthetic GroundCheck test photos (our own, no licence issues):
fog_dr25.jpg (only DR-25 readable), clear_markers.jpg (all markers), dark.jpg (too dark)."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import random, os

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "samples")
W, H = 1600, 1000


def font(sz):
    for f in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def scene(fog: float, dark: float = 0.0):
    img = Image.new("RGB", (W, H), (120, 160, 210))
    d = ImageDraw.Draw(img)
    # sky gradient + ground (football pitch)
    for y in range(H):
        if y < 430:
            c = (int(130 + y * 0.1), int(170 + y * 0.08), int(220 - y * 0.05))
        else:
            g = int(110 + (y - 430) * 0.12)
            c = (40, g, 45)
        d.line([(0, y), (W, y)], fill=c)
    # trees and goal posts on the horizon
    rnd = random.Random(7)
    for x in range(0, W, 38):
        h = rnd.randint(40, 110)
        d.ellipse([x, 430 - h, x + 60, 450], fill=(30, 70 + rnd.randint(0, 30), 35))
    d.rectangle([700, 360, 900, 372], fill=(245, 245, 245))
    d.rectangle([700, 360, 712, 440], fill=(245, 245, 245))
    d.rectangle([888, 360, 900, 440], fill=(245, 245, 245))
    # pitch lines
    d.line([(0, 720), (W, 650)], fill=(230, 230, 230), width=6)
    # markers: (label, x, y, scale)  nearer = bigger/lower
    markers = [("DR-25", 200, 760, 1.0), ("DR-50", 640, 600, 0.62), ("DR-100", 1000, 520, 0.42), ("DR-200", 1300, 470, 0.28)]
    layers = []
    for label, x, y, s in markers:
        w, h = int(420 * s), int(170 * s)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.rectangle([x, y - h, x + w, y], fill=(255, 214, 0, 255), outline=(20, 20, 20, 255), width=max(2, int(8 * s)))
        ld.text((x + int(22 * s), y - h + int(28 * s)), label, font=font(int(110 * s)), fill=(15, 15, 15, 255))
        ld.rectangle([x + w // 2 - 6, y, x + w // 2 + 6, y + int(120 * s)], fill=(60, 60, 60, 255))
        # traffic cone
        cx = x - int(70 * s)
        ld.polygon([(cx, y + int(110 * s)), (cx + int(40 * s), y - int(30 * s)), (cx + int(80 * s), y + int(110 * s))], fill=(255, 90, 0, 255))
        layers.append((layer, s))
    for layer, s in layers:
        img.paste(layer, (0, 0), layer)
    if fog > 0:
        # distance-dependent fog: far objects vanish first
        fog_layer = Image.new("RGB", (W, H), (205, 208, 210))
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        for y in range(H):
            depth = max(0.0, min(1.0, (760 - y) / 330))  # 0 near (bottom), 1 far (horizon)
            a = int(255 * min(1.0, fog * (0.45 + 2.2 * depth)))
            md.line([(0, y), (W, y)], fill=a)
        img = Image.composite(fog_layer, img, mask).filter(ImageFilter.GaussianBlur(2.2))
    if dark > 0:
        img = Image.eval(img, lambda v: int(v * (1 - dark)))
    return img


os.makedirs(OUT, exist_ok=True)
scene(0.0).save(os.path.join(OUT, "clear_markers.jpg"), quality=90)
scene(0.93).save(os.path.join(OUT, "fog_dr25.jpg"), quality=90)
scene(0.42).save(os.path.join(OUT, "haze_dr100.jpg"), quality=90)
scene(0.0, dark=0.95).save(os.path.join(OUT, "dark.jpg"), quality=90)
print("ok")
