"""Pictures of the rig, drawn straight from the cages.py geometry (a small z-buffer renderer, no Blender).

    python hardware/cages/render.py        # writes hardware/images/cad/*.png (needs pillow as well as the check's packages)

rig_assembled.png, rig_exploded.png, cage_exploded.png, stand.png, system.png + system_side.png (with camera and
light; `render.py system` draws only those two). They are exact; the photo-like pictures in
hardware/images/*.jpg were made from them with an image model, as illustrations only.
"""
import sys, math, os
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cages as C
from PIL import Image, ImageFilter

OUT = str(HERE.parent / "images" / "cad")
W, H, SS = 1800, 1350, 2          # output size, supersampling

COL = {"stand": (0.50, 0.53, 0.58), "cage": (0.95, 0.95, 0.94), "found": (0.86, 0.68, 0.32),
       "holder": (0.20, 0.45, 0.85), "cap": (0.93, 0.93, 0.92), "feeder": (0.90, 0.45, 0.15),
       "plug": (0.93, 0.93, 0.92), "glass": (0.70, 0.85, 0.95), "wax": (0.66, 0.45, 0.24),
       "candy": (0.93, 0.80, 0.50), "tube": (0.88, 0.92, 0.95), "liquid": (0.80, 0.90, 0.97),
       "alu": (0.74, 0.76, 0.79), "camera": (0.17, 0.18, 0.20), "lens": (0.08, 0.08, 0.09),
       "frame": (0.26, 0.27, 0.29), "opal": (1.0, 0.985, 0.95), "polar": (0.30, 0.30, 0.34)}
EMISSIVE = {"opal"}                                              # glows: the lit diffuser
TRANSPARENT = {"glass": 0.38, "tube": 0.30, "liquid": 0.45, "polar": 0.22}     # kind: how much of its own colour it adds


def mesh(m):
    t = C.to_trimesh(m)
    return np.asarray(t.vertices, float), np.asarray(t.faces)


def look(eye, target, up=(0, 0, 1)):
    f = np.asarray(target, float) - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return np.array([r, u, -f])


