"""Bee cages for the recording rig: 4 white cages and a stand that holds each one on its own.

    python hardware/cages/cages.py           # write every printable part to hardware/cages/stl/
    python hardware/cages/cages.py check     # also build the full assembly and test that everything fits

Needs: pip install manifold3d trimesh numpy scipy matplotlib

All sizes are millimetres. Measure your real glass, queen-cell holders and tubes, change the numbers under
PARAMETERS, and run the script again. Every part fits the Bambu Lab P2S bed (256 x 256 x 256 mm).

What one cage needs (print / buy):
    cage.stl          1   white PETG   the cage: 3 feeder holes (back, low) + 3 queen-cell holes (top)
    foundation.stl    1   white/natural the comb foundation sheet that lies against the inside of the back wall
    qc_cap.stl        3   white PETG   caps that close the queen-cell holes that are not used
    feed_plug.stl     3   white PETG   plugs that close the feeder holes that are not used (from behind)
    glass             1   2 mm glass, 104.5 x 96 mm (see GLASS_W / GLASS_L below), slides in from the top
And for the 4 cages: stand.stl (1). Optional: 2 x M5 screws + T-nuts to bolt it onto a 2020 profile.

World coordinates (used for the assembly): x = left -> right, y = back -> front (towards the camera),
z = up. The cage stands up: the glass is its front face, the queen cells hang from the top wall, the
feeders come in through the back wall.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, FillRule, JoinType, Manifold, Mesh

# --------------------------------------------------------------------------- #
# PARAMETERS
# --------------------------------------------------------------------------- #
# cage: the room for the bees
IN_W = 100.0            # inside width
IN_H = 90.0             # inside height (minimum 90)
# (the depth of the bee room is not set here: it is made as small as the queen-cell holders allow, see below)
WALL = 5.0              # left/right/bottom walls (they hold the glass groove)
TOP_T = 5.0             # top wall (holds the queen-cell holes and the glass slot)
BACK_T = 4.0            # back wall (holds the feeder holes)

# glass cover: slides down from the TOP, through a slot in the top wall, into grooves in the left, right and
# bottom walls. Its top edge ends flush with the top of the cage. The queen-cell holders' discs (and the caps)
# then rest across the slot and hold the glass down: glass in first, holders after; to open, holders out first.
GLASS_T = 2.0           # measure your glass / perspex!
GLASS_SLOT = 3.0        # width of the glass route (grooves + top slot); 3 mm like the cages already in use
GLASS_CLR = GLASS_SLOT - GLASS_T   # play, so the glass slides freely
GROOVE = 2.5            # how deep the glass sits in the left, right and bottom walls
LIP = 2.0               # wall in front of the glass on the left, right and bottom (holds it in); open at the top

# comb foundation sheet (printed separately, lies on the inside of the back wall)
FOUND_BASE = 1.0        # the flat sheet
CELL_H = 2.0            # how far the cell walls stand up from the sheet
FOUND_T = FOUND_BASE + CELL_H
CELL_IN = 5.0           # inside of a worker cell, flat to flat, wall not included (measured on real foundation)
CELL_WALL = 0.5         # cell wall thickness (one 0.5 mm line of a 0.4 mm nozzle)
CELL = CELL_IN + CELL_WALL   # centre to centre: 5.5 mm, close to real worker comb (5.3-5.5)
FIT = 0.3               # clearance around parts that go into each other
# the first layer always squashes out a little ("elephant foot"). A small 45-degree bevel on bed-face edges and
# hole mouths would help, but the cages, foundations, caps are ALREADY PRINTED without it: keep 0 so the
# files stay the printed ones. (0.4 is a good value for a future reprint.)
BED_CHAMFER = 0.0
# the foundation is a press fit, so it can't fall forward: the sheet itself has a small gap to the walls, and
# round ribs on its 4 edges stand out past that gap and press into the walls (left, right, floor, roof)
FOUND_CLR = 0.15        # gap between the sheet's edges and the walls
RIB_PRESS = 0.15        # how far each rib presses into the wall. Too tight: 0.05-0.1. Still loose: 0.25.
RIB_D = 1.6             # rib diameter (runs front-to-back over the full 3 mm thickness)
RIB_LEAD = 0.8          # the back end of each rib is tapered over this length, so the sheet starts in easily

# holes
FEED_D = 10.5           # feeders: candy, water, pollen (9 mm was too small for the real feeders)
FEED_X = (-30.0, 0.0, 30.0)
FEED_Z = 10.0           # centre height of the feeder holes above the inside floor
QC_D = 13.0             # queen-cell holder holes in the top wall
QC_X = (-30.0, 0.0, 30.0)

# queen-cell holder (the blue plastic cup with a disc on top). MEASURE YOURS: the disc decides where the holes go.
QC_FLANGE_D = 22.0      # disc that rests on the top wall
QC_ABOVE = 8.0          # how far the holder sticks out above the top wall
QC_CELL_LEN = 30.0      # how far the cup + cell hang down into the cage
QC_COMB_GAP = 1.0       # hole edge -> tops of the foundation cells (the foundation stays whole)
QC_GLASS_GAP = 1.0      # hole edge -> glass route

# cap for an unused queen-cell hole
# the first printed caps (plain 12.6 stem) were loose: the cap is now a press fit, a 12.7 stem (0.15 mm gap) with
# 6 vertical ribs that press into the 13 mm hole
CAP_STEM_D = 12.7
CAP_RIBS = 6
CAP_RIB_D = 1.2
CAP_PRESS = 0.3                   # how far each rib presses into the hole wall (ribs reach Ø 13.6). Too tight: 0.2.
CAP_RIB_LEAD = 1.0                # the lower end of each rib is tapered, so the cap starts into the hole easily
CAP_FLANGE_D = 18.0               # as printed (22 would cover the whole glass edge, like a holder disc)
CAP_FLANGE_T = 1.6
CAP_PRY_W, CAP_PRY_D = 4.0, 1.0   # small groove under one edge of the flange: lift the cap with a screwdriver tip

# plug for a feeder hole you don't use (from behind, like the caps: press fit with ribs)
PLUG_STEM_D = FEED_D - 0.3        # 0.15 mm gap all round
PLUG_STEM_L = BACK_T + FOUND_T - 0.5   # through the back wall and the foundation, to just behind the cell tops
PLUG_RIBS, PLUG_RIB_D, PLUG_PRESS, PLUG_RIB_LEAD = 6, 1.2, 0.3, 1.0
PLUG_FLANGE_D, PLUG_FLANGE_T = 16.0, 1.6

# vents (bees can't pass 1.8 mm)
VENT_W, VENT_PITCH = 1.8, 3.6   # slit height, slit-to-slit (1.8 mm bars between slits)

# 2 round sockets in the back of each cage (Ø 10.3 x 2.2 mm), made for the old rack's pegs. The stand below
# doesn't use them; they stay because the cages are already printed.
SOCKET_D, SOCKET_T = 10.3, 2.2
SOCKET_X, SOCKET_Z = 38.0, 80.0   # from the cage centre / from the cage bottom

# stand: 2 x 2 cages, the TOP ROW SET BACK behind the bottom row, so nothing is above any cage. Every cage drops in
# from above into its own channel between two posts and sits on 2 ledges: no springs, nothing thin. Its top (queen
# cells, glass), back (feeders) and front (window) stay free: holders and glass come out with the cage in place, and
# a cage lifts out with its feeders in.
#   channel  per side of a cage: the post beside it, a BACK flange behind the back corner (the back stop, full height)
#            and a FRONT flange in front of the front corner (the low part of the cage only, beside the window)
#   ledge    under each side wall (the cage stands on them)
#   ribs     small vertical ribs on the flanges press the cage front-to-back, so it sits tight and doesn't rattle
# To take a cage out: lift it until it clears the front flanges (LIFT mm), then forward. Putting it in: the reverse;
# the flanges are bevelled at the top so it finds its way.
HOLD_CLR = 0.3          # cage <-> posts (sideways)
POST_T = 8.0            # outer posts, thickness
MID_T = 12.0            # the middle post (between the two columns)
ROW_GAP = 12.0          # bottom cage top -> top cage bottom (the holders stick out 8 mm, in front of the top row)
ROW_SETBACK_GAP = 5.0   # the top row stands behind the bottom row: its front this far behind the bottom
                        # cages' backs, so nothing of the top row is over a bottom cage
Z_LOW = 10.0            # bottom of the bottom cages (on their ledges)
LEDGE_W = 3.0           # ledge reaches this far under the cage's 5 mm side wall (45 degrees underneath)
FLANGE_BACK_T, FLANGE_BACK_W = 6.0, 8.3    # back flange: thickness (y), how far it reaches in behind the cage
FLANGE_FRONT_T = 4.0    # front flange thickness (y); it reaches 3 mm in, over the 5 mm strip beside the window
FLANGE_FRONT_H = 45.0   # front flange height (the cage lifts this much to come out)
FLANGE_CLR = 0.3        # cage <-> flanges, front to back (the ribs take it up)
GRIP_RIBS_D, GRIP_PRESS, GRIP_LEAD = 1.6, 0.15, 5.0   # vertical ribs on the flanges, press into the cage, top taper
WIN_Y = (8.5, 20.5)     # air window in each post beside the cage's vents (the vents run y = 9..20 on the cage)
BACK_FOOT, FRONT_FOOT = -95.0, 80.0     # how far the base reaches behind / in front of the bottom cages' backs
STAND_T = 6.0           # base frame height
SPINE_W, SPINE_H = 28.0, 9.0            # centre beam (over the 2020 groove, with the 2 M5 holes)
FOOT_W, BAR_W, STRUT = 16.0, 10.0, 7.0  # side beams, cross bars, wing struts
M5_Y = (-65.0, 55.0)    # the 2 M5 holes (for T-nuts in a 2020 profile), along the camera axis
RAIL_W, RAIL_DEPTH = 20.4, 3.0           # groove underneath for a 2020 profile
M5, M5_HEAD = 5.5, 10.4                  # M5 hole; countersunk head diameter

BED = 256.0
SEG = 96
HERE = Path(__file__).parent
STL = HERE / "stl"
CHECK = HERE / "check"

# --------------------------------------------------------------------------- #
# derived sizes
# --------------------------------------------------------------------------- #
G = GLASS_T + GLASS_CLR
Y_FOUND = BACK_T                         # inside face of the back wall
Y_BEE0 = Y_FOUND + FOUND_T               # front face of the foundation (tops of the cells)
# The queen-cell holes decide the depth: each hole sits QC_COMB_GAP in front of the foundation cells (and far
# enough forward that the holder's disc doesn't stick out behind the cage), and the glass comes QC_GLASS_GAP
# in front of the hole. Everything else follows.
QC_YW = max(Y_BEE0 + QC_COMB_GAP + QC_D / 2, QC_FLANGE_D / 2 + 0.5)    # hole centre, world y
Y_GLASS = QC_YW + QC_D / 2 + QC_GLASS_GAP                            # back of the glass groove
BEE_D = Y_GLASS - Y_BEE0                 # bee room: cell tops -> glass
QC_Y = QC_YW - Y_BEE0                    # hole centre, from the cell tops
Y_LIP = Y_GLASS + G                      # back of the front lip
CAGE_D = Y_LIP + LIP                     # cage depth (back -> front)
CAGE_W = IN_W + 2 * WALL
Z_FLOOR = WALL
Z_ROOF = WALL + IN_H
CAGE_H = Z_ROOF + TOP_T
GLASS_SIDE_PLAY = 0.25  # play at each side: nearly to the groove bottoms, so glass pushed to one side stays 2 mm deep in the
                        # other groove (with 1.0 it was only 0.5 mm). Order it cut +0 / -0.5 mm.
GLASS_TOP_GAP = 1.5     # glass top this far below the cage top when it stands on the groove bottom
GLASS_X0 = -IN_W / 2 - GROOVE + GLASS_SIDE_PLAY
GLASS_X1 = IN_W / 2 + GROOVE - GLASS_SIDE_PLAY
GLASS_W = GLASS_X1 - GLASS_X0                                       # glass to order (width): 104.5 mm
GLASS_Z0 = Z_FLOOR - GROOVE                                         # standing on the bottom of the groove
GLASS_L = CAGE_H - GLASS_Z0 - GLASS_TOP_GAP                         # glass to order (height): 96 mm

CX = MID_T / 2 + HOLD_CLR + CAGE_W / 2                      # cage centres at x = -CX, +CX
Y_HIGH = -(CAGE_D + ROW_SETBACK_GAP)                                     # top cages: back face (bottom cages: 0)
Z_HIGH = Z_LOW + CAGE_H + ROW_GAP
STAND_W = 2 * (CX + CAGE_W / 2 + HOLD_CLR + POST_T)
STAND_TOP = Z_HIGH + CAGE_H
LIFT = FLANGE_FRONT_H + 1.0                                # lift a cage this much, then pull it forward
GLASS_FRONT_Y = Y_GLASS + GLASS_CLR / 2 + GLASS_T

# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def box(x0, x1, y0, y1, z0, z1) -> Manifold:
    """Axis-aligned box from min/max corners."""
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl_z(d, z0, z1, x=0.0, y=0.0, seg=SEG) -> Manifold:
    return Manifold.cylinder(z1 - z0, d / 2, d / 2, seg).translate([x, y, z0])


def cyl_y(d, y0, y1, x=0.0, z=0.0, seg=SEG) -> Manifold:
    # cylinder along +y: build along z, rotate -90 about x  (z -> y)
    return Manifold.cylinder(y1 - y0, d / 2, d / 2, seg).rotate([-90, 0, 0]).translate([x, y0, z])


def mouth_y(d, y0, x=0.0, z=0.0, c=None) -> Manifold:
    """45-degree bevel at the mouth of a hole along +y whose open face is at y = y0 (the bed face)."""
    c = BED_CHAMFER if c is None else c
    if c <= 0:
        return Manifold()
    return Manifold.cylinder(c + 0.01, d / 2 + c + 0.01, d / 2 - 0.0, SEG).rotate([-90, 0, 0]).translate([x, y0 - 0.01, z])


def cyl_x(d, x0, x1, y=0.0, z=0.0, seg=SEG) -> Manifold:
    return Manifold.cylinder(x1 - x0, d / 2, d / 2, seg).rotate([0, 90, 0]).translate([x0, y, z])


def union(parts) -> Manifold:
    return Manifold.batch_boolean(list(parts), 0) if len(parts) > 1 else parts[0]   # 0 = Add


def unsupported(m: Manifold, z_levels, res=0.2, margin=12.0):
    """For a part in print orientation: at each height where a flat face points down, the overhanging area is what
    is solid just above but not just below. For every overhanging point, measure how far it is (in x-y) to the
    nearest material underneath it: half a bridge's span, or a ledge's full width. Returns [(distance, z, size)]."""
    from matplotlib.path import Path as MPath
    from scipy.ndimage import distance_transform_edt

    def raster(cs, x0, y0, nx, ny):
        polys = cs.to_polygons()
        if not polys:
            return np.zeros((ny, nx), bool)
        path = MPath.make_compound_path(*[MPath(np.vstack([p, p[:1]]), closed=True) for p in polys])
        gx, gy = np.meshgrid(x0 + (np.arange(nx) + 0.5) * res, y0 + (np.arange(ny) + 0.5) * res)
        return path.contains_points(np.c_[gx.ravel(), gy.ravel()]).reshape(ny, nx)

    out = []
    for z in z_levels:
        below = m.slice(z - 0.1)
        over = m.slice(z + 0.1) - below
        for piece in over.decompose():
            if piece.area() < 0.3:
                continue
            bx0, by0, bx1, by1 = piece.bounds()
            x0, y0 = bx0 - margin, by0 - margin
            nx, ny = int((bx1 - bx0 + 2 * margin) / res) + 1, int((by1 - by0 + 2 * margin) / res) + 1
            face = raster(piece, x0, y0, nx, ny)
            if not face.any():
                continue
            sup = raster(below, x0, y0, nx, ny)
            d = distance_transform_edt(~sup) * res if sup.any() else np.full(sup.shape, 1e9)
            out.append((float(d[face].max()), z, (bx1 - bx0, by1 - by0)))
    return out


def to_trimesh(m: Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts))


# --------------------------------------------------------------------------- #
# parts, in world position for one cage standing at the origin
# (cage: x centred, back face at y = 0, bottom at z = 0)
# --------------------------------------------------------------------------- #
def cage() -> Manifold:
    hw = CAGE_W / 2
    body = box(-hw, hw, 0, CAGE_D, 0, CAGE_H)
    # the room: foundation + bees
    body -= box(-IN_W / 2, IN_W / 2, Y_FOUND, Y_GLASS + 0.01, Z_FLOOR, Z_ROOF)
    # glass route: grooves in the left, right and bottom walls, and straight up through the top wall
    gw = IN_W / 2 + GROOVE
    body -= box(-gw, gw, Y_GLASS, Y_LIP, Z_FLOOR - GROOVE, CAGE_H + 1)
    # front window, open to the top (the lip holds the glass at the sides and the bottom; nothing bridges over
    # the slot, so the cage prints without supports; push the glass up with a thumb on its face)
    body -= box(-IN_W / 2, IN_W / 2, Y_LIP - 0.01, CAGE_D + 1, Z_FLOOR, CAGE_H + 1)
    # feeder holes: back wall, low
    for x in FEED_X:
        body -= cyl_y(FEED_D, -1, Y_FOUND + 0.01, x, Z_FLOOR + FEED_Z)
        body -= mouth_y(FEED_D, 0, x, Z_FLOOR + FEED_Z)
    # queen-cell holes: top wall
    for x in QC_X:
        body -= cyl_z(QC_D, Z_ROOF - 0.01, CAGE_H + 1, x, QC_YW)
    # vents: horizontal slits through both side walls, in the bee room
    vy0, vy1 = Y_BEE0 + 2, Y_GLASS - 2
    z = Z_FLOOR + 3
    while z + VENT_W <= Z_ROOF - 3:
        body -= box(-hw - 1, -IN_W / 2 + 0.01, vy0, vy1, z, z + VENT_W)
        body -= box(IN_W / 2 - 0.01, hw + 1, vy0, vy1, z, z + VENT_W)
        z += VENT_PITCH
    # 2 locating sockets in the outside of the back wall (for the old rack's pegs; kept, the cages are printed)
    for x in (-SOCKET_X, SOCKET_X):
        body -= cyl_y(SOCKET_D, -1, SOCKET_T, x, SOCKET_Z)
        body -= mouth_y(SOCKET_D, 0, x, SOCKET_Z)
    return body


def glass() -> Manifold:
    y0 = Y_GLASS + GLASS_CLR / 2
    return box(GLASS_X0, GLASS_X1, y0, y0 + GLASS_T, GLASS_Z0, GLASS_Z0 + GLASS_L)


def foundation(ribs: bool = True) -> Manifold:
    """Sheet with hexagonal worker cells; 3 holes line up with the feeder holes. Lies flat on the inside of the back
    wall, held by press-fit ribs on its edges."""
    w, h = IN_W - 2 * FOUND_CLR, IN_H - 2 * FOUND_CLR
    x0, z0 = -w / 2, Z_FLOOR + FOUND_CLR
    c = BED_CHAMFER
    sheet = box(x0, x0 + w, Y_FOUND, Y_FOUND + FOUND_T, z0, z0 + h) if c <= 0 else union([box(x0, x0 + w, Y_FOUND + c, Y_FOUND + FOUND_T, z0, z0 + h),
                   Manifold.hull(union([box(x0 + c, x0 + w - c, Y_FOUND, Y_FOUND + 0.01, z0 + c, z0 + h - c),
                                        box(x0, x0 + w, Y_FOUND + c, Y_FOUND + c + 0.01, z0, z0 + h)]))])
    # cells: hexagonal pockets in the front face, kept 1.5 mm from the edges and 1.8 mm from the holes
    r = (CELL - CELL_WALL) / math.sqrt(3)        # circumradius of a cell pocket
    hexes = []
    dx, dz = CELL * math.sqrt(3) / 2, CELL
    edge = 1.5 + r
    i = 0
    x = x0 + edge
    while x <= x0 + w - edge:
        z = z0 + edge + (CELL / 2 if i % 2 else 0)
        while z <= z0 + h - edge:
            if all(math.hypot(x - fx, z - (Z_FLOOR + FEED_Z)) > FEED_D / 2 + 1.8 + r for fx in FEED_X):
                # hexagon with flats facing up/down (vertex towards x), as a prism along y
                hp = Manifold.cylinder(FOUND_T, r, r, 6).rotate([-90, 0, 0])
                hexes.append(hp.translate([x, Y_FOUND + FOUND_BASE, z]))
            z += dz
        x += dx
        i += 1
    sheet -= Manifold.compose(hexes)
    if ribs:
        sheet = union([sheet, foundation_ribs()])
    for fx in FEED_X:
        sheet -= cyl_y(FEED_D, Y_FOUND - 1, Y_FOUND + FOUND_T + 1, fx, Z_FLOOR + FEED_Z)
        sheet -= mouth_y(FEED_D, Y_FOUND, fx, Z_FLOOR + FEED_Z)
    return sheet


def foundation_ribs() -> Manifold:
    """Round ribs along y on the 4 edges of the sheet; each stands RIB_PRESS past the wall it presses on."""
    rr = RIB_D / 2
    inset = rr - RIB_PRESS                        # rib centre, this far inside the wall line
    def rib(x, z):
        lead = Manifold.cylinder(RIB_LEAD, rr - 0.3, rr, SEG)
        body = Manifold.cylinder(FOUND_T - RIB_LEAD, rr, rr, SEG).translate([0, 0, RIB_LEAD])
        return union([lead, body]).rotate([-90, 0, 0]).translate([x, Y_FOUND, z])
    zs = [Z_FLOOR + IN_H * k for k in (0.25, 0.5, 0.75)]
    xs = (-40.0, -15.0, 15.0, 40.0)               # clear of the feeder holes at -30 / 0 / 30
    out = [rib(sx * (IN_W / 2 - inset), z) for z in zs for sx in (-1, 1)]
    out += [rib(x, Z_FLOOR + inset) for x in xs] + [rib(x, Z_ROOF - inset) for x in xs]
    return Manifold.compose(out)


def pressed(f: Manifold) -> Manifold:
    """The foundation as it sits in the cage: the rib tips squashed flat against the walls."""
    return f ^ box(-IN_W / 2, IN_W / 2, Y_FOUND - 1, Y_FOUND + FOUND_T + 1, Z_FLOOR, Z_ROOF)


def qc_cap() -> Manifold:
    """Closes an unused queen-cell hole. Sits in the hole at QC_X[0] position."""
    stem = cyl_z(CAP_STEM_D, Z_ROOF, CAGE_H, 0, 0)
    fl = cyl_z(CAP_FLANGE_D, CAGE_H, CAGE_H + CAP_FLANGE_T, 0, 0)
    cap = union([stem, fl, cap_ribs()])
    # pry groove: under the flange, from its rim to the stem
    cap -= box(CAP_STEM_D / 2, CAP_FLANGE_D / 2 + 1, -CAP_PRY_W / 2, CAP_PRY_W / 2, CAGE_H - 0.01, CAGE_H + CAP_PRY_D)
    return cap


def cap_ribs() -> Manifold:
    """Round vertical ribs around the cap stem (cap at the origin); each reaches CAP_PRESS past the hole wall."""
    if CAP_RIBS == 0:
        return Manifold()
    rr = CAP_RIB_D / 2
    rc = QC_D / 2 + CAP_PRESS - rr
    stem_l = CAGE_H - Z_ROOF
    one = union([Manifold.cylinder(CAP_RIB_LEAD, rr - 0.35, rr, 24),
                 Manifold.cylinder(stem_l - CAP_RIB_LEAD + 0.5, rr, rr, 24).translate([0, 0, CAP_RIB_LEAD])])
    one = one.translate([0, 0, Z_ROOF])
    return Manifold.compose([one.translate([rc * math.cos(a), rc * math.sin(a), 0])
                             for a in (2 * math.pi * (k + 0.5) / CAP_RIBS for k in range(CAP_RIBS))])


def pressed_cap() -> Manifold:
    """The cap as it sits in its hole: the rib tips squashed flat against the hole wall."""
    ring = cyl_z(QC_D + 2, Z_ROOF - 1, CAGE_H, 0, 0) - cyl_z(QC_D, Z_ROOF - 2, CAGE_H + 1, 0, 0)
    return qc_cap() - ring


def qc_holder_dummy() -> Manifold:
    """Rough copy of the queen-cell holder in the photo (not printed, only for the fit check)."""
    tube = cyl_z(QC_D - 0.4, CAGE_H - QC_CELL_LEN, CAGE_H, 0, 0)
    fl = cyl_z(QC_FLANGE_D, CAGE_H, CAGE_H + 1.5, 0, 0)
    peg = cyl_z(5, CAGE_H + 1.5, CAGE_H + QC_ABOVE, 0, 0)
    return tube + fl + peg


# --------------------------------------------------------------------------- #
# stand (world: x centred, y = 0 at the backs of the bottom cages, z = 0 on the table)
# --------------------------------------------------------------------------- #
def cage_origins():
    """(x centre, y of the back face, z bottom) of the 4 cages: bottom-left, bottom-right, top-left, top-right."""
    return [(-CX, 0.0, Z_LOW), (CX, 0.0, Z_LOW), (-CX, Y_HIGH, Z_HIGH), (CX, Y_HIGH, Z_HIGH)]


def post_faces():
    """(x of a post face, direction from the face into the post) for every face that holds a cage side."""
    return [(cx + side * (CAGE_W / 2 + HOLD_CLR), side) for cx in (-CX, CX) for side in (-1, 1)]


def yz_extrude(pts, xa, xb) -> Manifold:
    """A y-z polygon, extruded over x = xa..xb."""
    cs = CrossSection([pts], FillRule.NonZero)
    return cs.extrude(xb - xa).transform([[0, 0, 1, xa], [1, 0, 0, 0], [0, 1, 0, 0]])


def countersunk(x, y, z_top, length):
    """Countersunk M5 hole downwards from z_top (90 degree head)."""
    head = Manifold.cylinder((M5_HEAD - M5) / 2, M5 / 2, M5_HEAD / 2, SEG).translate([x, y, z_top - (M5_HEAD - M5) / 2])
    return head + cyl_z(M5_HEAD, z_top - 0.01, z_top + 5, x, y) + cyl_z(M5, z_top - length, z_top, x, y)


# y limits of the posts
Y_POST0 = Y_HIGH - FLANGE_CLR - FLANGE_BACK_T - 1.0        # back (1 mm behind the top cages' back flanges)
Y_POST1 = CAGE_D + FLANGE_CLR + FLANGE_FRONT_T + 1.0        # front (1 mm in front of the bottom front flanges)
Y_POST1_HIGH = Y_HIGH + CAGE_D + FLANGE_CLR + FLANGE_FRONT_T + 1.0   # front beside the top cages


def post_outline():
    """Side outline (y, z) of a post: deep beside the bottom cage, stepping back at 45 degrees above its front
    flanges to beside the top cage, and back again above the top cage's front flanges. Every edge facing down is
    45 degrees or steeper, so it prints standing up without supports."""
    zf, zfh = Z_LOW + FLANGE_FRONT_H, Z_HIGH + FLANGE_FRONT_H
    y_back = Y_HIGH + WIN_Y[0]                              # back strip of the top cage (behind its vents)
    return [(Y_POST0, 0), (Y_POST1, 0), (Y_POST1, zf), (Y_POST1_HIGH, zf + Y_POST1 - Y_POST1_HIGH),
            (Y_POST1_HIGH, zfh), (y_back, zfh + Y_POST1_HIGH - y_back), (y_back, STAND_TOP), (Y_POST0, STAND_TOP)]


def flange(xf, d, reach, y0, y1, z0, z1, bevel_at=None) -> Manifold:
    """A flange on a post face: from 0.5 mm inside the post to `reach` in front of the face (towards the cage).
    bevel_at = y of the face the cage slides along: its top edge gets a 45-degree lead-in."""
    xa, xb = sorted((xf + d * 0.5, xf - d * reach))
    if bevel_at is None:
        return box(xa, xb, y0, y1, z0, z1)
    b = 2.0
    ya, yb = (y0 + b, y1) if abs(bevel_at - y0) < 1e-6 else (y0, y1 - b)
    return Manifold.hull(union([box(xa, xb, y0, y1, z0, z1 - b), box(xa, xb, ya, yb, z1 - 0.01, z1)]))


def grip_rib(x, y, z0, h) -> Manifold:
    """Vertical rib, tapered at the top so the cage starts over it easily."""
    r = GRIP_RIBS_D / 2
    return union([Manifold.cylinder(h - GRIP_LEAD, r, r, 24),
                  Manifold.cylinder(GRIP_LEAD, r, r - 0.45, 24).translate([0, 0, h - GRIP_LEAD])]).translate([x, y, z0])


def grip_ribs() -> Manifold:
    """Ribs on the flanges: 2 on each back flange, 1 on each front flange; each presses GRIP_PRESS into the cage."""
    r = GRIP_RIBS_D / 2
    out = []
    for xf, d in post_faces():
        for (yc, zc) in ((0.0, Z_LOW), (Y_HIGH, Z_HIGH)):
            for u in (2.5, 6.5):                                   # back: behind the cage's back corner
                out.append(grip_rib(xf - d * u, yc + GRIP_PRESS - r, zc, FLANGE_FRONT_H))
            out.append(grip_rib(xf - d * 1.8, yc + CAGE_D - GRIP_PRESS + r, zc, FLANGE_FRONT_H))   # front
    return Manifold.compose(out)


def post(xa, xb) -> Manifold:
    """A post (x = xa..xb) with its air windows beside the cages' vents."""
    p = yz_extrude(post_outline(), xa, xb)
    for yc, zc in ((0.0, Z_LOW), (Y_HIGH, Z_HIGH)):
        top = Z_HIGH - 2 if zc == Z_LOW else STAND_TOP + 1
        p -= box(xa - 1, xb + 1, yc + WIN_Y[0], yc + WIN_Y[1], zc + 5, top)
    return p


