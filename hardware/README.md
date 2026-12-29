# Bee cages and stand

Four white cages, each holding **exactly 10 marked workers** and up to **3 queen cells**, held in one
stand, two rows so a single camera can film all four at once. This folder covers what is being built now:
**the cages and the stand**. The camera and light come later (see the end of this page).

- **What to print:** [`cages/stl/`](cages/stl/), made by [`cages/cages.py`](cages/cages.py).
- **Fit check:** [`cages/check/`](cages/check/): every part assembled together and tested (see below).
- **What to buy:** [SHOPPING_LIST.md](SHOPPING_LIST.md).
- **Pictures:** [`images/`](images/), below.
- **3D page:** [`viewer.html`](viewer.html). Download it and double-click (GitHub only shows its code). Turn the rig,
  pull it apart, take a cage out, cut it open, measure it, see what the camera sees, and test a glass size.

| The rig | Exploded |
|---|---|
| ![The stand with 4 cages](images/rig_assembled.jpg) | ![One cage lifted out and taken apart](images/rig_exploded.jpg) |
| **One cage, taken apart** | **The stand alone** |
| ![Glass, foundation, cage, queen-cell holder and caps, feeders](images/cage_exploded.jpg) | ![The empty stand](images/stand.jpg) |
| **With camera and light (later stage)** | **From the side** |
| ![Camera behind the light panel, looking at the 4 cages](images/system.jpg) | ![The lit panel, the rail and the stand](images/system_side.jpg) |

These photo-like pictures are illustrations: an image model drew them from the exact CAD renders in
[`images/cad/`](images/cad/) (made by [`cages/render.py`](cages/render.py)). For real sizes and shapes trust the
CAD renders, the STLs and the fit check. Each cage has one queen cell (blue holder, middle hole) and caps on the
other two holes; the three clear feeder tubes behind it hold candy, water and sugar water.

![Fit check: front view, side section, horizontal section](cages/check/assembly.png)

![The stand, alone and with the 4 cages (seen from behind)](cages/check/stand_3d.png)

### What is in this folder

```
hardware/
├── README.md, SHOPPING_LIST.md
├── viewer.html      the rig in 3D, works offline (made by cages/viewer.py)
├── images/          pictures of the rig (*.jpg illustrations; cad/*.png exact renders)
├── cages/
│   ├── cages.py     all the parts + the fit check   (python hardware/cages/cages.py check)
│   ├── render.py    the CAD pictures in images/cad/ (python hardware/cages/render.py)
│   ├── viewer.py    makes ../viewer.html from the CAD   (python hardware/cages/viewer.py); page: viewer/
│   ├── stl/         what to print
│   └── check/       fit-check report, pictures and the whole assembly (STL / GLB)
└── local/           your own working files (Bambu projects, PDFs, orders): git-ignored, never published
```

## One cage

| | Size |
|---|---|
| Outside | **110 × 100 × 27 mm** (width × height × depth) |
| Room for the bees | 100 × 90 mm, **15 mm deep** from the cell tops to the glass (18 mm from the back wall) |
| Glass to order | **104.5 × 96 × 2 mm**, cut **+0 / −0.5 mm**, 4 + spares (not printed). Measure a printed cage first: 105 mm between the groove bottoms, 97.5 mm from the bottom groove to the cage top, 3 mm groove. Type what you measure into the [3D page](viewer.html), "Glass size" |
| Glass route | **3 mm** wide, like the cages already in use: 2 mm glass + 1 mm play |

- **White PETG body**, printed back-wall-down, no supports.
- **3 feeder holes, Ø 10.5 mm**, in the back wall, low (centres 10 mm above the floor, at −30 / 0 / +30 mm):
  candy, water, pollen. They stay open.
- **3 queen-cell holes, Ø 13 mm**, in the top wall, above the same three positions. The queen-cell
  holder (the blue cup with a disc and a small peg) drops in from above; its disc rests on the top and sticks
  out about 8 mm.
