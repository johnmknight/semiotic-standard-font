"""
build_base_mono.py
Convert the colored Cobb originals (louh/semiotic-standard, CC BY 4.0) into
single-path monochrome glyph SVGs for the font.

Source: docs/reference/louh-semiotic-standard/NNN.NAME.svg
Output: svg/mono/base/ss-{slug}.svg  (one nonzero-winding compound path)
        svg/mono/base/manifest.json  (slug -> codepoint, source file)

How the colors become one color:
  * The white backing plate (first path) is dropped.
  * Every other colored layer is ink, merged with a boolean union.
  * A few icons stack one color directly on another with no white gap, which
    would merge into a blob. Per icon, a listed color is either dropped (it was
    only a backing that filled holes in the layer above, see DROP) or knocked
    out of the ink (see KNOCKOUT).
  * 029A differs from 029 only by color (green vs grey inner square), so in
    one color its inner square is drawn as an outline to keep the two apart
    (see OUTLINE).
  * skia-pathops simplifies the result, so holes wind opposite to outlines.
    That stays correct under the font's nonzero rule even after the Y flip in
    svgicons2svgfont, which reverses every subpath equally.

Codepoints follow docs/WEBFONT-SPEC.md: base NNN -> U+E000+NNN,
letter variants (020A-C, 029A) -> U+E020 onward.
"""
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pathops
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "reference" / "louh-semiotic-standard"
OUT = ROOT / "svg" / "mono" / "base"
NS = "{http://www.w3.org/2000/svg}"

# number, slug, codepoint
ICONS = [
    ("000", "blank", 0xE000),
    ("001", "pressurised-area", 0xE001),
    ("002", "pressurised-gravity", 0xE002),
    ("003", "gravity-absent", 0xE003),
    ("004", "cryogenic-vault", 0xE004),
    ("005", "airlock", 0xE005),
    ("006", "bulkhead-door", 0xE006),
    ("007", "non-pressurised-beyond", 0xE007),
    ("008", "pressure-suit-locker", 0xE008),
    ("009", "photonic-system", 0xE009),
    ("010", "laser", 0xE00A),
    ("011", "astronic-system", 0xE00B),
    ("012", "hazard-warning", 0xE00C),
    ("013", "gravity-suit-required", 0xE00D),
    ("014", "no-pressure-gravity-suit", 0xE00E),
    ("015", "exhaust", 0xE00F),
    ("016", "radiation-shielded", 0xE010),
    ("017", "radiation-hazard", 0xE011),
    ("018", "high-radioactivity", 0xE012),
    ("019", "refrigeration", 0xE013),
    ("020", "direction-up", 0xE014),
    ("021", "life-support", 0xE015),
    ("022", "galley", 0xE016),
    ("023", "coffee", 0xE017),
    ("024", "bridge", 0xE018),
    ("025", "autodoc", 0xE019),
    ("026", "maintenance", 0xE01A),
    ("027", "ladderway", 0xE01B),
    ("028", "intercom", 0xE01C),
    ("029", "storage-non-organic", 0xE01D),
    ("030", "computer-terminal", 0xE01E),
    ("020A", "direction-down", 0xE020),
    ("020B", "direction-right", 0xE021),
    ("020C", "direction-left", 0xE022),
    ("029A", "storage-organic", 0xE023),
]

# Colors that only back up holes in the layer drawn over them: ignore.
DROP = {
    "017": {"black"},            # black plate behind the bar + dot cut in the yellow field
}
# Colors drawn directly against another color: subtract them from the ink.
KNOCKOUT = {
    "018": {"rgb(255,170,0)"},   # yellow side triangles touching the black ones
}
# Rects of this color become outlines of this width (source units, x10 in output).
OUTLINE = {
    "029A": ("rgb(0,68,17)", 7.5),
}

# Frame bounds in the source canvas (100-unit art scaled x10, shifted y+30).
VIEWBOX = (50, 50, 900, 950)


def parse_matrix(s):
    if not s:
        return (1, 0, 0, 1, 0, 0)
    m = re.match(r"matrix\(([^)]*)\)", s.strip())
    if not m:
        raise ValueError(f"unsupported transform: {s}")
    vals = [float(v) for v in re.split(r"[ ,]+", m.group(1).strip())]
    return tuple(vals)


def compose(a, b):
    """Return a*b for affine 6-tuples (apply b first, then a)."""
    a0, a1, a2, a3, a4, a5 = a
    b0, b1, b2, b3, b4, b5 = b
    return (
        a0 * b0 + a2 * b1,
        a1 * b0 + a3 * b1,
        a0 * b2 + a2 * b3,
        a1 * b2 + a3 * b3,
        a0 * b4 + a2 * b5 + a4,
        a1 * b4 + a3 * b5 + a5,
    )