def wing(pts, xa, xb) -> Manifold:
    """Open triangle (3 struts) in a y-z plane."""
    cs = CrossSection([pts], FillRule.NonZero)
    cs = cs - cs.offset(-STRUT, JoinType.Miter, 6.0)
    return cs.extrude(xb - xa).transform([[0, 0, 1, xa], [1, 0, 0, 0], [0, 1, 0, 0]])


def stand(ribs: bool = True) -> Manifold:
    """3 posts (left, middle, right) on a base frame; channels (flanges + ledges) for the 4 cages.
    ribs=False leaves the grip ribs off (to test the cages' path in and out)."""
    W2 = STAND_W / 2
    posts = [(-W2, -W2 + POST_T), (-MID_T / 2, MID_T / 2), (W2 - POST_T, W2)]
    parts = [post(xa, xb) for xa, xb in posts]
    # --- base frame -------------------------------------------------------------------------------------------------
    parts += [box(-W2, -W2 + FOOT_W, BACK_FOOT, FRONT_FOOT, 0, STAND_T), box(W2 - FOOT_W, W2, BACK_FOOT, FRONT_FOOT, 0, STAND_T),
              box(-SPINE_W / 2, SPINE_W / 2, BACK_FOOT, FRONT_FOOT, 0, SPINE_H),
              box(-W2, W2, BACK_FOOT, BACK_FOOT + BAR_W, 0, STAND_T), box(-W2, W2, FRONT_FOOT - BAR_W, FRONT_FOOT, 0, STAND_T),
              box(-W2 + 0.3, W2 - 0.3, Y_POST0 + 0.3, Y_POST0 + BAR_W, 0, STAND_T), box(-W2 + 0.3, W2 - 0.3, Y_POST1 - BAR_W, Y_POST1 - 0.3, 0, STAND_T)]
    # wings: open triangles in front of and behind each post, down to the ends of the base (45 degrees)
    for xa, xb in (posts[0], posts[2]):          # (the middle post is thicker; the M5 holes sit under its line)
        parts.append(wing([(BACK_FOOT, 1), (Y_POST0 + 0.6, 1), (Y_POST0 + 0.6, 1 + Y_POST0 + 0.6 - BACK_FOOT)], xa, xb))
        parts.append(wing([(Y_POST1 - 0.6, 1), (FRONT_FOOT, 1), (Y_POST1 - 0.6, 1 + FRONT_FOOT - Y_POST1 + 0.6)], xa, xb))
    # --- channels: ledges and flanges on every post face ------------------------------------------------------------
    for xf, d in post_faces():
        for yc, zc in ((0.0, Z_LOW), (Y_HIGH, Z_HIGH)):
            yb0, yb1 = yc - FLANGE_CLR - FLANGE_BACK_T, yc - FLANGE_CLR          # back flange
            yf0, yf1 = yc + CAGE_D + FLANGE_CLR, yc + CAGE_D + FLANGE_CLR + FLANGE_FRONT_T   # front flange
            # ledge: flat on top (the cage stands on it), 45 degrees underneath
            u0, u1 = sorted((xf + d * 0.5, xf - d * LEDGE_W))
            top = box(u0, u1, yb0 + 0.2, yf1 - 0.2, zc - 0.8, zc)   # (ends set in a little: no flush faces)
            root = box(*sorted((xf + d * 0.5, xf + d * 0.4)), yb0 + 0.2, yf1 - 0.2, zc - 0.8 - LEDGE_W - 0.5, zc)
            parts.append(Manifold.hull(union([top, root])))
            parts.append(flange(xf, d, FLANGE_BACK_W, yb0, yb1, zc - 0.8, zc + CAGE_H))
            parts.append(flange(xf, d, HOLD_CLR + 3.0, yf0, yf1, zc - 0.8, zc + FLANGE_FRONT_H, bevel_at=yf0))
    if ribs:
        parts.append(grip_ribs())
    s = union(parts)
    # --- holes ------------------------------------------------------------------------------------------------------
    s -= box(-RAIL_W / 2, RAIL_W / 2, BACK_FOOT - 1, FRONT_FOOT + 1, -1, RAIL_DEPTH)
    for y in M5_Y:
        s -= countersunk(0, y, SPINE_H, SPINE_H + 1)
    for x in (-W2 + FOOT_W / 2, W2 - FOOT_W / 2):
        for y in (BACK_FOOT + BAR_W / 2 + 1, FRONT_FOOT - BAR_W / 2 - 1):
            s -= cyl_z(10.5, -0.01, 0.8, x, y)
    return s


