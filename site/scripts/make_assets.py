"""Build the landing page's images from local work files (work/ is not in git).

Sources are screenshots of the test game copy and our own art; the outputs go to
site/public/assets/. Run from the repository root:

    python site/scripts/make_assets.py
"""
from __future__ import annotations

import glob
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageSequence

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "site/public/assets")

MENU_NEW = "work/tmp/dx11/nogrid2_b.full.png"     # the menu of the mod, 3840x2160
NEBULA_OLD = "work/png/common.pkg/DATA/BGObj/bg13.webp"   # 2000x2000
NEBULA_NEW = "work/nebula_photo/h5/bg13_s_8000.png"       # 8000x8000
NEBULA_BOX = (560, 380, 480, 270)                 # x, y, w, h in the original's pixels
SHOT = (1920, 1080)


def src(path: str) -> Image.Image:
    return Image.open(os.path.join(ROOT, path))


def save(im: Image.Image, name: str, quality: int = 82) -> None:
    path = os.path.join(OUT, name)
    im.save(path, quality=quality, method=6)
    print(f"{name}  {im.size[0]}x{im.size[1]}  {os.path.getsize(path) // 1024} KB")


PNG = "work/png"                                  # the game's pictures as exported
OURS = ("work/ui_up2x/stills", "work/up2x")       # ours: the interface in x3, the rest in x2 or x3
PAIR = (1600, 900)
FLOOR = (11, 13, 22)


def find(root: str, name: str) -> Image.Image:
    """The first frame of <root>/<name>.<any picture extension>."""
    base = os.path.join(ROOT, root, name)
    files = [f for f in glob.glob(glob.escape(base) + ".*") if not f.endswith(".json")]
    files.sort(key=lambda f: not f.endswith(".webp"))
    if not files:
        raise FileNotFoundError(base)
    return Image.open(files[0]).convert("RGBA")


def pair(name: str) -> tuple[Image.Image, Image.Image]:
    for root in OURS:
        try:
            return find(PNG, name), find(root, name)
        except FileNotFoundError:
            continue
    raise FileNotFoundError(name)


def flat(im: Image.Image) -> Image.Image:
    bg = Image.new("RGBA", im.size, FLOOR + (255,))
    bg.alpha_composite(im)
    return bg.convert("RGB")


def crop_pair(out: str, name: str, box: tuple[int, int, int, int]) -> None:
    """The same part of one picture: the original enlarged, ours at about its own size."""
    old, new = pair(name)
    k = new.size[0] / old.size[0]
    x, y, w, h = box
    save(flat(old.crop((x, y, x + w, y + h))).resize(PAIR, Image.BICUBIC), out + "-before.webp")
    part = new.crop((round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)))
    save(flat(part).resize(PAIR, Image.LANCZOS), out + "-after.webp")


