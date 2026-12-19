"""Builds the toy SUV as GLB.  Run:  py -3.12 scripts/car/luxury_suv.py   (needs numpy, scipy, pillow)
Full-size metres, x forward from the front axle, y to the car's left, z up; scaled to 1:24 on export.
Dimensions come from a camera solve of the product photo plus the 360-degree reference sheet."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from meshkit import *
import textures as T

WB, WZ, WR, RIM = -3.295, .40, .400, .305           # rear axle x, axle height, tyre and rim radius
ARCH, AZ = .500, .375                               # wheel-arch radius and centre height
DX0, DX1, DX2 = -.712, -1.870, -2.885               # door shut lines



# ---------------------------------------------------------------- master surfaces
# Plan outline of the lower body, left half, nose to tail.
PL = A([(.872, 0), (.868, .2), (.852, .40), (.828, .56), (.775, .715), (.680, .840), (.520, .925), (.28, .966), (0, .982),
        (-.35, .976), (-.8, .958), (-1.6, .952), (-2.45, .958), (-2.95, .974), (-3.295, .984), (-3.65, .974), (-3.97, .935),
        (-4.155, .850), (-4.250, .71), (-4.300, .50), (-4.325, .25), (-4.335, 0)])
ZT = CubicSpline([-4.4, -4.2, -3.6, -2.8, -1.8, -.8, -.2, .3, .6, .9], [1.195, 1.215, 1.230, 1.222, 1.208, 1.180, 1.146, 1.110, 1.076, 1.040])  # shoulder height
TUCK = PchipInterpolator([.2, .27, .38, .55, .75, .95, 1.06, 1.3], [.075, .052, .024, .006, 0, .006, .010, .010])
RS = .075                                           # shoulder radius


SHELL = Shell(PL, ZT, TUCK, RS)
plan, wall, vtop, topline, XZ, YF, YR, ux, uf, ur, LEN, WOUT = (getattr(SHELL, k) for k in 'plan wall vtop topline XZ YF YR ux uf ur LEN out'.split())
trim = lambda S, pts, w, t, off=0., h=.04, closed=False, **k: strip(S, pts, w, t, off, h, closed, WOUT, **k)
loop = lambda S, pts, w, t, off=0., h=.03, **k: trim(S, pts, w, t, off, h, True, **k)

# Bonnet: the shut line runs from the grille corner out to the screen pillar.
YH = lambda x: np.interp(x, [-.70, -.2, .40, .72], [.800, .700, .565, .455])
HC = PchipInterpolator([-.9, -.60, -.2, .3, .75, .88], [1.318, 1.300, 1.268, 1.222, 1.172, 1.145])


def top(p):
    x, y = p[:, 0], p[:, 1]; e = ZT(x) + .006; q = np.clip(np.abs(y) / YH(x), 0, 1)
    ridge = .006 * np.exp(-np.abs(y) / .05) * ease((.75 - x) / .1)
    return np.c_[x, y, e + (HC(x) - e) * (1 - q ** 2.3) + ridge]


YB = CubicSpline([-4.3, -4.15, -3.9, -3.6, -3.0, -2.0, -1.2, -.7, -.45], [.70, .735, .785, .828, .866, .882, .872, .838, .812])
ZE = PchipInterpolator([-4.2, -3.8, -3.5, -3.1, -2.7, -2.1, -1.65, -1.2, -.9], [1.60, 1.635, 1.655, 1.678, 1.692, 1.700, 1.694, 1.664, 1.60])  # flank meets roof
WSL, WST = A([-.625, .782, 1.245]), A([-1.226, .627, 1.664])             # screen corners from the camera solve


def flank(off=0.):
    """Cabin side, parameterised by (x, z)."""
    def S(p):
        x, z = p[:, 0], p[:, 1]; t = np.clip((z - 1.22) / .45, -.3, 1.4); y = YB(x) - .188 * t - .020 * t * t
        d = -(x - WSL[0]) * .573 - (z - WSL[2]) * .82; k = np.clip(1 - np.clip(d, 0, .075) / .075, 0, 1)
        y = y - .075 * (1 - np.sqrt(1 - k * k * .98))                    # rolls into the screen pillar
        y = y - .035 * ease(1 - (x + 3.60 + (1.655 - z) * 1.56) / .30)
        return np.c_[x, y + off, z]
    return S


SIDE = lambda P: np.tile([0, 1., .05], (len(P), 1))
ZR = PchipInterpolator([-3.95, -3.78, -3.5, -3.1, -2.5, -2.0, -1.6, -1.35, -1.238], [1.690, 1.706, 1.738, 1.766, 1.784, 1.786, 1.770, 1.728, 1.690])


def roof(p):
    x, y = p[:, 0], p[:, 1]; ye = flank()(np.c_[x, ZE(x)])[:, 1]; q = np.abs(y) / ye; R = .115
    k = np.clip(1 - np.clip(ye - np.abs(y), 0, R) / R, 0, 1); drop = np.maximum(ZR(x) - .022 - ZE(x), 0)
    return np.c_[x, y, ZR(x) - .022 * q ** 2 - drop * (1 - np.sqrt(1 - k ** 2 * .985)) / (1 - .015 ** .5)]     # lands exactly on the flank


def ruled(b0, bc, t0, tc, bulge):
    """Screen glass: v across (-1..1), t from base to header, bowed in plan and lightly domed."""
    def mk(off=0.):
        def S(p):
            v, t = p[:, :1], p[:, 1:]; w = np.abs(v) ** 2.2
            B = np.c_[bc[0] + (b0[0] - bc[0]) * w, v * b0[1], bc[2] + (b0[2] - bc[2]) * w]
            U = np.c_[tc[0] + (t0[0] - tc[0]) * w, v * t0[1], tc[2] + (t0[2] - tc[2]) * w]
            q = B + (U - B) * t; q[:, 2] += (bulge * 4 * t * (1 - t) + off)[:, 0]; q[:, 0] += np.sign(bc[0] + 2) * .6 * off
            return q
        return S
    return mk


screen = ruled(WSL, A([-.565, 0, 1.268]), WST, A([-1.240, 0, 1.684]), .022)
hatch = ruled(A([-4.15, .735, 1.232]), A([-4.205, 0, 1.238]), A([-3.52, .615, 1.640]), A([-3.60, 0, 1.672]), .018)


# ---------------------------------------------------------------- materials
def materials(s):
    s.tex['leather_color'], s.tex['leather_normal'], s.tex['leather_orm'] = T.leather()
    s.tex['tread_normal'], s.tex['tread_color'] = T.tread()
    s.tex['mesh_color'], s.tex['mesh_normal'] = T.lattice()
    s.tex['lamp_color'], s.tex['lamp_normal'] = T.taillight()
    s.tex.update(feather_normal=T.feather(), monogram=T.monogram(), plaque=T.plaque(), dash=T.dash())
    col = lambda k: {'baseColorTexture': {'index': k}}; nrm = lambda k, v: {'normalTexture': {'index': k, 'scale': v}}
    two = {'doubleSided': True}; see = {'alphaMode': 'BLEND'}
    s.mats.update(
        paint=pbr([.0035, .0035, .004, 1], 0, .22, **two, **coat()),
        gloss_black=pbr([.004, .004, .0045, 1], 0, .12, **two), satin_black=pbr([.010, .010, .011, 1], 0, .46, **two), matte_black=pbr([.004, .004, .004, 1], 0, .9, **two),
        chrome=pbr([.90, .89, .87, 1], 1, .09), satin_chrome=pbr([.80, .77, .73, 1], 1, .27), alloy=pbr([.74, .71, .68, 1], 1, .30),
        figurine=pbr([.88, .86, .83, 1], 1, .17, **nrm('feather_normal', .8)),
        glass=pbr([.02, .022, .024, .13], 0, .02, **see), glass_tint=pbr([.006, .007, .008, .62], 0, .03, **see),
        glass_roof=pbr([.004, .004, .005, .86], 0, .03, **see), lens=pbr([.7, .75, .8, .10], 0, .02, **see),
        leather=pbr(rgb(235, 175, 121), 0, 1, {**col('leather_color'), 'metallicRoughnessTexture': {'index': 'leather_orm'}}, **nrm('leather_normal', .5), **two),
        leather_seam=pbr(rgb(158, 98, 52), 0, .7), headliner=pbr(rgb(214, 190, 160), 0, .95, **two), carpet=pbr(rgb(120, 78, 44), 0, 1),
        rubber=pbr([.006, .006, .006, 1], 0, .62), tread=pbr([.016, .016, .016, 1], 0, .80, col('tread_color'), **nrm('tread_normal', 1.6)),
        intake=pbr([1, 1, 1, 1], .1, .42, col('mesh_color'), **nrm('mesh_normal', 1.)),
        monogram=pbr([1, 1, 1, 1], .15, .35, col('monogram'), alphaMode='MASK', alphaCutoff=.5),
        plaque=pbr([1, 1, 1, 1], .85, .25, col('plaque')), dash_display=pbr([1, 1, 1, 1], 0, .2, col('dash')),
        mirror=pbr([.85, .87, .9, 1], 1, .02), reflector=pbr([.8, .8, .82, 1], 1, .16),
        tail_red=pbr(rgb(214, 22, 18), 0, .12, emissiveFactor=[.20, .004, .003], **coat(.02)),
        tail_core=pbr([1, 1, 1, 1], 0, .2, col('lamp_color'), **nrm('lamp_normal', .8), emissiveFactor=[.06, 0, 0]),
        marker=pbr([.86, .82, .78, 1], .6, .2), marker_red=pbr(rgb(206, 96, 78), .2, .25),
        lamp_white=pbr([.9, .9, .9, 1], 0, .2, emissiveFactor=[.45, .45, .45]))


# ---------------------------------------------------------------- helpers
def decal_on(S, u, z, w, h):
    P = S(A([(u - w / 2, z - h / 2), (u + w / 2, z - h / 2), (u + w / 2, z + h / 2), (u - w / 2, z + h / 2)]))
    return Mesh(P, np.tile(np.r_[plan([u])[1][0], 0], (4, 1)), [(1, 1), (0, 1), (0, 0), (1, 0)], [(0, 1, 2), (0, 2, 3)])


arch = lambda x, a0, a1, r=ARCH, n=30: circ((x, AZ), r, a0, a1, n)
angz = lambda z, r=ARCH: np.degrees(np.arcsin((z - AZ) / r))            # front-side angle where an arch crosses height z


# ---------------------------------------------------------------- wheels
def wheel(s, node, x, side):
    """Axle along y, outer face towards +y (mirrored for the right-hand side)."""
    ms = {}; put = lambda mat, *m: ms.setdefault(mat, []).extend(m); R, r = WR, RIM
    put('rubber', lathe([(r - .012, .085), (r + .004, .118), (r + .020, .128), (r + .055, .134), (R - .030, .126), (R - .012, .112), (R - .004, .100)], 72),
        lathe([(R - .004, -.100), (R - .012, -.112), (R - .05, -.128), (r, -.120), (r - .03, -.09)], 72), lathe([(r + .062, .1325), (r + .066, .1365), (r + .070, .1320)], 72))
    put('tread', lathe([(R - .004, .100), (R, .080), (R, -.080), (R - .004, -.100)], 96, 60, uvs=(7, 1)))
    put('alloy', lathe([(r - .050, -.09), (r - .045, .02), (r - .030, .060), (r - .022, .098), (r - .016, .112), (r - .004, .119), (r + .004, .117), (r + .006, .105)], 80, 50))
    put('matte_black', lathe([(.02, .02), (r - .045, .02)], 48))
    for i in range(8):                                                   # eight pairs of parallel blades
        a = np.radians(90 + i * 45); d, e = A([np.cos(a), 0, np.sin(a)]), A([-np.sin(a), 0, np.cos(a)]); t = np.linspace(0, 1, 7)[:, None]
        for g in (-1, 1):
            P = d * (.085 + t * (r - .104)) + g * e * (.0205 + .0135 * t) + A([0, 1, 0]) * (.094 + .008 * t)
            put('alloy', sweep(P, (0, 1., 0), .050, .034, .008, cap=False, k=2, taper=.68 + .42 * t[:, 0]))
    put('alloy', lathe([(.054, .112), (.060, .116), (.068, .115), (.073, .108), (.079, .108), (.086, .114), (.100, .112), (.108, .104), (.112, .080)], 64, 40))
    put('gloss_black', lathe([(.0005, .114), (.03, .113), (.055, .108)], 40)); put('monogram', decal((0, .1165, 0), (-1, 0, 0), (0, 0, 1), .078, .070))
    for mat, m in ms.items():
        m = join(m)
        if side < 0: m = m.rot('z', 180) if mat == 'monogram' else m.mirror()
        s.add(node, mat, m.move((x, side * .842, WZ)))
    s.pivot[node] = (x, side * .842, WZ)


# ---------------------------------------------------------------- cabin
WF = A([(-.868, 1.262), (-1.800, 1.262), (-1.880, 1.650), (-1.62, 1.640), (-1.42, 1.597), (-1.24, 1.512), (-1.06, 1.397)])   # front door glass
WM = A([(-2.000, 1.262), (-2.755, 1.262), (-2.655, 1.643), (-2.100, 1.653)])                                                 # rear door glass
WQ = A([(-2.885, 1.262), (-3.395, 1.262), (-3.035, 1.620), (-2.840, 1.642)])                                                 # quarter glass


XB = lambda z: np.interp(z, [1.15, 1.205, 1.70], [DX1, DX1, DX1 - .138])                # front/rear door joint, leaning back above the waist
XC = lambda z: np.interp(z, [1.15, 1.205, 1.25, 1.70], [DX2, DX2 + .004, DX2 + .045, DX2 + .155])   # trailing edge of the rear door
_rail = A([(-.735, 1.243), (-.90, 1.345), (-1.08, 1.468), (-1.26, 1.573), (-1.44, 1.645), (-1.65, 1.680), (-2.1, 1.692), (-2.6, 1.686), (-3.02, 1.668)])
_rc = CubicSpline(np.r_[0, np.cumsum(np.linalg.norm(np.diff(_rail, axis=0), axis=1))], _rail)


def rail(off=0., x0=0., x1=-9.):
    """Cant-rail curve in (x, z), shifted down by off and clipped to x1 < x < x0."""
    t = np.linspace(0, _rc.x[-1], 90); d = unit(_rc(t, 1)); q = _rc(t) + np.c_[-d[:, 1], d[:, 0]] * off; return q[(q[:, 0] < x0) & (q[:, 0] > x1)]


PILLAR = [(np.linspace(WSL[[0, 2]], WST[[0, 2]], 12) + A([-.573, -.82]) * d, (0,)) for d in (.006, .016, .030, .046, .062, .078)]      # mesh rows along the screen-pillar radius


def greenhouse(s):
    xs = np.linspace(WST[0] - .02, -3.50, 40); top_ = rail(.010, x1=XC(1.68) - .003)[::-1]
    poly = np.vstack([[(WSL[0] - .012, 1.205), (WST[0] + .006, WST[2] - .004)], np.c_[xs, ZE(xs)], [(-3.58, 1.645), (-3.66, 1.632), (-3.665, 1.600), (-3.655, 1.560), (-4.150, 1.236), (-4.16, 1.205)],
                      [(XC(z) - .003, z) for z in (1.205, 1.25, 1.66)], top_, [(-.757, 1.205)]])
    both(s, 'paint', 'Body', panel(flank(), poly, [rnd(WQ, .03)], r=.003, h=.05, thick=.045, out=SIDE, folds=PILLAR, edge=.011))
    both(s, 'gloss_black', 'Body', panel(flank(.006), A([(-2.850, 1.250), (-2.888, 1.250), (-2.843, 1.658), (-2.752, 1.662)]), r=.004, h=.06, thick=.012, out=SIDE), loop(flank(), rnd(WQ, .03), .020, .016, -.006, h=.05, k=2))
    both(s, 'chrome', 'Body', trim(flank(), rail(), .018, .018, .004, h=1, r=.005), trim(flank(), [(DX2 - .004, 1.238), (-3.50, 1.238)], .026, .020, .005, h=.08),
         panel(flank(.012), rnd([(-3.005, 1.684), (-3.092, 1.678), (-3.600, 1.226), (-3.36, 1.226), (-3.36, 1.251), (-3.445, 1.252)], [.004, .03, .03, .003, .003, .01]), r=.007, h=.04, thick=.02, out=SIDE))
    both(s, 'glass_tint', 'Glass', panel(flank(-.016), rnd(WQ, .03), r=0, h=.09, thick=0, out=SIDE))
    z = np.r_[.385, 1.00, np.linspace(1.10, 1.69, 10)]; px = np.interp(z, [1.15, 1.26, 1.70], [DX1 - .005, DX1 - .022, DX1 - .138]); y = np.where(z < 1.05, .815, 0)
    up = flank(-.070)(np.c_[px, np.maximum(z, 1.2)])[:, 1]; both(s, 'gloss_black', 'Body', sweep(np.c_[px, np.where(y > 0, y, np.minimum(up, .815)), z], (0, 1, 0), .110, .046, .012))      # one-piece centre pillar


def roofing(s):
    xs = np.linspace(WST[0], -3.55, 48); ye = flank()(np.c_[xs, ZE(xs)])[:, 1]; yf = np.linspace(-.60, .60, 15)
    tail = A([(-3.66, .590), (-3.76, .50), (-3.79, .30), (-3.795, 0), (-3.79, -.30), (-3.76, -.50), (-3.66, -.590)])
    poly = np.vstack([np.c_[-1.2385 + .0125 * (np.abs(yf) / .627) ** 2.2, yf], np.c_[xs, ye - .001], tail, np.c_[xs, -ye + .001][::-1]])
    sun = rnd([(-1.475, .40), (-1.475, -.40), (-2.93, -.40), (-2.93, .40)], .07); up = (0, 0, 1); c = sun.mean(0)
    s.add('Body', 'paint', panel(roof, poly, [sun], r=.004, h=.042, thick=.022, out=up, rings=(.010, .022, .040, .062, .088, .116)))
    s.add('Glass', 'glass_roof', panel(lambda p: roof(p) - [0, 0, .004], about(sun, .992, .986), r=.004, h=.07, thick=.006, out=up))
    q = resample(about(sun, .94, .88), .06); s.add('Body', 'satin_black', sweep(roof(q) - [0, 0, .0025], up, .006, .003, closed=True, k=1))
    s.add('Interior', 'headliner', panel(lambda p: roof(p) - [0, 0, .035], c + (poly - c) * [.93, .90], [about(sun, .97, .95)], r=0, h=.12, thick=0, out=(0, 0, -1)))
    # spoiler underside, brake light, shark fin, drip seams
    lip = np.vstack([[(-3.50, .57)], tail * [.999, .97], [(-3.50, -.57)]])
    s.add('Body', 'gloss_black', panel(lambda p: np.c_[p, roof(p)[:, 2] - .030 - .05 * ease((p[:, 0] + 3.80) / .25)], lip, r=0, h=.06, thick=0, out=(0, 0, -1)))
    s.add('Body', 'tail_red', softbox((.016, .42, .012), .005, (-3.776, 0, 1.676), 3))
    def fin(v): k = np.clip(v[:, 2] / .062 + .5, 0, 1); return np.c_[v[:, 0] - .07 * k, v[:, 1] * (1 - .72 * k ** .7), v[:, 2]]
    s.add('Body', 'gloss_black', softbox((.17, .075, .062), .024, (-3.10, 0, 1.785), 6, fn=fin))
    d = np.c_[xs[6:-2], ye[6:-2] - .105]; both(s, 'satin_black', 'Body', sweep(roof(d) + [0, 0, .0005], up, .005, .003, k=1))


def screens(s):
    fwd, aft = (1, 0, 1), (-1, 0, 1)
    w = rnd([(-.885, .105), (.885, .105), (.885, .935), (-.885, .935)], .05)
    s.add('Body', 'gloss_black', panel(screen(), rnd([(-1, -.06), (1, -.06), (1, 1), (-1, 1)], .01), [w], r=0, h=.05, thick=.02, out=fwd))
    s.add('Glass', 'glass', panel(screen(-.003), w, r=0, h=.07, thick=0, out=fwd)); s.add('Body', 'satin_black', loop(screen(.001), w, .010, .008, h=.06, k=1))
    hw = rnd([(-.76, .16), (.76, .16), (.70, .80), (-.70, .80)], .09)
    s.add('Body', 'gloss_black', panel(hatch(), rnd([(-1, -.02), (1, -.02), (1, 1), (-1, 1)], .01), [hw], r=0, h=.06, thick=.02, out=aft)); s.add('Glass', 'glass', panel(hatch(-.003), hw, r=0, h=.08, thick=0, out=aft))
    s.add('Interior', 'satin_black', softbox((.03, .25, .065), .014, (-1.30, 0, 1.585), 4), tube([(-1.30, 0, 1.60), (-1.26, 0, 1.66)], .010)); s.add('Interior', 'mirror', softbox((.004, .225, .045), .0019, (-1.3165, 0, 1.585), 2))
    for y0, y1, t0, t1 in ((.10, -.62, .035, .10), (.66, -.02, .02, .115)):                                                  # wipers
        line = lambda v: np.c_[(y0 + (y1 - y0) * v) / .78, t0 + (t1 - t0) * v]; v = np.linspace(0, 1, 16); P = screen(.018)(line(v))
        s.add('Body', 'satin_black', sweep(P, fwd, .014, .012, k=1, taper=np.interp(v, [0, .3, 1], [1.3, 1, .7])), softbox((.07, .05, .035), .014, P[0] + [.01, 0, -.004], 2))
        s.add('Body', 'matte_black', sweep(screen(.008)(line(v * .88 + .16) + [0, .012]), fwd, .010, .016, k=1))


# ---------------------------------------------------------------- front
def bonnet(s):
    up = (0, 0, 1); front = lambda y: .755 - .10 * (np.abs(y) / .455) ** 2.4; back = lambda y: -.205 - .43 * (np.abs(y) / .80) ** 1.7
    ys = np.linspace(.004, YH(.655) - .006, 14); xr = np.linspace(front(ys[-1]) - .006, back(.74), 26); yb = np.linspace(YH(xr[-1]) - .006, .004, 14)
    both(s, 'paint', 'Body', panel(top, np.vstack([np.c_[front(ys), ys], np.c_[xr, YH(xr) - .006], np.c_[back(yb), yb]]), r=.007, h=.04, thick=.03, out=up))
    yc = np.linspace(0, .775, 16); cowl = np.vstack([np.c_[back(yc) - .009, yc], np.c_[-.585 - .06 * (yc[::-1] / .782) ** 2.2, yc[::-1]]])
    both(s, 'gloss_black', 'Body', panel(top, cowl, r=.005, h=.045, thick=.03, out=up, sharp=lambda m: m[:, 1] < .002))
    # fender crowns: from the shoulder seam in to the bonnet shut line
    u = np.linspace(uf(.425), ux(-.70), 60); c, n = plan(u); rim = c - n * (TUCK(ZT(c[:, 0]) - RS) + RS)[:, None]; rim = rim[rim[:, 1] > YH(rim[:, 0]) + .012]
    xi = np.linspace(-.70, rim[0, 0], 34); s.add('Chassis', 'matte_black', panel(lambda p: top(p) - [0, 0, .045], np.vstack([rim * [1, .985], (rim * [1, -.985])[::-1]]), r=0, h=.09, thick=0, out=up))
    both(s, 'paint', 'Body', panel(top, np.vstack([rim, np.c_[xi, YH(xi)]]), r=.006, h=.04, thick=.03, out=up, sharp=lambda m: m[:, 1] > YH(m[:, 0]) + .006))


def nose(s):
    P, B, G, X = 'paint', 'Body', 'gloss_black', (1, 0, 0); S = wall(); seam = .822; aF = angz(seam)
    lamp = rnd(YF([(.868, .988), (.502, .988), (.496, .882), (.690, .874), (.725, .854), (.858, .858), (.874, .880)]), [.03, .012, .02, .03, .03, .03, .02])
    upper = np.vstack([XZ(arch(0, 180 - angz(.388), aF + 1)), [(ux(.50), seam + .006)], YF([(.885, .835), (.43, .835)]), topline(uf(.43), ux(DX0 + .003)), XZ([(DX0 + .003, .388)])])
    both(s, P, B, panel(S, upper, [lamp], r=.007, h=.038, thick=.035, out=WOUT, sharp=lambda m: m[:, 1] > vtop(m[:, 0]) - .004))
    scoop = rnd(YF([(.475, .812), (.880, .812), (.872, .660), (.820, .622), (.475, .612)]), [.012, .012, .05, .04, .012])
    intake = rnd(YF([(.440, .560), (.850, .572), (.872, .54), (.868, .375), (.835, .338), (.56, .322), (.440, .425)]), [.012, .03, .02, .04, .03, .03, .02])
    bumper = np.vstack([YF([(.403, .829), (.885, .829)]), [(ux(.50), seam)], XZ(arch(0, aF, angz(.275))), XZ([(.40, .262)]), YF([(.60, .262), (.403, .345)])])
    both(s, P, B, panel(S, bumper, [scoop, intake], r=.010, h=.036, thick=.06, out=WOUT))
    # headlamp: chrome surround, dark bowl, projector, light bar, lens
    both(s, 'chrome', B, loop(S, lamp, .016, .020, h=.02)); both(s, G, B, panel(wall(-.055), about(lamp, 1.03), r=0, h=.05, thick=0, out=WOUT)); both(s, 'lens', 'Glass', panel(wall(-.004), about(lamp, .97), r=.006, h=.05, thick=0, out=WOUT))
    at = YF([(.812, .925)]); q0 = wall(-.030)(at)[0]; nn = np.r_[plan(at[:, 0])[1][0], 0]; a = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    both(s, 'chrome', B, sweep(q0 + .045 * (np.cos(a)[:, None] * A([-nn[1], nn[0], 0]) + np.sin(a)[:, None] * A([0, 0, 1])), nn, .010, .016, closed=True))
    both(s, 'reflector', B, softbox((.050, .050, .050), .0249, q0, 3)); both(s, G, B, softbox((.07, .07, .07), .0349, q0 - nn * .022, 3))
    both(s, 'reflector', B, trim(wall(-.028), YF([(.735, .925), (.590, .930)]), .014, .014, h=.03), loop(wall(-.028), rnd(YF([(.745, .900), (.712, .900), (.712, .948), (.745, .948)]), .012), .006, .008, h=.02), loop(wall(-.030), rnd(YF([(.60, .905), (.56, .905), (.56, .955), (.60, .955)]), .008), .005, .008, h=.02))
    both(s, 'lamp_white', B, trim(wall(-.020), YF([(.728, .927), (.605, .931)]), .005, .006, h=.03)); both(s, 'satin_black', B, trim(wall(-.034), YF([(.865, .878), (.52, .888)]), .030, .03, h=.04))
    # stepped scoop below the lamp with ledges, and the meshed lower intake
    both(s, G, B, panel(wall(-.035), about(scoop, 1.03), r=0, h=.05, thick=0, out=WOUT))
    both(s, P, B, trim(wall(-.020), YF([(.480, .800), (.872, .800)]), .03, .03), trim(wall(-.014), YF([(.480, .688), (.866, .700)]), .012, .03), trim(wall(-.006), YF([(.480, .640), (.840, .650)]), .012, .03), trim(wall(-.02), YF([(.50, .372), (.855, .385)]), .014, .03))
    both(s, 'intake', B, panel(wall(-.050), about(intake, 1.04), r=0, h=.05, thick=0, out=WOUT, uv=19.)); both(s, 'chrome', B, trim(S, YF([(.445, .462), (.868, .476)]), .018, .020, -.002))
    both(s, 'marker', B, panel(wall(.005), rnd(XZ([(.550, .798), (.375, .790), (.387, .758), (.535, .766)]), .010), r=.006, h=.03, thick=.012, out=WOUT))
    s.add(B, 'plaque', decal_on(wall(.0085), ux(-.622), .742, .026, .132), decal_on(wall(.0085), ux(-.622), .742, .026, .132).mirror()); both(s, 'chrome', B, panel(wall(.007), rnd(XZ([(-.604, .672), (-.640, .672), (-.640, .812), (-.604, .812)]), .018), r=.005, h=.02, thick=.01, out=WOUT))
    both(s, 'satin_chrome', B, softbox((.012,) * 3, .0058, wall(.001)(YF([(.835, .598)]))[0], 2), softbox((.012,) * 3, .0058, (.902, .33, .50), 2))
    # projecting centre section: plate panel, lower mesh, bright skid plate
    C = lambda o=0.: (lambda p: np.c_[.912 - .10 * p[:, 0] ** 2 - .05 * np.clip(.40 - p[:, 1], 0, 1) + o, p]); m1 = rnd([(.365, .435), (.095, .435), (.095, .355), (.365, .360)], .008)
    s.add(B, P, panel(C(), [(.397, .30), (.397, .645), (-.397, .645), (-.397, .30)], [m1, m1 * [-1, 1]], r=.008, h=.04, thick=.12, out=X)); both(s, 'intake', B, panel(C(-.035), m1, r=0, h=.06, thick=0, out=X, uv=16.))
    s.add(B, 'satin_black', panel(C(.008), rnd([(.272, .447), (.272, .588), (-.272, .588), (-.272, .447)], .006), r=.004, h=.05, thick=.014, out=X)); s.add(B, G, panel(C(.004), rnd([(.075, .338), (.075, .440), (-.075, .440), (-.075, .338)], .004), r=.003, h=.05, thick=.01, out=X))
    s.add(B, 'monogram', decal((.9225, 0, .519), (0, 1, 0), (0, 0, 1), .150, .178))
    K = lambda p: np.c_[.922 - .16 * p[:, 0] ** 2 - .34 * np.clip(.335 - p[:, 1], 0, 1) ** 1.3 - .10 * np.clip(np.abs(p[:, 0]) - .38, 0, 1), p]; slot = rnd([(.335, .283), (.135, .283), (.150, .300), (.320, .300)], .004)
    s.add(B, 'satin_chrome', panel(K, rnd([(.530, .252), (.390, .340), (-.390, .340), (-.530, .252)], [.01, .02, .02, .01]), [slot, slot * [-1, 1]], r=.010, h=.035, thick=.06, out=(1, 0, .1))); both(s, 'matte_black', B, panel(lambda p: K(p) - [.016, 0, 0], slot, r=0, h=.05, thick=0, out=X))
    # cap in front of the bonnet shut line, wrapping over the grille, and its cheeks
    def cap(p):
        y, t = p[:, :1], p[:, 1:] * np.pi / 2; q = np.abs(y) / .448; x0 = .764 - .10 * q ** 2.4; z0 = top(np.c_[x0, y])[:, 2:]
        return np.c_[x0 + (.852 - .05 * q ** 2 - x0) * np.sin(t), y, (1.075 - .06 * q ** 2.4) * (1 - np.cos(t)) + z0 * np.cos(t)]
    s.add(B, P, panel(cap, [(-.448, 0), (.448, 0), (.448, 1), (-.448, 1)], r=0, h=.05, thick=0, out=(1, 0, 1)))
    both(s, P, B, panel(lambda p: np.c_[p[:, 0], .447 - .03 * np.clip(p[:, 0] - .80, 0, 1), p[:, 1]], [(.62, .55), (.905, .55), (.895, .66), (.855, 1.00), (.80, 1.03), (.655, 1.09), (.62, 1.09)], r=0, h=.05, thick=0, out=(0, 1, 0)),
         panel(lambda p: np.c_[.905 - .13 * np.clip(p[:, 1] - .62, 0, 1) - .10 * (p[:, 0] - .41), p], [(.404, .61), (.449, .61), (.449, 1.02), (.404, 1.035)], r=0, h=.04, thick=0, out=X))


def grille(s):
    G = lambda o=0.: (lambda p: np.c_[.922 - .115 * np.clip(p[:, 1] - .62, 0, 1) - .06 * p[:, 0] ** 2 - .22 * np.clip(p[:, 1] - .985, 0, 1) ** 1.2 + o, p])
    ys = np.linspace(.408, -.408, 21); outer = np.vstack([np.c_[ys, 1.092 - .030 * (np.abs(ys) / .408) ** 2.4], [(-.404, .618), (.404, .618)]])
    s.add('Body', 'chrome', panel(G(), rnd(outer, [.014] + [0] * 19 + [.014, .02, .02]), [rnd([(.368, .968), (.368, .670), (-.368, .670), (-.368, .968)], .008)], r=.013, h=.03, thick=.10, out=(1, 0, .1)))
    s.add('Body', 'matte_black', panel(G(-.085), [(.38, .98), (.38, .66), (-.38, .66), (-.38, .98)], r=0, h=.1, thick=0, out=(1, 0, 0)))
    for y in (np.arange(16) - 7.5) * .0462:
        z = np.linspace(.664, .974, 6); s.add('Body', 'chrome', sweep(G(-.014)(np.c_[np.full(6, y), z]), (1, 0, 0), .0135, .026, .006, cap=False))
    c = G(.002)(A([(0, 1.022)]))[0]; q = resample(rnd([(-.017, -.031), (.017, -.031), (.017, .031), (-.017, .031)], .01), .01)
    s.add('Body', 'gloss_black', softbox((.010, .036, .064), .0048, c, 3)); s.add('Body', 'chrome', sweep(np.c_[q[:, 0] * 0, q] + c + [.004, 0, 0], (1, 0, 0), .005, .005, closed=True, k=2)); s.add('Body', 'monogram', decal(c + [.0068, 0, 0], (0, 1, 0), (0, 0, 1), .024, .034))
    # mascot: plinth, leaning figure, swept wings
    b = A([.805, 0, 1.150]); M, F = 'Mascot', 'figurine'; s.pivot[M] = tuple(b); s.add(M, 'chrome', softbox((.100, .100, .022), .010, b + [0, 0, .008], 4), softbox((.066, .062, .026), .012, b + [0, 0, .028], 4))
    s.add(M, F, tube(b + A([(-.004, 0, .034), (.002, 0, .058), (.008, 0, .082), (.012, 0, .104), (.018, 0, .122)]), .0155, k=4, taper=[1.5, 1.1, .85, 1.1, .7]), softbox((.022, .020, .026), .0099, b + [.024, 0, .134], 3), softbox((.050, .026, .030), .0125, b + [-.012, 0, .046], 4))
    t = np.linspace(0, 1, 10)
    for q in (-1, 1):
        P = b + np.c_[.008 - .050 * t ** 1.2, q * (.008 + .056 * t ** .85), .092 + .098 * t]
        s.add(M, F, sweep(P, unit(A([.95, -q * .10, .30])), .050, .020, .0095, k=4, taper=np.interp(t, [0, .25, .65, .9, 1], [.45, .72, 1.05, .85, .35]), uv=9.))


# ---------------------------------------------------------------- tail
def tail(s):
    P, B = 'paint', 'Body'; S = wall(); m = .115; uh = ur(.655); seam = .832; aR = 180 - angz(seam); flip = lambda q: np.c_[2 * LEN - q[:, 0], q[:, 1]]
    mid = lambda q: np.c_[LEN - A(q)[:, 0], A(q)[:, 1]]                  # (y, z) across the tailgate -> (u, v)
    lamp = rnd(YR([(.842, .872), (.842, 1.168), (.690, 1.180), (.690, .872)]), .016)
    lead = XZ(np.vstack([[(DX2 - .003, .84)], arch(WB, angz(.62, .58), angz(.40, .58), .576, 6), [(WB + ARCH, .40)]]))         # shut line follows the arch lip
    both(s, P, B, panel(S, np.vstack([lead, XZ(arch(WB, 0, aR, n=34)), [(uh - .003, seam)], topline(uh - .003, ux(DX2 - .003), m)]), [lamp], r=.007, h=.042, thick=.04, out=WOUT))
    low = np.vstack([XZ(arch(WB, aR, 180 - angz(.505), n=10)), XZ([(-3.82, .505), (-3.98, .575)]), YR([(.87, .655)]), [(uh - .003, .668), (uh - .003, seam - .006)]]); both(s, P, B, panel(S, low, r=.007, h=.042, thick=.04, out=WOUT))
    plate = rnd([(-.405, 1.140), (.405, 1.140), (.405, 1.130), (.360, .955), (.400, .925), (-.400, .925), (-.360, .955), (-.405, 1.130)], .010); u = np.linspace(uh + .003, 2 * LEN - uh - .003, 40)
    s.add(B, P, panel(S, np.vstack([[(u[0], .672), (u[-1], .672)], np.c_[u, vtop(u, m)][::-1]]), [mid(plate)], r=.007, h=.045, thick=.05, out=WOUT), panel(wall(-.035), mid(plate * [1.02, 1]), r=0, h=.06, thick=0, out=WOUT))
    s.add(B, P, trim(S, mid([(.398, 1.135), (-.398, 1.135)]), .036, .040, .002, h=.05), trim(S, mid([(.402, .915), (-.402, .915)]), .014, .022, .002, h=.05), trim(S, [(uh + .01, .765), (2 * LEN - uh - .01, .765)], .012, .020, .002, h=.06))
    s.add(B, 'satin_black', panel(wall(-.027), mid(rnd([(.285, .965), (.285, 1.095), (-.285, 1.095), (-.285, .965)], .008)), r=.004, h=.06, thick=.008, out=WOUT), trim(S, [(uh + .01, .878), (2 * LEN - uh - .01, .878)], .004, .002, .0005, h=.06, k=1))
    back = (0, -1, 0), (0, 0, 1); s.add(B, 'monogram', decal((-4.3120, 0, 1.032), *back, .150, .172), decal((-4.3485, 0, 1.172), *back, .032, .050)); s.add(B, 'chrome', softbox((.022, .046, .086), .008, (-4.3370, 0, 1.172), 3))
    # lamps: red body, bright inset frame, textured core
    i = rnd(YR([(.803, .915), (.803, 1.128), (.728, 1.133), (.728, .915)]), .012); both(s, 'tail_red', B, panel(wall(.004), about(lamp, .965), r=.010, h=.03, thick=.03, out=WOUT)); both(s, 'chrome', B, loop(wall(.006), i, .012, .010, h=.02)); both(s, 'tail_core', B, panel(wall(.0065), i, r=0, h=.04, thick=0, out=WOUT, uv=9.))
    both(s, 'marker_red', B, panel(wall(.005), rnd(XZ([(-3.93, .772), (-4.06, .778), (-4.06, .806), (-3.93, .800)]), .010), r=.006, h=.03, thick=.012, out=WOUT))
    # bumper, exhausts, bright diffuser
    lo = np.vstack([XZ(arch(WB, 180 - angz(.499), 180 - angz(.30), n=6)), XZ([(-3.76, .285), (-3.92, .282)])]); hi = np.vstack([XZ([(-3.82, .499), (-3.98, .569)]), YR([(.87, .649), (.60, .664)])])
    ex = rnd(YR([(.812, .555), (.600, .565), (.580, .545), (.590, .452), (.612, .437), (.775, .440), (.800, .462)]), .014)
    s.add(B, 'satin_black', panel(wall(.014), np.vstack([lo, flip(lo)[::-1], flip(hi), hi[::-1]]), [ex, flip(ex)], r=.012, h=.042, thick=.06, out=WOUT)); both(s, 'chrome', B, loop(wall(.016), ex, .018, .030, h=.02)); both(s, 'matte_black', B, panel(wall(-.04), ex, r=0, h=.05, thick=0, out=WOUT))
    s.add(B, 'satin_chrome', panel(wall(.028), mid(rnd([(-.530, .535), (.530, .535), (.565, .318), (.42, .318), (.40, .350), (-.40, .350), (-.42, .318), (-.565, .318)], [.012, .012, .012, .006, .012, .012, .006, .012])), r=.010, h=.04, thick=.02, out=WOUT))


# ---------------------------------------------------------------- sills, arches, underside, mirrors
def lower(s):
    both(s, 'satin_black', 'Body', panel(wall(.004), XZ([(-.515, .255), (-2.775, .255), (-2.760, .380), (-.505, .380)]), r=.010, h=.05, thick=.08, out=WOUT)); C, K = 'Chassis', 'matte_black'
    for x in (0, WB):
        p = arch(x, -18, 198, .520, 44); both(s, 'gloss_black', 'Body', trim(wall(), XZ(p[p[:, 1] > .268]), .052, .020, r=.006))
        c = arch(x, -11, 191, .512, 30); V = np.vstack([np.c_[c[:, 0], np.full(30, v), c[:, 1]] for v in (.50, .965)]); i = np.arange(29)
        both(s, K, C, Mesh(V, unit(np.vstack([np.c_[x - c[:, 0], np.zeros(30), AZ - c[:, 1]]] * 2)), V[:, :2], np.vstack([np.c_[i, i + 1, i + 31], np.c_[i, i + 31, i + 30]])), panel(lambda p: np.c_[p[:, 0], np.full(len(p), .50), p[:, 1]], c, r=0, h=.2, thick=0, out=(0, 1, 0)))
        s.add(C, K, softbox((.07, 1.5, .07), .03, (x, 0, WZ), 2))
    for size, at in (((2.36, 1.74, .06), (-1.64, 0, .275)), ((.90, 1.02, .07), (.36, 0, .30)), ((1.36, 1.02, .07), (-3.50, 0, .30)), ((.32, 1.34, .05), (-3.98, 0, .315)), ((.22, 1.30, .05), (.60, 0, .285)), ((.03, 1.62, .78), (-.60, 0, .70)), ((.9, .98, .60), (.22, 0, .66))): s.add(C, K, softbox(size, .012, at, 3))


def mirrors(s):
    def pod(v): y = v[:, 1] / .11; return np.c_[v[:, 0] * (1 - .23 * np.abs(y)) - .035 * y, v[:, 1], v[:, 2] * (1 - .16 * y) + .006]
    for k, n in ((1, 'Door_FL'), (-1, 'Door_FR')):
        for m, g in (('paint', softbox((.115, .212, .138), .046, (-.905, 1.045, 1.300), 8, .004, pod)), ('gloss_black', sweep([(-.850, .835, 1.222), (-.868, .895, 1.228), (-.888, .965, 1.252)], (0, 0, 1), .070, .042, .018)), ('gloss_black', softbox((.13, .05, .06), .02, (-.845, .842, 1.222), 3)),
                     ('mirror', softbox((.004, .170, .104), .0019, (0, 0, 0), 2).rot('z', 17).move((-.963, 1.043, 1.302))), ('chrome', sweep([(-.838, .975, 1.262), (-.846, 1.10, 1.268)], (1, 0, 0), .006, .006, k=1))): s.add(n, m, g if k > 0 else g.mirror())


# ---------------------------------------------------------------- interior
def seat(s, x, y, w):
    I = 'Interior'; lean = lambda b, a, at: b.rot('y', a).move(at)
    g = [softbox((.60, w * .62, .17), .055, (x + .30, y, .685), 5, .020), softbox((.60, w * .62, .22), .05, (x + .28, y, .545), 3, .004), lean(softbox((.17, w * .62, .62), .06, seg=5, puff=.018), -15, (x - .105, y, 1.020)), lean(softbox((.12, w * .97, .62), .05, seg=3), -15, (x - .165, y, .995)), lean(softbox((.125, .285, .235), .055, seg=5, puff=.014), -8, (x - .205, y, 1.440))]
    for q in (-1, 1): g += [softbox((.58, w * .205, .205), .050, (x + .29, y + q * w * .405, .690), 4, .012), lean(softbox((.15, w * .21, .56), .055, seg=5, puff=.012), -15, (x - .075, y + q * w * .395, 1.005))]
    s.add(I, 'leather', *g); s.add(I, 'chrome', *[tube([(x - .20, y + q, 1.28), (x - .205, y + q, 1.36)], .008) for q in (-.06, .06)]); s.add(I, 'satin_black', softbox((.50, w * .8, .14), .03, (x + .26, y, .40), 2))
    for z in (.90, 1.10): s.add(I, 'leather_seam', sweep([(x + .018 - (z - .72) * .268, y + v, z) for v in np.linspace(-w * .27, w * .27, 8)], (1, 0, .2), .004, .004, k=1))


def interior(s):
    I, L = 'Interior', 'leather'; s.add(I, 'carpet', softbox((2.35, 1.66, .03), .012, (-1.85, 0, .318), 3), softbox((.95, 1.02, .04), .01, (-3.45, 0, .56), 2))
    for y in (.44, -.44): seat(s, -1.650, y, .52); seat(s, -2.580, y * .97, .56)
    s.add(I, L, softbox((.14, .26, .60), .05, seg=5, puff=.01).rot('y', -15).move((-2.68, 0, 1.0)), softbox((.58, .25, .22), .05, (-2.27, 0, .66), 5, .012), softbox((.95, .21, .34), .05, (-1.42, 0, .62), 6, .008), softbox((.40, .20, .05), .022, (-1.62, 0, .815), 4, .006)); s.add(I, 'gloss_black', softbox((.38, .15, .02), .008, (-1.14, 0, .795), 3)); s.add(I, 'chrome', softbox((.05, .05, .045), .02, (-1.12, 0, .825), 3))
    # dashboard: padded tan top, dark fascia band, displays; steering wheel on the car's left
    def bow(v): q = (v[:, 1] / .8) ** 2; return np.c_[v[:, 0] - .06 * q, v[:, 1], v[:, 2] + .02 * (1 - q)]
    s.add(I, L, softbox((.40, 1.52, .10), .045, (-.885, 0, 1.232), 10, .004, bow), softbox((.26, 1.50, .30), .05, (-.86, 0, .87), 8, .004, bow)); s.add(I, 'gloss_black', softbox((.30, 1.50, .13), .03, (-.905, 0, 1.115), 8, 0, bow)); s.add(I, 'satin_black', softbox((.17, .40, .05), .02, (-.985, .39, 1.285), 5)); s.add(I, 'dash_display', decal((-1.062, .16, 1.120), (0, -1, 0), (0, 0, 1), .66, .105))
    c = A([-1.150, .40, 1.165]); ax = unit(A([-.90, 0, .42])); e1 = A([0, 1., 0]); e2 = np.cross(ax, e1); e2 = e2 * np.sign(e2[2]); a = np.linspace(0, 2 * np.pi, 48, endpoint=False); at = lambda a, r: r * (np.cos(a) * e1 + np.sin(a) * e2)
    s.add(I, 'satin_black', sweep([c + at(q, .185) for q in a], ax, .026, .028, closed=True, k=4), *[sweep([c - ax * .015, c + at(q, .178)], ax, .030, .012) for q in (0, np.pi, -np.pi / 2)], tube([c, c - ax * .16], .03)); s.add(I, 'gloss_black', softbox((.05, .13, .12), .022, seg=4).rot('y', 25).move(c))
    s.add(I, L, softbox((.78, 1.40, .04), .015, (-3.30, 0, 1.130), 4), softbox((.05, 1.06, .62), .02, (-2.93, 0, .84), 3))
    both(s, 'headliner', I, *[sweep(flank(-.074)(A(q)), (0, 1, .3), w, .02, .008) for q, w in (([(-1.890, 1.22), (-2.00, 1.68)], .09), ([(-2.81, 1.22), (-2.74, 1.67)], .06))])
    both(s, L, I, sweep(flank(-.06)(np.c_[np.linspace(-2.93, -3.55, 6), np.full(6, 1.205)]), (0, 1, .3), .05, .04, .018))
    both(s, L, I, panel(lambda p: np.c_[p[:, 0], np.full(len(p), .845), p[:, 1]], [(-2.97, .95), (-3.55, .95), (-3.60, 1.2), (-2.97, 1.2)], r=0, h=.2, thick=0, out=(0, -1, 0), uv=5.))


# ---------------------------------------------------------------- doors
def door_outline(i, m=.012):
    if i == 0: return np.vstack([XZ([(DX0 - .003, .388), (DX1 + .003, .388)]), topline(ux(DX1 + .003), ux(DX0 - .003), m)])
    return np.vstack([XZ([(DX1 - .003, .388)]), XZ(arch(WB, angz(.388, .58), angz(.62, .58), .582, 8)), XZ([(DX2 + .003, .84)]), topline(ux(DX2 + .003), ux(DX1 - .003), m)])


OPEN = {0: -64, 1: 68}                                                   # degrees, left side: front doors hinge forward, rear doors hinge aft


def door(i):
    """One left-hand coach door as (material, mesh) pairs: skin, window frame and glass, brightwork, trimmed inner face."""
    S = wall(); F = flank(); a, b = [(DX0 - .020, DX1 + .012), (DX1 - .012, -2.665)][i]; z = 1.092; h0, h1 = ux([(-1.600, -1.862), (-1.878, -2.140)][i]); g = np.linspace(0, 1, 14); q = np.c_[h0 + (h1 - h0) * g, np.full(14, z)]; n = np.c_[plan(q[:, 0])[1], g * 0]
    r = [('paint', panel(S, door_outline(i), r=.006, h=.045, thick=.088, out=WOUT)), ('chrome', trim(S, XZ([(a, .486), (b, .486)]), .034, .020, .006, h=.08)), ('matte_black', trim(S, [(h0 - .012, z - .012), (h1 + .012, z - .012)], .050, .010, .0005, h=.03)),
         ('chrome', sweep(S(q) + n * (.030 * np.minimum(1, np.sin(g * np.pi) * 2.2 + .25))[:, None], n, .030, .018, .008))]
    # window frame: its bright edge closes up against the body's cant rail to read as one strip
    lo = 1.180; e = .003; gl = rnd([WF, WM][i], .03)
    if i == 0: head = rail(.014, x1=XB(1.68) + e); frame = np.vstack([[(-.770, lo)], head, [(XB(1.30) + e, 1.30), (XB(1.205) + e, 1.205), (XB(lo) + e, lo)]]); w0, w1 = -.775, XB(1.238) + e
    else: head = rail(.014, XB(1.68) - e, XC(1.675) + e); frame = np.vstack([[(XB(lo) - e, lo), (XB(1.205) - e, 1.205), (XB(1.30) - e, 1.30)], head, [(XC(1.25) + e, 1.25), (XC(1.205) + e, 1.205), (XC(lo) + e, lo)]]); w0, w1 = XB(1.238) - e, XC(1.238) + e
    r += [('paint', panel(F, frame, [gl], r=.003, h=.045, thick=.036, out=SIDE, back=True)), ('glass', panel(flank(-.016), gl, r=0, h=.09, thick=0, out=SIDE)), ('gloss_black', loop(F, gl, .020, .016, -.006, h=.05, k=2)),
          ('chrome', trim(F, rail(.021, head[0, 0] - .006, head[-1, 0] + .006), .012, .016, .004, h=1, r=.004)), ('chrome', trim(F, [(w0, 1.238), (w1, 1.238)], .026, .020, .005, h=.08))]
    # inner face: black shell, tan card, padded top roll, armrest, pocket, framed handle
    K = lambda o: (lambda p: np.c_[p[:, 0], plan(ux(p[:, 0]))[0][:, 1] - .088 - o, p[:, 1]]); inn = (0, -1, 0)
    shell = [A([(DX0 - .004, .392), (DX1 + .004, .392), (DX1 + .004, 1.205), (DX0 - .004, 1.205)]), np.vstack([[(DX1 - .004, .392)], arch(WB, angz(.392, .59), angz(.62, .59), .586, 8), [(DX2 + .006, .84), (DX2 + .006, 1.205), (DX1 - .004, 1.205)]])][i]
    x0, x1 = [(-.775, -1.800), (-1.955, -2.800)][i]; xm = (x0 + x1) / 2; xl = [x1, -2.655][i]; put = lambda mat, o, poly, holes=(), **k: r.append((mat, panel(K(o), poly, holes, out=inn, uv=5., **k)))
    put('gloss_black', 0., shell, r=0, h=.09, thick=0)
    put('leather', .026, rnd([(x0, .450), (xl, .450), (x1, [.62, .80][i]), (x1, 1.170), (x0, 1.170)], [.07, .07, .05, .03, .03]), r=.018, h=.045, thick=.028)
    put('leather', .036, rnd([(x0 - .05, .490), (xl + .04, .490), (x1 + .05, [.60, .78][i]), (x1 + .05, .790), (x0 - .05, .790)], .03), r=.010, h=.045, thick=.014)
    cap = np.linspace(x0 + .02, x1 - .02, 12); roll = K(.030)(np.c_[cap, np.full(12, 1.192)]); r.append(('leather', sweep(roll, (0, 0, 1), .085, .056, .024, k=4, uv=5.)))
    arm = K(.058)(A([(xm, .868)]))[0]; r += [('leather', softbox((.56, .085, .070), .030, arm, 6, .006)), ('gloss_black', softbox((.17, .030, .010), .004, arm + [.12, -.004, .037], 2))] + [('satin_chrome', softbox((.026, .014, .010), .004, arm + [.07 + .034 * k, -.004, .043], 2)) for k in range(4)]
    r.append(('leather_seam', sweep(K(.027)(np.c_[np.linspace(x0 - .03, x1 + .03, 10), np.full(10, .945)]), (0, -1, 0), .005, .003, k=1)))
    xh = xm - .02; box = lambda w, h: rnd([(xh - w, 1.052 - h), (xh + w, 1.052 - h), (xh + w, 1.052 + h), (xh - w, 1.052 + h)], .012); put('matte_black', .0275, box(.070, .028), r=0, h=.05, thick=0)
    ring = resample(box(.074, .032), .015); r += [('chrome', sweep(K(.028)(ring), (0, -1, 0), .010, .010, closed=True, k=2)), ('chrome', sweep(K(.034)(A([(xh - .045, 1.052), (xh + .045, 1.052)])), (0, -1, 0), .020, .008, .003)), ('chrome', softbox((.024, .014, .024), .0069, K(.028)(A([(xh + .125, 1.052)]))[0], 3))]
    if i == 0:                                                           # speaker ahead of the armrest
        c = K(.028)(A([(-.905, 1.045)]))[0]; t = np.linspace(0, 2 * np.pi, 32, endpoint=False); r += [('chrome', sweep(c + .046 * np.c_[np.cos(t), t * 0, np.sin(t)], (0, -1, 0), .010, .012, closed=True, k=2)), ('satin_chrome', softbox((.084, .012, .084), .0059, c, 4, fn=lambda v: v * np.c_[[1 / max(1, np.hypot(x, z_) / .042) for x, _, z_ in v]] ))]
    return r


def doors(s):
    for i in (0, 1):
        for side in (1, -1):
            n = f'Door_{"FR"[i]}{"L" if side > 0 else "R"}'; x = [DX0, DX2][i]; s.pivot[n] = (x, side * (plan(ux(x))[0][0, 1] - .012), .8); s.swing[n] = OPEN[i] * side
            for mat, m in door(i): s.add(n, mat, m if side > 0 else m.mirror())


def doorway(s):
    """What the open doors expose: sill, tread plate, shut faces and the centre pillar."""
    B, G = 'Body', 'gloss_black'
    both(s, G, B, panel(lambda p: np.c_[p, np.full(len(p), .386)], [(-.71, .60), (-.71, .935), (-2.76, .935), (-2.76, .60)], r=0, h=.2, thick=0, out=(0, 0, 1)), panel(lambda p: np.c_[np.full(len(p), DX0 + .004), p], [(.60, .385), (.93, .385), (.93, 1.12), (.86, 1.20), (.60, 1.20)], r=0, h=.1, thick=0, out=(-1, 0, 0)))
    lead = np.vstack([arch(WB, angz(.386, .58), angz(.62, .58), .576, 8), [(DX2 - .004, .84), (DX2 - .004, 1.21)]]); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lead, axis=0), axis=1))]
    both(s, G, B, panel(lambda p: np.c_[np.interp(p[:, 0], t, lead[:, 0]), p[:, 1], np.interp(p[:, 0], t, lead[:, 1])], [(0, .55), (t[-1], .55), (t[-1], .86), (t[-2], .94), (0, .94)], r=0, h=.06, thick=0, out=(1, 0, .2)))
    both(s, 'satin_chrome', B, softbox((1.02, .022, .008), .003, (-1.29, .905, .390), 2), softbox((.70, .022, .008), .003, (-2.31, .905, .390), 2)); both(s, 'carpet', B, softbox((2.0, .26, .02), .008, (-1.75, .72, .392), 2))


def shade(mat, m):
    """Baked cabin occlusion (vertex colour): floor and footwells fall off into shadow."""
    if mat not in ('leather', 'carpet', 'headliner', 'leather_seam'): return None
    k = (.34 + .66 * ease((m.v[:, 2] - .34) / .78)) * np.where(m.n[:, 2] < -.3, .72, 1)
    return np.where(np.abs(m.v[:, 1]) < .86, k, np.maximum(k, .80))


def build(path):
    s = Scene(); materials(s)
    for part in (greenhouse, interior, bonnet, nose, grille, roofing, screens, tail, lower, doors, mirrors, doorway): part(s)
    wheel(s, 'Wheel_FL', 0, 1); s.copies = {n: ('Wheel_FL', (x, k * .842, WZ), 'turn' if k < 0 else '') for n, x, k in (('Wheel_FR', 0, -1), ('Wheel_RL', WB, 1), ('Wheel_RR', WB, -1))}
    s.write(path, 1 / 24, 'ToySUV', shade)


if __name__ == '__main__':
    build(str(Path(__file__).resolve().parents[2] / 'assets' / 'models' / 'luxury-suv.glb'))