def pressed_stand() -> Manifold:
    """The stand with the 4 cages in: the rib tips squashed flat against the cages."""
    return stand() - union([box(x - CAGE_W / 2, x + CAGE_W / 2, y, y + CAGE_D, z, z + CAGE_H) for x, y, z in cage_origins()])


def feeder() -> Manifold:
    """Rough feeder tube (not printed, only for the fit check): sits in a feeder hole, sticks out 40 mm behind."""
    return cyl_y(FEED_D - 0.3, -40.0, Y_BEE0 + 3, 0, Z_FLOOR + FEED_Z)


def feed_plug() -> Manifold:
    """Closes a feeder hole from behind (plug in the hole at x = 0): stem + press ribs, a thin flange, a pry groove."""
    zc = Z_FLOOR + FEED_Z
    stem = cyl_y(PLUG_STEM_D, -0.5, PLUG_STEM_L, 0, zc)
    fl = cyl_y(PLUG_FLANGE_D, -PLUG_FLANGE_T, 0.0, 0, zc)
    r = PLUG_RIB_D / 2
    rc = FEED_D / 2 + PLUG_PRESS - r
    one = union([Manifold.cylinder(PLUG_STEM_L - PLUG_RIB_LEAD + 0.5, r, r, 24).translate([0, 0, -0.5]),
                 Manifold.cylinder(PLUG_RIB_LEAD, r, r - 0.35, 24).translate([0, 0, PLUG_STEM_L - PLUG_RIB_LEAD])])
    one = one.rotate([-90, 0, 0])                                 # along +y
    ribs = [one.translate([rc * math.cos(a), 0, zc + rc * math.sin(a)])
            for a in (2 * math.pi * (k + 0.5) / PLUG_RIBS for k in range(PLUG_RIBS))]
    p = union([stem, fl] + ribs)
    p -= box(-CAP_PRY_W / 2, CAP_PRY_W / 2, -PLUG_FLANGE_T - 1, -PLUG_FLANGE_T + CAP_PRY_D, zc + PLUG_STEM_D / 2, zc + PLUG_FLANGE_D / 2 + 1)
    return p