def render(items, eye, target, fov, fname):
    w, h = W * SS, H * SS
    R = look(np.asarray(eye, float), target)
    f = 0.5 * h / math.tan(math.radians(fov) / 2)
    zbuf = np.full((h, w), np.inf); img = np.ones((h, w, 3)) * np.array([0.93, 0.94, 0.95])
    tbuf = {k: (np.full((h, w), np.inf), np.zeros((h, w, 3))) for k in TRANSPARENT}
    # soft floor gradient
    yy = np.linspace(0, 1, h)[:, None, None]
    img = img * (1 - 0.08 * yy) + 0.0
    lights = [(np.array([-0.4, 0.6, 0.7]), 0.65), (np.array([0.7, 0.3, 0.4]), 0.25), (np.array([0.0, -0.5, 0.3]), 0.15)]
    lights = [(d / np.linalg.norm(d), k) for d, k in lights]
    for kind, (V, F) in items:
        P = (V - eye) @ R.T                      # camera coords: x right, y up, -z forward
        z = -P[:, 2]
        sx = w / 2 + f * P[:, 0] / z
        sy = h / 2 - f * P[:, 1] / z
        tri = F
        a, b, c = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
        n = np.cross(b - a, c - a); nn = np.linalg.norm(n, axis=1); ok = nn > 1e-12
        n[ok] /= nn[ok, None]
        base = np.array(COL[kind])
        shade = 0.38 + sum(k * np.clip(n @ d, 0, 1) for d, k in lights)
        if kind in EMISSIVE:
            shade = np.ones(len(tri))
        elif kind in TRANSPARENT:
            shade = 0.85 + 0.25 * np.clip(n @ lights[0][0], 0, 1)
        cols = np.clip(base[None, :] * shade[:, None], 0, 1)
        X, Y, Z = sx[tri], sy[tri], z[tri]
        for i in np.nonzero(ok)[0]:
            x0, x1 = int(max(0, np.floor(X[i].min()))), int(min(w - 1, np.ceil(X[i].max())))
            y0, y1 = int(max(0, np.floor(Y[i].min()))), int(min(h - 1, np.ceil(Y[i].max())))
            if x0 > x1 or y0 > y1 or Z[i].min() <= 1:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax, bx, cx), (ay, by, cy) = X[i], Y[i]
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
            l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
            l3 = 1 - l1 - l2
            inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
            if not inside.any():
                continue
            iz = l1 / Z[i][0] + l2 / Z[i][1] + l3 / Z[i][2]      # perspective-correct depth
            d = 1 / np.where(inside, iz, 1e-12)
            if kind in TRANSPARENT:
                zb, cb = tbuf[kind][0][y0:y1 + 1, x0:x1 + 1], tbuf[kind][1][y0:y1 + 1, x0:x1 + 1]
            else:
                zb, cb = zbuf[y0:y1 + 1, x0:x1 + 1], img[y0:y1 + 1, x0:x1 + 1]
            m = inside & (d < zb)
            zb[m] = d[m]; cb[m] = cols[i]
    # transparent layers (glass, tube walls, liquid), blended back to front over the opaque image
    layers = sorted(TRANSPARENT, key=lambda k: -np.nanmean(np.where(np.isinf(tbuf[k][0]), np.nan, tbuf[k][0]))
                    if np.isfinite(tbuf[k][0]).any() else 0)
    order = np.stack([np.where(tbuf[k][0] < zbuf, tbuf[k][0], -np.inf) for k in TRANSPARENT])   # per-pixel sort
    keys = list(TRANSPARENT)
    idx = np.argsort(-order, axis=0)                   # farthest first
    for r in range(len(keys)):
        for j, k in enumerate(keys):
            m = (idx[r] == j) & np.isfinite(order[j])
            a_ = TRANSPARENT[k]
            img[m] = img[m] * (1 - a_) + tbuf[k][1][m] * a_
        # silhouettes of the transparent parts
    for k in keys:
        zk = np.where(np.isinf(tbuf[k][0]), 1e6, tbuf[k][0])
        vis = tbuf[k][0] < zbuf
        e = np.zeros_like(vis)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            e |= (np.abs(zk - np.roll(np.roll(zk, dy, 0), dx, 1)) > 20) & vis
        img[e] = img[e] * 0.55 + np.array([0.35, 0.5, 0.65]) * 0.45
    # outlines: depth discontinuities
    zz = np.where(np.isinf(zbuf), 1e6, zbuf)
    edge = np.zeros_like(zz, bool)
    for dy, dx in ((0, 1), (1, 0)):
        dz = np.abs(zz - np.roll(np.roll(zz, dy, 0), dx, 1))
        edge |= dz > 0.012 * np.minimum(zz, np.roll(np.roll(zz, dy, 0), dx, 1))
    img[edge] *= 0.55
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    im.save(fname)
    print("saved", fname)


def queen_cell_holder():
    """The blue holder (disc, peg, short cup) with a real-looking wax queen cell hanging from it, in a hole at x = 0."""
    top = C.CAGE_H
    disc = C.cyl_z(C.QC_FLANGE_D, top, top + 1.5)
    peg = C.cyl_z(5.0, top + 1.5, top + C.QC_ABOVE)
    cup = C.cyl_z(C.QC_D - 0.4, top - 11, top) - C.cyl_z(C.QC_D - 2.0, top - 12, top - 1.5)
    # queen cell: a peanut-shaped wax cell, about 9-10 mm thick and 20 mm long, pitted all over, rounded tip
    L, prof = 21.0, []
    for i in range(41):
        t = i / 40
        r = 4.3 + 0.7 * math.sin(math.pi * min(1, t * 1.2)) - (3.9 * (t - 0.82) / 0.18 if t > 0.82 else 0)
        prof.append((max(r, 0.4), -t * L))
    prof = [(0, 0)] + prof + [(0, -L)]
    cs = C.CrossSection([prof], C.FillRule.NonZero)
    cell = cs.revolve(48).translate([0, 0, top - 9.5])
    rng = np.random.default_rng(3)
    pits = []
    for _ in range(70):
        zz = top - 10.5 - rng.uniform(0, L * 0.85)
        a = rng.uniform(0, 2 * math.pi)
        pits.append(C.Manifold.sphere(0.9, 12).translate([4.9 * math.cos(a), 4.9 * math.sin(a), zz]))
    cell = cell - C.Manifold.compose(pits)
    return [("holder", disc + peg + cup), ("wax", cell)]


