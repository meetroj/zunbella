"""Small mesh toolkit: trimmed surface panels, sweeps, lathes, soft boxes and a GLB writer."""
import io, json, struct
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import Delaunay

A = lambda v: np.asarray(v, float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Mesh:
    def __init__(s, v, n, uv, f):
        s.v, s.n, s.uv, s.f = A(v), A(n), A(uv), np.asarray(f, int)
        # Winding always follows the shading normal, so builders never have to care.
        g = np.cross(s.v[s.f[:, 1]] - s.v[s.f[:, 0]], s.v[s.f[:, 2]] - s.v[s.f[:, 0]])
        keep = np.linalg.norm(g, axis=1) > 1e-13
        bad = (g * s.n[s.f].sum(1)).sum(1) < 0
        s.f[bad] = s.f[bad][:, ::-1]
        s.f = s.f[keep]

    def map(s, fn):
        return Mesh(fn(s.v), unit(fn(s.v + s.n * 1e-4) - fn(s.v)), s.uv, s.f.copy())

    def move(s, d):
        return Mesh(s.v + A(d), s.n, s.uv, s.f.copy())

    def rot(s, axis, deg, at=(0, 0, 0)):
        a = np.radians(deg); c, q = np.cos(a), np.sin(a); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]
        M = np.eye(3); M[i, i] = M[j, j] = c; M[i, j] = -q; M[j, i] = q
        return Mesh((s.v - A(at)) @ M.T + A(at), s.n @ M.T, s.uv, s.f.copy())

    def mirror(s):
        k = A([1, -1, 1]); return Mesh(s.v * k, s.n * k, s.uv, s.f.copy())


def join(ms):
    o = 0; f = []
    for m in ms: f.append(m.f + o); o += len(m.v)
    return Mesh(np.vstack([m.v for m in ms]), np.vstack([m.n for m in ms]), np.vstack([m.uv for m in ms]), np.vstack(f))


def resample(poly, h, closed=True):
    poly = A(poly); out = []; n = len(poly)
    for i in range(n if closed else n - 1):
        a, b = poly[i], poly[(i + 1) % n]; k = max(1, int(np.ceil(np.linalg.norm(b - a) / h)))
        out += [a + (b - a) * t / k for t in range(k)]
    if not closed: out.append(poly[-1])
    return A(out)


def rnd(poly, r, k=6):
    """Round polygon corners. r is one radius or one per corner."""
    poly = A(poly); n = len(poly); r = np.broadcast_to(r, n); out = []
    for i in range(n):
        p, a, b = poly[i], poly[i - 1], poly[(i + 1) % n]
        da, db = a - p, b - p; la, lb = np.linalg.norm(da), np.linalg.norm(db)
        t = min(r[i], la * .49, lb * .49)
        if t < 1e-5: out.append(p); continue
        p0, p1 = p + da / la * t, p + db / lb * t
        for s in np.linspace(0, 1, k + 1): out.append((1 - s) ** 2 * p0 + 2 * s * (1 - s) * p + s * s * p1)
    return A(out)


def seg_dist(p, a, b):
    """Distance and unit direction away from the nearest of segments a-b, for each p."""
    D = np.empty(len(p)); G = np.empty((len(p), 2)); ab = b - a; L = np.maximum((ab ** 2).sum(1), 1e-18)
    for i in range(0, len(p), 4000):
        q = p[i:i + 4000, None] - a[None]; t = np.clip((q * ab).sum(2) / L, 0, 1)
        d = q - t[..., None] * ab; m = (d ** 2).sum(2); j = m.argmin(1); r = np.arange(len(j))
        D[i:i + 4000] = np.sqrt(m[r, j]); G[i:i + 4000] = d[r, j]
    return D, unit(G)