def pressed_plug() -> Manifold:
    """The plug as it sits in its hole: rib tips squashed against the hole wall."""
    zc = Z_FLOOR + FEED_Z
    ring = cyl_y(FEED_D + 2, -0.0, PLUG_STEM_L + 1, 0, zc) - cyl_y(FEED_D, -1, PLUG_STEM_L + 2, 0, zc)
    return feed_plug() - ring


# --------------------------------------------------------------------------- #
# print orientation and export
# --------------------------------------------------------------------------- #
def on_back(m: Manifold) -> Manifold:
    """Print with the back face (y = 0) on the bed."""
    return m.rotate([90, 0, 0])


def flat_front_up(m: Manifold) -> Manifold:
    """Foundation: back on the bed, cells up."""
    return m.rotate([90, 0, 0])


# these parts are ALREADY PRINTED: their STL files must never change. The check compares each file with the
# fingerprint (SHA-256) of the file that was printed and fails if it differs.
ALREADY_PRINTED = {
    "cage": "3bf847dfec9a7a50c2cfd2b7a5c813ecd3541c8cc1cadd8961fff981cb4ed479",
    # foundation: reprinted with 5.0 mm cells (2026-12-20); the first print (4.6 mm cells) was 4bfbb8d8...1c40
}

PARTS = {
    # name: (builder, print orientation, how many to print, colour, note)
    "cage": (cage, on_back, "4 (+1 spare)", "white", "back wall on the bed, no supports"),
    "foundation": (foundation, flat_front_up, "4 (+1)", "white / natural", "flat, cells up, 0.12 mm layers"),
    "qc_cap": (qc_cap, lambda m: m.rotate([180, 0, 0]), "12", "white", "flat top on the bed, stem up: no supports"),
    "feed_plug": (feed_plug, lambda m: m.rotate([90, 0, 0]), "12", "white", "flange on the bed, stem up: no supports"),
    "stand": (stand, lambda m: m, "1", "any", "as modelled (base down, posts up), no supports"),
}


