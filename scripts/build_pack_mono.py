"""
build_pack_mono.py
Turn the two icon packs (CC BY 4.0, John M. Knight; redrawn as solid symbols by
scripts/draw_packs.py) into framed, filled glyph SVGs for the extended font.

Source: docs/reference/semiotic-icons-pack/v1/*.svg  (18 icons)
        docs/reference/semiotic-icons-pack/v2/*.svg  (20 icons)
Output: svg/mono/pack/ss-{slug}.svg   (one nonzero-winding compound path)
        svg/mono/pack/manifest.json   (slug -> codepoint, source file)

Steps per icon:
  1. Read every shape (line, polyline, polygon, rect with rx, circle, path)
     with its transform. Fills are used as they are; anything stroked is
     outlined the way the SVG asks, using skia-pathops.
  2. Union the pieces into one filled outline.
  3. Scale the 100x100 art into the interior of a Cobb frame. DECISIONS.md
     requires every font glyph to carry the Cobb border; the frame is the
     same ring as the base glyphs (Cobb 001 geometry, 900x950).

Names: the pack's own names, underscores to hyphens. Names that clash with
a Cobb glyph get "-alt" (airlock, coffee, laser, direction-*).
Codepoints: U+E0B0 onward, v1 then v2, alphabetical (spec: reserved range).
"""
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pathops
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "reference" / "semiotic-icons-pack"
BASE_MANIFEST = ROOT / "svg" / "mono" / "base" / "manifest.json"
OUT = ROOT / "svg" / "mono" / "pack"
NS = "{http://www.w3.org/2000/svg}"
START_CP = 0xE0B0

# Cobb frame (same as svg/mono/base): outer ring and its interior knockout.
VIEWBOX = (50, 50, 900, 950)
FRAME_OUTER = (50, 50, 950, 1000, 100)   # x0, y0, x1, y1, corner radius
FRAME_INNER = (150, 150, 850, 900, 50)
# 100-unit art -> frame interior, centred in the 700x750 interior. The art spans
# 6..94, so 6.8x leaves the 50-unit gap Cobb keeps between frame and symbol.
ART_SCALE = 6.8
ART_DX = 150 + (700 - 100 * ART_SCALE) / 2
ART_DY = 150 + (750 - 100 * ART_SCALE) / 2

CAPS = {"butt": pathops.LineCap.BUTT_CAP, "round": pathops.LineCap.ROUND_CAP,
        "square": pathops.LineCap.SQUARE_CAP}
JOINS = {"miter": pathops.LineJoin.MITER_JOIN, "round": pathops.LineJoin.ROUND_JOIN,
         "bevel": pathops.LineJoin.BEVEL_JOIN}

IDENTITY = (1, 0, 0, 1, 0, 0)


def compose(a, b):
    """a*b for affine 6-tuples (apply b first, then a)."""
    a0, a1, a2, a3, a4, a5 = a
    b0, b1, b2, b3, b4, b5 = b
    return (a0 * b0 + a2 * b1, a1 * b0 + a3 * b1, a0 * b2 + a2 * b3,
            a1 * b2 + a3 * b3, a0 * b4 + a2 * b5 + a4, a1 * b4 + a3 * b5 + a5)


def parse_transform(s):
    tf = IDENTITY
    for name, args in re.findall(r"(\w+)\(([^)]*)\)", s or ""):
        v = [float(x) for x in re.split(r"[ ,]+", args.strip())]
        if name == "matrix":
            m = tuple(v)
        elif name == "translate":
            m = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            m = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            r = math.radians(v[0])
            c, s_ = math.cos(r), math.sin(r)
            m = (c, s_, -s_, c, 0, 0)
            if len(v) == 3:
                cx, cy = v[1], v[2]
                m = compose((1, 0, 0, 1, cx, cy), compose(m, (1, 0, 0, 1, -cx, -cy)))
        else:
            raise ValueError(f"unsupported transform {name}")
        tf = compose(tf, m)
    return tf