def grid_pair(out: str, names: list[str], cols: int, cell: int, boxes: dict | None = None) -> None:
    """Several pictures side by side, each fitted into a square cell."""
    rows = -(-len(names) // cols)
    sheets = [Image.new("RGB", PAIR, FLOOR), Image.new("RGB", PAIR, FLOOR)]
    gx, gy = PAIR[0] / cols, PAIR[1] / rows
    for i, name in enumerate(names):
        old, new = pair(name)
        if boxes and name in boxes:
            x, y, w, h = boxes[name]
            k = new.size[0] / old.size[0]
            old = old.crop((x, y, x + w, y + h))
            new = new.crop((round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)))
        f = min(cell / old.size[0], cell / old.size[1])
        size = (round(old.size[0] * f), round(old.size[1] * f))
        cx, cy = round(gx * (i % cols + 0.5)), round(gy * (i // cols + 0.5))
        at = (cx - size[0] // 2, cy - size[1] // 2)
        for sheet, im, how in ((sheets[0], old, Image.BICUBIC), (sheets[1], new, Image.LANCZOS)):
            sheet.paste(flat(im.resize(size, how)), at)
    save(sheets[0], out + "-before.webp")
    save(sheets[1], out + "-after.webp")


def frames(root: str, name: str) -> list[Image.Image]:
    base = os.path.join(ROOT, root, name)
    files = [f for f in glob.glob(glob.escape(base) + ".*") if not f.endswith(".json")]
    files.sort(key=lambda f: not f.endswith(".webp"))
    if not files:
        raise FileNotFoundError(base)
    return [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(files[0]))]


def has(name: str) -> bool:
    return bool(glob.glob(glob.escape(os.path.join(ROOT, PNG, name)) + ".*"))


def scene_pair(out: str, canvas: tuple[int, int], layers: list[tuple[str, int, int]], count: int,
               back: tuple[str, tuple[int, int, int, int]] | None = None) -> None:
    """An animated comparison: sprites of the game laid out on a canvas given in the original's pixels.

    Writes <out>-before.mp4 / <out>-after.mp4 (20 frames a second, as the game plays them) and the
    first frame of each as .webp.
    """
    f = PAIR[0] / canvas[0]
    for side, how in ((0, Image.BICUBIC), (1, Image.LANCZOS)):
        tag = ("before", "after")[side]
        if back:
            old, new = pair(back[0])
            im = (old, new)[side]
            k = im.size[0] / old.size[0]
            x, y, w, h = back[1]
            base = flat(im.crop((round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)))).resize(PAIR, how)
        else:
            base = Image.new("RGB", PAIR, FLOOR)
        base = base.convert("RGBA")
        drawn = []
        for name, x, y in layers:
            old = frames(PNG, name)
            fr = old if side == 0 else next(frames(r, name) for r in OURS if glob.glob(
                glob.escape(os.path.join(ROOT, r, name)) + ".*"))
            size = (round(old[0].size[0] * f), round(old[0].size[1] * f))
            drawn.append(([q.resize(size, how) for q in fr], (round(x * f), round(y * f))))
        path = os.path.join(OUT, f"{out}-{tag}.mp4")
        ff = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % PAIR, "-r", "20",
             "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21", "-preset", "slow",
             "-movflags", "+faststart", "-an", path], stdin=subprocess.PIPE)
        for t in range(count):
            sheet = base.copy()
            for fr, at in drawn:
                sheet.alpha_composite(fr[t % len(fr)], at)
            if t == 0:
                save(sheet.convert("RGB"), f"{out}-{tag}.webp")
            ff.stdin.write(sheet.convert("RGB").tobytes())
        ff.stdin.close()
        ff.wait()
        print(f"{out}-{tag}.mp4  {os.path.getsize(path) // 1024} KB")


def pairs() -> None:
    quest = {"PQI.pkg/DATA/PQI/Bank_06": (60, 10, 260, 292), "PQI.pkg/DATA/PQI/Build_00": (20, 60, 260, 292)}
    grid_pair("quest", list(quest), 2, 790, quest)

    # Ships redrawn frame by frame (the ranger hulls of the races); all loop in 100 frames.
    ships = ["PeopleR", "FeiR", "PelengR", "PeopleW", "terron1"]
    scene_pair("ships", (640, 360), [("ships.pkg/DATA/Ship/" + n, i * 128, 116) for i, n in enumerate(ships)], 100)

    ab = "arcade.pkg/DATA/"
    scene_pair("arcade", (800, 450), [
        (ab + "AB/2wall03", 70, 50), (ab + "AB/2wall03", 134, 50), (ab + "AB/2wall00", 198, 66),
        (ab + "AB/2wall04", 600, 340), (ab + "AB/2wall05", 664, 340),
        (ab + "ABClot/20_0", 540, 30), (ab + "ABClot/21_2", 90, 250),
        (ab + "ABItem/2_00", 290, 70), (ab + "ABItem/2_02", 420, 330), (ab + "ABItem/2_Ring", 250, 300),
        ("ships.pkg/DATA/Ship/PeopleR", 336, 150), ("ships.pkg/DATA/Ship/blazer1", 560, 170),
        (ab + "AB/EXPL0_F", 440, 60),
    ], 160, back=(ab + "AB/2BG00", (100, 150, 800, 450)))