def place_on_bed(m: Manifold) -> Manifold:
    lo, hi = np.array(m.bounding_box()[:3]), np.array(m.bounding_box()[3:])
    c = (lo + hi) / 2
    return m.translate([-c[0], -c[1], -lo[2]])


def export_parts(names=None) -> dict[str, trimesh.Trimesh]:
    STL.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, (build, orient, qty, colour, note) in PARTS.items():
        if names and name not in names:
            continue
        t = to_trimesh(place_on_bed(orient(build())))
        t.export(STL / f"{name}.stl")
        ext = t.bounds[1] - t.bounds[0]
        print(f"{name:12s} {ext[0]:6.1f} x {ext[1]:6.1f} x {ext[2]:6.1f} mm  print {qty:12s} {colour:16s} watertight={t.is_watertight}")
        out[name] = t
    return out


# --------------------------------------------------------------------------- #
# the fit check: build everything together and test it
# --------------------------------------------------------------------------- #
def assembly():
    """Every printed part in place: the stand, 4 cages each with foundation and 3 caps (no glass), plus rough feeder
    tubes in the 12 feeder holes (not printed; they show the feeders stay in). Returns {name: Manifold}."""
    c, f, cap, fd = cage(), foundation(), pressed_cap(), feeder()
    parts = {"stand": pressed_stand()}
    for i, (x, y, z) in enumerate(cage_origins(), 1):
        parts[f"cage{i}"] = c.translate([x, y, z])
        parts[f"foundation{i}"] = pressed(f).translate([x, y, z])   # ribs squashed, as in the cage
        for j, qx in enumerate(QC_X, 1):
            parts[f"cap{i}.{j}"] = cap.translate([x + qx, y + QC_YW, z])
        for j, fx in enumerate(FEED_X, 1):
            parts[f"feeder{i}.{j}"] = fd.translate([x + fx, y, z])
    return parts


