"""Builds the toy sports car as GLB.  Run:  py -3.12 scripts/car/sports_car.py   (needs numpy, scipy, pillow)
Same conventions as luxury_suv.py: full-size metres, x forward from the front axle, y to the car's left, z up, exported at 1:24.
The body is folded from panels stretched between crease lines; dimensions are read off the 360-degree reference sheet."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from meshkit import *
from luxury_suv import ruled, seat
import textures as T

WB = -2.70                                           # rear axle x
FW = dict(x=0., z=.335, R=.335, rim=.275, w=.125, y=.850, arch=.376)      # front and rear wheel data
RW = dict(x=WB, z=.355, R=.355, rim=.285, w=.155, y=.835, arch=.398)
UP, FWD, AFT, OUT, IN = (0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, .05), (0, -1, 0)
B, P, G, K, M = 'Body', 'paint', 'gloss_black', 'satin_black', 'matte_black'
pch = lambda *q: PchipInterpolator(*A(sorted(q)).T)


# ---------------------------------------------------------------- surface tools
def line(pts):
    """Smooth, overshoot-free curve through 3D points, parameterised 0..1 by length."""
    q = A(pts); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; f = PchipInterpolator(t / t[-1], q); f.len = t[-1]; return f


def stretch(a, b, bulge=0.):
    """Surface pulled between two curves; returns it with its (length, width) so parameters stay metric."""
    a, b = line(a), line(b); t = np.linspace(0, 1, 9); L, W = (a.len + b.len) / 2, np.linalg.norm(a(t) - b(t), axis=1).mean()
    def mk(off=0.):
        def S(p):
            u, v = p[:, 0] / L, p[:, 1:] / W; q = a(u) * (1 - v) + b(u) * v; q[:, 2] += (bulge * 4 * v * (1 - v))[:, 0] + off; return q
        return S
    return mk, A([L, W])


def patch(a, b, r=.0035, h=.045, bulge=0., holes=(), out=UP, off=0., area=((0, 0), (1, 0), (1, 1), (0, 1)), thick=.018, **k):
    mk, LW = stretch(a, b, bulge); return panel(mk(off), A(area) * LW, [A(q) * LW for q in holes], r=r, h=h, thick=thick, out=out, **k)


mir = lambda pts: A(pts) * [1, -1, 1]
span = lambda pts: np.vstack([mir(pts)[::-1], A(pts)[1:]])              # centre-to-left points -> right-to-left curve


def side(top_z, top_y, mid_z, mid_y, low_y, zb=.20):
    """Body side as y(x, z): upper and lower facets folded along a mid crease."""
    def Y(x, z):
        tz, mz = top_z(x), mid_z(x); my = mid_y(x); up_ = my + (top_y(x) - my) * (z - mz) / np.maximum(tz - mz, .02); dn = my + (low_y(x) - my) * (mz - z) / np.maximum(mz - zb, .02); return np.where(z > mz, up_, dn)
    mk = lambda off=0.: (lambda p: np.c_[p[:, 0], sum(Y(p[:, 0], p[:, 1] + d) for d in (-.008, 0, .008)) / 3 + off, p[:, 1]]); mk.fold = [np.c_[(x := np.linspace(*mid_z.x[[0, -1]], 90)), mid_z(x)]]; return mk


TZ = pch((.90, .440), (.70, .505), (.52, .607), (.25, .690), (0, .728), (-.25, .742), (-.47, .755), (-.80, .785), (-1.20, .812), (-1.55, .830), (-1.75, .836))
TY = pch((.90, .785), (.70, .858), (.52, .868), (.25, .890), (0, .905), (-.25, .910), (-.47, .905), (-.80, .890), (-1.20, .876), (-1.75, .865))
flankF = side(TZ, TY, pch((.90, .420), (.70, .465), (.50, .520), (.20, .580), (-.10, .598), (-.47, .605), (-1.0, .670), (-1.75, .775)),
              pch((.90, .790), (.70, .895), (.50, .945), (.25, .985), (0, 1.0), (-.25, .985), (-.47, .955), (-1.0, .940), (-1.75, .915)),
              pch((.90, .800), (.70, .915), (.30, .965), (0, .985), (-.30, .955), (-.50, .905), (-1.0, .862), (-1.60, .805), (-1.75, .80)))
RZ = pch((-1.4, .80), (-2.20, .846), (-2.60, .892), (-3.08, .882), (-3.45, .842)); RY = pch((-1.4, .86), (-2.20, .872), (-2.60, .888), (-3.08, .868), (-3.36, .815), (-3.45, .79))
flankR = side(RZ, RY, pch((-1.4, .56), (-2.0, .600), (-2.7, .655), (-3.1, .640), (-3.45, .600)), pch((-1.4, .930), (-1.9, .962), (-2.3, 1.0), (-2.7, 1.018), (-3.05, .985), (-3.30, .915), (-3.45, .850)),
              pch((-1.4, .925), (-1.9, .955), (-2.3, .985), (-2.7, 1.0), (-3.05, .960), (-3.30, .885), (-3.45, .830)))
CZ = lambda x: np.interp(x, [-1.98, -1.80, -1.64, -1.40, -1.20, -1.0, -.86, -.16], [1.018, 1.078, 1.108, 1.130, 1.136, 1.126, 1.100, .790])          # cant rail / screen edge height
CB = pch((-2.1, .800), (-1.6, .825), (-1.0, .825), (-.5, .812), (-.16, .778), (0, .76))


def cabin(off=0.): return lambda p: np.c_[p[:, 0], CB(p[:, 0]) - .84 * (p[:, 1] - .82) + off, p[:, 1]]


cant = lambda xs, d=0.: cabin()(np.c_[A(xs), CZ(A(xs)) - d])
SIDE = lambda Q: np.tile([0, 1., .05], (len(Q), 1))
_c0, _c1 = cant([-.16])[0], cant([-.86])[0]
screen = ruled(_c0, A([.050, 0, .800]), _c1, A([-.815, 0, 1.140]), .014)

# crease lines, left half
HOODF = A([(.935, 0, .497), (.905, .25, .503), (.800, .520, .535)]); LIP = A([(1.075, 0, .405), (1.055, .22, .410), (1.005, .43, .420), (.875, .790, .436)])
HC1 = A([(.905, .250, .503), (.600, .325, .605), (.300, .385, .702), (.070, .425, .786)]); HC0 = A([(.935, 0, .497), (.600, 0, .612), (.300, 0, .712), (.135, 0, .785)])
HC2 = A([(.800, .520, .535), (.550, .630, .628), (.250, .735, .718), (-.105, .800, .784)]); RIDGE = np.vstack([[(.785, .555, .524)], np.c_[(xs := A([.52, .40, .25, 0, -.25, -.466])), TY(xs), TZ(xs)]])


def materials(s):
    s.tex['leather_color'], s.tex['leather_normal'], s.tex['leather_orm'] = T.leather(); s.tex['tread_normal'], s.tex['tread_color'] = T.tread(); s.tex['mesh_color'], s.tex['mesh_normal'] = T.lattice(); s.tex.update(shield=T.shield(), gauges=T.gauges(), flakes=T.flakes(), disc=T.drilled_disc()); s.tex['carbon_color'], s.tex['carbon_normal'] = T.carbon(); s.tex['rubber_color'], s.tex['rubber_normal'], s.tex['rubber_orm'] = T.dusty_rubber(dust=0.)
    tiled = lambda k, n, **q: {'index': k, 'extensions': {'KHR_texture_transform': {'scale': [n, n]}}, **q}
    col = lambda k: {'baseColorTexture': {'index': k}}; nrm = lambda k, v: {'normalTexture': {'index': k, 'scale': v}}; two = {'doubleSided': True}; see = {'alphaMode': 'BLEND'}
    s.mats.update(
        paint=pbr(rgb(122, 124, 131), .78, .27, normalTexture=tiled('flakes', 5., scale=.10), **two, **coat(.02)), yellow=pbr(rgb(250, 192, 6), 0, .30, **two, **coat(.05)), gloss_black=pbr([.006, .006, .0065, 1], 0, .14, **two, **coat(.02)), satin_black=pbr([1, 1, 1, 1], .25, .40, {'baseColorTexture': tiled('carbon_color', 3.4)}, normalTexture=tiled('carbon_normal', 3.4, scale=.45), **two, **coat(.04)), matte_black=pbr([.005, .005, .005, 1], 0, .9, **two),
        wheel_black=pbr([.022, .022, .024, 1], .5, .30, **coat(.06)), disc=pbr([1, 1, 1, 1], 1, .32, col('disc')), chrome=pbr([.90, .89, .87, 1], 1, .12), satin_chrome=pbr([.80, .77, .73, 1], 1, .30), engine_metal=pbr([.78, .78, .78, 1], 1, .26), exhaust=pbr([.62, .52, .38, 1], 1, .30),
        glass=pbr([.02, .022, .024, .24], 0, .02, **see), glass_tint=pbr([.006, .007, .008, .60], 0, .03, **see), lens=pbr([.75, .85, 1, .14], 0, .02, **see),
        leather=pbr(rgb(44, 44, 47), 0, 1, {**col('leather_color'), 'metallicRoughnessTexture': {'index': 'leather_orm'}}, **nrm('leather_normal', .5), **two), leather_seam=pbr(rgb(240, 186, 12), 0, .7), carpet=pbr(rgb(24, 24, 26), 0, 1),
        rubber=pbr([.016, .016, .016, 1], 0, .9, {'baseColorTexture': tiled('rubber_color', 6.), 'metallicRoughnessTexture': tiled('rubber_orm', 6.)}, normalTexture=tiled('rubber_normal', 6., scale=.35)), tread=pbr([.014, .014, .014, 1], 0, .80, col('tread_color'), **nrm('tread_normal', 1.6)), mesh=pbr([.6, .6, .6, 1], .1, .5, col('mesh_color'), **nrm('mesh_normal', 1.)),
        shield=pbr([1, 1, 1, 1], .1, .3, col('shield'), alphaMode='MASK', alphaCutoff=.5), gauges=pbr([1, 1, 1, 1], 0, .25, col('gauges'), emissiveFactor=[.35, .35, .35], emissiveTexture={'index': 'gauges'}),
        reflector=pbr([.50, .56, .66, 1], 1, .20), mirror=pbr([.85, .87, .9, 1], 1, .02), lamp_white=pbr([.92, .96, 1, 1], 0, .2, emissiveFactor=[.80, .90, 1.]), marker=pbr(rgb(236, 214, 196), .3, .25),
        tail_glow=pbr(rgb(255, 50, 34), 0, .25, emissiveFactor=[1., .07, .04]), tail_red=pbr(rgb(96, 8, 8), 0, .12, emissiveFactor=[.06, .002, .002], **coat(.02)))


# ---------------------------------------------------------------- front
PF = line([(1.062, 0, 0), (1.045, .22, 0), (.992, .43, 0), (.865, .785, 0), (.735, .885, 0), (.420, .955, 0)]); _t = np.linspace(0, 1, 400); _y = PF(_t)[:, 1]; uy = lambda y: np.interp(y, _y, _t) * PF.len


def nosewall(off=0.):
    """Vertical bumper face: u runs round the nose from the centre (negative to the right)."""
    def S(p):
        u = p[:, 0]; q = lambda w: PF(np.abs(w) / PF.len) * np.c_[np.ones_like(w), np.sign(w) + (w == 0), np.ones_like(w)]; t = unit(q(u + .004) - q(u - .004)); n = np.c_[t[:, 1], -t[:, 0]]
        return np.c_[q(u)[:, :2] + n * (off - .10 * np.clip(.40 - p[:, 1], 0, 1) ** 2)[:, None], p[:, 1]]
    return S


NF = lambda q: np.c_[uy(A(q)[:, 0]), A(q)[:, 1]]; both_ways = lambda q: np.vstack([(q := NF(q)), (q * [-1, 1])[::-1]]); NOUT = lambda Q: np.c_[Q[:, 0] + .2, Q[:, 1] * 1.2, Q[:, 2] * 0]


def nose(s):
    both(s, P, B, patch(HC0, HC1, bulge=.006), patch(HC1, HC2, bulge=.004)); s.add(B, P, patch(span(HOODF), span(LIP), bulge=.012, r=.0045, thick=.03))
    # fender tops run from the lamp back to the door; lamp sits between fender and corner panel
    both(s, P, B, patch(np.vstack([HC2, [(-.300, .822, .792), (-.466, .830, .797)]]), RIDGE, bulge=.012))
    LT, LB = [(.790, .545, .526), (.660, .700, .578), (.520, .862, .605)], [(.835, .590, .492), (.775, .740, .494), (.655, .868, .512)]
    both(s, P, B, patch([(.800, .520, .535), (.836, .588, .490), (.776, .742, .491), (.652, .872, .509)], [LIP[2], (.955, .600, .429), LIP[3], (.725, .880, .455)], bulge=.004, thick=.03))
    both(s, G, B, patch(LT, LB, off=-.028, r=0, thick=0)); both(s, 'lens', 'Glass', patch(LT, LB, off=-.002, r=.004, thick=0)); both(s, 'reflector', B, patch(LT, LB, off=-.020, r=.004, area=[(.10, .30), (.94, .10), (.94, .62), (.12, .86)], thick=.006))
    mk, LW = stretch(LT, LB); S = mk(-.012); glow = lambda pts, w=.013: strip(S, A(pts) * LW, w, .010, h=.03, out=lambda Q: Q * 0 + [0, 0, 1.]); both(s, 'lamp_white', B, glow([(.08, .74), (.90, .84)]), glow([(.30, .80), (.36, .34)]), glow([(.62, .80), (.68, .28)]), glow([(.88, .84), (.94, .14)]), glow([(.14, .52), (.24, .42)], .020), glow([(.48, .50), (.56, .46)], .022), glow([(.76, .50), (.84, .46)], .022))
    # front fender side with wheel arch
    a = FW; ar = circ((a['x'], a['z']), a['arch'], -32, 207, 40); xs_ = np.linspace(-.463, .86, 34); poly = np.vstack([ar, [(-.480, .162), (-.502, .222), (-.463, .600)], np.c_[xs_, TZ(xs_)], [(.872, .432), (.712, .278), (.680, .150)]])
    both(s, P, B, panel(flankF(), poly, r=.005, h=.04, thick=.04, out=SIDE, folds=flankF.fold)); both(s, 'marker', B, strip(flankF(.004), A([(.500, .484), (.385, .500)]), .026, .010, out=SIDE))
    both(s, 'yellow', B, panel(flankF(.012), A([(.728, .150), (.610, .266), (.545, .266), (.470, .192), (.352, .184), (.332, .140)]), r=.005, h=.04, thick=.03, out=SIDE))
    # open mouth, fangs, splitter line, blades
    s.add(B, M, panel(nosewall(-.10), both_ways([(0, .120), (.860, .120), (.860, .440), (0, .420)])[[1, 2, 5, 6]], r=0, h=.08, thick=0, out=NOUT)); both(s, 'mesh', B, panel(nosewall(-.085), NF([(.44, .315), (.80, .315), (.785, .405), (.44, .395)]), r=0, h=.06, thick=0, out=NOUT, uv=18.)); s.add(B, 'mesh', panel(nosewall(-.07), both_ways([(0, .155), (.335, .155), (.262, .275), (0, .275)])[[1, 2, 5, 6]], r=0, h=.06, thick=0, out=NOUT, uv=18.))
    both(s, K, B, panel(nosewall(-.004), NF([(.375, .148), (.880, .178), (.885, .235), (.815, .290), (.560, .262), (.430, .300), (.270, .300)]), r=.006, h=.04, thick=.05, out=NOUT)); s.add(B, G, panel(nosewall(-.004), both_ways([(0, .292), (.440, .292), (.430, .325), (0, .335)])[[1, 2, 5, 6]], r=.006, h=.05, thick=.05, out=NOUT))
    both(s, 'yellow', B, strip(nosewall(.004), NF([(0, .284), (.266, .284), (.362, .142), (.600, .150), (.880, .166), (.922, .168)]), .016, .020, h=.05, out=NOUT, r=.004)); both(s, K, B, strip(nosewall(.006), NF([(.0, .135), (.36, .132)]), .014, .03, h=.05, out=NOUT))
    both(s, 'satin_chrome', B, strip(nosewall(-.012), NF([(.430, .318), (.540, .286), (.800, .322)]), .009, .016, h=.05, out=NOUT)); both(s, 'marker', B, strip(nosewall(.008), NF([(.772, .420), (.868, .285)]), .026, .014, h=.03, out=NOUT, r=.004))
    both(s, G, B, *[strip(nosewall(-.04), NF([(y, .30), (y, .41)]), .010, .05, out=NOUT) for y in (.20, .62)]); n = unit(A([.55, 0, 1.])); s.add(B, 'shield', decal(A([1.005, 0, .462]) + n * .004, (0, 1, 0), unit(A([-1., 0, .55])), .085, .095))
    # cowl and underside of the bonnet
    s.add(B, K, patch(span([(.128, 0, .777), (.063, .425, .778), (-.110, .795, .776)]), span([(.030, 0, .790), (-.040, .45, .788), (-.185, .790, .782)]), r=0, thick=0)); both(s, M, 'Chassis', patch(HC0 - [0, 0, .05], RIDGE[[0, 1, 3, 4, 5, 6]] - [0, .02, .05], r=0, h=.12, thick=0))


# ---------------------------------------------------------------- cabin, roof, rear deck
BELT = lambda x: np.interp(x, [-1.95, -1.55, -.80, -.34], [.865, .858, .822, .792]); dx1 = lambda z: np.interp(z, [.20, .398, .55, .83], [-1.440, -1.550, -1.632, -1.690])
INNER = A([(-1.965, .500, 1.092), (-2.40, .478, 1.020), (-2.86, .455, .940), (-2.93, .452, .928)]); JL = A([(-1.640, .600, 1.106), (-1.965, .640, 1.050), (-2.40, .655, .978), (-2.85, .655, .912), (-2.98, .650, .898)])
HIN = A([(-1.655, .612, 1.092), (-1.90, .705, .985), (-2.20, .805, .866), (-2.60, .828, .897), (-3.00, .790, .889)]); _rx = A([-2.20, -2.40, -2.60, -2.85, -3.08, -3.385]); RTOP = np.c_[_rx, RY(_rx), RZ(_rx)]
TAILTOP = A([(-3.440, 0, .846), (-3.432, .400, .846), (-3.385, RY(-3.385), RZ(-3.385))])


def cabinshell(s):
    xs_ = np.r_[np.linspace(-.86, -1.64, 14)]; edge = cant(xs_); c = A([(-.817, 0, 1.141), (-1.0, 0, 1.160), (-1.25, 0, 1.170), (-1.64, 0, 1.152)])
    both(s, P, B, patch(c, edge, bulge=.014, r=.003)); both(s, P, B, patch(span([(-1.645, 0, 1.152), (-1.640, .600, 1.106)])[1:], A([(-1.955, 0, 1.112), (-1.965, .500, 1.092)]), bulge=.006))
    both(s, P, B, patch(JL[:2], [(-1.655, .585, 1.107), (-1.965, .500, 1.092)], r=.003), patch(JL[1:], INNER, r=.004), patch(JL, HIN, bulge=.010, r=.004), patch(HIN[2:], RTOP, r=.003, bulge=.004))
    s.add(B, P, patch(span([(-2.935, 0, .942), (-2.935, .450, .926), (-3.00, .790, .889)]), span(TAILTOP), r=.005, bulge=.006, thick=.03))
    # screen-pillar strip, quarter window and its black surround
    top_ = np.linspace(-.30, -1.560, 26); pil = np.vstack([np.c_[(q := np.r_[np.linspace(-.162, -.86, 12), np.linspace(-.95, -1.80, 10)]), CZ(q)], [(-1.930, .935), (-1.905, .868), (-1.563, .862)], np.c_[top_[::-1], CZ(top_[::-1]) - .034], [(-.290, .800), (-.190, .782)]])
    wq = rnd([(-1.595, .905), (-1.800, .905), (-1.845, .945), (-1.735, 1.050), (-1.595, 1.066)], .02); both(s, G, B, panel(cabin(), pil, [wq], r=.003, h=.04, thick=.035, out=SIDE)); both(s, 'glass_tint', 'Glass', panel(cabin(-.012), wq, r=0, h=.08, thick=0, out=SIDE)); both(s, K, B, strip(cabin(.001), np.c_[(q := np.linspace(-.17, -1.75, 30)), CZ(q) - .004], .012, .012, out=SIDE, h=1))
    # shoulder behind the door, over the side intake
    both(s, P, B, patch([(-1.700, .800, .862), (-1.95, .795, .868), (-2.195, .803, .866)], [(-1.698, TY(-1.698), TZ(-1.698)), (-1.95, .868, .842), (-2.195, .872, .845)], r=.004, thick=.03), patch([(-1.696, .865, .836), (-2.19, .872, .846)], [(-1.690, .905, .770), (-2.10, .880, .772)], r=.004, out=SIDE, thick=.05))
    both(s, G, B, patch([(-1.555, .800, .862), (-1.700, .800, .862)], [(-1.69, .866, .836), (-1.698, .866, .836)], r=0, thick=0)); w = rnd([(-.90, .10), (.90, .10), (.90, .945), (-.90, .945)], .05)
    s.add(B, G, panel(screen(), rnd([(-1, -.04), (1, -.04), (1, 1), (-1, 1)], .01), [w], r=0, h=.05, thick=.02, out=(1, 0, 1))); s.add(B, G, strip(screen(.001), A([(-.99, .985), (.99, .985)]), .026, .014, h=.05, out=lambda Q: Q * 0 + [1, 0, 1.])); s.add('Glass', 'glass', panel(screen(-.003), w, r=0, h=.08, thick=0, out=(1, 0, 1)))
    for y0, y1, t0, t1 in ((.06, -.62, .02, .085), (.62, -.04, .02, .075)): v = np.linspace(0, 1, 16); ln = lambda v: np.c_[(y0 + (y1 - y0) * v) / .80, t0 + (t1 - t0) * v]; Q = screen(.016)(ln(v)); s.add(B, K, sweep(Q, (1, 0, 1), .016, .013, k=1, taper=np.interp(v, [0, .3, 1], [1.3, 1, .7])), softbox((.08, .05, .035), .014, Q[0], 2))
    s.add('Interior', K, softbox((.03, .20, .055), .014, (-.80, 0, 1.085), 4)); s.add('Interior', 'mirror', softbox((.004, .18, .04), .0019, (-.8165, 0, 1.085), 2)); s.add('Interior', M, patch(span([(-.80, 0, 1.105), (-.90, .54, 1.068)]), span([(-1.64, 0, 1.118), (-1.64, .54, 1.075)]), r=0, h=.15, thick=0, out=(0, 0, -1)))


def quarter(s):
    a = RW; ar = circ((a['x'], a['z']), a['arch'], 201, -20, 40); xs_ = np.linspace(-2.20, -3.385, 30)
    poly = np.vstack([ar, [(-2.325, .205), (-1.505, .205), (-1.555, .300), (-1.835, .505)], np.c_[xs_, RZ(xs_)], [(-3.405, .800), (-3.350, .640), (-3.385, .560), (-3.395, .420), (-3.300, .235)]]); both(s, P, B, panel(flankR(), poly, r=.006, h=.04, thick=.11, out=SIDE, folds=flankR.fold))
    both(s, M, B, panel(lambda p: np.c_[p[:, 0], .735 - .10 * np.clip(-1.60 - p[:, 0], 0, 1), p[:, 1]], [(-1.40, .205), (-1.60, .205), (-2.25, .62), (-2.25, .85), (-1.58, .85)], r=0, h=.1, thick=0, out=SIDE)); both(s, G, B, *[strip(lambda p: np.c_[p[:, 0], np.full(len(p), .815), p[:, 1]], A(q), .020, .10, out=SIDE) for q in ([(-1.70, .70), (-2.06, .74)], [(-1.66, .58), (-1.93, .61)])])
    both(s, 'marker', B, strip(flankR(.004), A([(-1.835, .395), (-2.110, .458)]), .028, .010, out=SIDE), strip(flankR(.004), A([(-2.965, .700), (-3.130, .722)]), .022, .010, out=SIDE)); both(s, K, B, strip(flankR(.0005), A([(-2.235, .50), (-2.285, .60), (-2.30, .565), (-2.262, .42)]), .004, .002, out=SIDE, k=1))
    # sill and the yellow skirt
    sill = lambda o=0.: (lambda p: np.c_[p[:, 0], .940 + .025 * ease((-1.6 - p[:, 0]) / .6) - .20 * np.clip(.20 - p[:, 1], 0, 1) + o, p[:, 1]]); both(s, K, B, panel(sill(), [(-.345, .125), (-2.325, .125), (-2.325, .208), (-.345, .208)], r=.006, h=.06, thick=.12, out=SIDE))
    both(s, 'yellow', B, panel(sill(.010), A([(-.365, .118), (-2.330, .118), (-2.330, .212), (-2.200, .216), (-2.118, .302), (-2.010, .298), (-1.860, .152), (-1.780, .152), (-1.720, .204), (-1.495, .204), (-1.470, .146), (-.620, .146), (-.505, .218), (-.365, .218)]), r=.005, h=.04, thick=.025, out=SIDE))
    both(s, P, B, panel(sill(-.012), [(-.50, .200), (-1.47, .200), (-1.47, .222), (-.50, .222)], r=.003, h=.06, thick=.02, out=SIDE))


# ---------------------------------------------------------------- tail
def tail(s):
    XT = pch((.10, -3.27), (.16, -3.30), (.40, -3.395), (.53, -3.445), (.62, -3.395), (.75, -3.405), (.85, -3.440)); R = lambda o=0.: (lambda p: np.c_[XT(p[:, 1]) + .075 * (np.abs(p[:, 0]) / .85) ** 3 - o, p]); TP = lambda q, o=0., **k: panel(R(o), q, out=AFT, **k); st = lambda q, w, t, o=0., **k: strip(R(o), A(q), w, t, out=lambda Q: Q * 0 + AFT, **k)
    s.add(B, G, TP([(-.825, .500), (.825, .500), (.800, .840), (-.800, .840)], -.012, r=0, h=.05, thick=0)); s.add(B, M, TP([(-.80, .13), (.80, .13), (.84, .52), (-.84, .52)], -.05, r=0, h=.08, thick=0)); both(s, 'mesh', B, TP([(.47, .545), (.78, .545), (.78, .655), (.56, .655)], -.008, r=0, h=.06, thick=0, uv=18.))
    both(s, 'tail_red', B, TP(rnd([(.385, .735), (.560, .675), (.815, .675), (.800, .812), (.520, .812)], .010), .002, r=.006, h=.04, thick=.02)); g = 'tail_glow'
    both(s, g, B, st([(.40, .742), (.795, .742)], .013, .010, .008), st([(.795, .742), (.755, .788)], .013, .010, .008, h=.02), st([(.795, .742), (.760, .700)], .013, .010, .008, h=.02), st([(.540, .790), (.565, .742), (.540, .700)], .010, .010, .008, h=.02), st([(.680, .770), (.680, .742)], .009, .010, .008, h=.02)); s.add(B, g, st([(-.40, .742), (.40, .742)], .009, .010, .002))
    s.add(B, 'yellow', *[softbox((.004, .020, .016), .0018, (float(XT(.79)) - .003 + .075 * (abs(y) / .85) ** 3 + .012, y, .793), 2) for y in (-.075, -.045, -.015, .015, .045, .075)])
    # body-colour bumper bar and corners
    bar = [(.885, .532), (.560, .532), (.375, .672), (0, .672)]; s.add(B, P, st(span(np.c_[np.zeros(4), A(bar)][::-1])[:, 1:] if 0 else np.vstack([A(bar), A(bar[:3])[::-1] * [-1, 1]]), .030, .050, .006, h=.05, r=.006))
    mesh_ = rnd([(.630, .335), (.820, .335), (.835, .470), (.590, .470)], .012); both(s, P, B, TP([(.500, .235), (.870, .235), (.885, .520), (.560, .520), (.600, .400)], .004, holes=[mesh_], r=.006, h=.04, thick=.06)); both(s, 'mesh', B, TP(about(mesh_, 1.04), -.020, r=0, h=.05, thick=0, uv=18.))
    s.add(B, K, TP([(-.205, .500), (.205, .500), (.205, .632), (-.205, .632)], .004, r=.005, h=.06, thick=.02)); s.add(B, 'exhaust', st([(-.07, .566), (.07, .566)], .004, .003, .006, k=1)); e = np.linspace(0, 2 * np.pi, 32, endpoint=False); ov = lambda k: np.c_[.335 + .078 * k * np.cos(e), .572 + .050 * k * np.sin(e)]
    both(s, 'exhaust', B, sweep(R(.006)(ov(1.)), AFT, .012, .050, .004, closed=True)); both(s, M, B, TP(ov(1.), -.012, r=0, h=.03, thick=0)); s.add(B, G, TP([(-.54, .440), (.54, .440), (.56, .505), (-.56, .505)], .012, r=.006, h=.05, thick=.05))
    # diffuser: twin yellow-edged tunnels with a centre fin each
    tun = [(.655, .155), (.530, .400), (.245, .400), (.195, .155)]; both(s, K, B, TP(tun, -.004, r=.004, h=.05, thick=.03)); both(s, 'yellow', B, st(tun, .018, .040, .008, h=.05, r=.005), st([(.410, .145), (.410, .300)], .012, .050, .010, h=.04, r=.004)); s.add(B, K, TP([(-.165, .165), (.165, .165), (.165, .335), (-.165, .335)], .004, r=.006, h=.05, thick=.05), softbox((.05, .07, .06), .015, (-3.325, 0, .235), 3))
    # wing on two swept posts; tips drop and sweep forwards
    W = 'Wing'; s.pivot[W] = (-3.2, 0, .9); y = np.r_[np.linspace(-.985, -.82, 5), np.linspace(-.76, .76, 13), np.linspace(.82, .985, 5)]; ay = np.abs(y); P_ = np.c_[-3.265 + .16 * (ay / .985) ** 2.2, y, 1.085 - .050 * ease((ay - .78) / .16)]
    s.add(W, K, sweep(P_, unit(A([-.16, 0, 1.])), .270, .030, .0145, k=5, taper=np.interp(ay, [0, .8, .985], [1, .95, .72]))); s.add(W, G, sweep(P_[4:-4] + [-.125, 0, .022], unit(A([-.4, 0, 1.])), .040, .012, .005, k=2))
    both(s, K, W, sweep([(-3.080, .465, .885), (-3.120, .465, .960), (-3.215, .462, 1.030), (-3.250, .460, 1.066)], (0, 1, 0), .130, .022, .009, k=3)); s.add(W, 'shield', decal((-3.4085, 0, 1.112), (0, -1, 0), unit(A([.5, 0, 1])), .040, .044))


# ---------------------------------------------------------------- engine
def engine(s):
    L = 'EngineLid'; s.pivot[L] = (-1.972, 0, 1.098); s.swing[L] = ((0, 1, 0), 52); lid, rid = INNER * [1, .985, 1] + [-.006, 0, 0], mir(INNER) * [1, .985, 1] + [-.006, 0, 0]; win = rnd([(.155, .13), (.895, .10), (.895, .90), (.155, .87)], .03, 3); mk, LW = stretch(lid, rid, .022)
    s.add(L, P, patch(lid, rid, bulge=.022, holes=[win], r=.005, thick=.022)); s.add(L, K, patch(lid, rid, bulge=.022, off=-.0225, holes=[win], r=0, thick=0, out=(0, 0, -1))); s.add('Glass' if 0 else L, 'glass_tint', patch(lid, rid, bulge=.022, off=-.014, area=win, r=0, h=.1, thick=0)); both_ = lambda q, w, t, o: strip(mk(o), A(q) * LW, w, t, h=.05, out=lambda Q: Q * 0 + [0, 0, 1.])
    for u in (.27, .42, .57, .72, .85): s.add(L, K, both_([(u, .11), (u + .035, .30), (u + .045, .50), (u + .035, .70), (u, .89)], .070, .014, -.002))
    s.add(L, G, *[both_([(.15, v), (.90, v)], .020, .016, .006) for v in (.315, .50, .685)], loopline(mk(.001), win * LW, .010, .010))
    E = 'Engine'; s.pivot[E] = (-2.42, 0, .70); s.add(E, M, panel(lambda p: np.c_[p, np.full(len(p), .560)], [(-1.80, -.60), (-1.80, .60), (-2.98, .60), (-2.98, -.60)], r=0, h=.3, thick=0, out=UP)); wall_ = lambda a, b, out: s.add(E, M, patch(a, b, r=0, h=.2, thick=0, out=out))
    for k in (1, -1): wall_(INNER * [1, k * 1.06, 1] - [0, 0, .035], INNER * [1, k * 1.15, 0] + [0, 0, .560], (0, -k, 0))
    wall_([(-1.955, -.52, 1.06), (-1.955, .52, 1.06)], [(-1.90, -.60, .56), (-1.90, .60, .56)], AFT); wall_([(-2.94, -.48, .915), (-2.94, .48, .915)], [(-2.96, -.60, .56), (-2.96, .60, .56)], FWD)
    s.add(E, K, softbox((.82, .50, .16), .04, (-2.43, 0, .640), 4), softbox((.10, .80, .10), .03, (-2.02, 0, .80), 3), softbox((.12, .86, .07), .025, (-2.86, 0, .800), 3))
    for k in (1, -1):                                                    # yellow plenums, polished heads, runners
        c = A([-2.42, k * .088, .815]); s.add(E, 'yellow', softbox((.56, .120, .085), .030, c, 6).rot('x', -k * 10, c)); s.add(E, G, *[softbox((.52, .006, .010), .003, c + [0, k * d, .043 - abs(d) * .25], 2) for d in (-.03, 0, .03)]); s.add(E, 'engine_metal', softbox((.60, .130, .120), .035, (-2.42, k * .265, .735), 5).rot('x', -k * 24, (-2.42, k * .265, .735)), tube([(-2.10, k * .24, .83), (-2.06, k * .30, .83), (-2.05, k * .40, .78)], .040, k=4), tube([(-2.76, k * .25, .80), (-2.80, k * .32, .79), (-2.81, k * .41, .74)], .038, k=4))
        s.add(E, 'engine_metal', *[tube([(x, k * .14, .815), (x, k * .19, .825), (x, k * .24, .775)], .020, k=3) for x in np.linspace(-2.63, -2.21, 6)]); s.add(E, 'chrome', tube([(-2.0, k * .46, 1.035), (-2.36, k * .10, .90), (-2.42, 0, .895)], .011), tube([(-2.88, k * .44, .895), (-2.50, k * .08, .892), (-2.42, 0, .895)], .011))


loopline = lambda S, q, w, t: strip(S, q, w, t, h=.05, closed=True, out=lambda Q: Q * 0 + [0, 0, 1.], k=1)


# ---------------------------------------------------------------- scissor doors
def door():
    """Left-hand door as (material, mesh) pairs."""
    e = .004; xs_ = np.linspace(-.468, dx1(.83), 26); low = [(-.506, .226), (dx1(.226) + e, .226), (dx1(.398) + e, .398), (dx1(.55) + e, .55), (dx1(.83) + e, TZ(-1.69))]; r = [(P, panel(flankF(), np.vstack([low, np.c_[xs_, TZ(xs_)][::-1][1:], [(-.468, .600)]]), r=.005, h=.04, thick=.06, out=SIDE, folds=flankF.fold))]
    xt = np.linspace(-.468, -1.550, 14); r.append((P, patch(np.c_[xt, TY(xt), TZ(xt)], cabin(.004)(np.c_[xt, BELT(xt) - .004]), r=.003, thick=.02))); xr = np.linspace(-1.550, -1.686, 4); r.append((P, patch(np.c_[xr, TY(xr), TZ(xr)], [(-1.550, .796, .858), (-1.686, .800, .862)], r=.003, thick=.02)))
    # lower ledge that fans out towards the sill, plus its yellow edge
    r += [(K, patch(flankF(.003)(A([(-.60, .262), (-1.05, .310), (-1.515, .372)])), [(-.60, .930, .232), (-1.05, .934, .232), (-1.455, .934, .232)], r=.004, out=(0, 1, 1), thick=.02)), ('yellow', sweep([(-.52, .932, .229), (-1.0, .936, .229), (-1.450, .936, .229)], (0, 1, 0), .012, .014, .003)), (G, strip(flankF(.002), A([(-1.450, .742), (-1.625, .762)]), .026, .010, out=SIDE)), (K, strip(flankF(.006), A([(-1.465, .744), (-1.610, .760)]), .008, .010, out=SIDE))]
    # window frame: follows the cant rail; quarter light divides off the front corner
    x = np.linspace(-.335, -1.555, 26); glass = rnd(np.vstack([[(-.520, BELT(-.52) + .022)], [(-1.520, BELT(-1.52) + .022)], np.c_[(q := np.linspace(-1.520, -.560, 12)), CZ(q) - .070]]), [.02, .03, .03] + [0] * 11); frame = np.vstack([np.c_[x, CZ(x) - .038], [(-1.555, BELT(-1.555) - .006), (-.80, BELT(-.80) - .006), (-.300, .786)]])
    r += [(G, panel(cabin(), frame, [glass], r=.003, h=.04, thick=.030, out=SIDE, back=True)), ('glass', panel(cabin(-.012), glass, r=0, h=.1, thick=0, out=SIDE)), (G, strip(cabin(-.004), A([(-.700, BELT(-.70) + .01), (-.745, CZ(-.745) - .06)]), .022, .016, out=SIDE))]
    # inner face
    C = lambda o: (lambda p: flankF(-.062 - o)(p)); inn = IN; r += [(G, panel(C(0.), np.vstack([low[:4], [(-1.675, .815), (-.472, .745), (-.474, .600)]]), r=0, h=.08, thick=0, out=inn)), ('leather', panel(C(.018), rnd([(-.545, .262), (-1.400, .262), (-1.585, .56), (-1.620, .785), (-.535, .722)], .04), r=.014, h=.05, thick=.018, out=inn, uv=5.)), ('leather', softbox((.62, .07, .06), .025, (-1.09, .800, .600), 5, .004)), ('leather_seam', strip(C(.0185), A([(-.60, .690), (-1.56, .735)]), .012, .006, out=lambda Q: Q * 0 + [0, -1., 0])), ('satin_chrome', softbox((.11, .014, .022), .006, (-.90, .812, .672), 2)), (K, patch(np.c_[xt, TY(xt) - .06, TZ(xt) - .012], cabin(-.03)(np.c_[xt, BELT(xt) - .012]), r=0, thick=0, out=(0, -.5, -1)))]
    # mirror on a forked stalk
    pod = lambda v: np.c_[v[:, 0] * (1 - .20 * v[:, 1] / .13) - .05 * (v[:, 1] / .13), v[:, 1], v[:, 2] * (1 - .34 * (v[:, 1] / .13)) + .008 * v[:, 1] / .13]; r += [(P, softbox((.150, .260, .092), .034, (-.625, 1.015, .885), 7, .002, pod)), (K, softbox((.145, .235, .030), .013, (-.628, 1.005, .842), 4, fn=pod)), (K, sweep([(-.600, .875, .742), (-.612, .905, .805), (-.618, .950, .846)], (0, -.4, 1), .080, .026, .011)), ('mirror', softbox((.004, .200, .060), .0019).rot('z', 14).move((-.707, 1.000, .885)))]
    return r


def doors(s):
    for k, n in ((1, 'Door_FL'), (-1, 'Door_FR')):
        s.pivot[n] = (-.470, k * .88, .600); s.swing[n] = ((0, 1, -.13 * k), 60)
        for mat, m in door(): s.add(n, mat, m if k > 0 else m.mirror())


# ---------------------------------------------------------------- interior, underside, wheels
def interior(s):
    I, L = 'Interior', 'leather'; t = Scene(); t.mats = {**s.mats, 'headliner': 0}
    for y in (.37, -.37): seat(t, -1.180, y, .50)
    def low(v): z = v[:, 2]; return np.c_[v[:, 0] - .16 * np.clip(z - .80, 0, 1), v[:, 1], .215 + (z - .40) * .690]
    for mat, ms in t.nodes[I].items(): s.add(I, mat, *[m.map(low) for m in ms])
    for y in (.37, -.37):                                                # yellow bolster piping
        for q in (-1, 1): s.add(I, 'yellow', tube(low(A([(-.62, y + q * .215, .800), (-.90, y + q * .218, .806), (-1.10, y + q * .215, .815), (-1.205, y + q * .205, .95), (-1.270, y + q * .200, 1.15), (-1.325, y + q * .170, 1.30)])), .014, k=3))
    s.add(I, 'carpet', softbox((1.45, 1.50, .03), .012, (-1.02, 0, .200), 3)); s.add(I, K, softbox((.03, 1.46, .86), .01, (-1.745, 0, .60), 2), softbox((1.10, .22, .24), .04, (-1.05, 0, .33), 5), softbox((.34, .20, .10), .03, (-.62, 0, .56), 4).rot('y', -28, (-.62, 0, .56)))
    s.add(I, L, softbox((.36, 1.44, .10), .035, (-.375, 0, .765), 8), softbox((.20, 1.42, .30), .04, (-.36, 0, .585), 6)); s.add(I, K, softbox((.20, .40, .070), .030, (-.500, .37, .830), 5)); n = unit(A([-1, 0, .25])); up = unit(A([.25, 0, 1])); s.add(I, 'gauges', decal((-.612, .37, .790), (0, -1, 0), up, .30, .095), decal((-.566, 0, .745), (0, -1, 0), up, .20, .085)); s.add(I, 'yellow', *[softbox((.05, .022, .008), .003, (-.80 - .10 * i, y, .454), 2) for i in range(2) for y in (-.05, .05)], softbox((.012, .060, .050), .005, (-.565, .66, .740), 2))
    c = A([-.760, .37, .700]); ax = unit(A([-.92, 0, .38])); e1 = A([0, 1., 0]); e2 = np.cross(ax, e1); e2 = e2 * np.sign(e2[2]); at = lambda a, r: r * (np.cos(a) * e1 + np.sin(a) * e2); s.add(I, K, sweep([c + at(q, .172 - .022 * max(0, -np.sin(q)) ** 6) for q in np.linspace(0, 2 * np.pi, 48, endpoint=False)], ax, .028, .032, closed=True, k=4), *[sweep([c - ax * .015, c + at(q, .162)], ax, .034, .012) for q in (0, np.pi, -np.pi / 2)], tube([c, c - ax * .20], .03), softbox((.05, .12, .11), .022, seg=4).rot('y', 22).move(c)); s.add(I, 'shield', decal(c + ax * .030, (0, -1, 0), e2, .040, .046))
    both(s, K, I, panel(lambda p: np.c_[p[:, 0], np.full(len(p), .745), p[:, 1]], [(-1.50, .22), (-1.75, .22), (-1.75, .88), (-1.62, .88)], r=0, h=.2, thick=0, out=IN))


def lower(s):
    C = 'Chassis'; z = np.linspace(.21, .87, 12); both(s, G, B, panel(lambda p: np.c_[p, np.full(len(p), .214)], [(-.50, .55), (-.50, .930), (-1.46, .930), (-1.46, .55)], r=0, h=.2, thick=0, out=UP), patch(np.c_[np.full(6, -.458), np.full(6, .56), np.linspace(.21, .79, 6)], np.c_[np.full(6, -.458), np.full(6, .885), np.linspace(.21, .75, 6)], r=0, thick=0, out=AFT), patch(np.c_[dx1(z) - .006, np.full(12, .56), z], np.c_[dx1(z) - .006, np.interp(z, [.2, .6, .87], [.90, .87, .80]), z], r=0, thick=0, out=FWD)); both(s, 'satin_chrome', B, softbox((.80, .020, .006), .002, (-.97, .895, .217), 2))
    for w in (FW, RW):
        c = circ((w['x'], w['z']), w['arch'] + .010, -24, 204, 30); V = np.vstack([np.c_[c[:, 0], np.full(30, v), c[:, 1]] for v in (.52, .93)]); i = np.arange(29); both(s, M, C, Mesh(V, unit(np.vstack([np.c_[w['x'] - c[:, 0], np.zeros(30), w['z'] - c[:, 1]]] * 2)), V[:, :2], np.vstack([np.c_[i, i + 1, i + 31], np.c_[i, i + 31, i + 30]])), panel(lambda p: np.c_[p[:, 0], np.full(len(p), .52), p[:, 1]], c, r=0, h=.2, thick=0, out=SIDE)); s.add(C, M, softbox((.06, 1.5, .06), .02, (w['x'], 0, w['z']), 2))
    for size, at in (((1.96, 1.72, .05), (-1.34, 0, .145)), ((1.20, 1.00, .05), (.10, 0, .145)), ((.40, 1.40, .04), (.66, 0, .140)), ((1.10, 1.00, .06), (-2.75, 0, .165)), ((.03, 1.46, .55), (-.30, 0, .48)), ((.90, 1.0, .30), (.18, 0, .36))): s.add(C, M, softbox(size, .010, at, 3))


def wheel(s, node, d, k):
    """Black multi-spoke wheel with a yellow rim line, yellow cap and caliper."""
    ms = {}; put = lambda mat, *m: ms.setdefault(mat, []).extend(m); R, r, w = d['R'], d['rim'], d['w']
    put('rubber', lathe([(r - .010, w - .030), (r + .004, w), (r + .016, w + .008), (R - .020, w + .002), (R - .006, w - .016), (R - .002, w - .028)], 72), lathe([(R - .002, -w + .028), (R - .008, -w + .012), (R - .03, -w), (r, -w + .01), (r - .03, -w + .03)], 72)); put('tread', lathe([(R - .002, w - .028), (R, w - .045), (R, -w + .045), (R - .002, -w + .028)], 96, 60, uvs=(7, 1)))
    f = w - .020; put('wheel_black', lathe([(r - .040, -w + .04), (r - .036, .0), (r - .026, f - .050), (r - .020, f - .005)], 72, 50)); put('yellow', lathe([(r - .022, f - .006), (r - .018, f + .006), (r - .004, f + .012), (r + .004, f + .008), (r + .006, f - .004)], 88, 50)); put(M, lathe([(.02, -.01), (r - .038, -.01)], 48)); put('disc', lathe([(.085, .002), (.208, .002)], 64)); put('satin_chrome', lathe([(.208, .002), (.208, -.014)], 64))
    put('yellow', sweep(np.c_[.178 * np.cos(a := np.radians(np.linspace(-32, 32, 10)) + (np.pi if d is RW else 0)), np.full(10, .012), .178 * np.sin(a)], (0, 1., 0), .075, .050, .014))
    for i in range(12):
        a = np.radians(90 + i * 30); e, g = A([np.cos(a), 0, np.sin(a)]), A([-np.sin(a), 0, np.cos(a)]); t = np.linspace(0, 1, 7)[:, None]; put('wheel_black', sweep(e * (.040 + t * (r - .062)) + g * .014 * np.sin(t * np.pi) * (-1) ** i + A([0, 1, 0]) * (f - .030 + .026 * t), (0, 1., 0), .022, .026, .006, cap=False, k=2, taper=1.25 - .30 * t[:, 0]))
    put('wheel_black', lathe([(.030, f - .012), (.052, f - .016), (.060, f - .035)], 40)); put('yellow', lathe([(.0005, f - .008), (.026, f - .009), (.031, f - .013)], 32)); [put('satin_chrome', softbox((.010, .008, .010), .0039, (.043 * np.cos(q), f - .012, .043 * np.sin(q)), 2)) for q in np.linspace(0, 2 * np.pi, 5, endpoint=False)]
    for mat, m in ms.items(): m = join(m); s.add(node, mat, (m if k > 0 else m.mirror()).move((d['x'], k * d['y'], d['z'])))
    s.pivot[node] = (d['x'], k * d['y'], d['z'])


def build(path):
    s = Scene(); materials(s)
    for part in (nose, cabinshell, quarter, tail, engine, doors, interior, lower): part(s)
    for n, d in (('Wheel_F', FW), ('Wheel_R', RW)): wheel(s, n + 'L', d, 1); s.copies[n + 'R'] = (n + 'L', (d['x'], -d['y'], d['z']), 'mirror')
    s.write(path, 1 / 24, 'ToySportsCar')


if __name__ == '__main__':
    build(str(Path(__file__).resolve().parents[2] / 'assets' / 'models' / 'sports-car.glb'))
