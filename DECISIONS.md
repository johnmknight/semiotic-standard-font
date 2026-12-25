# Semiotic Standard Font — Design Decisions

## Glyph Composition (Decided Feb 2025)

**Final font glyphs MUST include the Cobb border(s).**

The SVG conversion pipeline (`trace_v2.py`) extracts **symbol-only** artwork from the
hand-drawn source PNGs. The Cobb rounded-rectangle frame borders are composed
separately — not traced from the source images.

- `trace_v2.py` → isolates and traces the interior symbol pictogram only
- `step5_compose.py` composes the traced symbol into a standardized Cobb frame
- The final font glyph = Cobb frame + traced symbol (combined compound path)

## Tracer Choice: OpenCV over vtracer (Decided Feb 2026)

**Use OpenCV `findContours` + `approxPolyDP` for tracing, not vtracer.**

vtracer's polygon mode was too aggressive — it lost body width and shoulder shape on
simple icons like the bottle. OpenCV contour tracing with per-icon epsilon tuning gives
superior fidelity.

- Default epsilon: **1.3** (most icons)
- Exceptions at **1.1**: alcohol, emergency_rations, frozen_goods, rations
- Script: `scripts/trace_all.py` (batch), `scripts/cv_trace.py` (single/comparison)

## Crop Pipeline: Color-based Red Band Detection (Decided Feb 2026)

**Use the COLOR source image to detect Cobb frame boundaries, not grayscale brightness.**

The Cobb frame always contains a dark-red band (R>70, G<40, B<40) regardless of
interior color. Grayscale approaches failed on dark-background icons (frozen_goods,
hydroponic, etc).

Algorithm: find the innermost red band on each edge, then add INSET=15px to clear the
remaining white band + inner black ring. Script: `scripts/step1_extract.py`.

## Frame Geometry: Tight Outer Margin (Decided Feb 2026)

**The outer border ring must sit tight to the canvas edge (~10u margin on a 1000u canvas).**

Early versions used OUTER_X=50 (5% margin), which left too much dead black space outside
the ring. Pixel analysis of source PNGs showed the true outer margin is only 4–8px on a
228–240px source (≈8–35u at 1000u scale). Corrected to OUTER_X=10.

Ring thickness (outer edge to interior knockout) is ~80u, matching the bold visual weight
of the Cobb originals.

## Frame Geometry: Double Border Icons (Decided Feb 2026)

**Two icons use a double concentric border: `allergen_warning` only.**

Pixel scanning of all 16 source PNGs for red band count revealed:
- 15 icons: single red band → single border (2 subpaths: outer fill + interior knockout)
- 1 icon: double red band → double border (`allergen_warning`: 4 subpaths)
- `emergency_rations` initially appeared double-bordered but was reverted to single after
  visual review — the second band was a scan artifact.

The double border structure: outer fill → stripe knockout → inner ring fill → interior
knockout. Encoded in `step5_compose.py` as `DOUBLE_BORDER` dict and `DB_RECTS`.

## Per-Icon Corrections Table (Feb 2026)

| Icon | Issue | Fix |
|------|-------|-----|
| `allergen_warning` | Double Cobb border | `DOUBLE_BORDER` set in step5_compose.py |
| `protein` | Trace correct; source orientation confirmed | No flip needed (FLIP_H set is empty) |

## Font Build: Direct Pipeline over svgtofont (Decided Feb 2026)

**Use `build-font-direct.js` (direct svgicons2svgfont → svg2ttf chain), not svgtofont.**

`svgtofont` v4's wrapper layer had two fatal bugs:
1. Its CSS copy-template step crashed with `ERR_INVALID_ARG_TYPE` on Node v24 (non-fatal
   to font files but caused noisy failures)
2. More critically: the SVG font came out empty (0 glyphs) — svgtofont's internal glyph
   embedding silently failed on our compound evenodd paths

Root cause confirmed by testing `svgicons2svgfont` directly — it embedded glyphs correctly.
Solution: bypass svgtofont entirely and call the underlying libraries directly:
`svgicons2svgfont` → `svg2ttf` → `ttf2woff` → `ttf2woff2`, with CSS generated inline.

## Font Winding: SVG evenodd → Font nonzero (Decided Feb 2026)

**Font rasterizers use non-zero winding rule. Our composed SVGs use evenodd. A conversion
step (`step6_fix_winding.py`) is required between compose and font build.**

### Why evenodd fails in fonts

SVG supports `fill-rule="evenodd"` which alternates fill/hole by subpath index. Font
glyph renderers (FreeType, CoreText, DirectWrite) use the **non-zero winding rule** — a
path area is filled if the signed winding count is non-zero. Under non-zero winding, two
CW subpaths both fill; a CCW subpath inside a CW one creates a hole.