- **Glass cover slides in from the top**: down through a 3 mm slot in the top wall into grooves in the left,
  right and bottom walls. Its top edge ends **flush with the top of the cage**. The front is open at the top,
  so you push the glass up with a thumb on its face.
- **The queen-cell holders and caps lock the glass.** In a cage this shallow their discs (22 mm and 18 mm)
  reach over the glass slot and rest across the glass edge. So: **glass in first, then the holders/caps; to
  open, take the holders/caps out first, then slide the glass up.** The check tests both.
- **Comb foundation** (`foundation.stl`, printed separately): a 99.7 × 89.7 mm sheet, 1 mm thick, with
  worker-sized hexagonal cells, **5.0 mm inside** (flat to flat, as measured on real foundation; 5.5 mm centre to
  centre), whose walls stand **2 mm** above it (0.5 mm thick), 3 mm in total. Change `CELL_IN`, `CELL_H` or
  `CELL_WALL` for other cells. (The first print had 4.6 mm cells; reprint only the foundation, the cage is unchanged.) It lies against the inside of the back wall and
  goes in and out through the front when the glass is off. Its 3 holes line up with the feeder holes, so
  feeder tubes go through it. The sheet is whole: the queen cells hang just in front of it.
  - **It is a press fit, so it can't fall forward.** The sheet has only 0.15 mm of gap to the walls, and
    14 small round ribs (Ø 1.6 mm) on its edges (3 on each side, 4 on the bottom and 4 on the top) stick out
    0.3 mm, so each presses 0.15 mm into the wall. Push it in flat with your thumbs until it touches the back wall:
    the ribs squash a little and grip. Tapered rib ends help it start; to take it out, lever it at a feeder hole.
  - Too tight: set `RIB_PRESS` to 0.05–0.1. Still loose: 0.25. Then reprint only the foundation; the cage
    doesn't change.
  - **Its 3 holes are exactly the cage's feeder holes: Ø 10.5 mm, same centres.** The ribs keep the sheet
    centred, so the holes line up; the check measures both from the parts and compares them.
- **Queen-cell caps** (`qc_cap.stl`): close any queen-cell hole you don't use. 3 per cage. A flat plug that
  sticks out only 1.6 mm; a small groove under one edge of its rim lets you lift it out with a screwdriver tip.
  **Press fit:** the first caps (a plain 12.6 mm stem) were loose, so the stem is now 12.7 mm with **6 small
  ribs** that press **0.3 mm** into the 13 mm hole (they reach Ø 13.6). The ribs are tapered at the bottom so
  the cap starts in easily. Too tight: set `CAP_PRESS` to 0.2.