def inside(p, loops):
    c = np.zeros(len(p), int)
    for L in loops:
        a, b = L, np.roll(L, -1, 0)
        for i in range(0, len(p), 4000):
            q = p[i:i + 4000]; y = q[:, 1:2]
            with np.errstate(divide='ignore', invalid='ignore'):
                x = a[:, 0] + (y - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
            c[i:i + 4000] += (((a[:, 1] > y) != (b[:, 1] > y)) & (q[:, :1] < x)).sum(1)
    return c % 2 == 1


def surf_frame(S, p, e=1e-4):
    du = (S(p + [e, 0]) - S(p - [e, 0])) / (2 * e); dv = (S(p + [0, e]) - S(p - [0, e])) / (2 * e)
    return du, dv, unit(np.cross(du, dv))


def panel(S, poly, holes=(), r=.006, h=.035, thick=.018, out=None, sharp=None, uv=1., back=False, rings=(), folds=(), edge=None):
    """Trim region `poly` minus `holes` out of surface S(u,v), roll its edges over by radius r
    and give it a returned edge. `out` is a direction the visible side faces; `sharp(mid)`
    marks boundary segments which must not be rolled (they meet a neighbouring panel). `rings` adds
    vertex rows at those inset distances, for surfaces that curve sharply near their edge; `folds`
    are (u,v) polylines the mesh must follow, so a crease in the surface stays a clean line
    (pass (polyline, offsets) to choose the rows laid beside it). `edge` is a finer outline spacing,
    needed when such rows run close to the outline."""
    loops = [resample(q, edge or h) for q in [poly, *holes]]
    a = np.vstack(loops); b = np.vstack([np.roll(q, -1, 0) for q in loops])
    roll = np.ones(len(a), bool) if sharp is None else ~sharp((a + b) / 2)
    pts = [a]
    rows = [r * k for k in (.12, .4, 1.)] * (r > 0) + [d for d in rings if d > r]
    if rows:
        for q in loops:
            t = unit(np.roll(q, -1, 0) - q); tp = np.roll(t, 1, 0)
            nrm = np.c_[-t[:, 1], t[:, 0]] + np.c_[-tp[:, 1], tp[:, 0]]
            nrm = nrm / np.maximum((nrm ** 2).sum(1, keepdims=True) / 2, .5)
            for d in rows:
                for sg in (1, -1):
                    c = q + sg * nrm * d; ok = inside(c, loops)
                    if ok.any():
                        c = c[ok]; pts.append(c[seg_dist(c, a, b)[0] > d * .85])
    lo, hi = a.min(0), a.max(0)
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + h, h), np.arange(lo[1], hi[1] + h, h * .866))
    gx[1::2] += h / 2; g = np.c_[gx.ravel(), gy.ravel()]; g = g[inside(g, loops)]
    for q in folds:
        q, rows_ = q if isinstance(q, tuple) else (q, (-.016, -.008, 0, .008, .016)); q = resample(q, h * .6, False); t = unit(np.gradient(q, axis=0)); nrm = np.c_[-t[:, 1], t[:, 0]]
        for d in rows_:
            c = q + nrm * d; c = c[inside(c, loops)]
            if len(c): pts.append(c[seg_dist(c, a, b)[0] > r + .004])
        if len(g): g = g[seg_dist(g, q[:-1], q[1:])[0] > .016 + h * .35]
    if len(g): pts.append(g[seg_dist(g, a, b)[0] > max([r, *rings]) + h * .4])
    p = np.vstack(pts); _, ix = np.unique(np.round(p / 1e-5), axis=0, return_index=True); ix.sort(); p = p[ix]
    f = Delaunay(p).simplices
    ta = p[f[:, 1]] - p[f[:, 0]]; tb = p[f[:, 2]] - p[f[:, 0]]; area = np.abs(ta[:, 0] * tb[:, 1] - ta[:, 1] * tb[:, 0]) / 2
    f = f[inside(p[f].mean(1), loops) & (area > 1e-10)]
    # Self-check: kept triangles must tile the trimmed region exactly.
    sh = lambda q: abs((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) / 2
    want = sh(loops[0]) - sum(map(sh, loops[1:])); ta = p[f[:, 1]] - p[f[:, 0]]; tb = p[f[:, 2]] - p[f[:, 0]]
    got = np.abs(ta[:, 0] * tb[:, 1] - ta[:, 1] * tb[:, 0]).sum() / 2
    if abs(got - want) > .03 * want: print(f'  warn: panel area {got:.4f} vs {want:.4f} at', poly[0])

    def lift(q):
        du, dv, N = surf_frame(S, q); P = S(q)
        sgn = 1. if out is None else np.where((N * (out(P) if callable(out) else A(out))).sum(1, keepdims=True) < 0, -1., 1.)
        N = N * sgn
        if r <= 0 or not roll.any(): return P, N, np.zeros_like(N), np.zeros(len(q))
        d, gr = seg_dist(q, a[roll], b[roll])
        # on the boundary the nearest-point direction vanishes: probe slightly inside instead
        near = d < 1e-6
        if near.any():
            ang = np.linspace(0, 2 * np.pi, 16, endpoint=False); best = np.full(near.sum(), -1.); gg = np.zeros((near.sum(), 2))
            for t in ang:
                c = q[near] + r * .1 * A([np.cos(t), np.sin(t)]); dd, g2 = seg_dist(c, a, b); dd = np.where(inside(c, loops), dd, -1)
                m = dd > best; best[m] = dd[m]; gg[m] = g2[m]
            gr[near] = gg
        T = -(gr[:, :1] * du + gr[:, 1:] * dv); T = unit(T - N * (T * N).sum(1, keepdims=True))
        k = np.clip((r - d) / r, 0, 1); return P - N * (r * (1 - np.sqrt(1 - k * k * .98)))[:, None], unit(N * np.sqrt(1 - k * k * .98)[:, None] + T * k[:, None]), T, k
    P, N, _, _ = lift(p); ms = [Mesh(P, N, p * uv, f)]
    if back: ms.append(Mesh(P - N * thick, -N, p * uv, f.copy()))
    if thick > 0:
        for q in loops:
            P, N, T, _ = lift(q); _, _, N0 = surf_frame(S, q)
            if out is not None: N0 = N0 * np.where((N0 * (out(P) if callable(out) else A(out))).sum(1, keepdims=True) < 0, -1., 1.)
            if not T.any(): T = unit(np.cross(np.roll(P, -1, 0) - P, N0))
            n = len(q); i = np.arange(n); j = (i + 1) % n
            fs = np.vstack([np.c_[i, j, j + n], np.c_[i, j + n, i + n]])
            ms.append(Mesh(np.vstack([P, P - N0 * thick]), np.vstack([T, T]), np.vstack([q, q]) * uv, fs))
    return join(ms)


def sweep(path, up, w, t, r=None, closed=False, cap=True, k=3, taper=None, uv=1.):
    """Rounded-rectangle section (w across, t high) along a path; `up` is the outward normal."""
    P = A(path); up = np.broadcast_to(A(up), P.shape); n = len(P)
    T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))
    X = unit(np.cross(T, up)); Y = unit(np.cross(X, T)); r = min(w, t) * .49 if r is None else min(r, min(w, t) * .499)
    sec = []; sn = []
    for cx, cy, a0 in ((w / 2 - r, t / 2 - r, 0), (-w / 2 + r, t / 2 - r, 90), (-w / 2 + r, -t / 2 + r, 180), (w / 2 - r, -t / 2 + r, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, k + 1)): sec.append((cx + r * np.cos(a), cy + r * np.sin(a))); sn.append((np.cos(a), np.sin(a)))
    sec, sn = A(sec), A(sn); m = len(sec); tp = np.ones(n) if taper is None else A(taper)
    V = P[:, None] + tp[:, None, None] * (X[:, None] * sec[None, :, :1] + Y[:, None] * sec[None, :, 1:]); N = X[:, None] * sn[None, :, :1] + Y[:, None] * sn[None, :, 1:]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    U = np.stack(np.broadcast_arrays(L[:, None], np.r_[0, np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))][None]), 2) * uv
    f = []
    for i in range(n if closed else n - 1):
        a = i * m + np.arange(m); b = ((i + 1) % n) * m + np.arange(m); f += [np.c_[a, np.roll(a, -1), np.roll(b, -1)], np.c_[a, np.roll(b, -1), b]]
    ms = [Mesh(V.reshape(-1, 3), unit(N.reshape(-1, 3)), U.reshape(-1, 2), np.vstack(f))]
    if cap and not closed:
        for i, s in ((0, -1), (n - 1, 1)):
            ms.append(Mesh(np.vstack([V[i], P[i]]), np.tile(T[i] * s, (m + 1, 1)), np.zeros((m + 1, 2)), np.c_[np.arange(m), (np.arange(m) + 1) % m, np.full(m, m)]))
    return join(ms)