def fill_of(el):
    style = el.get("style", "")
    m = re.search(r"fill:([^;]+)", style)
    color = m.group(1).strip() if m else el.get("fill", "black")
    return color.replace(" ", "")


def rect_d(x, y, w, h):
    return f"M{x},{y}L{x + w},{y}L{x + w},{y + h}L{x},{y + h}Z"


def circle_d(cx, cy, r):
    k = 0.5522847498 * r  # cubic Bezier quarter-circle constant
    return (
        f"M{cx + r},{cy}"
        f"C{cx + r},{cy + k} {cx + k},{cy + r} {cx},{cy + r}"
        f"C{cx - k},{cy + r} {cx - r},{cy + k} {cx - r},{cy}"
        f"C{cx - r},{cy - k} {cx - k},{cy - r} {cx},{cy - r}"
        f"C{cx + k},{cy - r} {cx + r},{cy - k} {cx + r},{cy}Z"
    )


def collect(el, tf, out, outline=None):
    tf = compose(tf, parse_matrix(el.get("transform")))
    tag = el.tag[len(NS):] if el.tag.startswith(NS) else el.tag
    a = lambda k: float(el.get(k, 0))
    if tag == "path":
        out.append((fill_of(el), el.get("d"), tf))
    elif tag == "rect":
        if el.get("rx") or el.get("ry"):
            raise ValueError("rounded rect not supported")
        x, y, w, h = a("x"), a("y"), a("width"), a("height")
        d = rect_d(x, y, w, h)
        if outline and fill_of(el) == outline[0]:
            t = outline[1]  # reversed inner rect cuts the hole
            d += f"M{x + t},{y + t}L{x + t},{y + h - t}L{x + w - t},{y + h - t}L{x + w - t},{y + t}Z"
        out.append((fill_of(el), d, tf))
    elif tag == "circle":
        out.append((fill_of(el), circle_d(a("cx"), a("cy"), a("r")), tf))
    elif tag not in ("svg", "g"):
        raise ValueError(f"unsupported element <{tag}>")
    for child in el:
        collect(child, tf, out, outline)


def to_skpath(d, tf):
    p = pathops.Path()
    pen = TransformPen(p.getPen(), tf)
    parse_path(d, pen)
    return p


def union(paths):
    result = pathops.Path()
    for p in paths:
        result = pathops.op(result, p, pathops.PathOp.UNION)
    return result


def svg_d(path):
    parts = []
    for verb, pts in path.segments:
        if verb == "moveTo":
            parts.append("M%s" % fmt(pts[0]))
        elif verb == "lineTo":
            parts.append("L%s" % fmt(pts[0]))
        elif verb == "qCurveTo":
            parts.append("Q%s %s" % (fmt(pts[0]), fmt(pts[1])))
        elif verb == "curveTo":
            parts.append("C%s %s %s" % tuple(fmt(p) for p in pts))
        elif verb == "closePath":
            parts.append("Z")
        elif verb == "endPath":
            pass
        else:
            raise ValueError(verb)
    return "".join(parts)


def fmt(pt):
    return "%s,%s" % tuple(("%.2f" % v).rstrip("0").rstrip(".") for v in pt)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for num, slug, cp in ICONS:
        src = next(SRC.glob(f"{num}.*.svg"))
        root = ET.parse(src).getroot()
        layers = []
        collect(root, (1, 0, 0, 1, 0, 0), layers, OUTLINE.get(num))
        assert layers[0][0] == "white", src.name
        layers = [l for l in layers[1:] if l[0] not in DROP.get(num, set())]
        assert all(c != "white" for c, _, _ in layers), src.name
        knock = KNOCKOUT.get(num, set())
        ink = union(to_skpath(d, tf) for c, d, tf in layers if c not in knock)
        if knock:
            holes = union(to_skpath(d, tf) for c, d, tf in layers if c in knock)
            ink = pathops.op(ink, holes, pathops.PathOp.DIFFERENCE)
        ink = pathops.simplify(ink, fix_winding=True)
        name = f"ss-{slug}"
        vb = " ".join(str(v) for v in VIEWBOX)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">'
            f'<path d="{svg_d(ink)}"/></svg>\n'
        )
        (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
        manifest[name] = {"codepoint": cp, "source": src.name, "cobb": num}
        print(f"{name:32s} U+{cp:04X}  <- {src.name}")
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n{len(manifest)} base glyphs -> {OUT}")


if __name__ == "__main__":
    main()
