"""Builds the toy off-roader as GLB.  Run:  py -3.12 scripts/car/offroad_suv.py   (needs numpy, scipy, pillow)
Same conventions as luxury_suv.py: full-size metres, x forward from the front axle, y to the car's left, z up, exported at 1:24.
Dimensions are read off the 360-degree reference sheet."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from meshkit import *
from luxury_suv import ruled, seat, shade
import textures as T

WB, WZ, WR, RIM = -3.022, .415, .415, .310          # rear axle x, axle height, tyre and rim radius
AR = .515                                           # wheel-arch opening radius
DX0, DX1, DX2 = -.712, -1.816, -2.830               # door shut lines
CLAD = .600                                         # top of the black lower cladding

PL = A([(.760, 0), (.752, .2), (.722, .40), (.662, .55), (.570, .67), (.450, .775), (.310, .855), (.120, .908), (-.15, .930), (-.60, .934), (-1.5, .934),
        (-2.6, .934), (-3.15, .930), (-3.46, .915), (-3.62, .872), (-3.695, .780), (-3.715, .62), (-3.722, .35), (-3.725, 0)])
ZT = PchipInterpolator([-3.9, -1.4, -.9, -.5, -.2, .2, .5, .7, .9], [1.372, 1.372, 1.352, 1.300, 1.268, 1.222, 1.185, 1.158, 1.150])   # shoulder height
TUCK = PchipInterpolator([.2, .31, .42, .60, .90, 1.10, 1.25, 1.40], [.060, .040, .012, 0, 0, .008, .024, .030])
SHELL = Shell(PL, ZT, TUCK, .042)
plan, wall, vtop, topline, XZ, YF, YR, ux, uf, ur, LEN, WOUT = (getattr(SHELL, k) for k in 'plan wall vtop topline XZ YF YR ux uf ur LEN out'.split())
trim = lambda S, pts, w, t, off=0., h=.04, closed=False, **k: strip(S, pts, w, t, off, h, closed, WOUT, **k)
loop = lambda S, pts, w, t, off=0., h=.03, **k: trim(S, pts, w, t, off, h, True, **k)
arch = lambda x, a0, a1, r=AR, n=30: circ((x, WZ), r, a0, a1, n)
angz = lambda z, r=AR: np.degrees(np.arcsin((z - WZ) / r))
mir = lambda q: A(q) * [-1, 1]
rear = lambda q: np.c_[LEN - A(q)[:, 0], A(q)[:, 1]]                     # (y, z) across the tail -> (u, v)
tail2 = lambda q: np.c_[2 * LEN - A(q)[:, 0], A(q)[:, 1]]                # mirror a tail polygon to the other side
UP, FWD, AFT, IN = (0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, -1, 0)

# bonnet: raised flat centre, falling to the fender edges
HC = PchipInterpolator([-.65, -.30, .05, .35, .55, .68, .80], [1.384, 1.364, 1.332, 1.282, 1.222, 1.172, 1.120])
YC = lambda x: np.interp(x, [-.35, .70], [.415, .500]); YH = .800


def top(p):
    x, y = p[:, 0], np.abs(p[:, 1]); e = ZT(x) + .002; d = HC(x) - e; q = y - YC(x)
    f = 1 - .42 * ease(q / .060) - .58 * ease((q - .03) / (.86 - YC(x))); return np.c_[x, p[:, 1], e + d * f + .006 * np.exp(-((q + .01) / .02) ** 2)]


YB = PchipInterpolator([-3.75, -3.60, -3.40, -2.6, -1.2, -.80, -.50], [.812, .832, .842, .846, .846, .836, .815])
WSL, WST = A([-.655, .790, 1.315]), A([-1.115, .682, 1.792]); ZE = 1.800                  # screen corners, height where the white roof starts


def flank(off=0.):
    def S(p):
        x, z = p[:, 0], p[:, 1]; y = YB(x) - .235 * (z - 1.36); d = -(x - WSL[0]) * .72 - (z - WSL[2]) * .69; k = np.clip(1 - np.clip(d, 0, .05) / .05, 0, 1)
        y = y - .075 * np.clip((-3.54 - x) / .16, 0, 1.2) ** 2                  # rounds into the tail
        return np.c_[x, y - .04 * (1 - np.sqrt(1 - k * k * .98)) + off, z]
    return S


SIDE = lambda P: np.tile([0, 1., .05], (len(P), 1))
screen = ruled(WSL, A([-.520, 0, 1.372]), WST, A([-1.000, 0, 1.838]), .012)
RX = lambda z: -3.712 + .115 * (z - 1.36)                                # upper tail surface
_yr = np.linspace(-.675, .675, 21); _xs = np.linspace(-1.13, -3.625, 44)
ROOF = np.vstack([np.c_[-1.002 - .118 * (np.abs(_yr) / .69) ** 2.2, _yr], np.c_[_xs, flank()(np.c_[_xs, np.full(44, ZE)])[:, 1]],
                  np.c_[RX(1.8) + .045 * (np.abs(_yr) / .80) ** 5, -_yr * .94], np.c_[_xs[::-1], -flank()(np.c_[_xs[::-1], np.full(44, ZE)])[:, 1]]])
_ra, _rb = ROOF, np.roll(ROOF, -1, 0)


def roof(p):
    """White roof: upright sides rounding into a nearly flat top; its edge lands on the cabin surfaces."""
    d, _ = seg_dist(p, _ra, _rb); x, y = p[:, 0], p[:, 1]; k = np.clip(1 - d / .17, 0, 1)
    edge = ZE + .038 * (1 - np.clip(np.abs(y) / .69, 0, 1) ** 2.2) * ease((x + 1.5) / .45); crest = 1.928 - .010 * (y / .7) ** 2 - .030 * ease((x + 1.65) / .6)
    return np.c_[x, y, crest - (crest - edge) * (1 - (1 - .97 * k ** 2.6) ** .5) / (1 - .03 ** .5)]


def materials(s):
    s.tex['leather_color'], s.tex['leather_normal'], s.tex['leather_orm'] = T.leather(); s.tex['tread_normal'], s.tex['tread_color'] = T.tread()
    s.tex['mesh_color'], s.tex['mesh_normal'] = T.lattice(); s.tex['vent_color'], s.tex['vent_normal'] = T.vent(); s.tex['lamp_color'], s.tex['lamp_normal'] = T.taillight()
    s.tex.update(wordmark=T.wordmark('DEFENDER'), oval=T.oval(), dash=T.dash(), flakes=T.flakes(), disc=T.drilled_disc())
    s.tex['abs_color'], s.tex['abs_normal'], s.tex['abs_orm'] = T.moulded_plastic(); s.tex['rubber_color'], s.tex['rubber_normal'], s.tex['rubber_orm'] = T.dusty_rubber(dust=.35); s.tex['brushed_color'], s.tex['brushed_normal'], s.tex['brushed_orm'] = T.brushed()
    tiled = lambda k, n, **q: {'index': k, 'extensions': {'KHR_texture_transform': {'scale': [n, n]}}, **q}
    def mould(c, rough, bump, n=6., kind='abs', metal=0., **q): return pbr(c, metal, rough, {'baseColorTexture': tiled(kind + '_color', n), 'metallicRoughnessTexture': tiled(kind + '_orm', n)}, normalTexture=tiled(kind + '_normal', n, scale=bump), **q)
    col = lambda k: {'baseColorTexture': {'index': k}}; nrm = lambda k, v: {'normalTexture': {'index': k, 'scale': v}}; two = {'doubleSided': True}; see = {'alphaMode': 'BLEND'}
    s.mats.update(
        paint=pbr(rgb(84, 109, 131), .38, .30, normalTexture=tiled('flakes', 5., scale=.10), **two, **coat(.02)), roof_white=pbr(rgb(240, 245, 250), 0, .28, **two, **coat(.03)),
        gloss_black=pbr([.006, .006, .0065, 1], 0, .12, **two, **coat(.02)), satin_black=mould(rgb(50, 51, 54), .80, .60, **two), matte_black=pbr([.005, .005, .005, 1], 0, .9, **two), rack=mould(rgb(40, 40, 42), .66, .85, 9., **two),
        silver=mould([.80, .79, .77, 1], .46, .30, 2.2, 'brushed', 1.), chrome=pbr([.90, .89, .87, 1], 1, .10), satin_chrome=pbr([.80, .77, .73, 1], 1, .27), alloy=pbr([.90, .89, .88, 1], 1, .28, **coat(.05)), disc=pbr([1, 1, 1, 1], 1, .32, col('disc')),
        glass=pbr([.02, .022, .024, .26], 0, .02, **see), glass_tint=pbr([.006, .007, .008, .72], 0, .03, **see), lens=pbr([.75, .8, .85, .12], 0, .02, **see),
        leather=pbr(rgb(52, 52, 55), 0, 1, {**col('leather_color'), 'metallicRoughnessTexture': {'index': 'leather_orm'}}, **nrm('leather_normal', .5), **two), leather_seam=pbr(rgb(110, 110, 112), 0, .7),
        headliner=pbr(rgb(120, 118, 114), 0, .95, **two), carpet=pbr(rgb(30, 30, 32), 0, 1), dash_display=pbr([1, 1, 1, 1], 0, .2, col('dash')),
        rubber=mould(rgb(40, 40, 41), 1., .50, 6., 'rubber'), tread=pbr([.022, .022, .022, 1], 0, .84, col('tread_color'), **nrm('tread_normal', 2.4)),
        mesh=pbr([.7, .7, .7, 1], .1, .5, col('mesh_color'), **nrm('mesh_normal', 1.)), vent=pbr([1, 1, 1, 1], .2, .45, col('vent_color'), **nrm('vent_normal', 1.)),
        wordmark=pbr([1, 1, 1, 1], .1, .35, col('wordmark'), alphaMode='MASK', alphaCutoff=.5), oval=pbr([1, 1, 1, 1], .1, .3, col('oval'), alphaMode='MASK', alphaCutoff=.5),
        reflector=pbr([.62, .63, .65, 1], 1, .22), mirror=pbr([.85, .87, .9, 1], 1, .02), lamp_white=pbr([.95, .95, .95, 1], 0, .2, emissiveFactor=[.55, .56, .58]),
        tail_red=pbr(rgb(222, 34, 24), 0, .12, emissiveFactor=[.28, .012, .006], **coat(.02)), tail_core=pbr([1, 1, 1, 1], 0, .2, col('lamp_color'), **nrm('lamp_normal', .8), emissiveFactor=[.08, .01, 0]), amber=pbr(rgb(236, 132, 30), 0, .15, emissiveFactor=[.20, .07, .004]),
        fin_red=pbr(rgb(92, 16, 20), 0, .2, **coat(.03)), box_yellow=mould(rgb(255, 200, 18), .60, .45, 1.2))


# ---------------------------------------------------------------- front
def bonnet(s):
    back = lambda y: -.255 - .155 * (np.abs(y) / YH) ** 2.2; u = np.linspace(0, uf(.85), 90); rim = SHELL.rim(u) - plan(u)[1] * .004; rim = rim[rim[:, 1] < YH - .004]; yb = np.linspace(YH - .004, .0, 18)
    vent = rnd([(.455, .505), (.320, .655), (-.250, .735), (-.290, .690), (-.120, .575)], [.03, .04, .02, .03, .05])
    outline = np.vstack([np.c_[rim[::-1, 0], -rim[::-1, 1]], rim[1:], np.c_[back(yb), yb], np.c_[back(yb[::-1][1:]), -yb[::-1][1:]]])
    s.add('Body', 'paint', panel(top, outline, [vent, vent * [1, -1]], r=.006, h=.036, thick=.03, out=UP)); both(s, 'vent', 'Body', panel(lambda p: top(p) - [0, 0, .006], about(vent, 1.03), r=0, h=.05, thick=0, out=UP, uv=3.6))
    yc = np.linspace(-.79, .79, 30); front = np.c_[back(yc) - .008, yc]; ws = np.c_[-.540 - .13 * (np.abs(yc[::-1]) / .79) ** 2.2, yc[::-1]]; s.add('Body', 'satin_black', panel(lambda p: top(p) - [0, 0, .004], np.vstack([front, ws]), r=.004, h=.045, thick=.03, out=UP))
    ym = np.linspace(-.54, .54, 20); s.add('Body', 'vent', panel(lambda p: top(p) + [0, 0, .003], np.vstack([np.c_[back(ym) - .030, ym], np.c_[back(ym[::-1]) - .135, ym[::-1]]]), r=0, h=.05, thick=.006, out=UP, uv=3.6))
    # slim fender crown between the shoulder and the bonnet shut line
    u = np.linspace(uf(.80), ux(DX0), 60); q = SHELL.rim(u); q = q[q[:, 1] > YH + .004]; both(s, 'paint', 'Body', panel(top, np.vstack([q, [(DX0, YH + .004)], [(q[0, 0], YH + .004)]]), r=.004, h=.035, thick=.03, out=UP, sharp=lambda m: m[:, 1] > YH + .008))
    s.add('Chassis', 'matte_black', panel(lambda p: top(p) - [0, 0, .05], np.vstack([q * [1, .985], (q * [1, -.985])[::-1]]), r=0, h=.1, thick=0, out=UP))


def nose(s):
    B, S = 'Body', wall(); X = lambda off, q, **k: panel(wall(off), q, out=WOUT, **k)
    full = lambda half: np.vstack([np.c_[uf(A(half)[:, 0]), A(half)[:, 1]], np.c_[-uf(A(half)[::-1, 0]), A(half)[::-1, 1]]]); sq = lambda y, z0, z1: full([(0, z0), (y, z0), (y, z1), (0, z1)])[[1, 2, 5, 6]]
    # centre fascia with two slots
    uc = uf(.487); slot = rnd(sq(.372, .952, 1.048), .012); slot2 = rnd(sq(.372, .842, .868), .010); tl = topline(uc, -uc, -.0)
    s.add(B, 'paint', X(0., np.vstack([[(-uc, .772), (uc, .772)], tl]), holes=[slot, slot2], r=.006, h=.035, thick=.05, sharp=lambda m: m[:, 1] > vtop(m[:, 0]) - .004, folds=SHELL.shoulder(-uc, uc))); s.add(B, 'satin_black', X(-.030, about(slot, 1.02, 1.1), r=0, h=.05, thick=0), X(-.020, about(slot2, 1.02, 1.2), r=0, h=.05, thick=0))
    s.add(B, 'mesh', X(-.016, rnd(sq(.335, .985, 1.020), .008), r=.004, h=.04, thick=.02, uv=26.)); s.add(B, 'oval', decal_on(wall(.004), uf(.225), 1.000, .125, .064)); s.add(B, 'wordmark', decal_on(wall(.006), 0., 1.092, .68, .046, 16))
    s.add(B, 'paint', trim(wall(.004), [(-uf(.40), .905), (uf(.40), .905)], .030, .014, .0, h=.05))
    # fender and lamp surround
    lamp = rnd(YF([(.500, .915), (.775, .915), (.765, 1.085), (.500, 1.090)]), [.02, .03, .03, .02]); a0 = angz(.772)
    both(s, 'paint', B, X(0., np.vstack([XZ(arch(0, 180 - angz(CLAD), a0)), [(uf(.800), .772)], [(uc + .004, .772)], topline(uc + .004, ux(DX0 + .003)), XZ([(DX0 + .003, CLAD)])]), holes=[lamp], r=.006, h=.036, thick=.04, sharp=lambda m: m[:, 1] > vtop(m[:, 0]) - .004, folds=SHELL.shoulder(uc, ux(DX0))))
    both(s, 'satin_black', B, X(-.045, about(lamp, 1.03), r=0, h=.05, thick=0), loop(wall(-.003), lamp, .010, .012, h=.02)); both(s, 'lens', 'Glass', X(-.003, about(lamp, .97), r=.006, h=.05, thick=0))
    both(s, 'reflector', B, X(-.034, rnd(YF([(.512, .965), (.560, .965), (.585, .930), (.690, .930), (.715, .965), (.766, .970), (.757, 1.076), (.512, 1.080)]), .010), r=.004, h=.035, thick=.012))
    c = wall(-.024)(YF([(.640, 1.004)]))[0]; n = np.r_[plan([uf(.640)])[1][0], 0]; t = np.linspace(0, 2 * np.pi, 36, endpoint=False); ring = lambda r_, o, a=t: c + n * o + r_ * (np.cos(a)[:, None] * A([-n[1], n[0], 0]) + np.sin(a)[:, None] * A([0, 0, 1]))
    both(s, 'lamp_white', B, sweep(ring(.066, .010), n, .011, .012, closed=True), sweep(ring(.033, .012), n, .007, .010, closed=True)); both(s, 'gloss_black', B, softbox((.05, .05, .05), .0249, c - n * .006, 3)); both(s, 'chrome', B, sweep(ring(.051, .006), n, .005, .008, closed=True))
    both(s, 'lamp_white', B, trim(wall(-.020), YF([(.516, 1.072), (.590, 1.070)]), .009, .010, h=.03), trim(wall(-.020), YF([(.690, 1.068), (.752, 1.066)]), .009, .010, h=.03), trim(wall(-.020), YF([(.754, 1.060), (.761, .985)]), .009, .010, h=.02))
    # black lower bumper wrapping to the wheel arches, with the bright skid bumper over it
    half = np.vstack([YF([(0, .400), (.46, .400), (.60, .425)]), XZ(arch(0, angz(.47), angz(.764), n=10)), YF([(.80, .764)]), [(0, .764)]]); s.add(B, 'satin_black', X(.012, np.vstack([half, (half * [-1, 1])[::-1][1:-1]]), r=.012, h=.045, thick=.07))
    s.add(B, 'mesh', X(.026, rnd(sq(.372, .650, .752), .012), r=.004, h=.05, thick=.02, uv=22.))
    skid = full([(0, .645), (.375, .645), (.388, .722), (.470, .738), (.705, .758), (.742, .735), (.735, .650), (.520, .572), (.478, .480), (0, .472)]); skid = np.vstack([skid[1:10], skid[10:19]]); fog = rnd(YF([(.505, .640), (.655, .655), (.690, .690), (.685, .712), (.505, .706)]), .010)
    s.add(B, 'silver', X(.046, rnd(skid, .014), holes=[fog, fog * [-1, 1]], r=.012, h=.035, thick=.045)); both(s, 'gloss_black', B, X(.020, about(fog, 1.05), r=0, h=.05, thick=0)); both(s, 'lamp_white', B, trim(wall(.024), YF([(.60, .678), (.655, .684)]), .018, .012, h=.03)); both(s, 'chrome', B, loop(wall(.046), fog, .010, .010, h=.02))
    s.add(B, 'silver', X(.052, rnd(sq(.335, .486, .538), .008), r=.005, h=.05, thick=.01)); both(s, 'satin_black', B, softbox((.10, .16, .08), .03, (.60, .46, .40), 3))
    # side vent on the fender
    v = rnd(XZ([(-.524, 1.235), (-.545, .850), (-.600, .792), (-.694, .792), (-.694, 1.262), (-.600, 1.262)]), [.03, .05, .04, .01, .01, .03]); both(s, 'satin_black', B, X(.007, v, r=.006, h=.03, thick=.02)); both(s, 'gloss_black', B, X(.011, about(v, .62, .80), r=.005, h=.03, thick=.01)); both(s, 'satin_black', B, *[trim(wall(.013), XZ([(-.580, z), (-.665, z - .010)]), .012, .012, h=.03) for z in np.linspace(.90, 1.18, 7)])


def decal_on(S, u, z, w, h, n=1):
    """Textured strip that follows the curvature of a body surface."""
    q = np.linspace(0, 1, n + 1); U = np.r_[u + (q - .5) * w, u + (q - .5) * w]; V = np.r_[np.full(n + 1, z - h / 2), np.full(n + 1, z + h / 2)]; i = np.arange(n); P = S(np.c_[U, V]); N = np.c_[plan(U)[1], U * 0]
    # u grows towards the car's left, which is the viewer's right when facing the surface
    return Mesh(P, N, np.c_[np.r_[q, q], np.r_[q * 0 + 1, q * 0]], np.vstack([np.c_[i, i + 1, i + n + 2], np.c_[i, i + n + 2, i + n + 1]]))


# ---------------------------------------------------------------- cabin shell, roof, screens
WF = A([(-1.085, 1.392), (-1.690, 1.392), (-1.690, 1.742), (-1.270, 1.742)]); WM = A([(-1.945, 1.392), (-2.700, 1.392), (-2.700, 1.742), (-1.945, 1.742)]); WQ = A([(-2.880, 1.425), (-3.405, 1.425), (-3.405, 1.755), (-2.880, 1.755)])


PILLAR = [(np.linspace(WSL[[0, 2]], WST[[0, 2]], 12) + A([-.72, -.69]) * d, (0,)) for d in (.005, .012, .021, .032, .044, .056)]      # mesh rows along the screen-pillar radius
CORNER = [(A([(x, 1.35), (x, 1.80)]), (0,)) for x in np.linspace(-3.535, -3.685, 8)]


def greenhouse(s):
    B, F = 'Body', flank(); pillar = [(WSL[0] - .010, 1.318), (WST[0] + .004, WST[2]), (-1.135, ZE), (-2.827, ZE), (-2.827, 1.783), (-1.182, 1.783), (-.800, 1.335)]
    both(s, 'gloss_black', B, panel(F, pillar, r=.003, h=.045, thick=.045, out=SIDE, folds=PILLAR, edge=.011), tube(np.linspace(WSL, WST, 8) + [-.006, -.006, -.004], .013)); both(s, 'satin_chrome', B, trim(F, [(-.772, 1.335), (-1.154, 1.783)], .006, .008, .002, h=.06, k=1))
    q = A([(-2.833, 1.345), (-3.700, 1.345), (RX(ZE) + .012, ZE), (-2.833, ZE)]); glass = rnd(WQ, .035)
    s.add(B, 'gloss_black', panel(F, q, [glass], r=.005, h=.05, thick=.03, out=SIDE, folds=CORNER, edge=.011), panel(F, q, r=.005, h=.05, thick=.03, out=SIDE, folds=CORNER, edge=.011).mirror(), loop(F, glass, .016, .014, -.004, h=.05, k=2)); s.add('Glass', 'glass_tint', panel(flank(-.014), glass, r=0, h=.1, thick=0, out=SIDE))
    # right-hand side carries a body-colour storage panel instead of glass
    pod = rnd([(-2.865, 1.418), (-3.415, 1.418), (-3.415, 1.758), (-2.865, 1.758)], .035); s.add(B, 'paint', panel(flank(.018), pod, r=.012, h=.04, thick=.03, out=SIDE).mirror(), panel(flank(.027), rnd([(-3.010, 1.442), (-3.385, 1.442), (-3.385, 1.732), (-3.010, 1.732)], .035), r=.009, h=.04, thick=.012, out=SIDE).mirror())
    s.add(B, 'satin_black', loop(flank(.026), rnd([(-3.045, 1.475), (-3.200, 1.475), (-3.200, 1.700), (-3.045, 1.700)], .02), .004, .004, h=.04, k=1).mirror())
    z = np.r_[.40, 1.0, np.linspace(1.15, 1.785, 8)]; y = np.minimum(flank(-.075)(np.c_[np.full(10, DX1), np.maximum(z, 1.3)])[:, 1], .80); both(s, 'gloss_black', B, sweep(np.c_[np.full(10, DX1), y, z], (0, 1, 0), .105, .045, .012))
    # upper tail: black surround, glass
    R = lambda o=0.: (lambda p: np.c_[RX(p[:, 1]) + .045 * (np.abs(p[:, 0]) / .80) ** 5 - o, p]); e = lambda z: flank()(A([(-3.69, z)]))[0, 1] - .004; hg = rnd([(-.470, 1.425), (.470, 1.425), (.455, 1.765), (-.455, 1.765)], .05)
    s.add(B, 'gloss_black', panel(R(), [(e(1.345), 1.345), (e(ZE), ZE), (.597, ZE), (.597, 1.345)], r=.006, h=.05, thick=.03, out=AFT), panel(R(), [(-e(1.345), 1.345), (-e(ZE), ZE), (-.597, ZE), (-.597, 1.345)], r=.006, h=.05, thick=.03, out=AFT), panel(R(), [(-.592, 1.345), (.592, 1.345), (.592, ZE), (-.592, ZE)], [hg], r=.006, h=.05, thick=.03, out=AFT)); s.add('Glass', 'glass_tint', panel(R(-.010), hg, r=0, h=.1, thick=0, out=AFT))


def roofing(s):
    s.add('Body', 'roof_white', panel(roof, ROOF, r=0, h=.036, thick=0, out=UP, rings=(.0015, .005, .011, .020, .033, .050, .072, .098, .128, .160))); g = resample(ROOF, .05); s.add('Body', 'gloss_black', sweep(roof(about(g, .9995)) + [0, 0, -.004], UP, .020, .016, .006, closed=True, k=2)); s.add('Interior', 'headliner', panel(lambda p: roof(p) - [0, 0, .04], about(ROOF, .95, .86), r=0, h=.15, thick=0, out=(0, 0, -1)))
    s.add('Body', 'gloss_black', panel(lambda p: roof(p) + [0, 0, .004], rnd([(-1.50, -.43), (-1.50, .43), (-3.28, .43), (-3.28, -.43)], .06), r=.004, h=.08, thick=.008, out=UP)); both(s, 'satin_black', 'Body', *[sweep(roof(np.c_[np.full(14, x), np.linspace(.45, .715, 14)]) + [0, 0, .0005], (0, .5, 1), .004, .003, k=1) for x in (DX1, DX2)])
    def fin(v): k = np.clip(v[:, 2] / .09 + .5, 0, 1); return np.c_[v[:, 0] - .05 * k, v[:, 1] * (1 - .8 * k ** .8), v[:, 2]]
    s.add('Body', 'fin_red', softbox((.13, .072, .09), .025, (-3.545, 0, 1.945), 5, fn=fin)); s.add('Body', 'tail_red', softbox((.012, .34, .016), .005, (RX(1.80) - .002, 0, 1.822), 3))


def screens(s):
    f = (1, 0, 1); w = rnd([(-.895, .115), (.895, .115), (.895, .930), (-.895, .930)], .05); s.add('Body', 'gloss_black', panel(screen(), rnd([(-1, -.05), (1, -.05), (1, 1), (-1, 1)], .01), [w], r=0, h=.05, thick=.02, out=f)); s.add('Glass', 'glass', panel(screen(-.003), w, r=0, h=.08, thick=0, out=f))
    s.add('Interior', 'satin_black', softbox((.03, .25, .07), .014, (-1.14, 0, 1.730), 4), tube([(-1.14, 0, 1.75), (-1.09, 0, 1.82)], .012)); s.add('Interior', 'mirror', softbox((.004, .225, .05), .0019, (-1.157, 0, 1.730), 2))
    for y0, y1, t0, t1 in ((.12, -.60, .035, .115), (.68, -.02, .02, .130)):
        v = np.linspace(0, 1, 16); line = lambda v: np.c_[(y0 + (y1 - y0) * v) / .79, t0 + (t1 - t0) * v]; P = screen(.018)(line(v)); s.add('Body', 'satin_black', sweep(P, f, .015, .013, k=1, taper=np.interp(v, [0, .3, 1], [1.3, 1, .7])), softbox((.07, .05, .035), .014, P[0], 2)); s.add('Body', 'matte_black', sweep(screen(.008)(line(v * .88 + .16) + [0, .012]), f, .011, .016, k=1))


# ---------------------------------------------------------------- tail
def tail(s):
    B = 'Body'; X = lambda off, q, **k: panel(wall(off), q, out=WOUT, **k); m = .055; uc, uh = ur(.742), ur(.592); zb = .832; aR = 180 - angz(.80); a1 = np.degrees(np.arccos((DX2 - .003 - WB) / AR))
    quarter = np.vstack([XZ(arch(WB, a1, aR, n=24)), [(ux(-3.56), .800), (uc, .815)], topline(uc, ux(DX2 - .003), m)]); cap = rnd(XZ([(-3.055, 1.085), (-3.325, 1.085), (-3.325, 1.270), (-3.055, 1.270)]), .035)
    both(s, 'paint', B, X(0., quarter, r=.006, h=.04, thick=.04, folds=SHELL.shoulder(ux(DX2), uc))); s.add(B, 'satin_black', loop(S := wall(.0005), cap, .005, .004, h=.03, k=1).mirror()); s.add(B, 'paint', X(.004, about(cap, .94), r=.004, h=.04, thick=.006).mirror())
    # lamp columns
    col = np.vstack([[(uc + .003, zb), (uh - .003, zb)], topline(uh - .003, uc + .003, m, 4)]); both(s, 'gloss_black', B, X(-.004, col, r=.004, h=.04, thick=.03)); L = lambda z0, z1, y0=.612, y1=.724: rnd(YR([(y1, z0), (y0, z0), (y0, z1), (y1, z1)]), .018)
    for z0, z1 in ((1.150, 1.285), (.945, 1.072)): both(s, 'tail_red', B, X(.010, L(z0, z1), r=.010, h=.03, thick=.02)); both(s, 'tail_core', B, X(.0115, about(L(z0, z1), .52, .62), r=0, h=.03, thick=0, uv=8.))
    both(s, 'amber', B, X(.008, L(1.085, 1.136, .632, .704), r=.008, h=.02, thick=.02)); r_ = rnd(YR([(.842, .985), (.782, .985), (.782, 1.085), (.842, 1.085)]), .015); both(s, 'marker' if 0 else 'tail_red', B, X(.006, r_, r=.006, h=.02, thick=.012)); both(s, 'satin_black', B, X(.0075, about(r_, .55, .70), r=0, h=.03, thick=0))
    # side-hinged tailgate
    u = np.linspace(uh + .003, 2 * LEN - uh - .003, 30); s.add(B, 'paint', X(0., np.vstack([[(u[0], zb), (u[-1], zb)], np.c_[u, vtop(u, m)][::-1]]), r=.006, h=.045, thick=.05, folds=SHELL.shoulder(u[0], u[-1]))); hd = rnd(rear([(.505, 1.010), (.548, 1.010), (.548, 1.245), (.505, 1.245)]), .018); s.add(B, 'satin_black', X(.003, hd, r=.004, h=.03, thick=.01)); s.add(B, 'paint', X(.010, about(hd, .55, .88), r=.006, h=.03, thick=.014))
    s.add(B, 'oval', *[Mesh(q.v, q.n, q.uv, q.f) for q in (decal_on(wall(.005), LEN - .478, .930, .118, .062), decal_on(wall(.005), LEN + .478, .930, .118, .062))])
    # bumper: black corners, bright centre and wings
    lo = np.vstack([XZ(arch(WB, 180 - angz(.792), 180 - angz(.470), n=8)), [(ur(.86), .455), (ur(.60), .440)]]); hi = np.vstack([[(ux(-3.56), .792), (ur(.60), .822)]]); s.add(B, 'satin_black', X(.016, np.vstack([lo, tail2(lo)[::-1], tail2(hi), hi[::-1]]), r=.014, h=.045, thick=.07))
    wing = [(.850, .775), (.585, .772), (.585, .836), (.850, .828)]; both(s, 'silver', B, X(.036, rnd(YR(wing), .012), r=.010, h=.035, thick=.03)); both(s, 'tail_red', B, trim(wall(.018), YR([(.790, .695), (.640, .688)]), .022, .010, h=.03))
    mid = [(-.592, .842), (.592, .842), (.600, .600), (.560, .520), (.470, .520), (.455, .545), (.385, .545), (.372, .520), (-.372, .520), (-.385, .545), (-.455, .545), (-.470, .520), (-.560, .520), (-.600, .600)]; s.add(B, 'silver', X(.062, rnd(rear(mid), .012), r=.014, h=.035, thick=.07))
    s.add(B, 'silver', X(.067, rnd(rear([(-.318, .560), (.318, .560), (.318, .738), (-.318, .738)]), .015), r=.006, h=.05, thick=.01));
    for k in (1, -1): s.add(B, 'silver', X(.067, rnd(rear(A([(.395, .600), (.515, .600), (.515, .728), (.395, .728)]) * [k, 1]), .012), r=.006, h=.04, thick=.01))
    s.add(B, 'satin_black', softbox((.12, .30, .07), .02, (-3.70, 0, .445), 3), softbox((.16, 1.10, .10), .03, (-3.60, 0, .430), 3))
    # spare wheel in its moulded cover
    r, x, z = .398, -3.800, 1.215; P = lathe([(r - .02, -.085), (r, -.070), (r, .055), (r - .012, .085), (r - .040, .102), (r - .052, .104), (r - .30, .112), (.001, .113)], 96, 25).rot('z', 90).move((x, 0, z)); n = 'SpareWheel'; s.pivot[n] = (x, 0, z); s.add(n, 'satin_black', P)
    face = lambda d: np.interp(d, [0, .10, r - .052, r - .04, r - .012], [.113, .1125, .104, .102, .085]); chord = lambda dz, e=.02: np.c_[np.full(24, 0.), np.linspace(-1, 1, 24) * np.sqrt((r - e) ** 2 - dz ** 2), np.full(24, dz)]
    for dz in (.180, -.195): q = chord(dz); q[:, 0] = -face(np.hypot(q[:, 1], q[:, 2])) - .0005; s.add(n, 'matte_black', sweep(q + [x, 0, z], AFT, .008, .004, k=1))
    for dz in (.095, -.045, -.130): q = chord(dz) * [1, .66, 1]; q[:, 0] = -face(np.hypot(q[:, 1], q[:, 2])) + .001; s.add(n, 'satin_black', sweep(q + [x, 0, z], AFT, .010, .012, k=2))
    s.add(n, 'wordmark', decal((x - .1175, 0, z + .028), (0, -1, 0), (0, 0, 1), .52, .060)); s.add(n, 'matte_black', softbox((.10, .30, .30), .03, (-3.725, 0, z), 3))


# ---------------------------------------------------------------- flares, sills, underside
def band(x, a0, a1, off=.034):
    """Wheel-arch flare: a raised moulding between the opening and an outer radius."""
    i, o = arch(x, a0, a1, AR - .008, 34), arch(x, a0, a1, AR + .088, 34); return panel(wall(off), XZ(np.vstack([i, o[::-1]])), r=.016, h=.035, thick=.055, out=WOUT)


SPLIT = np.degrees(np.arccos((DX2 - WB) / (AR + .04)))                   # rear flare divides at the door shut line


def lower(s):
    B, C, K = 'Body', 'Chassis', 'matte_black'; lo = lambda z: angz(z, AR + .04)
    both(s, 'satin_black', B, band(0, lo(.470), 180 - lo(.350)), band(WB, SPLIT + .5, 180 - lo(.470)))
    both(s, 'satin_black', B, panel(wall(.006), XZ([(-.555, .330), (DX0 + .003, .330), (DX0 + .003, CLAD - .004), (-.500, CLAD - .004)]), r=.006, h=.05, thick=.05, out=WOUT), panel(wall(.008), XZ([(-.560, .312), (-2.485, .312), (-2.485, .408), (-.560, .408)]), r=.010, h=.06, thick=.08, out=WOUT))
    P = wall(.030)(XZ(np.c_[np.linspace(-.66, -2.44, 24), np.full(24, .362)])); both(s, 'satin_black', B, sweep(P, UP, .085, .038, .014, k=3)); both(s, 'satin_black', B, softbox((.03, .18, .17), .012, (-.560, .84, .300), 3), softbox((.03, .16, .10), .012, (-3.60, .80, .400), 3))
    for x in (0, WB):
        c = arch(x, -8, 188, AR + .012, 30); V = np.vstack([np.c_[c[:, 0], np.full(30, v), c[:, 1]] for v in (.50, .93)]); i = np.arange(29); both(s, K, C, Mesh(V, unit(np.vstack([np.c_[x - c[:, 0], np.zeros(30), WZ - c[:, 1]]] * 2)), V[:, :2], np.vstack([np.c_[i, i + 1, i + 31], np.c_[i, i + 31, i + 30]])), panel(lambda p: np.c_[p[:, 0], np.full(len(p), .50), p[:, 1]], c, r=0, h=.2, thick=0, out=(0, 1, 0))); s.add(C, K, softbox((.08, 1.5, .08), .03, (x, 0, WZ), 2))
    for size, at in (((1.96, 1.66, .07), (-1.51, 0, .335)), ((.90, .98, .10), (.10, 0, .375)), ((1.10, .98, .10), (-3.02, 0, .375)), ((.24, 1.24, .08), (-3.52, 0, .420)), ((.20, 1.10, .08), (.52, 0, .400)), ((.03, 1.60, .76), (-.600, 0, .80)), ((.80, .96, .62), (.12, 0, .74))): s.add(C, K, softbox(size, .012, at, 3))


def wheel(s, node, x, side):
    """Ten bright machined spokes over a black centre."""
    ms = {}; put = lambda mat, *m: ms.setdefault(mat, []).extend(m); R, r = WR, RIM
    put('rubber', lathe([(r - .012, .085), (r + .004, .120), (r + .020, .132), (r + .050, .140), (R - .030, .134), (R - .010, .118), (R - .004, .104)], 72), lathe([(R - .004, -.104), (R - .012, -.118), (R - .05, -.134), (r, -.120), (r - .03, -.09)], 72)); put('tread', lathe([(R - .004, .104), (R, .086), (R, -.086), (R - .004, -.104)], 96, 60, uvs=(6, 1)))
    for a in np.linspace(0, 2 * np.pi, 48, endpoint=False): put('rubber', softbox((.016, .030, .020), .005, (R - .010, .118, 0), 2).rot('y', np.degrees(a)))        # shoulder lugs
    put('gloss_black', lathe([(r - .050, -.09), (r - .045, .02), (r - .030, .060), (r - .024, .098)], 72, 50)); put('alloy', lathe([(r - .026, .096), (r - .024, .110), (r - .006, .122), (r + .004, .119), (r + .006, .105)], 80, 50)); put('matte_black', lathe([(.02, .01), (r - .045, .01)], 48)); put('disc', lathe([(.095, .012), (.215, .012)], 64)); put('satin_chrome', lathe([(.215, .012), (.215, -.006)], 64))
    for i in range(10):
        a = np.radians(90 + i * 36); d, e = A([np.cos(a), 0, np.sin(a)]), A([-np.sin(a), 0, np.cos(a)]); t = np.linspace(0, 1, 7)[:, None]; P = d * (.045 + t * (r - .066)) + e * .012 * np.sin(t * 2.4) + A([0, 1, 0]) * (.092 + .010 * t)
        put('gloss_black', sweep(P - [0, .008, 0], (0, 1., 0), .050, .030, .008, cap=False, k=2, taper=.75 + .30 * t[:, 0])); put('alloy', sweep(P[1:] + [0, .008, 0], (0, 1., 0), .0215, .006, .002, k=1, taper=.75 + .45 * t[1:, 0]))
    put('gloss_black', lathe([(.0005, .112), (.040, .110), (.062, .102), (.070, .080)], 40)); put('chrome', lathe([(.018, .1115), (.020, .1135), (.024, .1115)], 32)); [put('satin_chrome', softbox((.012, .010, .012), .0049, (.050 * np.cos(q), .106, .050 * np.sin(q)), 2)) for q in np.linspace(0, 2 * np.pi, 5, endpoint=False)]
    for mat, m in ms.items(): m = join(m); s.add(node, mat, (m if side > 0 else m.mirror()).move((x, side * .818, WZ)))
    s.pivot[node] = (x, side * .818, WZ)


# ---------------------------------------------------------------- doors: all four hinge at their leading edge
def door(i):
    """One left-hand door as (material, mesh) pairs."""
    S, F = wall(), flank(); e = .003; x0, x1 = [(DX0 - e, DX1 + e), (DX1 - e, DX2 + e)][i]; a1 = np.degrees(np.arccos(min(1, (x1 - WB) / AR))); m = .030
    cut = XZ(arch(WB, angz(CLAD + .001), a1, n=16)) if i else XZ([(x1, CLAD + .001)]); r = [('paint', panel(S, np.vstack([XZ([(x0, CLAD + .001)]), cut, topline(ux(x1), ux(x0), m)]), r=.006, h=.042, thick=.085, out=WOUT, folds=SHELL.shoulder(ux(x0), ux(x1))))]
    low = XZ([(x0, .413), (x1, .413), (x1, CLAD - .003), (x0, CLAD - .003)]) if i == 0 else np.vstack([XZ([(x0, .413)]), XZ(arch(WB, 0, angz(CLAD - .003), n=8)), XZ([(x0, CLAD - .003)])]); r.append(('satin_black', panel(wall(.004), low, r=.006, h=.045, thick=.089, out=WOUT))); xe = [x1, -2.46][i]
    r.append(('satin_black', trim(wall(.004), XZ([(x0 - .02, .505), (xe + .02, .505)]), .030, .022, .0, h=.06)))
    if i: r.append(('satin_black', band(WB, angz(.350, AR + .04), SPLIT - .5)))
    # pull handle over a dished recess
    h0, h1 = [(-1.480, -1.755), (-2.450, -2.715)][i]; z = 1.112; g = np.linspace(0, 1, 12); q = XZ(np.c_[h0 + (h1 - h0) * g, np.full(12, z)]); n = np.c_[plan(q[:, 0])[1], g * 0]; hm = (h0 + h1) / 2; t = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    r += [('satin_black', panel(wall(.001), XZ(np.c_[hm + .052 * np.cos(t), z + .052 * np.sin(t)]), r=0, h=.03, thick=0, out=WOUT)), ('paint', sweep(S(q) + n * (.030 * np.minimum(1, np.sin(g * np.pi) * 2 + .3))[:, None], n, .032, .020, .009))]
    # window frame and glass
    lo, hi = 1.332, 1.780; gl = rnd([WF, WM][i], .025); frame = [(-.806, lo), (x1, lo), (x1, hi), (-1.186, hi)] if i == 0 else [(x0, lo), (x1, lo), (x1, hi), (x0, hi)]
    r += [('gloss_black', panel(F, frame, [gl], r=.004, h=.05, thick=.036, out=SIDE, back=True)), ('glass', panel(flank(-.014), gl, r=0, h=.1, thick=0, out=SIDE)), ('satin_black', loop(F, gl, .014, .014, -.004, h=.05, k=2))]
    if i: r.append(('gloss_black', sweep(flank(-.010)(A([(-2.452, 1.385), (-2.452, 1.750)])), (0, 1, .2), .034, .020, .004)))
    # inner face: dark card, top roll, armrest, pull and pocket
    K = lambda o: (lambda p: np.c_[p[:, 0], plan(ux(p[:, 0]))[0][:, 1] - .086 - o, p[:, 1]]); put = lambda mat, o, poly, **k: r.append((mat, panel(K(o), poly, out=IN, uv=5., **k))); shell = A([(x0 - .001, .417), (x1 + .001, .417), (x1 + .001, 1.345), (x0 - .001, 1.345)]) if i == 0 else np.vstack([[(x0 - .001, .417)], arch(WB, 1, a1, AR + .006, 14), [(x1 + .001, 1.345), (x0 - .001, 1.345)]])
    c0, c1 = [(-.780, -1.745), (-1.895, -2.770)][i]; cl = [c1, -2.46][i]; cm = (c0 + cl) / 2; cz = [.64, .96][i]; put('gloss_black', 0., shell, r=0, h=.09, thick=0); put('leather', .022, rnd([(c0, .500), (cl, .500), (c1, cz), (c1, 1.320), (c0, 1.320)], .05), r=.016, h=.045, thick=.024); put('leather', .032, rnd([(c0 - .05, .535), (cl + .05, .535), (cl + .02, .800), (c0 - .05, .800)], .03), r=.010, h=.045, thick=.014)
    cap = np.linspace(c0 + .01, c1 - .01, 10); r.append(('satin_black', sweep(K(.030)(np.c_[cap, np.full(10, 1.335)]), UP, .090, .050, .020, k=3))); arm = K(.056)(A([(cm, .930)]))[0]; r += [('leather', softbox((.50, .085, .075), .030, arm, 5, .004)), ('satin_chrome', softbox((.15, .016, .024), .007, K(.030)(A([(cm, 1.130)]))[0], 2)), ('gloss_black', softbox((.15, .030, .010), .004, arm + [.10, -.004, .039], 2))]
    return r


def doors(s):
    for i in (0, 1):
        for side in (1, -1):
            n = f'Door_{"FR"[i]}{"L" if side > 0 else "R"}'; x = [DX0, DX1][i]; s.pivot[n] = (x, side * (plan(ux(x))[0][0, 1] - .012), .9); s.swing[n] = -62 * side
            for mat, m in door(i): s.add(n, mat, m if side > 0 else m.mirror())
    for k, n in ((1, 'Door_FL'), (-1, 'Door_FR')):                       # mirrors ride on the front doors
        def pod(v): y = v[:, 1] / .10; return np.c_[v[:, 0] - .022 * y, v[:, 1], v[:, 2] * (1 - .05 * y)]
        for mat, g in (('paint', softbox((.105, .195, .190), .040, (-1.035, 1.085, 1.450), 7, .003, pod)), ('satin_black', softbox((.112, .190, .040), .018, (-1.035, 1.080, 1.352), 4)), ('satin_black', sweep([(-1.000, .835, 1.352), (-1.010, .92, 1.345), (-1.025, 1.02, 1.350)], UP, .080, .034, .015)), ('mirror', softbox((.004, .150, .140), .0019).rot('z', 12).move((-1.092, 1.082, 1.452)))): s.add(n, mat, g if k > 0 else g.mirror())


def doorway(s):
    B, G = 'Body', 'gloss_black'; both(s, G, B, panel(lambda p: np.c_[p, np.full(len(p), .410)], [(-.71, .58), (-.71, .912), (-2.52, .912), (-2.52, .58)], r=0, h=.2, thick=0, out=UP), panel(lambda p: np.c_[np.full(len(p), DX0 + .004), p], [(.58, .410), (.915, .410), (.895, 1.24), (.80, 1.31), (.58, 1.31)], r=0, h=.1, thick=0, out=AFT))
    a = np.degrees(np.arccos((DX2 - .004 - WB) / (AR + .004))); lead = np.vstack([arch(WB, 0, a, AR + .004, 14), [(DX2 - .004, 1.35)]]); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lead, axis=0), axis=1))]
    both(s, G, B, panel(lambda p: np.c_[np.interp(p[:, 0], t, lead[:, 0]), p[:, 1], np.interp(p[:, 0], t, lead[:, 1])], [(0, .50), (t[-1], .50), (t[-1], .84), (t[-1] - .08, .905), (0, .925)], r=0, h=.06, thick=0, out=(1, 0, .2))); both(s, 'satin_chrome', B, *[softbox((.90, .024, .008), .003, (x, .885, .414), 2) for x in (-1.26, -2.02 + .0)][:1]); both(s, 'carpet', B, softbox((1.78, .26, .02), .008, (-1.60, .71, .416), 2))


# ---------------------------------------------------------------- interior and roof gear
def interior(s):
    I, L = 'Interior', 'leather'; t = Scene(); t.mats = s.mats
    for y in (.42, -.42): seat(t, -1.560, y, .52); seat(t, -2.520, y, .54)
    for mat, ms in t.nodes[I].items(): s.add(I, mat, *[m.move((0, 0, .10)) for m in ms])
    s.add(I, 'carpet', softbox((2.05, 1.62, .03), .012, (-1.62, 0, .390), 3), softbox((.95, 1.0, .04), .01, (-3.14, 0, .800), 2), softbox((.04, 1.0, .40), .01, (-2.72, 0, .62), 2)); s.add(I, L, softbox((.80, .22, .36), .04, (-1.30, 0, .68), 5), softbox((.50, .24, .24), .05, (-2.24, 0, .76), 5, .010))
    s.add(I, 'satin_black', softbox((.34, 1.50, .13), .04, (-.890, 0, 1.275), 8), softbox((.24, 1.48, .34), .04, (-.850, 0, 1.000), 6), softbox((.14, .40, .06), .02, (-.985, .38, 1.365), 4)); s.add(I, 'dash_display', decal((-1.064, .12, 1.270), (0, -1, 0), UP, .62, .095)); s.add(I, L, softbox((.05, .40, .05), .02, (-1.040, -.45, 1.180), 3))
    c = A([-1.165, .38, 1.250]); ax = unit(A([-.90, 0, .42])); e1 = A([0, 1., 0]); e2 = np.cross(ax, e1); e2 = e2 * np.sign(e2[2]); at = lambda a, r: r * (np.cos(a) * e1 + np.sin(a) * e2); s.add(I, 'satin_black', sweep([c + at(q, .185) for q in np.linspace(0, 2 * np.pi, 48, endpoint=False)], ax, .028, .030, closed=True, k=4), *[sweep([c - ax * .015, c + at(q, .178)], ax, .034, .012) for q in (0, np.pi, -np.pi / 2)], tube([c, c - ax * .17], .03), softbox((.05, .14, .12), .022, seg=4).rot('y', 25).move(c))
    both(s, 'satin_black', I, panel(lambda p: np.c_[p[:, 0], np.full(len(p), .800), p[:, 1]], [(-2.86, .95), (-3.62, .80), (-3.62, 1.36), (-2.86, 1.36)], r=0, h=.2, thick=0, out=IN)); s.add(I, 'satin_black', softbox((.03, 1.5, .50), .01, (-3.645, 0, 1.08), 2))


def roofgear(s):
    N, K = 'RoofRack', 'rack'; s.pivot[N] = (-2.40, 0, 2.0); z = 2.062; x0, x1, w = -1.320, -3.520, .600; fr = resample(rnd([(x0, -w), (x0, w), (x1, w), (x1, -w)], .12, 8), .06); s.add(N, K, sweep(np.c_[fr, np.full(len(fr), z)], UP, .075, .050, .020, closed=True)); lip = about(fr, .985, .95); s.add(N, K, sweep(np.c_[lip, np.full(len(lip), z + .030)], UP, .030, .030, .012, closed=True, k=2))
    for x, wd in ((-1.745, .105), (-1.985, .070), (-2.130, .085), (-2.375, .085), (-2.680, .115), (-3.020, .170), (-3.215, .085)): s.add(N, K, sweep([(x, y, z + .022 + .006 * (1 - (y / w) ** 2)) for y in np.linspace(-w + .02, w - .02, 10)], UP, wd, .026, .008))
    both(s, K, N, sweep([(x, .40, z - .030) for x in np.linspace(x0 - .06, x1 + .06, 8)], UP, .050, .034, .010)); s.add(N, K, *[sweep([(x, -w + .03, z - .012), (x, w - .03, z - .012)], UP, .030, .026, .008) for x in (-1.46, -3.40)])
    for x in (-1.52, -1.93, -2.72, -3.36):
        for y in (.505, -.505): h = roof(A([(x, y)]))[0, 2]; s.add(N, K, softbox((.095, .050, z - h), .012, (x, y, (z + h) / 2 - .005), 3), softbox((.170, .080, .018), .007, (x, y, h + .006), 3))
    # yellow recovery case with its carry handle
    s.add(N, 'box_yellow', softbox((.170, .500, .085), .030, (-3.010, .010, z + .078), 6, .004), softbox((.090, .300, .055), .022, (-3.115, .010, z + .072), 4), sweep([(-3.010, y, z + .122) for y in np.linspace(-.17, .19, 6)], UP, .085, .010, .004)); s.add(N, 'rack', *[softbox((.020, .060, .050), .006, (-2.922, y, z + .080), 2) for y in (-.14, .16)])
    # side ladder, hooked over the roof edge on the car's left
    n, M = 'Ladder', 'silver'; s.pivot[n] = (-3.125, .88, 1.65); py = [.938, .905, .866, .832, .803, .782, .735, .670, .620]; pz = [1.305, 1.40, 1.55, 1.70, 1.82, 1.900, 1.965, 1.985, 1.965]; c = CubicSpline(np.r_[0, np.cumsum(np.hypot(np.diff(py), np.diff(pz)))], np.c_[py, pz]); q = c(np.linspace(0, c.x[-1], 26)); out = unit(np.c_[q[:, 0] * 0, np.gradient(q[:, 1]), -np.gradient(q[:, 0])])
    for x in (-2.965, -3.285): s.add(n, M, sweep(np.c_[np.full(26, x), q], out, .050, .034, .013, k=4)); s.add(n, 'satin_black', softbox((.050, .040, .050), .015, (x, .908, 1.315), 3))
    for h in (1.575, 1.815): y = np.interp(h, pz[:6], py[:6]); s.add(n, M, sweep([(-2.98, y, h), (-3.27, y, h)], (0, 1, .2), .044, .024, .010, k=3))
    s.add(n, M, softbox((.400, .050, .062), .022, (-3.125, .945, 1.335), 5)); s.add(n, 'satin_black', *[softbox((.012, .034, .034), .0059, (-3.125 + k * .202, .945, 1.335), 3) for k in (-1, 1)])


def build(path):
    s = Scene(); materials(s)
    for part in (greenhouse, interior, bonnet, nose, roofing, screens, tail, lower, doors, doorway, roofgear): part(s)
    wheel(s, 'Wheel_FL', 0, 1); s.copies = {n: ('Wheel_FL', (x, k * .818, WZ), 'turn' if k < 0 else '') for n, x, k in (('Wheel_FR', 0, -1), ('Wheel_RL', WB, 1), ('Wheel_RR', WB, -1))}
    s.write(path, 1 / 24, 'ToyOffroadSUV', shade)


if __name__ == '__main__':
    build(str(Path(__file__).resolve().parents[2] / 'assets' / 'models' / 'offroad-suv.glb'))