def check() -> bool:
    ok = True
    lines = []

    def report(passed: bool, text: str):
        nonlocal ok
        ok &= passed
        lines.append(f"[{'OK ' if passed else 'FAIL'}] {text}")
        print(lines[-1])

    MAX_BRIDGE = 21.0   # longest flat bridge PETG prints cleanly (mm); the stand's 20.4 mm rail groove is the longest
    TOL = 0.5   # mm^3: touching faces give ~0; anything bigger is a real collision

    # 1. every printable part is a closed solid and fits the printer
    #    (read back from the STL files that will be printed, not rebuilt)
    import hashlib
    changed = [n for n, h in ALREADY_PRINTED.items() if hashlib.sha256((STL / f"{n}.stl").read_bytes()).hexdigest() != h]
    report(not changed, f"already-printed parts unchanged ({', '.join(ALREADY_PRINTED)}.stl identical to the printed files)"
           + ("" if not changed else ": CHANGED: " + ", ".join(changed)))
    for name in PARTS:
        t = trimesh.load(STL / f"{name}.stl")
        ext = t.bounds[1] - t.bounds[0]
        pieces = len(t.split(only_watertight=False))
        report(t.is_watertight and pieces == 1 and bool(np.all(ext <= BED - 4)),
               f"{name}.stl: one closed solid ({pieces} piece), {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm fits the P2S bed")
        # printable without supports: every flat face pointing down (above the bed) must be a short bridge
        down = (t.face_normals[:, 2] < -0.95) & (t.triangles_center[:, 2] > 0.05)
        levels = sorted(set(np.round(t.triangles_center[down, 2], 2)))
        mf = Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
        spans = unsupported(mf, levels)
        worst = max(spans, default=(0.0, 0.0, (0, 0)))
        bad = [sp for sp in spans if sp[0] > MAX_BRIDGE / 2]
        ledges = sorted({round(sp[0], 1) for sp in spans if 1.5 < sp[0] <= MAX_BRIDGE / 2}, reverse=True)
        if bad and name in ALREADY_PRINTED:
            lines.append(f"[INFO] {name}.stl is already printed; for a reprint note: " + "; ".join(
                f"{d:.1f} mm from support at height {z:.1f} ({sz[0]:.0f} x {sz[1]:.0f} mm)" for d, z, sz in bad[:3]))
            print(lines[-1])
            continue
        report(not bad, f"{name}.stl prints without supports: no point of any overhang is more than {worst[0]:.1f} mm from "
               f"material below it (limit {MAX_BRIDGE / 2:.1f}: a {MAX_BRIDGE:.0f} mm bridge)"
               + (f"; widest ledges/half-bridges {', '.join(f'{v:.1f}' for v in ledges[:4])} mm" if ledges else "")
               + ("" if not bad else ": too far: " + "; ".join(f"{d:.1f} mm at height {z:.1f} ({sz[0]:.0f} x {sz[1]:.0f} mm)" for d, z, sz in bad[:5])))

    parts = assembly()

    # 2. no two parts overlap
    names = list(parts)
    bbs = {n: parts[n].bounding_box() for n in names}
    clashes = []
    for a in range(len(names)):
        for b in range(a + 1, len(names)):
            A, B = bbs[names[a]], bbs[names[b]]
            if any(A[i] > B[i + 3] or B[i] > A[i + 3] for i in range(3)):
                continue
            v = (parts[names[a]] ^ parts[names[b]]).volume()
            if v > TOL:
                clashes.append(f"{names[a]} / {names[b]}: {v:.1f} mm3")
    report(not clashes, f"all {len(names)} parts together, no part overlaps another" + ("" if not clashes else ": " + "; ".join(clashes[:8])))

    solid = union([p for n, p in parts.items()])

    # 3. feeder holes are open from behind: a tube passes straight from behind the stand, through cage and foundation
    solid = union([p for n, p in parts.items() if not n.startswith("feeder")])
    blocked = []
    for i, (x, y, z) in enumerate(cage_origins(), 1):
        for fx in FEED_X:
            probe = cyl_y(FEED_D - 0.05, BACK_FOOT - 5, y + Y_BEE0 + 2, x + fx, z + Z_FLOOR + FEED_Z)
            v = (probe ^ solid).volume()
            if v > TOL:
                blocked.append(f"cage{i} x={fx:+.0f}: {v:.1f} mm3")
    report(not blocked, f"12 feeder holes open from behind the stand into the bees (a {FEED_D - 0.05:.2f} mm tube passes "
           f"straight through cage and foundation; nothing of the stand behind them)" + ("" if not blocked else ": " + "; ".join(blocked)))

    # 4. a queen-cell holder fits in every top hole, not in the glass path
    c, g, f, holder = cage(), glass(), foundation(), qc_holder_dummy()
    holders = union([holder.translate([qx, QC_YW, 0]) for qx in QC_X])
    v1 = (holders ^ c).volume()
    report(v1 < TOL, f"3 queen-cell holders (flange {QC_FLANGE_D:.0f} mm, {QC_ABOVE:.0f} mm above the top) sit in the top holes without hitting the cage")
    v2 = (holders ^ f).volume()
    report(v2 < TOL and QC_Y - QC_D / 2 > 0,
           f"queen cells hang {QC_Y - QC_D / 2:.1f} mm in front of the foundation cells (foundation whole) "
           f"and {Y_GLASS - QC_YW - QC_D / 2:.1f} mm from the glass: bee room {BEE_D:.1f} mm deep")
    disc_back = QC_YW - QC_FLANGE_D / 2
    report(disc_back >= 0, f"holder discs stay on the cage top ({disc_back:.1f} mm from the back edge)")
    sweep = union([g.translate([0, 0, dz]) for dz in np.arange(0, GLASS_L + 2, 2.0)])
    v3 = (sweep ^ c).volume()
    report(v3 < TOL, "glass slides straight up and out of the top (once the queen-cell holders / caps are out)")
    caps = union([qc_cap().translate([qx, QC_YW, 0]) for qx in QC_X])
    lift = g.translate([0, 0, GLASS_TOP_GAP + 0.5])      # it can rise only GLASS_TOP_GAP, still deep in its grooves
    held_h = (lift ^ holders).volume() > TOL
    held_c = (lift ^ caps).volume() > TOL
    report(held_h and held_c and GLASS_TOP_GAP < GROOVE - 0.5,
           f"with holders or caps in place the glass is held in: it can rise only {GLASS_TOP_GAP:.1f} mm before their discs "
           f"stop it, still {GROOVE - GLASS_TOP_GAP:.1f} mm deep in the bottom groove")
    v4 = (g.translate([0, 0, 0.05]) ^ (c + holders)).volume() + (g ^ caps).volume()
    report(v4 < TOL, f"glass {GLASS_W:.1f} x {GLASS_L:.1f} x {GLASS_T:.1f} mm sits in the grooves "
           f"({GLASS_SIDE_PLAY:.2f} mm play at each side, top {GLASS_TOP_GAP:.1f} mm below the cage top, {GLASS_CLR:.1f} mm in thickness)")

    # 5. the foundation is a press fit: ribs press into the walls, nothing else touches; it goes in and out
    #    through the front window (glass removed)
    f0 = foundation(ribs=False)
    v_body = (f0 ^ c).volume()
    v_ribs = (f ^ c).volume()
    v_other = ((f ^ c) - foundation_ribs()).volume()
    press = []
    for d, probe in (("left", box(-IN_W / 2 - 1, -IN_W / 2, Y_FOUND, Y_BEE0, Z_FLOOR, Z_ROOF)),
                     ("right", box(IN_W / 2, IN_W / 2 + 1, Y_FOUND, Y_BEE0, Z_FLOOR, Z_ROOF)),
                     ("floor", box(-IN_W / 2, IN_W / 2, Y_FOUND, Y_BEE0, Z_FLOOR - 1, Z_FLOOR)),
                     ("roof", box(-IN_W / 2, IN_W / 2, Y_FOUND, Y_BEE0, Z_ROOF, Z_ROOF + 1))):
        bb = (f ^ probe).bounding_box()
        depth = {"left": -IN_W / 2 - bb[0], "right": bb[3] - IN_W / 2, "floor": Z_FLOOR - bb[2], "roof": bb[5] - Z_ROOF}[d]
        press.append((d, depth))
    press_ok = all(abs(dp - RIB_PRESS) < 0.02 for _, dp in press)
    report(v_body < TOL and v_ribs > TOL and v_other < TOL and press_ok,
           f"foundation is a press fit: sheet {IN_W - 2 * FOUND_CLR:.1f} x {IN_H - 2 * FOUND_CLR:.1f} mm ({FOUND_CLR} mm gap), "
           f"{len(foundation_ribs().decompose())} ribs press {RIB_PRESS} mm into the "
           + ", ".join(f"{d}" for d, _ in press) + "; only the ribs touch the cage")
    fs = union([f.translate([0, dy, 0]) for dy in np.arange(0, CAGE_D + 2, 1.0)])
    band = box(-IN_W / 2 - RIB_PRESS - 0.01, IN_W / 2 + RIB_PRESS + 0.01, -1, CAGE_D + 5,
               Z_FLOOR - RIB_PRESS - 0.01, Z_ROOF + RIB_PRESS + 0.01)
    v5 = ((fs ^ c) - band).volume()
    v5b = (union([f0.translate([0, dy, 0]) for dy in np.arange(0, CAGE_D + 2, 1.0)]) ^ c).volume()
    report(v5 < TOL and v5b < TOL, "foundation slides in/out through the front window; along the way only the rib tips rub the walls")
    # the foundation's feeder holes are exactly the cage's: same diameter, same centres (the ribs centre the sheet).
    # Measured from the real geometry: a cut through the foundation sheet and one through the cage's back wall.
    def holes_at(m, y):
        """{feeder x: (diameter from area, centre x, centre z)} of the round holes in a cut at depth y."""
        out = {}
        for poly in m.rotate([90, 0, 0]).slice(y).to_polygons():     # rotated so y -> height; 2D = (x, -z)
            p = np.asarray(poly)
            x, yy = p[:, 0], p[:, 1]
            x1, y1 = np.roll(x, -1), np.roll(yy, -1)
            cr = x * y1 - x1 * yy
            area = cr.sum() / 2
            cx, cz = ((x + x1) * cr).sum() / (6 * area), -((yy + y1) * cr).sum() / (6 * area)
            for fx in FEED_X:
                if abs(cx - fx) < 2 and abs(cz - (Z_FLOOR + FEED_Z)) < 2 and np.ptp(x) < FEED_D + 3:
                    out[fx] = (2 * math.sqrt(abs(area) / math.pi), cx, cz)
        return out
    hf = holes_at(pressed(f), Y_FOUND + FOUND_BASE / 2)
    hc = holes_at(c, BACK_T / 2)
    same = len(hf) == len(hc) == len(FEED_X) and all(
        abs(hf[x][0] - hc[x][0]) < 0.01 and math.hypot(hf[x][1] - hc[x][1], hf[x][2] - hc[x][2]) < 0.01 for x in FEED_X)
    detail = "; ".join(f"x={x:+.0f}: foundation Ø {hf[x][0]:.2f} / cage Ø {hc[x][0]:.2f}, centres {math.hypot(hf[x][1] - hc[x][1], hf[x][2] - hc[x][2]):.2f} mm apart"
                       for x in FEED_X if x in hf and x in hc)
    report(same, f"foundation feeder holes are exactly the cage's: Ø {FEED_D:.1f} mm, same centres ({detail})")
    # the ribs can squash a little unevenly: push the sheet FOUND_CLR to each side and pass a tube through all 3 holes
    tube = FEED_D - 2 * FOUND_CLR - 0.05
    hole_err = 0.0
    for dx, dz in ((0, 0), (FOUND_CLR, 0), (-FOUND_CLR, 0), (0, FOUND_CLR), (0, -FOUND_CLR)):
        fm = f0.translate([dx, 0, dz])
        for fx in FEED_X:
            probe = cyl_y(tube, -1, Y_BEE0 + 1, fx, Z_FLOOR + FEED_Z)
            hole_err = max(hole_err, (probe ^ (c + fm)).volume())
    report(hole_err < TOL, f"even if the ribs squash unevenly and the sheet sits {FOUND_CLR} mm off to any side, a {tube:.2f} mm tube passes all 3 holes")

    # 5b. the caps are a press fit in the queen-cell holes: only the rib tips touch, CAP_PRESS into the hole wall
    cap0 = qc_cap() - cap_ribs()
    one_hole = [(qx, QC_YW) for qx in QC_X]
    v_core = sum((cap0.translate([qx, qy, 0]) ^ c).volume() for qx, qy in one_hole)
    v_rib = sum((qc_cap().translate([qx, qy, 0]) ^ c).volume() for qx, qy in one_hole)
    v_out = sum(((qc_cap().translate([qx, qy, 0]) ^ c) - cyl_z(QC_D + 2 * CAP_PRESS + 0.05, Z_ROOF - 1, CAGE_H + 1, qx, qy)).volume()
                for qx, qy in one_hole)
    bb = cap_ribs().bounding_box()
    reach = max(-bb[0], bb[3], -bb[1], bb[4])
    cap_press = reach - QC_D / 2
    # ribs sit at 30, 90, 150 ... degrees: the bounding box sees the ones at 90/270 exactly
    if CAP_RIBS == 0:
        report(v_core < TOL, f"caps (as printed): plain stem Ø {CAP_STEM_D} in the Ø {QC_D:.0f} hole, "
               f"{(QC_D - CAP_STEM_D) / 2:.2f} mm play all round")
    else:
      report(v_core < TOL and v_rib > TOL and v_out < TOL and abs(cap_press - CAP_PRESS) < 0.02,
           f"caps are a press fit: stem core Ø {CAP_STEM_D} ({(QC_D - CAP_STEM_D) / 2:.2f} mm gap), {CAP_RIBS} ribs press "
           f"{cap_press:.2f} mm into the Ø {QC_D:.0f} hole; only the ribs touch")
    cap_h = CAP_FLANGE_T
    report(cap_h <= QC_ABOVE, f"caps stick out {cap_h:.1f} mm (holders {QC_ABOVE:.0f} mm)")

    # 5c. the feeder plugs are a press fit in the feeder holes: only the rib tips touch, PLUG_PRESS into the wall
    pl, pl0 = feed_plug(), feed_plug() - union([cyl_y(FEED_D + 2 * PLUG_PRESS + 0.2, -0.01, PLUG_STEM_L + 1, 0, Z_FLOOR + FEED_Z)
                                                  - cyl_y(PLUG_STEM_D + 0.01, -1, PLUG_STEM_L + 2, 0, Z_FLOOR + FEED_Z)])
    cf = c + pressed(f)
    v_core = sum((pl0.translate([fx, 0, 0]) ^ cf).volume() for fx in FEED_X)
    v_rib = sum((pl.translate([fx, 0, 0]) ^ cf).volume() for fx in FEED_X)
    v_out = sum(((pl.translate([fx, 0, 0]) ^ cf) - cyl_y(FEED_D + 2 * PLUG_PRESS + 0.05, -1, PLUG_STEM_L + 1, fx, Z_FLOOR + FEED_Z)).volume()
                for fx in FEED_X)
    report(v_core < TOL and v_rib > TOL and v_out < TOL and PLUG_STEM_L < Y_BEE0,
           f"feeder plugs (close a feeder hole you don't use, from behind): stem Ø {PLUG_STEM_D:.1f} "
           f"({(FEED_D - PLUG_STEM_D) / 2:.2f} mm gap), {PLUG_RIBS} ribs press {PLUG_PRESS} mm into the wall; "
           f"{PLUG_STEM_L:.1f} mm long, through the back wall and the foundation, {Y_BEE0 - PLUG_STEM_L:.1f} mm short of the "
           f"cell tops; flange {PLUG_FLANGE_T} mm behind the cage")

    # 6. every cage goes in from above and comes out the same way: lift LIFT mm (clear of the front flanges), then
    #    forward. Tested with 3 queen-cell holders on top and the 3 feeders still in (tubes 40 mm out the back),
    #    against the stand without its grip ribs (they only squash 0.15 mm) and the other 3 cages in place.
    st, st0 = stand(), stand(ribs=False)
    loaded = c + holders + union([feeder().translate([fx, 0, 0]) for fx in FEED_X])
    blocked = []
    for i, (x, y, z) in enumerate(cage_origins(), 1):
        others = union([c.translate(list(o)) + holders.translate(list(o)) for j, o in enumerate(cage_origins(), 1) if j != i])
        path = [loaded.translate([x, y, z + dz]) for dz in np.arange(0, LIFT + 2, 2.0)]
        path += [loaded.translate([x, y + dy, z + LIFT]) for dy in np.arange(0, FRONT_FOOT + 10, 3.0)]
        v = (union(path) ^ (st0 + others)).volume()
        if v > TOL:
            blocked.append(f"cage {i}: {v:.1f} mm3")
    report(not blocked, f"every cage comes out with 3 queen cells on top and its 3 feeders still in: lift {LIFT:.0f} mm, "
           f"then forward (in: the reverse); nothing of the stand or the other cages is in the way"
           + ("" if not blocked else ": " + "; ".join(blocked)))

    # 7. held: in place a cage sits on its ledges in its channel; it can't move forward, back, left, right or down,
    #    or tip (it only lifts straight up, which is how it comes out)
    cages_w = {i: c.translate([x, y, z]) for i, (x, y, z) in enumerate(cage_origins(), 1)}
    moves = {"forward": [0, 0.5, 0], "back": [0, -0.5, 0], "down": [0, 0, -0.5], "left": [-0.5, 0, 0], "right": [0.5, 0, 0]}
    free, tips = [], []
    for i, (x, y, z) in enumerate(cage_origins(), 1):
        cw = cages_w[i]
        free += [f"cage {i} {n}" for n, mv in moves.items() if (cw.translate(mv) ^ st0).volume() < TOL]
        for n, piv, ang in (("forward", [0, y + CAGE_D, z], -2), ("backward", [0, y, z], 2)):
            t = cw.translate([0, -piv[1], -piv[2]]).rotate([ang, 0, 0]).translate([0, piv[1], piv[2]])
            if (t ^ st0).volume() < TOL:
                tips.append(f"cage {i} tips {n}")
    up_ok = all((cw.translate([0, 0, 1]) ^ st0).volume() < TOL for cw in cages_w.values())
    report(not free and not tips and up_ok,
           f"each cage is held in its own channel: moved 0.5 mm forward, back, left, right or down, or tipped 2° forward "
           f"or back, it hits the stand; it only lifts straight up" + ("" if not (free or tips) else ": FREE: " + ", ".join(free + tips)))
    # the grip ribs: only they touch, each GRIP_PRESS deep, so the cage sits tight front-to-back
    v_walls = sum((cw ^ st0).volume() for cw in cages_w.values())
    depths = []
    for cw in cages_w.values():
        for piece in (grip_ribs() ^ cw).decompose():
            bb = piece.bounding_box()
            depths.append(bb[4] - bb[1])
    n_ribs = len(grip_ribs().decompose())
    report(v_walls < TOL and len(depths) == n_ribs and all(abs(dp - GRIP_PRESS) < 0.02 for dp in depths),
           f"the cages sit tight: {n_ribs} vertical ribs on the flanges ({n_ribs // 4} per cage, tapered at the top) press "
           f"{GRIP_PRESS} mm into the cages front-to-back; nothing else touches ({HOLD_CLR} mm at the sides)")

    # 8. nothing in front of the bees: the camera sees all 4 windows whole, the top row over the bottom row's queen cells
    view = union([box(x - IN_W / 2, x + IN_W / 2, y + Y_LIP, FRONT_FOOT + 50, z + Z_FLOOR, z + Z_ROOF) for x, y, z in cage_origins()])
    v8 = (view ^ st).volume()
    clear = Z_HIGH + Z_FLOOR - (Z_LOW + CAGE_H + QC_ABOVE)
    report(v8 < TOL and clear > 0, f"nothing of the stand is in front of the 4 windows; the top windows start {clear:.0f} mm "
           f"above the bottom cages' queen-cell holders. The top row is {-Y_HIGH:.0f} mm further from the camera (focus depth "
           f"at f/5.6 is about ±50 mm; each cage gets its own mm scale)")

    # 9. air: the side vents of each cage face open air (the posts have windows there)
    vents = []
    for x, y, z in cage_origins():
        zz = z + Z_FLOOR + 3
        while zz + VENT_W <= z + Z_ROOF - 3:
            for sx in (-1, 1):
                x0 = x + sx * CAGE_W / 2
                vents.append(box(*sorted((x0, x0 + sx * 2.0)), y + Y_BEE0 + 2, y + Y_GLASS - 2, zz, zz + VENT_W))
            zz += VENT_PITCH
    vent_all = union(vents)
    covered = (vent_all ^ st).volume() / vent_all.volume()
    report(covered < 0.15, f"air: {100 * (1 - covered):.0f} % of the side vents face open air (within 2 mm of the cage "
           f"wall nothing of the stand is in front of them)")

    # 10. glass and queen cells come out with the cage in the stand, on all 4 cages (nothing above any cage)
    every = union([c.translate(list(o)) for o in cage_origins()])
    glass_ok, qc_ok = [], []
    for i, (x, y, z) in enumerate(cage_origins(), 1):
        sw = union([g.translate([x, y, z + dz]) for dz in np.arange(0, GLASS_L + 4, 2.0)])
        glass_ok.append((sw ^ (st + every)).volume() < TOL)
        hs = union([holders.translate([x, y, z + dz]) for dz in np.arange(0, QC_CELL_LEN + QC_ABOVE + 4, 2.0)])
        qc_ok.append((hs ^ (st + every - c.translate([x, y, z]))).volume() < TOL)
    report(all(glass_ok) and all(qc_ok), "on all 4 cages, with the cages in the stand: the queen-cell holders lift straight "
           "out (with their 30 mm cells) and the glass slides straight up and out: nothing is above any cage"
           + ("" if all(glass_ok) and all(qc_ok) else f": glass {glass_ok}, holders {qc_ok}"))

    # 11. feeders are pushed in and out from behind with every cage in place (tested above: the holes are open from
    #     behind the stand). The plugs' flanges stay clear of the stand too.
    plugs = union([feed_plug().translate([x + fx, y, z]) for x, y, z in cage_origins() for fx in FEED_X])
    report((plugs ^ st).volume() < TOL, "feeder plugs fit in all 12 holes with the cages in the stand")

    # 12. stability: weight of the stand + 4 cages (with glass) against the base's edges
    load = union([st] + [c.translate([x, y, z]) + g.translate([x, y, z]) for x, y, z in cage_origins()])
    cg = to_trimesh(load).center_mass
    back = math.degrees(math.atan2(cg[1] - BACK_FOOT, cg[2]))
    front = math.degrees(math.atan2(FRONT_FOOT - cg[1], cg[2]))
    side = math.degrees(math.atan2(STAND_W / 2 - abs(cg[0]), cg[2]))
    report(min(back, front, side) > 25, f"stable on a table: it tips only past {back:.0f}° backward, {front:.0f}° forward, "
           f"{side:.0f}° sideways (centre of weight {cg[2]:.0f} mm high); for a fixed camera distance bolt it to a 2020 profile")

    write_check_files(parts, lines)
    print("\nALL CHECKS PASSED" if ok else "\nSOME CHECKS FAILED")
    return ok


