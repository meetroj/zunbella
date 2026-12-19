"""Procedural PBR textures (tileable where they repeat). Nothing is copied from the photo."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

rng = np.random.default_rng(7)
img = lambda a: Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def normal(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.dstack([-dx, dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return img(n * 127.5 + 127.5)


def noise(n, cells):
    """Tileable value noise."""
    g = rng.random((cells, cells)); x = np.arange(n) * cells / n
    i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); j = (i + 1) % cells
    a = g[i][:, i] * (1 - f) + g[i][:, j] * f
    b = g[j][:, i] * (1 - f) + g[j][:, j] * f
    return a * (1 - f[:, None]) + b * f[:, None]


def leather(n=512, cells=46):
    """Voronoi pebble grain: colour, normal and occlusion/roughness/metal maps."""
    p = (np.stack(np.meshgrid(np.arange(cells), np.arange(cells)), -1) + rng.random((cells, cells, 2))) / cells
    y, x = np.mgrid[:n, :n] / n; ci, cj = (y * cells).astype(int), (x * cells).astype(int); d = []
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = p[(ci + a) % cells, (cj + b) % cells]
            dx = q[..., 0] - x; dy = q[..., 1] - y; dx -= np.round(dx); dy -= np.round(dy); d.append(np.hypot(dx, dy))
    d = np.sort(np.stack(d), 0); h = np.clip((d[1] - d[0]) * cells * 2.2, 0, 1) ** .6
    v = .94 + .03 * noise(n, 6) + .03 * h
    rough = 150 + 40 * (1 - h) + 12 * noise(n, 24)
    return (img(np.dstack([v * 255, v * 253, v * 250])), normal(h, .55),
            img(np.dstack([np.full_like(h, 255), rough, np.zeros_like(h)])))


def tread(w=512, h=256):
    """Tyre tread: u runs round the tyre, v across it."""
    y, x = np.mgrid[:h, :w].astype(float); y /= h; x /= w
    H = np.ones((h, w)); s = abs(y - .5) * 2
    for c in (.22, .62): H[abs(s - c) < .045] = 0
    H[(s > .66) & (((x * 8 + s * .6) % 1) < .16)] = 0
    H[(s < .58) & (s > .27) & (((x * 8 + s * 1.1 + (y > .5) * .5) % 1) < .09)] = .2
    H = np.asarray(img(H * 255).filter(ImageFilter.GaussianBlur(1.6)), float) / 255
    return normal(H, 2.2), img(np.dstack([60 + 195 * H] * 3))


def lattice(n=256):
    """Diamond intake mesh."""
    y, x = np.mgrid[:n, :n] / n
    d = np.minimum(abs(((x + y) % 1) - .5), abs(((x - y) % 1) - .5)); h = np.clip(1 - d / .13, 0, 1) ** .5
    c = 5 + 62 * h
    return img(np.dstack([c, c, c * 1.02])), normal(h, 4.)


def feather(n=256):
    return normal(noise(n, 22) * .6 + noise(n, 9) * .4, 5.)


def font(sz, names=('georgiab.ttf', 'timesbd.ttf', 'DejaVuSerif-Bold.ttf')):
    for f in names:
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default(sz)


def monogram(n=512):
    """Two interlocked Rs, offset diagonally, with a thin gap where they cross."""
    f = font(int(n * .80), ('timesbd.ttf', 'georgiab.ttf', 'DejaVuSerif-Bold.ttf'))
    def letter(x, y, g=0):
        m = Image.new('L', (n, n)); ImageDraw.Draw(m).text((n / 2, n * y), 'R', 255, f, anchor='mm', stroke_width=g)
        m = m.resize((int(n * .70), n)); o = Image.new('L', (n, n)); o.paste(m, (int(n * (x - .35)), 0)); return np.asarray(o)
    a, b, gap = letter(.40, .46), letter(.61, .54), letter(.61, .54, 4)
    m = np.maximum(np.where(gap > 90, 0, a), b)
    return Image.fromarray(np.dstack([np.full((n, n, 3), 236, 'uint8'), m]), 'RGBA')


def plaque(w=96, h=512):
    """Vertical fender badge: bright plate with engraved marks."""
    im = Image.new('RGB', (w, h), (226, 222, 216)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((12, 12, w - 13, h - 13), 14, outline=(70, 66, 62), width=6); f = font(52)
    for i, c in enumerate('SILVER'): d.text((w / 2, 60 + i * 78), c, (48, 45, 43), f, anchor='mm')
    return im


def dash(w=512, h=80):
    im = Image.new('RGB', (w, h), (6, 7, 9)); d = ImageDraw.Draw(im)
    for x in (70, 160):
        d.ellipse((x - 32, 8, x + 32, 72), outline=(210, 214, 220), width=3); d.line((x, 40, x + 18, 22), (255, 150, 70), 3)
    d.rounded_rectangle((270, 8, 490, 72), 6, fill=(24, 42, 62))
    d.line([(280, 60), (340, 42), (400, 50), (480, 20)], (120, 190, 235), 3)
    return im


def taillight(n=256):
    y, x = np.mgrid[:n, :n]; h = (np.sin(x * np.pi / 16) * np.sin(y * np.pi / 16)) ** 2
    return img(np.dstack([120 + 120 * h, 4 + 12 * h, 6 + 12 * h])), normal(h, 1.2)


def wordmark(text, w=1024, h=128, gap=.5, sx=1.35):
    """Widely spaced block capitals with a transparent background."""
    f = font(int(h * .92), ('arialbd.ttf', 'DejaVuSans-Bold.ttf')); m = Image.new('L', (w, h)); d = ImageDraw.Draw(m)
    for i, c in enumerate(text):
        g = Image.new('L', (h * 2, h)); ImageDraw.Draw(g).text((h, h / 2), c, 255, f, anchor='mm'); g = g.resize((int(h * 2 * sx), h)); cx = int((i + .5) * w / len(text)); m.paste(255, (cx - g.width // 2, 0), g)
    return Image.fromarray(np.dstack([np.full((h, w, 3), 240, 'uint8'), np.asarray(m)]), 'RGBA')


def oval(w=256, h=128):
    """Green oval maker's badge."""
    im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im); d.ellipse((2, 2, w - 3, h - 3), fill=(205, 214, 205, 255)); d.ellipse((12, 12, w - 13, h - 13), fill=(16, 84, 58, 255))
    f = font(40, ('arialbd.ttf', 'DejaVuSans-Bold.ttf')); d.text((w / 2, h * .36), 'LAND', (226, 232, 226, 255), f, anchor='mm'); d.text((w / 2, h * .66), 'ROVER', (226, 232, 226, 255), f, anchor='mm'); return im