RUNS = "work/site_shots/run"   # pictures of replayed tests: site/scripts/shots_loop.ps1


def run_rows(run: str) -> list[list[str]]:
    path = os.path.join(ROOT, RUNS, run, "index.tsv")
    return [line.split("\t") for line in open(path, encoding="utf-8-sig", errors="replace").read().splitlines()]


ORIG_RUN = "game_orig"   # the unmodified game from Steam in a 1366x768 window (shots_loop.ps1 -Always)
ORIG_AT = (3, 43)        # where the game's picture starts inside the captured window (border, title bar)
FRAME_K = 3840 / 1366    # screen pixels of the mod per pixel of the original game's frame


def shot_pair(out: str, test: str, name: str, box: tuple[int, int, int, int], orig: str,
              shift: tuple[float, float] = (0, 0), size: tuple[int, int] = SHOT) -> None:
    """One place of the game twice: the mod on a 3840x2160 screen (replay of a recorded test) and the
    unmodified game in a 1366x768 window, which shows the same frame; its picture is enlarged to match.

    box: x, y, w, h on the mod's screen. orig: picture of the original game's run. shift: how far the
    same thing sits in the original's frame, in its pixels, when the view was not in the same place.
    size: of the saved pictures; larger than SHOT for a place the page shows zoomed in."""
    x, y, w, h = box
    im = Image.open(os.path.join(ROOT, RUNS, test + "_mod", name)).convert("RGB").crop((x, y, x + w, y + h))
    save(im.resize(size, Image.LANCZOS), f"{out}-after.webp", 86)
    ox, oy = x / FRAME_K + ORIG_AT[0] + shift[0], y / FRAME_K + ORIG_AT[1] + shift[1]
    old = Image.open(os.path.join(ROOT, RUNS, ORIG_RUN, orig)).convert("RGB")
    old = old.resize(size, Image.BICUBIC, box=(ox, oy, ox + w / FRAME_K, oy + h / FRAME_K))
    save(old, f"{out}-before.webp", 86)


def shots() -> None:
    shot_pair("g-equip", "shop", "008.png", (640, 300, 1920, 1080), "136.png")
    shot_pair("g-goods", "shop", "011.png", (760, 260, 1920, 1080), "132.png")
    shot_pair("g-ship", "shop", "015.png", (900, 300, 1920, 1080), "153.png")
    shot_pair("g-gov", "shop", "019.png", (1800, 420, 1920, 1080), "130.png")
    shot_pair("g-hangar", "shop", "024.png", (1000, 200, 1920, 1080), "147.png")
    shot_pair("g-planet", "shop", "004.png", (0, 0, 3616, 2034), "121.png", size=(3616, 2034))
    shot_pair("g-space", "space", "010.png", (1100, 1340, 1280, 720), "306.png", (44, -226))
    # the ship under the Earth: no nebula in the view, which the mod draws larger and elsewhere
    shot_pair("g-flight", "space", "009.png", (498, 548, 1920, 1080), "306.png", (47, 14))
    shot_pair("g-galaxy", "space", "023.png", (700, 60, 2560, 1440), "325.png")


UI = "work/ui_up2x/stills/"   # the game's interface pictures redrawn by the mod, three times the original