### Additional complication: Y-axis flip

`svgicons2svgfont` flips the Y axis when embedding glyphs (SVG Y increases downward;
font coordinate Y increases upward). This flip **reverses all winding directions**:
- CW in SVG → CCW in font coords → rendered as a **hole**
- CCW in SVG → CW in font coords → rendered as **filled**

This is counter-intuitive: to get a FILLED area in the font, the SVG subpath must be CCW.

### Winding rules applied in step6_fix_winding.py

Frame subpaths (first 2 for single border, first 4 for double border):
- Index 0 (outer fill): → CCW in SVG (fills after Y-flip)
- Index 1 (interior knockout): → CW in SVG (hole after Y-flip)
- Index 2 (inner ring fill, double only): → CCW in SVG
- Index 3 (inner interior, double only): → CW in SVG

Symbol subpaths (remainder, from OpenCV trace):
- OpenCV outer contours are CW in SVG Y-down → after Y-flip → CCW in font → **filled** ✓
- OpenCV hole contours are CCW in SVG Y-down → after Y-flip → CW in font → **hole** ✓
- Symbol subpaths are left unchanged — OpenCV's winding is already correct post-flip.

### Failed approaches

1. **Index-parity approach (v1)**: Reversed every odd-indexed subpath. Worked for simple
   icons but broke hydroponic and others where symbol subpaths have their own internal
   holes — the index parity assumed all subpaths nested cleanly, which they don't.

2. **Containment/depth approach (v2)**: Used ray-casting to compute nesting depth per
   subpath. Conceptually correct but broke most icons because all symbol subpaths are
   geometrically inside the outer frame rect (depth≥1), incorrectly marking them as holes.

3. **Frame-vs-symbol split (v3, current)**: Treat frame subpaths and symbol subpaths
   separately. Frame uses explicit CW/CCW assignment by slot. Symbol subpaths are left
   as-is (OpenCV winding is correct after font Y-flip). This correctly handles all 16 icons
   including hydroponic (11 subpaths, symbol has internal holes).

## Pipeline Status (Feb 2026) — COMPLETE for Food & Dining

| Step | Script | Output |
|------|--------|--------|
| 1. Extract + B&W + crop | `step1_extract.py` | `work/{name}_1_source.png` .. `_3_cropped.png` |
| 2. OpenCV trace | `trace_all.py` | `work/{name}_4_traced.svg` |
| 3. Normalize + compose Cobb frame | `step5_compose.py` | `svg/mono/extended/ss-{name}.svg` |
| 4. Fix winding for font | `step6_fix_winding.py` | `svg/mono/extended/ss-{name}.svg` (in-place) |
| 5. Build font | `build-font-direct.js` | `fonts/semiotic-standard.{ttf,woff,woff2,eot,svg}` |

All 16 Food & Dining glyphs shipped to `fonts/`. Unicode map: U+E001–U+E010.

## Extended Font: Cobb Originals Added (Decided Dec 2026)

**A separate font, `semiotic-standard-extended`, carries the 35 Cobb glyphs plus the 16
Food & Dining glyphs. The original `semiotic-standard` font is unchanged.**

- **Source:** louh/semiotic-standard vector SVGs (CC BY 4.0), already in
  `docs/reference/louh-semiotic-standard/`. They are clean vectors, so they are converted
  with boolean path operations (skia-pathops), not traced.
- **Codepoints follow WEBFONT-SPEC.md:** Cobb NNN → U+E000+NNN, letter variants at
  U+E020–E023. The Food & Dining set moves to U+E0A0–E0AF in this font only, because the
  spec gives E001–E01E to the Cobb set and E030–E09F to the Isolation, hexagonal and
  ArtemisOps sets. CSS class names are unchanged, so markup using `.ss-alcohol` etc. works
  with either font.
- **Color → one color:** drop the white backing plate; every other color is ink, unioned.
  Three icons put one color directly against another and need a rule:
  - 017 radiation hazard: the black plate only fills the bar and dot cut in the yellow
    field, so it is dropped; the bar and dot read as cut-outs in a solid field.
  - 018 high radioactivity: the yellow side triangles touch the black ones; yellow is
    knocked out, leaving the black hourglass.
  - 029A organic storage differs from 029 only in color (green vs grey inner square), so
    its inner square is drawn as an outline (75u). This is an addition, not Cobb's.
- **Winding:** pathops `simplify(fix_winding=True)` gives outlines and holes in opposite
  directions, which stays correct under nonzero fill after svgicons2svgfont's Y flip, so
  no step6-style winding pass is needed for this set.
