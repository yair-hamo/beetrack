"""The rig's website (https://yair-hamo.github.io/beetrack/), made straight from the cages.py geometry.

    python hardware/cages/viewer.py        # writes docs/index.html, which GitHub Pages serves

One self-contained file: open it with a double click, no internet or server needed. The page itself is
viewer/template.html; viewer/three.bundle.js is three.js r170 (MIT, see three.LICENSE) as one classic script and
the font is Familjen Grotesk (OFL). The bees in it are a simple animation, not recorded data.
Run this again after any change in cages.py.
"""
import base64
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cages as C  # noqa: E402
import render as R  # noqa: E402

OUT = HERE.parents[1] / "docs" / "index.html"


def pack(m):
    t = C.to_trimesh(m)
    b = lambda a, k: base64.b64encode(np.asarray(a, k).tobytes()).decode()
    return {"v": b(t.vertices, "<f4"), "i": b(t.faces, "<u4")}


def build():
    holder = dict(R.queen_cell_holder())
    tube_shell, tube_cap, candy = [m for _, m in R.feeder_parts("candy")]
    liquid = R.feeder_parts("water")[2][1]
    geo = {"stand": C.stand(), "cage": C.cage(), "found": C.pressed(C.foundation()), "cap": C.qc_cap(),
           "holder": holder["holder"], "wax": holder["wax"], "tube": tube_shell, "tubecap": tube_cap,
           "candy": candy, "liquid": liquid, "plug": C.feed_plug()}
    system = [{"kind": k, **pack(m)} for k, m in R.camera_and_light()]
    params = {
        "origins": [list(map(float, o)) for o in C.cage_origins()], "qcX": C.QC_X, "qcY": C.QC_YW, "feedX": C.FEED_X,
        "inW": C.IN_W, "groove": C.GROOVE, "routeT": C.GLASS_SLOT, "routeW": C.IN_W + 2 * C.GROOVE,
        "routeH": C.CAGE_H - (C.Z_FLOOR - C.GROOVE), "yGlass": C.Y_GLASS, "zFloor": C.Z_FLOOR, "zRoof": C.Z_ROOF,
        "cageW": C.CAGE_W, "cageH": C.CAGE_H, "cageD": C.CAGE_D, "lip": C.LIP, "topT": C.TOP_T,
        "glassW": C.GLASS_W, "glassH": C.GLASS_L, "glassT": C.GLASS_T, "glassFrontY": C.GLASS_FRONT_Y,
        "lift": C.LIFT, "camDist": R.CAM_DIST, "axisZ": R.AXIS_Z, "tableZ": R.RAIL_Z0 - R.FOOT_H,
        "rowStep": -C.Y_HIGH,
    }
    return {"geo": {k: pack(m) for k, m in geo.items()}, "system": system, "p": params}


if __name__ == "__main__":
    html = (HERE / "viewer" / "template.html").read_text()
    font = (HERE / "viewer" / "familjen-grotesk.woff2").read_bytes()
    html = html.replace("/*FONT*/", base64.b64encode(font).decode())
    html = html.replace("/*THREE*/", (HERE / "viewer" / "three.bundle.js").read_text())
    html = html.replace("/*DATA*/", json.dumps(build(), separators=(",", ":")))
    OUT.write_text(html)
    print(f"wrote {OUT}  ({OUT.stat().st_size / 1e6:.1f} MB)")