def nine(folder: str, prefix: str) -> Image.Image:
    """One picture out of the nine pieces of a stretchable window of the game."""
    get = lambda part: src(f"{UI}{folder}/2{prefix}{part}.png").convert("RGBA")
    tl, top, tr = get("TopLeft"), get("Top"), get("TopRight")
    left, mid, right = get("Left"), get("Texture"), get("Right")
    bl, bottom, br = get("BottomLeft"), get("Bottom"), get("BottomRight")
    out = Image.new("RGBA", (tl.width + mid.width + tr.width, tl.height + mid.height + bl.height))
    y = 0
    for row in ((tl, top, tr), (left, mid, right), (bl, bottom, br)):
        x = 0
        for piece in row:
            out.paste(piece, (x, y))
            x += piece.width
        y += row[0].height
    print("  nine", prefix, out.size, "slices", tl.height, tr.width, bl.height, tl.width)
    return out


GEN = "work/site_gen/"   # answers of the picture generator (site/scripts/gen_ui.mjs)


def unkey(im: Image.Image) -> Image.Image:
    """Magenta and green of a generated sheet become transparent."""
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, _ = px[x, y]
            if (r > 150 and b > 150 and g < 110 and abs(r - b) < 90) or (g > 170 and r < 120 and b < 120):
                px[x, y] = (0, 0, 0, 0)
    return im