def feeder_parts(fill):
    """A clear plastic feeder tube in a feeder hole at x = 0, closed at the back, 40 mm out behind the cage,
    filled with candy (wax colour) or with water / sugar water."""
    zc = C.Z_FLOOR + C.FEED_Z
    od, wall, y0, y1 = C.FEED_D - 0.3, 0.7, -40.0, C.Y_BEE0 + 3
    shell = C.cyl_y(od, y0, y1, 0, zc) - C.cyl_y(od - 2 * wall, y0 + 1.2, y1 + 1, 0, zc)
    cap = C.cyl_y(od + 1.6, y0 - 2.5, y0 + 3, 0, zc)                       # snap cap at the back end
    inner = C.cyl_y(od - 2 * wall - 0.05, y0 + 1.25, y1 - 0.3, 0, zc)
    return [("tube", shell), ("tube", cap), ("candy" if fill == "candy" else "liquid", inner)]


def parts_at(x, y, z, explode=False):
    """One cage and its parts, at the cage origin (x, y, z); exploded = pulled apart along their own axes.
    One queen cell (middle hole) and caps on the other two; feeders: candy, water, sugar water."""
    out = []
    e = (lambda d: d) if explode else (lambda d: 0.0)
    out.append(("cage", C.cage().translate([x, y, z])))
    out.append(("found", C.pressed(C.foundation()).translate([x, y + e(75), z])))
    out.append(("glass", C.glass().translate([x, y + e(150), z + e(10)])))
    for j, qx in enumerate(C.QC_X):
        pieces = queen_cell_holder() if j == 1 else [("cap", C.qc_cap())]
        for kind, m in pieces:
            out.append((kind, m.translate([x + qx, y + C.QC_YW, z + e(50)])))
    for j, (fx, fill) in enumerate(zip(C.FEED_X, ("candy", "water", "water"))):
        for kind, m in feeder_parts(fill):
            out.append((kind, m.translate([x + fx, y + e(-105), z])))
    if explode:                                                               # a spare feeder plug, beside the tubes
        out.append(("plug", C.feed_plug().translate([x + 52, y - 60, z])))
    return out


# --- camera and light (not designed in cages.py yet: drawn from the ordered parts, for the overview picture) ---
CAM_DIST = 420.0                        # lens front to the bottom cages' glass
AXIS_Z = 116.0                          # lens axis height: middle of the 4 windows (all 4 fully visible, see README)
PANEL = 300.0                           # opal diffuser 300 x 300 x 3 mm, Ø 60 mm hole for the lens
RAIL_Z0, RAIL_Z1 = -C.RAIL_DEPTH - 17.0, C.RAIL_DEPTH   # 2020 profile, top 3 mm up in the stand's groove
FOOT_H = 40.0                           # 2 feet under the rail so the panel's lower edge clears the table