COLOURS = {"stand": (120, 120, 120), "feeder": (200, 120, 60), "plug": (90, 140, 230), "cage": (245, 245, 245), "glass": (150, 210, 255),
           "foundation": (225, 190, 100), "cap": (90, 140, 230)}


def colour_of(name):
    for k, v in COLOURS.items():
        if name.startswith(k):
            return v
    return (200, 200, 200)


def write_check_files(parts, lines):
    CHECK.mkdir(parents=True, exist_ok=True)
    scene = trimesh.Scene()
    for n, m in parts.items():
        t = to_trimesh(m)
        t.visual.face_colors = [*colour_of(n), 140 if n.startswith("glass") else 255]
        scene.add_geometry(t, node_name=n, geom_name=n)
    scene.export(CHECK / "assembly.glb")
    to_trimesh(union(list(parts.values()))).export(CHECK / "assembly.stl")
    (CHECK / "check_report.txt").write_text("Fit check (python hardware/cages/cages.py check)\n\n" + "\n".join(lines) + "\n")
    render(parts)
    render_3d(parts)


def render(parts):
    """Three flat drawings of the assembly: front (what the camera sees), side section, top."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath

    def draw(ax, polys, colour, alpha=1.0, swap=None):
        verts, codes = [], []
        for p in polys:
            p = np.asarray(p)
            if len(p) < 3:
                continue
            if swap:
                p = swap(p)
            verts += list(p) + [p[0]]
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(p) - 1) + [MPath.CLOSEPOLY]
        if verts:
            ax.add_patch(PathPatch(MPath(verts, codes), fc=colour, ec="k", lw=0.3, alpha=alpha))

    def col(n):
        return np.array(colour_of(n)) / 255

    fig, axes = plt.subplots(1, 3, figsize=(20, 8), gridspec_kw={"width_ratios": [1.15, 0.8, 1.15]})
    # 1. front view, looking from the camera: cut every 0.5 mm from back to front and paint over
    #    (the front-most part wins), glass drawn last, see-through
    ax = axes[0]
    for y in np.r_[np.arange(Y_POST0, Y_POST1 + 1, 0.5), np.arange(Y_POST1 + 1, FRONT_FOOT, 2.0)]:
        for n, m in parts.items():
            if n.startswith("glass"):
                continue
            bb = m.bounding_box()
            if not (bb[1] <= y <= bb[4]):
                continue
            polys = m.rotate([-90, 0, 0]).slice(-y).to_polygons()         # rotated: (x, z, -y)
            draw(ax, polys, col(n), 1.0)
    for n, m in parts.items():
        if n.startswith("glass"):
            draw(ax, m.rotate([-90, 0, 0]).project().to_polygons(), col(n), 0.25)
    ax.set_title("Front view (what the camera sees)")
    ax.set_xlabel("x (mm)"); ax.set_ylabel("z (mm)")

    # 2. side section through the left column, through a queen-cell hole and a feeder hole
    ax = axes[1]
    x_cut = cage_origins()[0][0] + QC_X[0]
    for n, m in parts.items():
        polys = m.rotate([0, -90, 0]).slice(x_cut).to_polygons()         # (x', y') = (-z, y)
        draw(ax, polys, col(n), 0.9, swap=lambda p: np.c_[p[:, 1], -p[:, 0]])
    ax.set_title(f"Side section at x = {x_cut:.0f} mm\n(queen-cell caps, feeder holes)")
    ax.set_xlabel("y (mm):  back  ->  front (camera)"); ax.set_ylabel("z (mm)")

    # 3. horizontal section through the feeder holes of the bottom row
    ax = axes[2]
    z_cut = cage_origins()[0][2] + Z_FLOOR + FEED_Z
    for n, m in parts.items():
        draw(ax, m.slice(z_cut).to_polygons(), col(n), 0.9)
    ax.set_title(f"Horizontal section at z = {z_cut:.0f} mm (bottom row, through the 6 feeder holes)\n"
                 "camera is at the top of this picture")
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")

    for ax in axes:
        ax.autoscale_view()
        ax.set_aspect("equal")
        ax.grid(alpha=0.25)
    fig.suptitle("Fit check: stand + 4 cages, each with comb foundation, 3 queen-cell caps and 3 feeders (glass not shown)", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(CHECK / "assembly.png", dpi=110)
    plt.close(fig)


def render_3d(parts):
    """Two shaded 3D views: the stand alone (from the front), and with the 4 cages (from behind, feeders in)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    light = np.array([0.4, -0.7, 0.6]) / np.linalg.norm([0.4, -0.7, 0.6])

    def add(ax, m, base, light_dir):
        t = to_trimesh(m)
        n = np.nan_to_num(t.face_normals)
        k = 0.35 + 0.65 * np.clip(n @ light_dir, 0, 1)
        ax.add_collection3d(Poly3DCollection(t.triangles, facecolors=np.c_[np.outer(k, base), np.ones(len(k))],
                                             edgecolor="none"))

    fig = plt.figure(figsize=(16, 8))
    views = [("The stand", ["stand"], 22, -60, light),
             ("With the 4 cages and their feeders, from behind", None, 18, -120, light * [1, -1, 1])]
    for i, (title, only, el, az, ld) in enumerate(views):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d")
        for n, m in parts.items():
            if only is not None and n not in only:
                continue
            base = np.array([0.55, 0.6, 0.7]) if n == "stand" else np.array(colour_of(n)) / 255
            add(ax, m, base, ld)
        ax.set_xlim(-130, 130); ax.set_ylim(-80, 180); ax.set_zlim(0, 260)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az); ax.axis("off")
        ax.set_title(title)
    fig.tight_layout()
    fig.savefig(CHECK / "stand_3d.png", dpi=90)
    plt.close(fig)