def rounded_rect_d(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return f"M{x},{y}H{x + w}V{y + h}H{x}Z"
    k = 0.5522847498 * r
    return (f"M{x + r},{y}H{x + w - r}C{x + w - r + k},{y} {x + w},{y + r - k} {x + w},{y + r}"
            f"V{y + h - r}C{x + w},{y + h - r + k} {x + w - r + k},{y + h} {x + w - r},{y + h}"
            f"H{x + r}C{x + r - k},{y + h} {x},{y + h - r + k} {x},{y + h - r}"
            f"V{y + r}C{x},{y + r - k} {x + r - k},{y} {x + r},{y}Z")


def circle_d(cx, cy, r):
    k = 0.5522847498 * r
    return (f"M{cx + r},{cy}C{cx + r},{cy + k} {cx + k},{cy + r} {cx},{cy + r}"
            f"C{cx - k},{cy + r} {cx - r},{cy + k} {cx - r},{cy}"
            f"C{cx - r},{cy - k} {cx - k},{cy - r} {cx},{cy - r}"
            f"C{cx + k},{cy - r} {cx + r},{cy - k} {cx + r},{cy}Z")


def points_d(pts, close):
    nums = [float(n) for n in re.split(r"[ ,]+", pts.strip())]
    xy = list(zip(nums[0::2], nums[1::2]))
    d = "M%s,%s" % xy[0] + "".join("L%s,%s" % p for p in xy[1:])
    return d + ("Z" if close else "")


def shape_d(el):
    tag = el.tag[len(NS):]
    a = lambda k, dflt=0: float(el.get(k, dflt))
    if tag == "path":
        return el.get("d")
    if tag == "line":
        return f"M{a('x1')},{a('y1')}L{a('x2')},{a('y2')}"
    if tag == "polyline":
        return points_d(el.get("points"), close=False)
    if tag == "polygon":
        return points_d(el.get("points"), close=True)
    if tag == "rect":
        return rounded_rect_d(a("x"), a("y"), a("width"), a("height"), a("rx", el.get("ry", 0)))
    if tag == "circle":
        return circle_d(a("cx"), a("cy"), a("r"))
    raise ValueError(f"unsupported element <{tag}>")


def collect(el, tf, style, out):
    tf = compose(tf, parse_transform(el.get("transform")))
    style = dict(style)
    for k in ("fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin"):
        if el.get(k) is not None:
            style[k] = el.get(k)
    tag = el.tag[len(NS):]
    if tag not in ("svg", "g"):
        out.append((shape_d(el), tf, style))
    for child in el:
        collect(child, tf, style, out)


def to_path(d, tf):
    p = pathops.Path()
    parse_path(d, TransformPen(p.getPen(), tf))
    return p


def ink_of(d, tf, style):
    if style.get("stroke", "none") == "none":
        if style.get("fill", "black") == "none":
            return None
        return to_path(d, tf)
    if tf[:4] != (1, 0, 0, 1):
        # Stroke in local space so the width follows the shape's own transform.
        p = to_path(d, IDENTITY)
        stroke(p, style)
        out = pathops.Path()
        p.draw(TransformPen(out.getPen(), tf))
        return out
    p = to_path(d, tf)
    stroke(p, style)
    return p


def stroke(p, style):
    p.stroke(float(style.get("stroke-width", 1)),
             CAPS[style.get("stroke-linecap", "butt")],
             JOINS[style.get("stroke-linejoin", "miter")], 4.0)


def frame_path():
    p = pathops.Path()
    pen = p.getPen()
    x0, y0, x1, y1, r = FRAME_OUTER
    parse_path(rounded_rect_d(x0, y0, x1 - x0, y1 - y0, r), pen)
    outer = p
    q = pathops.Path()
    x0, y0, x1, y1, r = FRAME_INNER
    parse_path(rounded_rect_d(x0, y0, x1 - x0, y1 - y0, r), q.getPen())
    return pathops.op(outer, q, pathops.PathOp.DIFFERENCE)


def svg_d(path):
    # SVGPathPen expands TrueType-style quadratic runs (implied on-curve points)
    # that skia's stroker emits for curved strokes.
    pen = SVGPathPen(None, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
    path.draw(pen)
    return pen.getCommands()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    taken = set(json.loads(BASE_MANIFEST.read_text(encoding="utf-8")))
    art_tf = (ART_SCALE, 0, 0, ART_SCALE, ART_DX, ART_DY)
    frame = frame_path()
    manifest = {}
    cp = START_CP
    for pack in ("v1", "v2"):
        for src in sorted((SRC / pack).glob("*.svg")):
            name = "ss-" + src.stem.replace("_", "-")
            if name in taken or name in manifest:
                name += "-alt"
            layers = []
            collect(ET.parse(src).getroot(), art_tf, {}, layers)
            ink = pathops.Path()
            for d, tf, style in layers:
                piece = ink_of(d, tf, style)
                if piece is not None:
                    ink = pathops.op(ink, piece, pathops.PathOp.UNION)
            ink = pathops.op(ink, frame, pathops.PathOp.UNION)
            ink = pathops.simplify(ink, fix_winding=True)
            vb = " ".join(str(v) for v in VIEWBOX)
            (OUT / f"{name}.svg").write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">'
                f'<path d="{svg_d(ink)}"/></svg>\n', encoding="utf-8")
            manifest[name] = {"codepoint": cp, "source": f"{pack}/{src.name}"}
            print(f"{name:26s} U+{cp:04X}  <- {pack}/{src.name}")
            cp += 1
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n{len(manifest)} pack glyphs -> {OUT}")


if __name__ == "__main__":
    main()