def vent(n=256):
    """Irregular perforated vent mesh, light web over dark holes."""
    c = 14; p = (np.stack(np.meshgrid(np.arange(c), np.arange(c)), -1) + .5 + .5 * (rng.random((c, c, 2)) - .5)) / c; y, x = np.mgrid[:n, :n] / n; ci, cj = (y * c).astype(int), (x * c).astype(int); d = []
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = p[(ci + a) % c, (cj + b) % c]; dx = q[..., 0] - x; dy = q[..., 1] - y; dx -= np.round(dx); dy -= np.round(dy); d.append(np.hypot(dx, dy))
    d = np.sort(np.stack(d), 0); h = np.clip(1.25 - (d[1] - d[0]) * c * 2.4, 0, 1); return img(np.dstack([8 + 100 * h, 8 + 102 * h, 10 + 104 * h])), normal(h, 2.5)


def shield(n=256):
    """Black-and-gold shield badge with a simple bull-like mark."""
    im = Image.new('RGBA', (n, n)); d = ImageDraw.Draw(im); k = n / 256
    def form(g): return [(x * k, y * k) for x, y in ((20 + g, 22 + g), (70, 12 + g), (128, 8 + g), (186, 12 + g), (236 - g, 22 + g), (232 - g, 110), (208 - g, 176 - g / 2), (170, 222 - g), (128, 248 - g), (86, 222 - g), (48 + g, 176 - g / 2), (24 + g, 110))]
    gold = (244, 188, 22, 255); d.polygon(form(0), fill=gold); d.polygon(form(12), fill=(10, 10, 11, 255))
    d.polygon([(x * k, y * k) for x, y in ((70, 120), (92, 92), (134, 84), (160, 70), (186, 78), (176, 92), (190, 104), (172, 116), (166, 150), (178, 190), (160, 192), (146, 154), (116, 152), (106, 194), (88, 190), (94, 150), (76, 140), (60, 160), (56, 146))], fill=gold); return im