def tube(path, r, closed=False, k=3, taper=None):
    P = A(path); T = unit(np.gradient(P, axis=0)); up = A([0, 0, 1.]) if abs(T[:, 2]).max() < .9 else A([.35, 1., .1])
    return sweep(P, up, 2 * r, 2 * r, closed=closed, k=k, taper=taper)


def lathe(prof, n=64, crease=35, arc=None, uvs=(1, 1)):
    """Revolve (radius, axial) points about the local y axis (the wheel axle)."""
    p = A(prof); d = unit(np.diff(p, axis=0)); sn = np.c_[-d[:, 1], d[:, 0]]; rows = []
    for i in range(len(p)):
        a, b = sn[max(i - 1, 0)], sn[min(i, len(sn) - 1)]
        rows += [(p[i], unit(a + b))] if a @ b > np.cos(np.radians(crease)) else [(p[i], a), (p[i], b)]
    t = np.linspace(0, 2 * np.pi, n + 1); c, s = np.cos(t), np.sin(t); L = np.linspace(0, 1, len(rows)); V = []; N = []; U = []
    for (q, nn), l in zip(rows, L):
        V.append(np.c_[q[0] * c, np.full(n + 1, q[1]), q[0] * s]); N.append(np.c_[nn[0] * c, np.full(n + 1, nn[1]), nn[0] * s]); U.append(np.c_[t / (2 * np.pi) * uvs[0], np.full(n + 1, l * uvs[1])])
    f = []
    for i in range(len(rows) - 1):
        if np.allclose(rows[i][0], rows[i + 1][0]): continue
        a = i * (n + 1) + np.arange(n); b = a + n + 1; f += [np.c_[a, a + 1, b + 1], np.c_[a, b + 1, b]]
    return Mesh(np.vstack(V), np.vstack(N), np.vstack(U), np.vstack(f))