- **Vents**: 23 horizontal slits per side, 1.8 mm high (bees can't pass), with 1.8 mm bars between them, over
  the whole height of both side walls. The stand's posts have windows beside them.
- **2 round sockets** (Ø 10.3 × 2.2 mm) in the back of the cage, at the upper corners: made for the first
  rack's pegs. The new stand doesn't use them; they stay because the cages are already printed.

### How shallow it can be: the queen cells decide

The cage is made **as shallow as the queen-cell holders allow**, so bees can't turn over inside:

- Each queen cell hangs **1 mm in front of the foundation cells** (the sheet stays whole) and **1 mm behind
  the glass**. With the 13 mm holes that gives **15 mm from the cell tops to the glass** (18 mm from the back
  wall).
- The holders' 22 mm discs are wider than the bee room, so they cover the glass slot: that is why the glass
  has to come out after them (above). Letting the glass out with holders in place would need about 20 mm of
  bee room (the first design).
- The discs still fit on the top of the cage, 3.5 mm from its back edge.

**Measure your holders** (tube and disc) and the length of a hanging queen cell, then set `QC_D`,
`QC_FLANGE_D` and `QC_CELL_LEN` in `cages.py` and run it again. The depth follows automatically
(`QC_COMB_GAP` and `QC_GLASS_GAP` set the 1 mm gaps).

## The stand

`stand.stl`, **249 × 175 × 222 mm**, one print, no supports. It replaces the first design's rack + stand: the
rack hid the cages in closed pockets, so you couldn't reach the glass, and a cage couldn't come out with its
feeders in (they went through the rack's back wall).

**The top row stands 32 mm behind the bottom row, so nothing is above any cage.** That one change makes
everything else simple:

- **Drop in, lift out.** Each cage has its own **channel**: on each side a solid post, a **back flange** behind the
  cage's back corner (the back stop, full height) and a **front flange** in front of its front corner (only the
  lowest 45 mm, beside the window). The cage stands on two **ledges**. To put a cage in, hold it above its place
  and lower it: the bevelled tops of the flanges lead it in. To take it out: **lift it 46 mm, then pull it
  forward.** No springs, no catches, nothing thin.
- **It sits tight.** 6 small vertical ribs per cage on the flanges press **0.15 mm** into the cage front-to-back,
  so it doesn't rattle. Moved 0.5 mm forward, back, sideways or down, or tipped, it hits the stand: it can only
  lift straight up.
- **Everything stays reachable with the cages in place, on all 4 cages:**
  - **queen-cell holders** lift straight out (with their 30 mm cells) and drop back in;
  - **the glass** slides straight up and out;
  - **feeders** are pushed in and out from behind (nothing of the stand is behind the feeder holes; the bottom
    row's feeders reach under the top row);
  - **a cage comes out with its feeders and holders still in** (tested with tubes sticking out 40 mm behind).
- **Camera:** nothing of the stand is in front of the 4 windows. The top windows start 9 mm above the bottom
  cages' queen-cell holders, so the holders don't hide them. The top row is 32 mm further from the camera: well
  inside the lens's depth of focus (about ±50 mm at f/5.6); the software sets each cage's mm scale separately.
- **Air:** the posts have a window beside every cage's vents, so 100 % of the vent area faces open air.
- **Strong:** 3 solid posts (8, 12 and 8 mm thick) as deep as both rows (72 mm front to back), stiffened
  sideways by the flanges, on a frame of beams, with open triangles to the front and back of the base on the
  outer posts. About 170–230 g of PETG (3 walls, 15 % infill).
- **On a table:** it tips only past ~44°. Four shallow recesses underneath take 10 mm stick-on rubber feet.
- **On a rail (for the camera, later):** underneath is a groove that fits a **2020 aluminium profile** running
  towards the camera, with **2 countersunk M5 holes** for screws into T-nuts. Reference: the front face of the
  glass is **30.5 mm (bottom row) and 62.5 mm (top row) behind the stand's front M5 hole**.

**Feeder plugs** (`feed_plug.stl`, 12): close any feeder hole you don't use, from behind. Like the caps: a
Ø 10.2 mm stem with **6 ribs pressing 0.3 mm** into the hole, long enough to fill the back wall and the
foundation (it stops 0.5 mm short of the cell tops), a thin 16 mm flange and a small pry groove. Too tight:
`PLUG_PRESS` 0.2.

Order of work with a cage: foundation in; glass down from the top; bees in (through a queen-cell hole, or
with the glass part-way up); queen-cell holders and caps in; lower the cage into its channel; push the feeders
(or plugs) in from behind. All of this can also be done with the cage already in the stand.

## The fit check

```bash
pip install manifold3d trimesh numpy scipy matplotlib
python hardware/cages/cages.py check
```

This writes every STL, builds the **whole assembly** (the stand and 4 cages, each with its foundation, 3 caps
and 3 rough feeder tubes; the glass is left out of the assembly because it isn't printed, but the check still
tests it), and tests it:

- every STL file, read back from disk, is one closed solid (nothing loose or floating) and fits the P2S bed
  (256 × 256 × 256 mm);
- **the stand prints without supports:** at every overhang it measures how far each point is from material
  below it, and fails anything over 10.5 mm (half of a 21 mm bridge). The cage and foundation are
  already printed and stay exactly as printed (`ALREADY_PRINTED` in `cages.py`); for them it only notes what to
  improve in a future reprint;
- **no two of the 33 parts overlap** (the ribs on the foundation and the caps are counted as squashed, as when fitted);
- the holes in the cage and the foundation are **exactly the same size, on the same centres** (measured from the parts);
- all 12 feeder holes are open in a straight line (a 10.45 mm tube) from behind the stand, through the cage and the
  foundation, into the bees;
- the queen-cell holders fit their holes, miss the foundation and the glass, the glass slides up and out once they are
  removed, and **with them in place the glass is held down**;
- the glass fits its grooves; the foundation is a press fit (only its ribs touch the walls, 0.15 mm deep), its feeder holes are exactly the cage's (same diameter, same centres), and it goes in and out through the front;
- the feeder plugs press-fit the feeder holes (only their ribs touch);
- **every cage comes out (lift 46 mm, then forward) with 3 queen cells on top and its 3 feeders still in**, past
  the stand and the other 3 cages;
- **each cage is held in its own channel:** moved 0.5 mm forward, back, sideways or down, or tipped 2°, it hits
  the stand; only the grip ribs touch it, 0.15 mm deep;
- nothing of the stand is in front of the 4 windows (camera view), and the side vents face open air;
- **on all 4 cages, in the stand, the queen-cell holders and the glass lift straight out**;
- the stand is stable on a table.

Results: [`check/check_report.txt`](cages/check/check_report.txt), the picture above, and the whole assembly as
[`check/assembly.stl`](cages/check/assembly.stl) (opens in GitHub's 3D viewer and in Bambu Studio) and
[`check/assembly.glb`](cages/check/assembly.glb) (in colour). If you change any number in `cages.py`, run the
check again; it ends with `ALL CHECKS PASSED` or names what doesn't fit.

## Printing (Bambu Lab P2S, PETG)

| Part | Qty | Colour | How |
|---|---|---|---|
| `cage` | 4 (+1 spare) | white | back wall on the bed (as exported); 0.2 mm layers, 4 walls, 20 % infill; no supports |
| `foundation` | 4 (+1) | white or natural | flat, cells up (as exported); 0.12 mm layers so the cell walls come out clean |
| `qc_cap` | 12 | white | flat top on the bed, stem up (as exported); no supports |
| `feed_plug` | 12 | white | flange on the bed, stem up (as exported); no supports |
| `stand` | 1 | any | as exported (base down, posts up); 3 walls, 15 % infill; no supports |

PETG, not PLA: PLA softens in a warm bee room. The stand prints standing up: posts and flanges are vertical,
every overhang is 45° or a short bridge (the longest is the 20 mm rail groove).

**Test before printing all of them:** print one cage, one foundation and one cap. Check the glass slides
freely, the holder and the feeder tubes fit their holes, and the cap is snug. Then measure and correct
`GLASS_T`, `QC_FLANGE_D`, `FEED_D` or `CAP_STEM_D` in `cages.py` if needed, and run the check again.

## Later: camera and light (not being built now)

The plan stays as before: one colour industrial camera (Hikrobot MV-CS050-10UC, 5 MP) with a 12 mm lens about
42 cm in front of the glass. That gives about 8 px/mm, so a 2–3 mm paint dot is 16–24 pixels wide. Add
constant LED light (CRI ≥ 90) with cross-polarisation against glass reflections, and software that crops the
4 cages live into 4 videos and analyses them while the run goes on. The camera will mount on the same 2020
profile as the stand. The camera and light parts will be designed when that stage starts.

A first sketch of the whole system, drawn from the ordered parts ([`images/cad/system.png`](images/cad/system.png),
[`system_side.png`](images/cad/system_side.png)): camera and lens on a short 2020 post, looking through the Ø 60 mm
hole of the 300 × 300 mm opal panel (COB strip in a shallow box behind it, polariser sheet on its face, polariser
disc on the lens). Two things it shows: with the lens at the height of the windows' middle the panel reaches
34 mm below the stand's base, so **the rail needs feet (about 40 mm)** and **the panel needs a 23 mm notch** at
the bottom for the rail to pass through (cut it with the hole).

![The whole system: stand and cages, light panel, camera on the rail](images/system.jpg)