def box(x0, x1, y0, y1, z0, z1):
    return C.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def camera_and_light():
    """Rail, Hikrobot camera + 12 mm lens with a polariser disc, and the light panel (opal diffuser with a
    polariser sheet, COB strip inside a shallow box) that the lens looks through."""
    lf = C.GLASS_FRONT_Y + CAM_DIST                        # lens front (y)
    y_rail0, y_rail1 = C.BACK_FOOT - 25, lf + 120
    out = [("alu", box(-10, 10, y_rail0, y_rail1, RAIL_Z0, RAIL_Z1))]
    for yf in (y_rail0 + 5, y_rail1 - 35):                                    # printed feet
        out.append(("stand", box(-35, 35, yf, yf + 30, RAIL_Z0 - FOOT_H, RAIL_Z0)))
    # lens (Ø 34 x 31) with a polariser disc in a ring, camera body 29 x 29 x 42
    out.append(("lens", C.cyl_y(34, lf + 2, lf + 33, 0, AXIS_Z)))
    out.append(("frame", C.cyl_y(40, lf, lf + 4, 0, AXIS_Z) - C.cyl_y(33, lf - 1, lf + 5, 0, AXIS_Z)))
    out.append(("polar", C.cyl_y(33.5, lf + 0.5, lf + 1.5, 0, AXIS_Z)))
    out.append(("camera", box(-14.5, 14.5, lf + 33, lf + 75, AXIS_Z - 14.5, AXIS_Z + 14.5)))
    out.append(("lens", C.cyl_y(10, lf + 75, lf + 90, 6, AXIS_Z)))           # USB plug
    # camera on a 2020 post standing on the rail
    out.append(("alu", box(-10, 10, lf + 80, lf + 100, RAIL_Z1, AXIS_Z - 18.5)))
    out.append(("stand", box(-16, 16, lf + 36, lf + 102, AXIS_Z - 18.5, AXIS_Z - 14.5)))
    # light panel: polariser sheet, opal sheet, shallow box with the COB strip, back plate; notch for the rail
    py = lf + 6                                                                # front face of the opal sheet
    hole = C.cyl_y(60, py - 5, py + 40, 0, AXIS_Z)
    notch = box(-11.5, 11.5, py - 5, py + 40, -PANEL, RAIL_Z1 + 0.5)
    h0, h1 = AXIS_Z - PANEL / 2, AXIS_Z + PANEL / 2
    sheet = lambda y0, y1: box(-PANEL / 2, PANEL / 2, y0, y1, h0, h1) - hole - notch
    out.append(("polar", sheet(py - 0.6, py - 0.1)))
    out.append(("opal", sheet(py, py + 3)))
    ring = box(-PANEL / 2, PANEL / 2, py + 3, py + 28, h0, h1) - box(-PANEL / 2 + 6, PANEL / 2 - 6, py + 2, py + 29, h0 + 6, h1 - 6)
    out.append(("frame", ring - notch))
    out.append(("frame", sheet(py + 28, py + 31)))
    out.append(("stand", box(-16, 16, py + 31, py + 60, RAIL_Z1, RAIL_Z1 + 22)))  # panel bracket on the rail
    return out


def build_system():
    items = build(False)
    return items + [(k, mesh(m)) for k, m in camera_and_light()]


def build(explode):
    items = [("stand", mesh(C.stand()))]
    for i, (x, y, z) in enumerate(C.cage_origins()):
        lift = 0.0
        if explode:
            lift = 60.0 if i < 2 else 75.0              # cages lifted straight up out of their channels
        full = explode and i == 1                        # one bottom cage: every part pulled apart
        for kind, m in parts_at(x, y, z + lift, explode=full):
            items.append((kind, mesh(m)))
    return items


if __name__ == "__main__" and "system" not in sys.argv:
    os.makedirs(OUT, exist_ok=True)
    render(build(False), np.array([-430.0, 620.0, 380.0]), (0, -10, 105), 24, OUT + "/rig_assembled.png")
    render(build(True), np.array([560.0, 680.0, 700.0]), (25, 5, 120), 25, OUT + "/rig_exploded.png")
    one = [(k, mesh(m)) for k, m in parts_at(0, 0, 0, explode=True)]
    render(one, np.array([-470.0, 430.0, 300.0]), (5, 0, 75), 25, OUT + "/cage_exploded.png")
    render([("stand", mesh(C.stand()))], np.array([-430.0, 620.0, 380.0]), (0, -15, 100), 24, OUT + "/stand.png")
if __name__ == "__main__":
    items = build_system()
    render(items, np.array([-520.0, 1250.0, 820.0]), (-30, 240, 115), 30, OUT + "/system.png")       # over the camera
    render(items, np.array([-720.0, 360.0, 480.0]), (0, 210, 95), 42, OUT + "/system_side.png")      # lit panel face