def smooth(v, f, uv):
    """Angle-independent smooth normals with coincident vertices welded."""
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); _, inv = np.unique(np.round(v / 1e-5), axis=0, return_inverse=True); inv = inv.ravel()
    N = np.zeros((inv.max() + 1, 3))
    for k in range(3): np.add.at(N, inv[f[:, k]], g)
    return unit(N[inv])


def softbox(size, r, at=(0, 0, 0), seg=8, puff=0., fn=None, uv=6.):
    """Rounded box; puff inflates the faces like upholstery; fn deforms local coordinates."""
    H = A(size) / 2; r = min(r, H.min() * .999); V = []; F = []; U = []; o = 0
    for ax in range(3):
        i, j = [k for k in range(3) if k != ax]
        def line(h):
            c = h - r; e = np.sin(np.linspace(0, np.pi / 2, 3 if seg < 4 else 4))[1:] * r
            return np.r_[-(c + e)[::-1], np.linspace(-c, c, max(2, seg - 1)), c + e]
        a, b = line(H[i]), line(H[j]); X, Y = np.meshgrid(a, b, indexing='ij')
        for s in (-1, 1):
            p = np.zeros((X.size, 3)); p[:, i] = X.ravel(); p[:, j] = Y.ravel(); p[:, ax] = s * H[ax]; V.append(p); U.append(np.c_[X.ravel(), Y.ravel()] * uv)
            q = np.arange(X.size).reshape(X.shape); a0, b0, c0, d0 = q[:-1, :-1].ravel(), q[1:, :-1].ravel(), q[1:, 1:].ravel(), q[:-1, 1:].ravel()
            F += [np.c_[a0, b0, c0][:, ::s] + o, np.c_[a0, c0, d0][:, ::s] + o]; o += X.size
    V, U, F = np.vstack(V), np.vstack(U), np.vstack(F); c = np.clip(V, -(H - r), H - r); V = c + unit(V - c + 1e-12) * r * (np.abs(V - c).max(1, keepdims=True) > 1e-9)
    if puff:
        q = np.clip(V / H, -1, 1)
        for ax in range(3):
            i, j = [k for k in range(3) if k != ax]; V[:, ax] += np.sign(q[:, ax]) * np.abs(q[:, ax]) ** 3 * puff * (1 - q[:, i] ** 2) * (1 - q[:, j] ** 2)
    if fn: V = fn(V)
    g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (V[F].mean(1) - V.mean(0))[:].ravel() @ g.ravel() < 0: F = F[:, ::-1]
    # orient each face outward from the box centre before averaging
    bad = (g * (V[F].mean(1) - V.mean(0))).sum(1) < 0; F = np.where(bad[:, None], F[:, ::-1], F)
    return Mesh(V + A(at), smooth(V, F, U), U, F)


