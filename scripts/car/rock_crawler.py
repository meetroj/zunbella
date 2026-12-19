"""Builds the toy rock crawler as GLB.  Run:  py -3.12 scripts/car/rock_crawler.py   (needs numpy, scipy, pillow)
Same conventions as luxury_suv.py: metres before the 1:24 export scale, x forward from the front axle, y to the left, z up.
Body shape, decals and finish follow the photo of the real toy; the underside and interior follow the 360-degree sheet.
The empty node `SmokeOutlet` marks where the viewer starts the smoke; `SmokeButton` is the switch on the module."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from meshkit import *
from luxury_suv import seat
import textures as T

WB, WR, WZ, WY, TW = -3.45, .615, .615, 1.045, .30   # rear axle x, tyre radius, axle height, wheel centre y, half tyre width
UP, FWD, AFT, OUT, IN = (0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)
B, G, K, M = 'Body', 'gloss_black', 'body_black', 'matte_black'
ball = lambda c, r: softbox((2 * r,) * 3, r * .999, c, 3)


GRAIN = 6.


def grain(m): m.uv = m.uv * GRAIN; return m


def pipe(pts, r=.034):
    """Welded tube run: straight lengths with a ball at every bend."""
    q = A(pts); return join([grain(tube([a, b], r, k=3)) for a, b in zip(q[:-1], q[1:])] + [ball(p, r) for p in q])


def rod(a, b, r, k=4): return grain(tube([a, b], r, k=k))


def sheet(q, thick=.022, r=.008, **k):
    """Flat folded-metal plate from a planar 3D polygon (first three corners set the plane)."""
    q = A(q); o = q[0]; e = unit(q[1] - q[0]); n = unit(np.cross(e, q[2] - q[0])); f = np.cross(n, e); out = k.pop('out', n); holes = k.pop('holes', ())
    flat = lambda w: np.c_[(A(w) - o) @ e, (A(w) - o) @ f]; return panel(lambda p: o + p[:, :1] * e + p[:, 1:] * f, rnd(flat(q), k.pop('corner', .02)), [flat(h) for h in holes], r=r, thick=thick, h=k.pop('h', .10), out=out, uv=GRAIN, **k)


def bolt(c, out, r=.020):
    """Cross-head screw."""
    c, out = A(c), unit(A(out)); e = unit(np.cross(out, [.3, .2, .9])); g = np.cross(e, out); return lathe([(.0005, .004), (r * .30, .004), (r * .36, .010), (r * .75, .009), (r, .003), (r, -.006)], 14, 25).map(lambda v: c + v[:, 1:2] * out + v[:, :1] * e + v[:, 2:] * g)


def materials(s):
    s.tex['leather_color'], s.tex['leather_normal'], s.tex['leather_orm'] = T.leather(); s.tex['abs_color'], s.tex['abs_normal'], s.tex['abs_orm'] = T.moulded_plastic(); s.tex['rubber_color'], s.tex['rubber_normal'], s.tex['rubber_orm'] = T.dusty_rubber()
    s.tex.update(zn=T.lettering(['ZN'], 512, 256, .98), notes=T.placard(['ROCK CRAWLER', 'SMOKE EFFECT', '4X4 OFF ROAD']), strapline=T.lettering(['ZUNBELLA  ROCK  CRAWLER'], 768, 48, .9), peaks=T.peaks(), roofmark=T.placard(['ZUNBELLA', 'ROCK CRAWLER'], icon=False))
    img = lambda k: {'index': k}; two = {'doubleSided': True}; ink = dict(alphaMode='MASK', alphaCutoff=.5, emissiveFactor=[.16, .16, .16])
    def mould(c, rough, bump, kind='abs', metal=0., **k): return pbr(c, metal, rough, {'baseColorTexture': img(kind + '_color'), 'metallicRoughnessTexture': img(kind + '_orm')}, normalTexture={'index': kind + '_normal', 'scale': bump}, **k)
    s.mats.update(
        body_black=mould(rgb(46, 46, 49), .52, .36, **two), gloss_black=mould(rgb(36, 36, 39), .38, .22, **two), satin_black=mould(rgb(44, 44, 46), .60, .36, **two), module_grey=mould(rgb(92, 92, 94), .66, .55, **two), matte_black=pbr(rgb(16, 16, 17), 0, .85, **two),
        rubber=mould(rgb(50, 50, 51), 1., .55, 'rubber'), lug=mould(rgb(54, 54, 55), .94, .70, 'rubber'),
        gunmetal=pbr(rgb(112, 112, 116), .75, .38), silver=pbr(rgb(190, 190, 194), .9, .32), chrome=pbr([.90, .89, .87, 1], 1, .14), spring=pbr(rgb(226, 224, 220), .85, .26), spring_dark=pbr(rgb(120, 120, 122), .85, .30), lime=pbr(rgb(176, 222, 24), 0, .40, emissiveFactor=[.06, .10, .0]),
        leather=pbr(rgb(46, 46, 49), 0, 1, {'baseColorTexture': img('leather_color'), 'metallicRoughnessTexture': img('leather_orm')}, normalTexture={'index': 'leather_normal', 'scale': .5}, **two), leather_seam=pbr(rgb(176, 222, 24), 0, .7),
        led_green=pbr(rgb(190, 255, 170), 0, .2, emissiveFactor=[.35, 1., .40]), glow_green=pbr(rgb(16, 70, 18), 0, .35, emissiveFactor=[.004, .11, .008], **two), lamp_red=pbr(rgb(150, 16, 14), 0, .14, emissiveFactor=[.10, .004, .004], **coat(.03)),
        **{k: pbr([1, 1, 1, 1], 0, .42, {'baseColorTexture': img(k)}, **ink) for k in ('zn', 'notes', 'strapline', 'peaks', 'roofmark')})


# ---------------------------------------------------------------- tube frame and panels
BELT, A0, A1, R1 = 1.612, (-1.020, .632, 1.630), (-1.470, .500, 2.085), (-2.400, .512, 2.075)
deck = lambda x: 2.075 + (x + 2.40) * .112                               # module deck, falling slightly to the rear


def cage(s):
    C = 'Cage'; T1, T2, T3, T4 = (-3.150, .470, deck(-3.150)), (-3.285, .455, 1.800), (-3.110, .500, 1.620), (-2.630, .625, 1.520)
    both(s, K, C, pipe([A0, A1, R1, T1, (-3.245, .460, 1.925), T2, (-3.235, .475, 1.695), T3, T4], .034), pipe([R1, (-2.120, .672, 1.625)], .032), pipe([T2, (-2.460, .512, 1.945)], .024), pipe([(-3.080, .475, deck(-3.08)), (-2.600, .615, 1.560)], .024), pipe([(-2.760, .488, deck(-2.76)), (-2.900, .470, 1.865)], .018),
         pipe([(-1.130, .395, 1.640), (-1.490, .345, 2.070)], .022), pipe([A0, (-1.60, .684, 1.625), (-2.120, .672, 1.625), (-2.625, .640, 1.612)], .027), pipe([(-2.625, .652, 1.600), (-2.290, .708, 1.200), (-2.065, .720, .945)], .027))
    for q in (A0, A1, R1, T1, T2, T3): q = A(q); s.add(C, K, pipe([q * [1, -1, 1], q], .030))
    # nose frame under the bonnet
    both(s, K, C, pipe([(-1.060, .664, 1.255), (-.560, .585, 1.335), (-.100, .500, 1.405), (.110, .455, 1.500)], .027), pipe([(-.905, .560, .870), (-.580, .515, 1.060), (-.280, .470, 1.260), (-.100, .500, 1.405)], .025), pipe([(-.610, .590, 1.590), (-.655, .588, 1.440), (-.760, .575, 1.190), (-.880, .560, .900)], .022), pipe([(-2.065, .715, .945), (-2.440, .560, .960), (-2.760, .480, 1.180), (-2.900, .480, 1.600)], .024))
    s.add(C, K, pipe([(.110, -.455, 1.500), (.110, .455, 1.500)], .027), pipe([(-.10, -.50, 1.405), (-.10, .50, 1.405)], .022))
    # roof skin with turned-up edges and print
    rz = lambda x: 2.112 - (x + 1.47) * .010; roof_ = [(-1.455, -.430), (-1.515, -.500), (-2.370, -.505), (-2.370, .505), (-1.515, .500), (-1.455, .430)]; s.add(C, G, panel(lambda p: np.c_[p, rz(p[:, 0]) + .010 * ease((np.abs(p[:, 1]) - .40) / .07)], A(roof_), r=.010, h=.06, thick=.034, out=UP, uv=GRAIN))
    s.add(C, K, *[softbox((.70, .018, .010), .0045, (-1.93, y, rz(-1.93) + .001), 2) for y in (-.30, .30)]); s.add(C, 'roofmark', decal((-1.640, 0, rz(-1.64) + .0015), (0, 1, 0), (-1, 0, 0), .46, .16)); s.add(C, 'zn', decal((-1.900, 0, rz(-1.9) + .0015), (0, 1, 0), (-1, 0, 0), .40, .20))
    for x in (-1.56, -2.32): both(s, 'silver', C, bolt((x, .45, rz(x) + .006), UP, .016))
    both(s, 'lamp_red', C, softbox((.040, .100, .060), .019, (-3.318, .340, 1.800), 4)); both(s, K, C, softbox((.035, .130, .085), .015, (-3.298, .340, 1.800), 3))


def print_on(S, x, z, w, h, k, n=14):
    """Decal laid onto the curved side plate; k is +1 for the left side, -1 for the right."""
    t = np.linspace(0, 1, n + 1); X = x - k * (t - .5) * w; lo, hi = (S(np.c_[X, np.full(n + 1, z + d)]) * [1, k, 1] for d in (-h / 2, h / 2)); i = np.arange(n)
    return Mesh(np.vstack([lo, hi]), np.tile([0, float(k), 0], (2 * n + 2, 1)), np.vstack([np.c_[t, t * 0 + 1], np.c_[t, t * 0]]), np.vstack([np.c_[i, i + 1, i + n + 2], np.c_[i, i + n + 2, i + n + 1]]))


def panels(s):
    # bonnet: flat centre, folded-down wings, clipped nose
    tz = lambda x: 1.628 - (x + .98) * .030; f, b = .215, -.985
    s.add(B, G, sheet([(f, -.300, tz(f)), (f, .300, tz(f)), (b, .430, tz(b)), (b, -.430, tz(b))], out=UP, corner=.004, r=.007, thick=.040)); both(s, G, B, sheet([(f, .302, tz(f)), (f - .075, .452, tz(f) - .030), (b, .632, tz(b) - .030), (b, .432, tz(b))], out=UP, corner=.006, r=.007, thick=.040))
    s.add(B, K, softbox((.050, .66, .020), .008, (-.930, 0, tz(-.93) + .006), 3), *[softbox((.012, .20, .012), .004, (-.850 + .030 * i, y, tz(-.85) + .002), 2) for i in range(3) for y in (-.22, .22)])
    n = unit(A([.030, 0, 1.])); up_ = unit(A([-1, 0, .030])); s.add(B, 'peaks', decal((-.200, 0, tz(-.2) + .0015), (0, 1, 0), up_, .46, .23)); both(s, 'silver', B, *[bolt((x, .26, tz(x) + .006), UP, .016) for x in (.12, -.80)])
    for k in (1, -1): s.add(B, 'roofmark', decal((-.560, k * .235, tz(-.56) + .0015), (0, 1, 0), up_, .26, .090))
    # cockpit side plate with the long hand slot below the belt tube
    poly = rnd([(-1.000, BELT), (-.985, 1.470), (-1.105, .945), (-2.055, .940), (-2.610, BELT)], [.03, .04, .03, .03, .02]); slot = rnd([(-1.205, 1.560), (-1.225, 1.500), (-1.345, 1.452), (-1.835, 1.466), (-1.985, 1.560)], [.02, .03, .05, .05, .02])
    S = lambda o=0.: (lambda p: np.c_[p[:, 0], .702 - .062 * np.clip((p[:, 0] + 1.45) / .45, 0, 1) ** 1.6 - .060 * np.clip((-2.05 - p[:, 0]) / .56, 0, 1) ** 1.4 + o, p[:, 1]]); sd = lambda Q: np.tile([0, 1., 0], (len(Q), 1)); at = lambda x, z, o=.004: S(o)(A([(x, z)]))[0]
    both(s, K, B, panel(S(), poly, [slot], r=.010, h=.06, thick=.034, out=sd, back=True, uv=GRAIN)); both(s, M, B, strip(S(.0004), A([(-1.985, 1.43), (-1.955, 1.10), (-1.900, .955)]), .006, .003, out=sd, k=1)); both(s, 'silver', B, *[bolt(at(x, z), OUT, .019) for x, z in ((-1.075, 1.540), (-1.170, .990), (-1.640, .985), (-2.030, .985), (-2.085, 1.545), (-2.480, 1.555))])
    for k in (1, -1):                                                    # print reads left to right on both sides
        for mat, x, z, w, h in (('zn', -1.350, 1.275, .480, .240), ('strapline', -1.470, 1.075, .520, .0325), ('notes', -2.035, 1.310, .290, .290)): s.add(B, mat, print_on(S(.0015), x, z, w, h, k))
    # sill beam, belly plate and cross members
    beam = rnd([(-.860, .930), (-2.470, .955), (-2.420, .815), (-.940, .770)], .025); Y = lambda o=0.: (lambda p: np.c_[p[:, 0], .600 + .25 * (p[:, 1] - .77) + o, p[:, 1]]); both(s, G, B, panel(Y(), beam, r=.012, h=.08, thick=.05, out=sd, uv=GRAIN)); both(s, 'silver', B, *[bolt((x, .604 + .25 * (z - .77), z), OUT, .017) for x, z in ((-1.00, .86), (-1.66, .875), (-2.34, .885))])
    s.add(B, K, softbox((1.50, 1.180, .030), .012, (-1.680, 0, .788), 3), *[softbox((.075, 1.20, .016), .006, (x, 0, .770), 2) for x in (-1.20, -2.16)], softbox((.030, 1.18, .30), .012, (-.930, 0, .880), 3), softbox((.030, 1.18, .30), .012, (-2.420, 0, .900), 3)); s.add(B, M, softbox((1.40, 1.32, .025), .010, (-1.700, 0, .950), 3)); both(s, 'silver', B, *[bolt((x, .46, .761), (0, 0, -1)) for x in (-1.20, -2.16)])
    both(s, 'led_green', B, softbox((.90, .022, .012), .005, (-1.680, .530, .768), 2))


def chassis(s):
    C = 'Chassis'; both(s, K, C, pipe([(.060, .330, 1.420), (-.50, .380, 1.240), (-1.00, .430, .960)], .030), pipe([(-2.37, .430, .980), (-2.90, .390, 1.240), (-3.18, .370, 1.600)], .030), pipe([(-.06, .33, 1.39), (-.08, .32, .84)], .022), pipe([(-3.20, .36, 1.60), (-3.42, .30, .84)], .022))
    for x, y, z in ((.060, .33, 1.420), (-.50, .38, 1.240), (-2.90, .39, 1.240), (-3.18, .37, 1.600)): s.add(C, K, pipe([(x, -y, z), (x, y, z)], .024))
    both(s, K, C, pipe([(.110, .455, 1.500), (.085, .30, 1.440), (.060, .330, 1.420)], .020)); s.add(C, G, sheet([(.085, -.330, 1.530), (.085, .330, 1.530), (.020, .290, 1.180), (.020, -.290, 1.180)], out=FWD, corner=.02), *[softbox((.012, .54, .016), .005, (.080, 0, z), 2) for z in (1.48, 1.45, 1.42)])
    s.add(C, M, softbox((.62, .56, .34), .05, (-.44, 0, 1.31), 4), softbox((.50, .50, .42), .06, (-2.98, 0, 1.36), 4), softbox((.03, 1.16, .56), .010, (-.990, 0, 1.320), 2), softbox((.03, 1.16, .56), .010, (-2.480, 0, 1.290), 2)); s.add(C, 'gunmetal', *[lathe([(.06, -.16), (.075, -.16), (.075, .16), (.06, .16)][::-1], 24).rot('z', 90).move((-2.98, y, 1.60)) for y in (-.12, .12)])
    s.add(C, G, sheet([(-2.440, -.440, deck(-2.44) + .038), (-2.440, .440, deck(-2.44) + .038), (-3.140, .430, deck(-3.14) + .038), (-3.140, -.430, deck(-3.14) + .038)], out=UP, corner=.04))
    # angular front guard
    both(s, K, C, pipe([(.100, .290, .980), (.420, .250, .860), (.500, .215, .640), (.200, .255, .440)], .024), pipe([(.150, .230, .800), (.440, .165, .740), (.470, .150, .600)], .016)); s.add(C, K, *[pipe([(x, -y, z), (x, y, z)], .022) for x, y, z in ((.420, .250, .860), (.500, .215, .640), (.200, .255, .440))], sheet([(.415, -.215, .835), (.415, .215, .835), (.487, .185, .655), (.487, -.185, .655)], out=(1, 0, .4), corner=.03))


def axles(s):
    C = 'Axles'
    for x, d in ((0., 1), (WB, -1)):                                     # d points away from the cabin
        X = lambda q: A(q) * [d, 1, 1] + [x, 0, 0]
        s.add(C, K, rod(X((0, -.80, WZ)), X((0, .80, WZ)), .070), softbox((.30, .34, .30), .10, X((-.02, 0, WZ)), 5)); s.add(C, G, softbox((.10, .50, .25), .035, X((.175, 0, .590)), 4), softbox((.22, .46, .05), .02, X((.10, 0, .735)), 3)); both(s, K, C, softbox((.17, .16, .28), .045, X((0, .700, WZ)), 4), softbox((.11, .09, .10), .03, X((.06, .55, .76)), 3)); both(s, 'silver', C, bolt(X((.226, .20, .64)), (d, 0, 0), .02), bolt(X((.226, .20, .54)), (d, 0, 0), .02))
        both(s, G, C, pipe([X((-.06, .62, .690)), X((-.69 if d > 0 else -.64, .52, .760)), X((-1.02, .46, .850))], .032), pipe([X((-.06, .56, .540)), X((-1.02, .40, .800))], .034), rod(X((.12, .66, .60)), X((.12, .20, .64)), .018)); s.add(C, 'gunmetal', rod(X((-.15, 0, .63)), X((-1.02, 0, .86)), .038))
        # green lamp bar with its lit bay
        s.add(C, M, softbox((.060, .500, .085), .018, X((.150, 0, 1.010)), 3)); s.add(C, 'led_green', *[softbox((.030, .052, .046), .0149, X((.186, y, 1.012)), 3) for y in (-.170, -.056, .056, .170)]); s.add(C, 'glow_green', sheet([X((.05, -.30, 1.12)), X((.05, .30, 1.12)), X((.03, .24, .80)), X((.03, -.24, .80))], out=(d, 0, 0), r=0, thick=0), softbox((.16, .36, .014), .005, X((.10, 0, .768)), 2)); both(s, K, C, pipe([X((.10, .22, 1.01)), X((.0, .30, 1.22))], .018))
        s.lights.append((f'Glow_{"F" if d > 0 else "R"}', X((.34, 0, .92)), [.10, 1., .12], .007, .105))
        for k in (1, -1): shock(s, C, X(((-.330 if d > 0 else -.400), k * .660, .800)), X(((-.500, k * .480, 1.400) if d > 0 else (-.700, k * .500, 1.480))), 'spring' if d > 0 else 'spring_dark')
        for k in (1, -1): both(s, K, C, softbox((.10, .07, .12), .025, X(((-.330 if d > 0 else -.400), .660, .750)), 3)) if k > 0 else None
    s.lights += [(n, A([x, 0, .74]), [.06, 1., .16], .0085, .120) for n, x in (('Glow_MF', -1.15), ('Glow_MR', -2.30))]


def shock(s, node, a, b, coil):
    """Coil-over damper from its lower to its upper mount."""
    a, b = A(a), A(b); ax = unit(b - a); L = np.linalg.norm(b - a); e = unit(np.cross(ax, [1, .2, 0])); f = np.cross(ax, e); s.add(node, G, rod(a + ax * L * .36, b - ax * .03, .046), rod(a + ax * L * .86, a + ax * L * .90, .078)); s.add(node, 'chrome', rod(a, a + ax * L * .42, .020)); s.add(node, 'satin_black', ball(a, .045), ball(b, .050), rod(a + ax * L * .10, a + ax * L * .14, .076))
    t = np.linspace(0, 1, 150); w = t * 2 * np.pi * 7.5; P = a + ax * (L * (.145 + .71 * t))[:, None] + .066 * (np.cos(w)[:, None] * e + np.sin(w)[:, None] * f); s.add(node, coil, sweep(P, ax, .023, .023, k=2))


# ---------------------------------------------------------------- wheels
def wheel(s, node, x, k):
    """Balloon tyre with moulded lugs on a black ten-window wheel; axle along y, outer face towards +y."""
    ms = {}; put = lambda mat, *m: ms.setdefault(mat, []).extend(m); R, w, r = WR - .050, TW, .300
    put('rubber', lathe([(r - .010, -w + .085), (r + .012, -w + .045), (r + .06, -w + .010), (R - .12, -w), (R - .045, -w + .030), (R - .008, -w + .085), (R, -w + .16), (R, w - .16), (R - .008, w - .085), (R - .045, w - .030), (R - .12, w), (r + .06, w - .010), (r + .012, w - .045), (r - .010, w - .085)][::-1], 80, 62, uvs=(14, 6))); put('rubber', lathe([(r + .095, w - .0065), (r + .101, w + .003), (r + .107, w - .0065)], 72))
    n = 22
    for i in range(n):
        a = 360 / n * i; long_ = i % 2
        for q in (-1, 1):                                                # shoulder lugs wrap over the edge, centre lugs interlock
            h = 180 / n * (q > 0); put('lug', softbox((.104, .150 + .030 * long_, .088), .012, (0, 0, 0), 2).rot('x', -q * 20).move((0, q * (w - .078 - .012 * long_), R - .002)).rot('y', a + h), softbox((.088, .040, .060), .010, (0, q * (w - .010), R - .085 - .018 * long_), 2).rot('y', a + h), softbox((.092, .132, .062), .011, (0, 0, 0), 2).rot('z', q * 24).move((.020 * q, q * .068, R + .012)).rot('y', a + h * .5 + 4))
    f = w - .070; put('satin_black', lathe([(.222, -w + .10), (.222, f - .12), (.228, f - .030), (.238, f - .002), (r - .012, f + .012), (r + .006, f + .010), (r + .014, f - .004)], 72, 40, uvs=(10, 3))); put(M, lathe([(.02, f - .19), (.226, f - .19)], 48))
    for i in range(8):                                                   # short broad spokes between a flat lip and a deep hub
        a = np.radians(90 + i * 45); d = A([np.cos(a), 0, np.sin(a)]); t = np.linspace(0, 1, 5)[:, None]; put('satin_black', grain(sweep(d * (.070 + .168 * t) + A([0, 1, 0]) * (f - .070 + .050 * t), (0, 1., 0), .056, .060, .012, cap=False, k=2, taper=1.12 - .34 * t[:, 0]))); e = np.radians(90 + i * 45 + 22.5); put('silver', bolt(A([np.cos(e), 0, np.sin(e)]) * .268 + [0, f + .006, 0], OUT, .010))
    put('satin_black', lathe([(.034, f - .052), (.036, f - .020), (.078, f - .026), (.092, f - .048), (.094, f - .100)], 48, 35, uvs=(4, 2))); put(M, lathe([(.0005, f - .050), (.035, f - .050)], 24)); put('silver', lathe([(.0005, f - .012), (.016, f - .013), (.020, f - .020), (.021, f - .050)], 6, 20)); put('chrome', lathe([(.0005, f - .002), (.009, f - .004), (.010, f - .014)], 16))
    for mat, m in ms.items(): m = join(m); s.add(node, mat, (m if k > 0 else m.mirror()).move((x, k * WY, WZ)))
    s.pivot[node] = (x, k * WY, WZ)


# ---------------------------------------------------------------- smoke module
def module(s):
    """Boxy smoke unit on the rear deck: grey case, black waist, rounded front pod, jet at the back."""
    N, b, gy = 'SmokeModule', 'SmokeButton', 'module_grey'; o = A([-2.760, 0, deck(-2.76) + .062]); s.pivot[N] = tuple(o); seat_ = lambda m: m.rot('y', -6.4).move(o); add = lambda mat, *ms: s.add(N, mat, *map(seat_, ms)); along = lambda prof, y, z, n=40: lathe(prof, n, 30, uvs=(6, 1)).rot('z', -90).move((0, y, z))
    add(K, softbox((.66, .50, .040), .014, (-.02, 0, .016), 3)); wedge = lambda v: v * np.c_[np.ones(len(v)), 1 - .10 * np.clip(v[:, 2] / .20, 0, 1), np.ones(len(v))]
    add(gy, softbox((.590, .540, .410), .034, (-.165, 0, .240), 6, fn=wedge)); add('satin_black', softbox((.100, .490, .380), .030, (.160, 0, .232), 4)); add(gy, softbox((.200, .560, .430), .070, (.290, 0, .244), 6, fn=wedge))
    both_ = lambda mat, *ms: [add(mat, m, m.mirror()) for m in ms]
    both_('satin_black', softbox((.150, .020, .300), .0098, (.290, .276, .236), 4)); both_(gy, softbox((.110, .022, .240), .0105, (.290, .286, .230), 4)); both_('satin_black', softbox((.030, .030, .100), .010, (.098, .268, .150), 3), softbox((.016, .040, .030), .006, (.098, .274, .205), 2)); both_('silver', bolt((.098, .284, .120), OUT, .010), bolt((-.420, .272, .080), OUT, .011), bolt((.060, .272, .060), OUT, .011))
    # raised spine, carry loop and vents
    add('satin_black', softbox((.500, .270, .044), .016, (-.120, 0, .452), 4)); add(gy, softbox((.420, .190, .036), .014, (-.130, 0, .478), 4)); add(K, grain(sweep([(-.230, 0, .492), (-.205, 0, .530), (-.060, 0, .532), (-.030, 0, .492)], (0, 1, 0), .022, .090, .009)), softbox((.160, .300, .030), .012, (.285, 0, .462), 3)); add(M, *[softbox((.012, .150, .006), .002, (-.330 + .022 * i, 0, .4965), 2) for i in range(4)])
    # front lens and sensor block
    add(K, along([(.0005, .418), (.070, .418), (.088, .436), (.112, .440), (.120, .428), (.122, .380)], 0, .250)); add('gloss_black', along([(.0005, .422), (.068, .420)], 0, .250)); add(K, softbox((.050, .080, .080), .012, (.440, .150, .150), 3))
    # jet nozzle facing backwards
    back_ = lambda prof, n=40: lathe(prof, n, 30, uvs=(6, 1)).rot('z', 90).move((0, 0, .305)); add(K, back_([(.056, .512), (.062, .560), (.078, .556), (.104, .520), (.122, .480), (.126, .440)])); add('gunmetal', back_([(.034, .540), (.036, .590), (.052, .592), (.058, .580), (.060, .540)])); add(M, back_([(.0005, .548), (.036, .548)]))
    # round switch in a deep well on each side
    s.pivot[b] = tuple(o); both_(K, lathe([(.074, .266), (.078, .282), (.112, .282), (.122, .270), (.124, .240)], 48, 30, uvs=(6, 1)).move((-.345, 0, .300)))
    for m in (lathe([(.0005, .302), (.050, .302), (.062, .296), (.066, .284), (.067, .250)], 40, 30, uvs=(3, 1)).move((-.345, 0, .300)),): s.add(b, gy, seat_(m), seat_(m.mirror()))
    s.empties['SmokeOutlet'] = seat_(Mesh([(-.600, 0, .305)] * 3, [(0, 0, 1.)] * 3, [(0, 0)] * 3, np.zeros((0, 3), int))).v[0]


def interior(s):
    I = 'Interior'; t = Scene(); t.mats = {**s.mats, 'headliner': 0}
    for y in (.30, -.30): seat(t, -1.960, y, .42)
    low = lambda v: np.c_[v[:, 0], v[:, 1], 1.000 + (v[:, 2] - .47) * .72]
    for mat, ms in t.nodes[I].items(): s.add(I, mat, *[m.map(low) for m in ms])
    for y in (.30, -.30): s.add(I, 'lime', *[softbox((.34, .026, .016), .007, (-1.590, y + q * .175, 1.268), 3) for q in (-1, 1)], *[tube(low(A([(-2.015, y + q * .17, .92), (-2.065, y + q * .165, 1.10), (-2.115, y + q * .14, 1.26)])), .011) for q in (-1, 1)])
    s.add(I, K, softbox((.20, 1.14, .24), .05, (-1.110, 0, 1.480), 6), softbox((.80, .13, .16), .04, (-1.68, 0, 1.050), 4)); s.add(I, 'lime', softbox((.012, .16, .030), .005, (-1.225, -.26, 1.525), 2), softbox((.012, .20, .050), .005, (-1.225, .30, 1.535), 2), *[softbox((.07, .05, .016), .006, (-1.49 - .12 * i, 0, 1.135), 2) for i in range(2)])
    c = A([-1.385, .30, 1.540]); ax = unit(A([-.90, 0, .42])); e1 = A([0, 1., 0]); e2 = np.cross(ax, e1); at = lambda a, r: r * (np.cos(a) * e1 + np.sin(a) * e2); s.add(I, 'satin_black', sweep([c + at(q, .135) for q in np.linspace(0, 2 * np.pi, 40, endpoint=False)], ax, .026, .028, closed=True, k=4), *[sweep([c - ax * .012, c + at(q, .130)], ax, .026, .012) for q in np.radians((90, 210, 330))], rod(c, c - ax * .20, .026), softbox((.04, .07, .07), .018, seg=3).rot('y', 25).move(c)); s.add(I, 'satin_black', pipe([(-1.73, 0, 1.12), (-1.70, 0, 1.28)], .012), ball((-1.70, 0, 1.30), .032))


def build(path):
    s = Scene(); materials(s)
    for part in (cage, panels, chassis, axles, module, interior): part(s)
    wheel(s, 'Wheel_FL', 0, 1); s.copies = {n: ('Wheel_FL', (x, k * WY, WZ), 'turn' if k < 0 else '') for n, x, k in (('Wheel_FR', 0, -1), ('Wheel_RL', WB, 1), ('Wheel_RR', WB, -1))}
    s.write(path, 1 / 24, 'ToyRockCrawler')


if __name__ == '__main__':
    build(str(Path(__file__).resolve().parents[2] / 'assets' / 'models' / 'rock-crawler.glb'))