- **Aspect:** Cobb glyphs keep the source frame proportions (900×950), so they are a little
  narrower than the square Food & Dining glyphs.

## Extended Font: Icon Packs Added (Decided Dec 2026)

**The 38 icons from the two Semiotic-inspired packs (`dev/icons`, v1 18 + v2 20) are in
`semiotic-standard-extended` at U+E0B0–E0D5.**

- **Sources copied in** to `docs/reference/semiotic-icons-pack/{v1,v2}` (SVGs + README), so
  the build does not depend on the `dev/icons` folder, which is not under git.
- **Strokes → outlines** (superseded by the redraw below): the packs are stroked line art (width 8, square caps, miter
  joins). skia-pathops `Path.stroke` turns each shape into a filled outline; strokes on
  transformed shapes are made in local space so the width follows the transform.
- **Framed:** per the glyph-composition rule above, each icon is set in the same Cobb
  frame as the base glyphs, the 100-unit art scaled and centred in the frame interior.
- **Names:** pack names with hyphens. Seven clash with Cobb glyphs and get `-alt`:
  airlock, coffee, laser, direction-up/down/left/right.

## Icon Packs Redrawn as Solid Symbols (Decided Dec 2026)

**All 38 pack icons were redrawn in the manner of the AIGA / U.S. DOT Symbol Signs
(1974, 1979) and the National Park Service map symbols. Names, class names and
codepoints are unchanged.**

The first versions were thin outline drawings. Many could not be read without their label,
and they looked weak beside Cobb's solid shapes in the same frame.

- **Source of truth:** `scripts/draw_packs.py`. It writes the pack SVGs, so edit the script
  and not the SVGs. The first versions remain in git history.
- **Drawing rules:** solid silhouettes, one idea per sign, three line weights (12, 10, 7 on
  a 100-unit field), details cut out of the mass, 45° and 30/60° angles, and one standing
  human figure. The rules are listed at the top of the script.
- **Own drawings:** the shapes are drawn from scratch and not copied from either set. Two are exceptions: the
  high voltage arrow and the toxic gas skull follow official symbols (see below).
- **Changed ideas**, where the old picture did not say its name: airlock is a hatch with a
  handwheel, atmosphere is moving air, comms is a handset, docking is a probe and port,
  oxygen is "O₂", water is a tap (a plain drop is already `ss-potable-water`), explosive is
  a bursting casing, toxic gas is a skull and crossbones.
- **Size in the frame:** the art is scaled 6.8× (was 6.4×), which leaves the 50-unit gap Cobb
  keeps between frame and symbol. Park Service symbols fill their plate, and the smaller
  setting lost detail at 16px.
- **Hazards follow OSHA HazCom / GHS conventions** where one exists: explosive bursts instead
  of carrying a lit fuse, and toxic gas is a skull and crossbones, filled in from the outline of the GHS symbol. A gas mask was rejected
  because it tells people to wear one. These icons are not compliant chemical labels: those
  need a black symbol on white in a red diamond frame (29 CFR 1910.1200, Appendix C).
- **Published standards set the idea where one exists:** high voltage is the zigzag arrow of
  ISO 7010 W012 / IEC 60417-5036, in that symbol's own outline (`ss-electrical` keeps the
  plain bolt), flammable is a flame
  on a line (W021), and the radiation trefoil uses the standard 1 : 1.5 : 5 radii. The
  drawings are ours and are not certified safety signs.
- **Warning triangles** are kept for hazard, flammable and high voltage only.
- **Gravity pair:** `ss-gravity` and `ss-no-gravity` share one layout; the arrow reverses and
  the figure leaves the floor. A free-floating figure was rejected because it looked like
  the running man on exit signs.

## Food & Dining Redrawn (Decided Dec 2026)

**The 16 traced Food & Dining glyphs were redrawn with the icon pack rules. Names, class names
and codepoints are unchanged in both fonts.**

Tracing from small bitmaps left straight facets where curves should be, and the square outer
frame did not match the rounded Cobb frame of the other glyphs.

- **Source of truth:** `scripts/draw_food.py`. This supersedes the tracer, crop, frame, double
  border, winding and pipeline decisions above, which stay as a record. The hand-drawn originals
  in `from john/` are untouched.
- **Frame:** the same 900×950 rounded frame as every other glyph, so these are now slightly
  narrower than before (advance 947 instead of 1000).
- **Changed ideas:** allergen warning shows a peanut, because the exclamation mark was the same
  sign as `ss-hazard`; contaminated is an apple with the GHS skull; fresh produce is an apple;
  food heating is a pot on flames; organic waste is the `ss-waste` bin with a leaf; the two
  rations are one pouch, marked with cutlery or a cross.
