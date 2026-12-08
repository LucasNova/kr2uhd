"""Pictures of the repository page (README.md): the logo with its light on a dark plate and
close-up pairs "original / mod" cut 1:1 from the site's comparisons.

    python site/scripts/make_readme.py
"""
from PIL import Image, ImageDraw, ImageFont

SRC = "site/public/assets/"
OUT = ".github/readme/"
TONE = (255, 96, 175)   # the gas colour of the nebula, as on the site (app.js)


def light(name, strength):
    """The still picture of light the way glow.js shows it: the nebula's colour, opacity squared."""
    im = Image.open(SRC + name).convert("RGBA")
    out = []
    for r, g, b, a in list(im.getdata()):
        lum = max(r, g, b) / 255
        white = min(max((min(r, g, b) / 255 - 0.55) / 0.45, 0), 1)
        rgb = [round((t * lum * (1 - white) + 255 * lum * white)) for t in TONE]
        out.append((*rgb, round((a / 255) ** 2 * strength * 255)))
    im.putdata(out)
    return im


def banner():
    logo = Image.open(SRC + "logo.webp").convert("RGBA")
    w, h = logo.size
    # styles.css: the logo is 128% of the column, the subtitle 90%, raised by 12.6% of the column
    sw = round(w * 0.9 / 1.28)
    sub = Image.open(SRC + "sub.webp").convert("RGBA")
    sh = round(sw * sub.height / sub.width)
    top = h - round(w * 0.126 / 1.28)
    page = Image.new("RGBA", (w, top + sh), (0, 0, 0, 0))
    page.alpha_composite(light("logo-glow.webp", 0.9).resize((w, h), Image.LANCZOS))
    page.alpha_composite(logo)
    x = (w - sw) // 2
    page.alpha_composite(light("sub-glow.webp", 1).resize((sw, sh), Image.LANCZOS), (x, top))
    page.alpha_composite(sub.resize((sw, sh), Image.LANCZOS), (x, top))
    box = page.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()
    page = page.crop((0, box[1], w, box[3]))
    page = page.resize((1400, round(page.height * 1400 / w)), Image.LANCZOS)
    # On a dark plate of GitHub's dark ground: one picture for both themes, since the white subtitle
    # is lost on white and the choice of a picture by theme does not hold everywhere.
    plate = Image.new("RGBA", page.size, (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle((0, 0, page.width - 1, page.height - 1), 28, fill=(13, 17, 23, 255))
    plate.alpha_composite(page)
    plate.save(OUT + "logo.webp", quality=92, method=6)
    print("logo", page.size)


def pair(name, x, y, w=438, h=300):
    """Two close-ups side by side, pixel for pixel of the 4K screen, with their names."""
    gap = 6
    page = Image.new("RGB", (w * 2 + gap, h), (13, 17, 23))
    font = ImageFont.truetype("verdanab.ttf", 13)
    for i, (side, text) in enumerate((("before", "ОРИГИНАЛ"), ("after", "СИЯНИЕ"))):
        cut = Image.open(f"{SRC}{name}-{side}.webp").convert("RGB").crop((x, y, x + w, y + h))
        page.paste(cut, (i * (w + gap), 0))
        d = ImageDraw.Draw(page, "RGBA")
        tw = d.textlength(text, font=font)
        bx = i * (w + gap) + 10
        d.rounded_rectangle((bx, h - 34, bx + tw + 20, h - 10), 6, fill=(2, 11, 18, 215), outline=(20, 121, 163, 255))
        d.text((bx + 10, h - 30), text, font=font, fill=(143, 233, 245, 255))
    page.save(f"{OUT}{name}.webp", quality=93, method=6)
    print(name, page.size)


if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    banner()
    pair("g-equip", 440, 290)
    pair("g-ship", 520, 330)
    pair("g-space", 470, 90)