# ---------------------------------------------------------------- shared car-building helpers
ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
about = lambda q, kx, ky=None: q.mean(0) + (q - q.mean(0)) * [kx, kx if ky is None else ky]
rgb = lambda *c: [((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c] + [1]
pbr = lambda c, m, r, tex={}, **k: {'pbrMetallicRoughness': {'baseColorFactor': c, 'metallicFactor': m, 'roughnessFactor': r, **tex}, **k}
coat = lambda r=.03: {'extensions': {'KHR_materials_clearcoat': {'clearcoatFactor': 1, 'clearcoatRoughnessFactor': r}}}


def circ(c, r, a0, a1, n=28):
    a = np.radians(np.linspace(a0, a1, n)); return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]


def both(s, mat, node, *ms):
    for m in ms: s.add(node, mat, m, m.mirror())


def decal(c, right, up, w, h):
    c, right, up = A(c), A(right) * w / 2, A(up) * h / 2
    return Mesh([c - right - up, c + right - up, c + right + up, c - right + up], np.tile(unit(np.cross(right, up)), (4, 1)), [(0, 1), (1, 1), (1, 0), (0, 0)], [(0, 1, 2), (0, 2, 3)])


def strip(S, pts, w, t, off=0., h=.04, closed=False, out=None, **k):
    """Raised strip laid along (u,v) points on a surface; `out` hints which way is outward."""
    q = resample(pts, h, closed); P = S(q); N = surf_frame(S, q)[2]; N = N * np.where((N * out(P)).sum(1, keepdims=True) < 0, -1, 1)
    return sweep(P + N * off, N, w, t, closed=closed, **k)


class Shell:
    """Lower body: a plan outline (left half, nose to tail) swept up a side profile and over a rounded shoulder.
    u is distance round the plan from the nose; v is height, continuing over the shoulder and inwards."""

    def __init__(s, PL, ZT, TUCK, RS):
        s.ZT, s.TUCK, s.RS, s.ARC = ZT, TUCK, RS, RS * np.pi / 2
        ring = np.vstack([PL[:0:-1] * [1, -1], PL, PL[-2:0:-1] * [1, -1]]); k = len(PL) - 1
        ch = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]
        pf = CubicSpline(ch, ring)(np.linspace(ch[k], ch[2 * k], 6001)); pf[[0, -1], 1] = 0
        s.pf, s.arc = pf, np.r_[0, np.cumsum(np.linalg.norm(np.diff(pf, axis=0), axis=1))]; s.LEN = s.arc[-1]
        s.sgn = 1.; s.sgn = 1. if s.plan([0.])[1][0, 0] > 0 else -1.             # outward normal points forward at the nose

    def ux(s, x): return np.interp(-A(x), -s.pf[:, 0], s.arc)                    # station x on the flank -> u
    def uf(s, y): return np.interp(y, s.pf[:1800, 1], s.arc[:1800])              # half-width at the nose -> u
    def ur(s, y): return np.interp(y, s.pf[:-1800:-1, 1], s.arc[:-1800:-1])      # half-width at the tail -> u
    def XZ(s, q): return np.c_[s.ux(A(q)[:, 0]), A(q)[:, 1]]
    def YF(s, q): return np.c_[s.uf(A(q)[:, 0]), A(q)[:, 1]]
    def YR(s, q): return np.c_[s.ur(A(q)[:, 0]), A(q)[:, 1]]
    def out(s, P): return np.c_[P[:, 0] + 1.7, P[:, 1] * 3, np.maximum(0, P[:, 2] - .9) * 2]
    def vtop(s, u, m=0.): return s.ZT(s.plan(u)[0][:, 0]) - s.RS + s.ARC + m
    def shoulder(s, u0, u1, rows=6):
        """Mesh rows round the shoulder radius, so highlights run along it without rippling."""
        return [(s.topline(u0, u1, -s.ARC * k, 60), (0,)) for k in np.linspace(0, 1, rows)]

    def topline(s, u0, u1, m=0., n=40): u = np.linspace(u0, u1, n); return np.c_[u, s.vtop(u, m)]

    def curve(s, u):
        """Plan curve; u<0 and u>LEN continue onto the right-hand side."""
        w = np.abs(u); g = np.where(u < 0, -1., 1.) * np.where(w > s.LEN, -1., 1.); w = np.where(w > s.LEN, 2 * s.LEN - w, w)
        return np.c_[np.interp(w, s.arc, s.pf[:, 0]), np.interp(w, s.arc, s.pf[:, 1]) * g]

    def plan(s, u):
        u = np.atleast_1d(A(u)); t = unit(s.curve(u + 6e-3) - s.curve(u - 6e-3)); return s.curve(u), np.c_[t[:, 1], -t[:, 0]] * s.sgn

    def wall(s, off=0.):
        def S(p):
            c, n = s.plan(p[:, 0]); zw = s.ZT(c[:, 0]) - s.RS
            a = np.clip((p[:, 1] - zw) / s.RS, 0, np.pi / 2); ins = np.clip(p[:, 1] - zw - s.ARC, 0, None); z = np.minimum(p[:, 1], zw)
            o = s.TUCK(z) + s.RS * (1 - np.cos(a)) + ins
            return np.c_[c - n * o[:, None], z + s.RS * np.sin(a) + .10 * ins] + off * np.c_[n * np.cos(a)[:, None], np.sin(a)]
        return S

    def rim(s, u):
        """Where the shoulder rolls level: the edge that bonnet and crown panels meet."""
        c, n = s.plan(u); return c - n * (s.TUCK(s.ZT(c[:, 0]) - s.RS) + s.RS)[:, None]