def summary():
    print(f"cage outside      {CAGE_W:.1f} x {CAGE_H:.1f} x {CAGE_D:.1f} mm (w x h x depth); inside {IN_W:.0f} x {IN_H:.0f}, "
          f"bees {BEE_D:.1f} mm deep (cell tops -> glass), {Y_GLASS - Y_FOUND:.1f} mm back wall -> glass")
    print(f"glass to order    {GLASS_W:.1f} x {GLASS_L:.1f} x {GLASS_T:.1f} mm  (x 4, + spares)")
    print(f"foundation        {IN_W - 2 * FOUND_CLR:.1f} x {IN_H - 2 * FOUND_CLR:.1f} x {FOUND_T:.1f} mm + ribs pressing {RIB_PRESS} mm")
    print(f"stand             {STAND_W:.1f} x {FRONT_FOOT - BACK_FOOT:.1f} x {STAND_TOP:.1f} mm (w x depth x h); cages at "
          f"x = ±{CX:.1f}; bottom row z = {Z_LOW:.0f}, top row z = {Z_HIGH:.0f} and {-Y_HIGH:.0f} mm further back")
    print(f"glass front face  bottom row {M5_Y[1] - GLASS_FRONT_Y:.1f} mm, top row {M5_Y[1] - GLASS_FRONT_Y - Y_HIGH:.1f} mm behind the stand's front M5 hole "
          f"(measure the camera distance from that hole)")
    print()


if __name__ == "__main__":
    args = sys.argv[1:]
    summary()
    export_parts([a for a in args if a != "check"] or None)
    if "check" in args:
        print()
        sys.exit(0 if check() else 1)