def gauges(w=512, h=160):
    """Yellow instrument display."""
    im = Image.new('RGB', (w, h), (6, 6, 7)); d = ImageDraw.Draw(im); y = (250, 190, 20)
    d.ellipse((190, 14, 322, 146), outline=y, width=8); d.ellipse((214, 38, 298, 122), outline=(235, 235, 235), width=5); d.line((256, 80, 292, 44), (255, 90, 40), 5)
    for x0, x1 in ((30, 160), (352, 482)):
        d.rounded_rectangle((x0, 26, x1, 134), 16, outline=y, width=6)
        for j in range(4): d.line((x0 + 18, 48 + j * 22, x1 - 18 - 14 * j, 48 + j * 22), y, 7)
    return im


def lettering(lines, w, h, fill=.8):
    """White bold capitals, one row per line, each squeezed or stretched to a tidy block."""
    m = Image.new('L', (w, h)); n = len(lines); row = h / n
    for i, t in enumerate(lines):
        f = font(int(row), ('arialbd.ttf', 'DejaVuSans-Bold.ttf')); b = f.getbbox(t); g = Image.new('L', (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(g).text((-b[0], -b[1]), t, 255, f)
        tall = int(row * fill); wide = min(w, int(g.width * tall / g.height)); m.paste(g.resize((wide, tall), Image.LANCZOS), (0 if n > 1 else (w - wide) // 2, int(i * row + (row - tall) / 2)))
    return Image.fromarray(np.dstack([np.full((h, w, 3), 240, 'uint8'), np.asarray(m)]), 'RGBA')


def peaks(w=512, h=256):
    """Bonnet graphic: ridge line over the initials."""
    m = Image.new('L', (w, h)); d = ImageDraw.Draw(m); d.polygon([(10, 150), (120, 60), (170, 100), (256, 14), (340, 96), (392, 58), (502, 150), (400, 108), (345, 132), (256, 62), (168, 134), (122, 108)], fill=255)
    d.text((w / 2, 204), 'ZN  4X4', 255, font(72, ('arialbd.ttf', 'DejaVuSans-Bold.ttf')), anchor='mm'); return Image.fromarray(np.dstack([np.full((h, w, 3), 240, 'uint8'), np.asarray(m)]), 'RGBA')


def moulded_plastic(n=512):
    """Spark-eroded ABS: fine even grain, faint flow marks, fingerprints of extra shine."""
    g = noise(n, 190) * .55 + noise(n, 110) * .45; flow = noise(n, 7); v = .93 + .05 * flow + .03 * (g - .5); rough = 205 + 34 * (g - .5) - 46 * np.clip(noise(n, 5) - .62, 0, 1) * 2
    return img(np.dstack([v * 255] * 3)), normal(g, 1.5), img(np.dstack([np.full((n, n), 255.), rough, np.zeros((n, n))]))


def dusty_rubber(n=512, dust=1.):
    """Tyre rubber: coarse mould skin with dry trail dust caught in it."""
    g = noise(n, 128) * .6 + noise(n, 48) * .4; d = np.clip(noise(n, 9) * .6 + noise(n, 30) * .4 - .46, 0, 1) * 1.1 * dust; c = .86 + .06 * (g - .5); rough = 208 + 30 * d + 22 * (g - .5)
    return img(np.dstack([(c + d * k) * 255 for k in (.34, .31, .26)])), normal(g, 1.7), img(np.dstack([np.full((n, n), 255.), np.clip(rough, 0, 255), np.zeros((n, n))]))


def placard(lines, icon=True, n=512):
    """Small stacked print, left-aligned, with an optional arrow flag above."""
    rows = len(lines) + (1.2 if icon else 0); h = n if icon else int(n * .35); m = Image.new('L', (n, h)); d = ImageDraw.Draw(m); row = h / rows; y = 0.
    if icon: d.polygon([(6, 8), (n * .19, row * .62), (6, row * 1.02)], fill=255); d.line((n * .26, row * .62, n * .62, row * .62), 255, 7); y = row * 1.2
    for t in lines:
        f = font(int(row * .62), ('arialbd.ttf', 'DejaVuSans-Bold.ttf')); w = d.textlength(t, font=f); f = font(int(row * .62 * min(1, (n - 12) / w)), ('arialbd.ttf', 'DejaVuSans-Bold.ttf')); d.text((4, y + row / 2), t, 255, f, anchor='lm'); y += row
    return Image.fromarray(np.dstack([np.full((h, n, 3), 240, 'uint8'), np.asarray(m)]), 'RGBA')


def carbon(n=512, tows=16):
    """2x2 twill carbon weave: colour, normal and roughness follow the fibre direction of each tow."""
    y, x = np.mgrid[:n, :n] * tows / n; i, j = x.astype(int), y.astype(int); warp = ((i + j) % 4) < 2; u, v = np.where(warp, x % 1, y % 1) - .5, np.where(warp, y, x); crown = np.cos(u * np.pi) ** .6
    fibre = .5 + .5 * np.sin(u * 2 * np.pi * 7); run = np.where(warp, (j + i) % 4, (i + j) % 4 - 2) + v % 1; arch_ = np.sin(np.clip(run / 2, 0, 1) * np.pi) ** .5; h = crown * .6 + arch_ * .5 + fibre * .05
    c = np.where(warp, 74, 34) * (.55 + .45 * crown) * (.72 + .28 * arch_) + 5 * fibre; return img(np.dstack([c, c, c * 1.03])), normal(np.asarray(img(h * 200).filter(ImageFilter.GaussianBlur(.8)), float) / 200, 1.1)


def flakes(n=512):
    """Metallic paint flake: tiny random facets."""
    g = np.random.default_rng(3).random((n, n)); g = np.asarray(img(g * 255).filter(ImageFilter.GaussianBlur(.7)), float) / 255; return normal(g, 1.2)


def drilled_disc(w=1024, h=128):
    """Brake disc face, unrolled: brushed rings with staggered drilled holes."""
    y, x = np.mgrid[:h, :w].astype(float); c = 168 + 26 * np.random.default_rng(5).random((h, 1)) + 10 * np.sin(x * 2 * np.pi * 6 / w)
    for k, fy in enumerate((.30, .50, .70, .88)):
        step = w / 32; dx = (x + step * k * .37) % step - step / 2; c = np.where(np.hypot(dx / (7.5 - k), (y - fy * h) / 8.5) < 1, 18, c)
    c[y < h * .14] = 92; return img(np.dstack([c, c, c * 1.01]))


def brushed(n=512):
    """Satin-brushed aluminium: long fine scratches along u."""
    g = np.random.default_rng(11).random((n, n)); k = np.fft.fft(g, axis=1); k[:, 14:-13] = 0; g = np.real(np.fft.ifft(k, axis=1)); g = (g - g.min()) / np.ptp(g); fine = np.random.default_rng(12).random((n, 1))
    h = .65 * g + .35 * fine; return img(np.dstack([218 + 30 * (h - .5)] * 3)), normal(h, .9), img(np.dstack([np.full((n, n), 255.), 190 + 70 * (h - .5), np.full((n, n), 255.)]))