def slabs() -> None:
    """Buttons: the slabs of the game's settings window ("Space", "Planet"), normal and pressed.
    "Space" is rounded at the left and slanted like a backslash at the right. Buttons that stand side by
    side need the same slant on both sides of the gap, so the left end with that slant is made from the
    rounded end by a shear (the light stays on top, as a turn or a flip would not leave it)."""
    for state in ("N", "D"):
        space = src(f"{UI}forms.pkg/DATA/FormOptions2/2Space{state}.png").convert("RGBA")    # round left, slanted right
        planet = src(f"{UI}forms.pkg/DATA/FormOptions2/2Planet{state}.png").convert("RGBA")  # slanted left, round right
        w, h = space.size
        alpha = space.getchannel("A")
        edge = lambda y: max(x for x in range(w) if alpha.getpixel((x, y)) > 128)
        k = (edge(h - 40) - edge(40)) / (h - 80)          # how far the slanted end runs per pixel down
        back = space.transform((w, h), Image.AFFINE, (1, -k, 0, 0, 1, 0), Image.BICUBIC)   # its left end, slanted
        fore = planet.transform((w, h), Image.AFFINE, (1, k, 0, 0, 1, 0), Image.BICUBIC)   # its right end, slanted the other way
        # Left half of one, right half of another, faded into each other over the plain middle.
        ramp = Image.linear_gradient("L").rotate(90, expand=True).resize((120, h))
        mask = Image.new("L", (w, h), 0)
        mask.paste(255, (w // 2 + 60, 0, w, h))
        mask.paste(ramp, (w // 2 - 60, 0))
        join = lambda left, right: Image.composite(right, left, mask)
        tail = "" if state == "N" else "-d"
        # p: round both ends; r: slanted right; l: slanted left; lr: both, parallel; t: trapezoid; f: slanted right the other way.
        for im, name in ((join(space, planet), "p"), (space, "r"), (join(back, planet), "l"),
                         (join(back, space), "lr"), (join(planet, space), "t"), (join(space, fore), "f"),
                         (join(back, fore), "v")):       # v: wider at the top
            save(im, f"ui-slab-{name}{tail}.webp", 92)


def gen_frame(answer: str, out: str, filled: bool) -> None:
    """A generated window frame: with a hole (for the carousel) and, if asked, with the game's screen
    colour in place of the hole (for text)."""
    im = src(GEN + answer).convert("RGBA")
    tile = src(UI + "forms.pkg/DATA/FormMessageBox/2WinTexture.png").convert("RGB").resize((1, 1), Image.BOX)
    screen = tile.getpixel((0, 0))
    hole, fill = im.copy(), im.copy()
    ph, pf, px = hole.load(), fill.load(), im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, _ = px[x, y]
            green = max(0.0, min(1.0, (g - max(r, b) - 40) / 120))      # the margin
            pink = max(0.0, min(1.0, (min(r, b) - g - 40) / 120))       # the screen
            if green > 0:
                k = 1 - green
                ph[x, y] = pf[x, y] = (round(r * k), round(max(r, b) * k), round(b * k), round(255 * k))
            elif pink > 0:
                k = 1 - pink
                ph[x, y] = (round(g * k), g, round(g * k), round(255 * k))
                pf[x, y] = tuple(round(g * k + c * pink) for c in screen) + (255,)
    box = hole.getchannel("A").point(lambda a: 255 if a > 128 else 0).getbbox()
    print("  frame box", box, "screen", screen)
    save(hole.crop(box), out + ".webp", 92)
    if filled:
        save(fill.crop(box), out + "-fill.webp", 92)


def clear_corners(im: Image.Image) -> Image.Image:
    """The settings tag is drawn on black: the black outside its outline becomes transparent."""
    from PIL import ImageDraw
    key = (255, 0, 255, 0)
    for xy in ((0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)):
        if im.getpixel(xy) != key:
            ImageDraw.floodfill(im, xy, key, thresh=40)
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y] == key:
                px[x, y] = (0, 0, 0, 0)
    return im


def ui_kit() -> None:
    """Window frames, buttons and panels of the site: the mod's own pictures of the game's interface."""
    save(nine("forms.pkg/DATA/FormNote", "Tips"), "ui-tips.webp", 92)
    save(nine("forms.pkg/DATA/FormNote", "Simple"), "ui-simple.webp", 92)
    slabs()
    gen_frame("frame1.png", "ui-frame", True)          # the massive one: text windows
    gen_frame("frame_slim1.png", "ui-slim", False)
    gen_frame("frame_release3.png", "ui-frame2", True)      # the "Version and plans" block: a slim tube with collars     # the slim one: around the carousel
    for name, out in (("forms.pkg/DATA/FormOptions2/2PageN", "ui-tag"),
                      ("forms.pkg/DATA/FormOptions2/2PageA", "ui-tag-a"),
                      ("common.pkg/DATA/Msg/2TipsN", "ui-tips-icon"), ("forms.pkg/DATA/FormMessageBox/2Info", "ui-info")):
        im = src(UI + name + ".png").convert("RGBA")
        if out.startswith("ui-tag"):
            im = clear_corners(im)
        print(" ", out, im.size)
        save(im, out + ".webp", 92)
    # The Gaalian of the government screen speaks the note about AI tools: head and shoulders.
    gaal = src("work/up2x/locations.pkg/DATA/Govhd/GaalGov0.png").convert("RGBA").crop((150, 0, 1030, 1050))
    save(gaal.resize((440, 525), Image.LANCZOS), "ui-gaal.webp", 90)
    # The bottom panel of the game: its two ends and a piece of the tube between them to repeat.
    bar = src(UI + "common.pkg/DATA/PanelMain2/2BG.png").convert("RGBA")
    # the footer: only the long tube of the bottom panel, where the game writes its messages (its
    # ends are rounded by the page; the panel's blocks with buttons at both sides are not used)
    save(bar.crop((600, 151, 616, bar.height)), "ui-tube.webp", 92)


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    if "--ui" in sys.argv:
        ui_kit()
        return
    if "--sky" in sys.argv:
        sky()
        return
    if "--logo" in sys.argv:
        logo()
        return
    if "--share" in sys.argv:
        share()
        return
    shots()
    if '--shots' in sys.argv:
        return
    pairs()
    ui_kit()

    save(src(MENU_NEW).convert("RGB").resize(SHOT, Image.LANCZOS), "menu-after.webp")

    # The game stretches the original nebula about four times on a 4K screen.
    x, y, w, h = NEBULA_BOX
    old = src(NEBULA_OLD).convert("RGB").crop((x, y, x + w, y + h))
    save(old.resize(SHOT, Image.BICUBIC), "nebula-before.webp")
    new = src(NEBULA_NEW).convert("RGB")
    k = new.size[0] // 2000
    save(new.crop((x * k, y * k, (x + w) * k, (y + h) * k)), "nebula-after.webp")

    sky()

    logo()


def sky() -> None:
    """The page's background: the nebula of space as the game has it, its gas and its stars apart
    (tools/nebula_photo), so that the page moves them at different paces while it scrolls."""
    Image.MAX_IMAGE_PIXELS = None
    gas = src(NEBULA_NEW.replace("_s_8000", "_gas_8000")).convert("RGB")
    save(gas.resize((4000, 4000), Image.LANCZOS), "sky-gas.webp", 88)
    stars = src(NEBULA_NEW.replace(".png", "_stars.png")).convert("RGB").resize((4000, 4000), Image.LANCZOS)
    # kept as light on black (the page lays it over the gas as light: mix-blend-mode screen); the faint
    # haze about the stars is dropped, it is noise; brighter, since shrinking dims the points
    r, g, b = stars.split()
    keep = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v >= 14 else 0)
    stars = Image.composite(stars.point(lambda v: min(255, int(v * 1.8))), Image.new("RGB", stars.size), keep)
    save(stars, "sky-stars.webp", 75)


def logo() -> None:
    """The main menu's logo and subtitle with their lights apart (tools/uhd_menu_art.py); the page
    makes the lights live as the game's shader does (glow.js)."""
    art = "work/menu_art/out/"
    for name, out, width in (("Logo", "logo", 1800), ("LogoGlow", "logo-glow", 1200),
                             ("Sub", "sub", 1200), ("SubGlow", "sub-glow", 1200)):
        im = src(art + name + ".png").convert("RGBa")
        im = im.resize((width, round(im.size[1] * width / im.size[0])), Image.LANCZOS).convert("RGBA")
        print(out, im.size)
        save(im, out + ".webp", 90)


def share() -> None:
    """What other sites show of the page: the picture of a link (og.jpg, 1200x630: the page's sky, the
    logo and the subtitle with their lights) and the tab's icon (the mod's icon, work/icon/out)."""
    w, h = 1200, 630
    gas = src("site/public/assets/sky-gas.webp").convert("RGB")
    stars = src("site/public/assets/sky-stars.webp").convert("RGB")
    # the part of the sky the top of the page shows
    box = (700, 640, 700 + 2400, 640 + 1260)
    card = ImageChops.screen(gas.crop(box), stars.crop(box)).resize((w, h), Image.LANCZOS)
    card = card.point(lambda v: int(v * 0.8)).convert("RGBA")

    def lay(name: str, width: int, top: int, alpha: float = 1.0) -> None:
        im = src(f"site/public/assets/{name}.webp").convert("RGBA")
        im = im.resize((width, round(im.size[1] * width / im.size[0])), Image.LANCZOS)
        if alpha < 1:
            im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        card.alpha_composite(im, ((w - width) // 2, top))

    lay("logo-glow", 1100, 30, 0.7)
    lay("logo", 1100, 30)
    lay("sub-glow", 760, 420, 0.7)
    lay("sub", 760, 420)
    card.convert("RGB").save(os.path.join(ROOT, OUT, "og.jpg"), quality=88, optimize=True)
    # the mod's icon (tools/icon): the sign alone for the tab, the square with its sky for a phone's screen
    src("work/icon/out/favicon_32.png").save(os.path.join(ROOT, OUT, "icon-32.png"), optimize=True)
    square = src("work/icon/out/avatar_1024.png").convert("RGB").resize((180, 180), Image.LANCZOS)
    square.save(os.path.join(ROOT, OUT, "icon-180.png"), optimize=True)
    print("og.jpg", os.path.getsize(os.path.join(ROOT, OUT, "og.jpg")) // 1024, "KB")


if __name__ == "__main__":
    main()