def voxels(meshes, size, lo, dims):
    """Solid-surface occupancy grid: every triangle is sampled densely enough to leave no holes."""
    g = np.zeros(dims, bool)
    for m in meshes:
        a, b, c = (m.v[m.f[:, i]] for i in range(3)); k = np.ceil(np.maximum.reduce([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)]) / (size * .8)).astype(int).clip(1, 60)
        for n in np.unique(k):
            i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); w = np.c_[i.ravel(), j.ravel()][(i + j).ravel() <= n] / n; t = k == n
            q = (a[t][:, None] * (1 - w.sum(1))[None, :, None] + b[t][:, None] * w[None, :, :1] + c[t][:, None] * w[None, :, 1:]).reshape(-1, 3); ix = ((q - lo) / size).astype(int); ok = ((ix >= 0) & (ix < dims)).all(1); g[tuple(ix[ok].T)] = True
    return g


def occlusion(m, solids, size=.028, rays=40, steps=20):
    """Ambient light reaching each vertex (0..1): hemisphere rays marched through a voxel copy of the car, with the table below."""
    lo = np.minimum(m.v.min(0), min((q.v.min(0) for q in solids), key=lambda v: v[0])) - .1; hi = np.maximum.reduce([m.v.max(0), *(q.v.max(0) for q in solids)]) + .1; lo = np.minimum.reduce([lo, *(q.v.min(0) - .1 for q in solids)])
    dims = np.ceil((hi - lo) / size).astype(int) + 1; key = (id(solids), *np.round(lo, 3), *dims); g = occlusion.cache.get(key)
    if g is None: g = occlusion.cache[key] = voxels(solids, size, lo, dims)
    i = np.arange(rays) + .5; ph = np.arccos(1 - 2 * i / rays); th = np.pi * (1 + 5 ** .5) * i; dirs = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]; got = np.zeros(len(m.v)); tot = np.zeros(len(m.v)); start = (m.v + m.n * size * 1.6).astype('f4')
    for d in dirs:
        w = m.n @ d; live = np.flatnonzero(w > .06); tot[live] += w[live]; q = start[live]; light = np.ones(len(live))
        for t in range(1, steps + 1):
            z = q + d.astype('f4') * (size * 1.25 * t); ix = ((z - lo) / size).astype(int); ok = ((ix >= 0) & (ix < dims)).all(1); hit = np.zeros(len(z), bool); hit[ok] = g[tuple(ix[ok].T)]; light = np.where(hit, np.minimum(light, .75 * (t / steps) ** 1.5), light); light = np.where(z[:, 2] < 0, np.minimum(light, .35 + .5 * t / steps), light)
        got[live] += w[live] * light
    a = got / np.maximum(tot, 1e-6); e = np.vstack([m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
    for _ in range(2): n = np.bincount(e[:, 0], minlength=len(a)); a = np.where(n > 0, .5 * a + .5 * np.bincount(e[:, 0], a[e[:, 1]], len(a)) / np.maximum(n, 1), a)
    return np.clip(a * 1.12, .04, 1)


occlusion.cache = {}


class Scene:
    def __init__(s): s.nodes = {}; s.mats = {}; s.tex = {}; s.pivot = {}; s.swing = {}; s.lights = []; s.empties = {}; s.copies = {}

    def add(s, node, mat, *ms):
        assert mat in s.mats, mat
        s.nodes.setdefault(node, {}).setdefault(mat, []).extend(ms)

    def write(s, path, scale, name, shade=None, flat=('glass', 'lens', 'led', 'glow', 'lamp_white')):
        """Compact GLB: 16-bit positions and normals, shared vertices, and baked occlusion read through a ramp texture on UV set 1."""
        buf = bytearray(); views = []; acc = []; J = dict(asset={'version': '2.0', 'generator': 'zunbella scripts/car'}, extensionsUsed=[], meshes=[], nodes=[], materials=[], textures=[], images=[], samplers=[{'magFilter': 9729, 'minFilter': 9987}])
        def view(b, tgt=None):
            while len(buf) % 4: buf.append(0)
            views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b), **({'target': tgt} if tgt else {})}); buf.extend(b); return len(views) - 1
        def accessor(a, ct, ty, tgt, mm=False):
            acc.append({'bufferView': view(a.tobytes(), tgt), 'componentType': ct, **({'normalized': True} if ct in (5120, 5121, 5122, 5123) and ty != 'SCALAR' else {}), 'count': len(a) if ty != 'SCALAR' else a.size, 'type': ty, **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if mm else {})}); return len(acc) - 1
        used = {m for n in s.nodes.values() for m in n}; texid = {}
        def tex(k):
            if k not in texid:
                b = io.BytesIO(); im = s.tex[k]
                im.save(b, 'PNG', optimize=True) if im.mode == 'RGBA' else im.save(b, 'JPEG', quality=84, optimize=True)
                J['images'].append({'bufferView': view(b.getvalue()), 'mimeType': 'image/png' if im.mode == 'RGBA' else 'image/jpeg', 'name': k}); J['textures'].append({'source': len(J['images']) - 1, 'sampler': 0}); texid[k] = len(J['textures']) - 1
            return texid[k]
        def res(o):
            if isinstance(o, dict): return {k: res(tex(v) if k == 'index' and isinstance(v, str) else v) for k, v in o.items()}
            return o
        s.tex['ao_ramp'] = __import__('PIL.Image', fromlist=['Image']).fromarray(np.repeat(np.tile(np.arange(256, dtype='u1'), (4, 1))[..., None], 3, 2))
        box = {}
        for pr in s.nodes.values():
            for k, v in pr.items(): q = np.vstack([m.uv for m in v]); lo, hi = box.get(k, (q.min(0), q.max(0))); box[k] = (np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0)))
        def fit(o, k):                                      # compose uv = lo + span * stored with any tiling already on the texture
            if not isinstance(o, dict): return o
            o = {n: fit(v, k) for n, v in o.items()}
            if 'index' in o: lo, hi = box[k]; t = o.get('extensions', {}).get('KHR_texture_transform', {}).get('scale', [1, 1]); span = np.maximum(hi - lo, 1e-6); o['extensions'] = {'KHR_texture_transform': {'offset': [float(a * b) for a, b in zip(lo, t)], 'scale': [float(a * b) for a, b in zip(span, t)]}}
            return o
        mid = {}; soft = lambda k: s.mats[k].get('alphaMode') == 'BLEND' or k.startswith(flat)
        fixed = [q for n, pr in s.nodes.items() if n not in s.swing for k, v in pr.items() if not soft(k) for q in v]; moving = {n: [q for k, v in s.nodes[n].items() if not soft(k) for q in v] for n in s.swing}
        for k, m in s.mats.items():
            if k in used: mid[k] = len(J['materials']); J['materials'].append({'name': k, **fit(res(m), k), **({} if soft(k) else {'occlusionTexture': {'index': tex('ao_ramp'), 'texCoord': 1}})}); J['extensionsUsed'] += list(m.get('extensions', {}))
        W = lambda v: v[:, [1, 2, 0]]  # car (fwd, left, up) -> glTF (+Z fwd, +X left, +Y up)
        kids = []; tris = 0
        for node, prims in s.nodes.items():
            piv = A(s.pivot.get(node, (0, 0, 0))); pr = []; ext = max(np.abs(q.v - piv).max() for v in prims.values() for q in v) * 1.0001
            for mat, ms in prims.items():
                m = join(ms); bare = np.linalg.norm(m.n, axis=1) < .5
                if bare.any():                              # degenerate spots take their neighbours' normal (or up, if unused)
                    q = smooth(m.v, m.f, m.uv)[bare]; m.n[bare] = np.where(np.linalg.norm(q, axis=1, keepdims=True) < .5, [0, 0, 1.], q)
                row = [np.round(W(m.v - piv) / ext * 32767).astype('<i2'), np.round(unit(W(m.n)) * 32767).astype('<i2')]; lay = [('POSITION', 5122, 'VEC3'), ('NORMAL', 5122, 'VEC3')]
                if not soft(mat): row.append(np.c_[np.round((occlusion(m, moving.get(node, fixed)) * .98 + .01) * 65535), np.full(len(m.v), 32767)].astype('<u2')); lay.append(('TEXCOORD_1', 5123, 'VEC2'))
                c = shade(mat, m) if shade else None
                if c is not None: row.append(np.round(np.c_[c, c, c, np.ones(len(c))] * 255).astype('u1')); lay.append(('COLOR_0', 5121, 'VEC4'))
                if any('Texture' in k and k != 'occlusionTexture' for k in [*s.mats[mat], *s.mats[mat]['pbrMetallicRoughness']]): lo_, hi_ = box[mat]; row.append(np.round((m.uv - lo_) / np.maximum(hi_ - lo_, 1e-6) * 65535).astype('<u2')); lay.append(('TEXCOORD_0', 5123, 'VEC2'))
                raw = np.hstack([q.copy().view('u1').reshape(len(q), -1) for q in row]); _, first, inv = np.unique(raw.view([('', f'V{raw.shape[1]}')]).ravel(), return_index=True, return_inverse=True); rank = np.empty(len(first), int); order = first.argsort(); rank[order] = np.arange(len(first)); keep = first[order]; f = rank[inv.ravel()][m.f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; tris += len(f)
                def put(q, ct, ty, mm):                      # three-component shorts are padded to a four-byte stride
                    q = q[keep]; a = accessor(np.c_[q, np.zeros(len(q), q.dtype)] if ty == 'VEC3' else q, ct, ty, 34962)
                    if ty == 'VEC3': views[-1]['byteStride'] = 8
                    if mm: acc[a].update(min=q.min(0).tolist(), max=q.max(0).tolist())
                    return a
                at = {n: put(q, ct, ty, n == 'POSITION') for (n, ct, ty), q in zip(lay, row)}
                big = len(keep) > 65535; pr.append({'attributes': at, 'indices': accessor(f.ravel().astype('<u4' if big else '<u2'), 5125 if big else 5123, 'SCALAR', 34963), 'material': mid[mat]})
            J['meshes'].append({'name': node, 'primitives': pr}); J['nodes'].append({'name': node, 'mesh': len(J['meshes']) - 1, 'translation': W(piv[None])[0].tolist(), 'scale': [float(ext)] * 3}); kids.append(len(J['nodes']) - 1)
        for n, (src, p, how) in s.copies.items():          # wheels: one stored mesh, turned half a revolution or mirrored for the other side
            q = next(q for q in J['nodes'] if q['name'] == src); e = q['scale'][0]; J['nodes'].append({'name': n, 'mesh': q['mesh'], 'translation': W(A([p]))[0].tolist(), 'scale': [-e if how == 'mirror' else e, e, e], **({'rotation': [0., 1., 0., 0.]} if how == 'turn' else {})}); kids.append(len(J['nodes']) - 1)
        for n, p in s.empties.items(): J['nodes'].append({'name': n, 'translation': W(A([p]))[0].tolist()}); kids.append(len(J['nodes']) - 1)
        if s.lights:                                        # (name, position, rgb, candela, range in metres after scaling)
            J['extensions'] = {'KHR_lights_punctual': {'lights': [{'type': 'point', 'name': n, 'color': c, 'intensity': i, 'range': d} for n, _, c, i, d in s.lights]}}; J['extensionsUsed'].append('KHR_lights_punctual')
            for i, (n, p, *_) in enumerate(s.lights): J['nodes'].append({'name': n, 'translation': W(A([p]))[0].tolist(), 'extensions': {'KHR_lights_punctual': {'light': i}}}); kids.append(len(J['nodes']) - 1)
        # one opening clip per hinged part plus a combined one; s.swing is degrees about the vertical, or (car-space axis, degrees)
        t = np.linspace(0, 1, 13); time = None; clips = [(n, [n]) for n in s.swing] + ([('AllDoors', list(s.swing))] if s.swing else []); rot = {}
        for n, deg in s.swing.items():
            ax, deg = deg if isinstance(deg, tuple) else ((0, 0, 1), deg); ax = W(unit(A([ax])))
            h = np.radians(deg) * t * t * (3 - 2 * t) / 2; rot[n] = accessor(np.c_[ax * np.sin(h)[:, None], np.cos(h)].astype('<f4'), 5126, 'VEC4', None)
        if clips: time = accessor((t * 1.1).astype('<f4')[:, None], 5126, 'SCALAR', None, True)
        ids = {q['name']: i for i, q in enumerate(J['nodes'])}; J['animations'] = [{'name': c, 'samplers': [{'input': time, 'output': rot[n]} for n in ns], 'channels': [{'sampler': i, 'target': {'node': ids[n], 'path': 'rotation'}} for i, n in enumerate(ns)]} for c, ns in clips]
        J['nodes'].append({'name': name, 'children': kids, 'scale': [scale] * 3}); J['scenes'] = [{'nodes': [len(J['nodes']) - 1]}]; J['scene'] = 0
        J['extensionsUsed'] = sorted({*J['extensionsUsed'], 'KHR_mesh_quantization', *(['KHR_texture_transform'] if 'KHR_texture_transform' in json.dumps(J['materials']) else [])}); J['extensionsRequired'] = ['KHR_mesh_quantization']; J['bufferViews'] = views; J['accessors'] = acc
        while len(buf) % 4: buf.append(0)
        J['buffers'] = [{'byteLength': len(buf)}]; J = {k: v for k, v in J.items() if v != []}
        j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        with open(path, 'wb') as fh: fh.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(buf)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(buf), b'BIN\0') + buf)
        print(f'{path}: {tris:,} triangles, {(28 + len(j) + len(buf)) / 1e6:.2f} MB, {len(J["materials"])} materials')
