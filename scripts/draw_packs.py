"""
draw_packs.py
Draws the master SVGs for icon packs v1 (18) and v2 (20).

Output: docs/reference/semiotic-icons-pack/{v1,v2}/{name}.svg
        (one filled path each, 100x100 viewBox, currentColor)
Next:   scripts/build_pack_mono.py sets each master in a Cobb frame.

The symbols follow the manner of the AIGA / U.S. DOT Symbol Signs (1974, 1979) and
the National Park Service map symbols: solid silhouettes, plain geometry, few heavy
parts, one idea per sign. All shapes are drawn here from scratch; none are copied
from those sets. Two follow the
outline of an official symbol: the high voltage arrow (IEC) and the skull (GHS). The rules:

  Field    100 x 100, artwork inside 6..94, optically centred.
  Mass     Solid shapes first. A line is used only where the thing is a line.
  Weights  HEAVY 12, LINE 10, FINE 7. Nothing thinner than 6 carries meaning,
           except the gaps inside the human figure.
  Cuts     Interior detail is knocked out, CUT = 5 wide or more.
  Angles   0, 45 and 90 degrees; 30 and 60 for triangles and six-fold forms.
  Figure   One human figure (man()), scaled and turned, never redrawn.
"""
import math
from pathlib import Path

import pathops
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

OUT = Path(__file__).resolve().parent.parent / "docs/reference/semiotic-icons-pack"
HEAVY, LINE, FINE, CUT = 12, 10, 7, 5
K = 0.5522847498


# --- geometry -------------------------------------------------------------

def path(d):
    p = pathops.Path()
    parse_path(d, p.getPen())
    return p


def add(*shapes):
    out = pathops.Path()
    for s in shapes:
        out = pathops.op(out, s, pathops.PathOp.UNION)
    return out


def cut(shape, *holes):
    return pathops.op(shape, add(*holes), pathops.PathOp.DIFFERENCE)


def clip(a, b):
    return pathops.op(a, b, pathops.PathOp.INTERSECTION)


def rect(x0, y0, x1, y1, r=0):
    """Rectangle by corners. r is one radius or (tl, tr, br, bl)."""
    a, b, c, d = r if isinstance(r, tuple) else (r,) * 4
    q = 1 - K
    return path(
        f"M{x0 + a},{y0}L{x1 - b},{y0}C{x1 - b * q},{y0} {x1},{y0 + b * q} {x1},{y0 + b}"
        f"L{x1},{y1 - c}C{x1},{y1 - c * q} {x1 - c * q},{y1} {x1 - c},{y1}"
        f"L{x0 + d},{y1}C{x0 + d * q},{y1} {x0},{y1 - d * q} {x0},{y1 - d}"
        f"L{x0},{y0 + a}C{x0},{y0 + a * q} {x0 + a * q},{y0} {x0 + a},{y0}Z")


def ellipse(cx, cy, rx, ry):
    return path(
        f"M{cx + rx},{cy}C{cx + rx},{cy + K * ry} {cx + K * rx},{cy + ry} {cx},{cy + ry}"
        f"C{cx - K * rx},{cy + ry} {cx - rx},{cy + K * ry} {cx - rx},{cy}"
        f"C{cx - rx},{cy - K * ry} {cx - K * rx},{cy - ry} {cx},{cy - ry}"
        f"C{cx + K * rx},{cy - ry} {cx + rx},{cy - K * ry} {cx + rx},{cy}Z")


def disc(cx, cy, r):
    return ellipse(cx, cy, r, r)


def ring(cx, cy, outer, inner):
    return cut(disc(cx, cy, outer), disc(cx, cy, inner))


def poly(*pts):
    return path("M" + "L".join(f"{x},{y}" for x, y in pts) + "Z")


def line(d, w=LINE, round_cap=False, round_join=False):
    p = path(d)
    p.stroke(w, pathops.LineCap.ROUND_CAP if round_cap else pathops.LineCap.BUTT_CAP,
             pathops.LineJoin.ROUND_JOIN if round_join else pathops.LineJoin.MITER_JOIN, 6)
    p.convertConicsToQuads()
    return p


def grow(shape, by):
    """The shape plus a margin, for cutting an even gap around it."""
    s = pathops.Path(shape)
    s.stroke(by * 2, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 6)
    s.convertConicsToQuads()
    return add(shape, s)


def place(shape, dx=0, dy=0, scale=1, turn=0, about=(50, 50)):
    """Scale and rotate about a point (degrees, clockwise), then move."""
    c, s = math.cos(math.radians(turn)) * scale, math.sin(math.radians(turn)) * scale
    ax, ay = about
    out = pathops.Path()
    shape.draw(TransformPen(out.getPen(), (
        c, s, -s, c, ax - c * ax + s * ay + dx, ay - s * ax - c * ay + dy)))
    return out


def spin(shape, n, about=(50, 50)):
    return add(*(place(shape, turn=360 / n * i, about=about) for i in range(n)))


# --- shared parts ---------------------------------------------------------

def man(cx, top, height):
    """Standing figure, 40 x 100 before scaling."""
    fig = add(
        disc(20, 8.5, 8.5),
        rect(0, 20, 40, 34, (9, 9, 0, 0)),
        rect(0, 28, 7.6, 59, (0, 0, 3.8, 3.8)),
        rect(32.4, 28, 40, 59, (0, 0, 3.8, 3.8)),
        rect(11, 28, 29, 60),
        rect(11, 58, 18.4, 100, (0, 0, 3.7, 3.7)),
        rect(21.6, 58, 29, 100, (0, 0, 3.7, 3.7)))
    k = height / 100
    return place(fig, cx - 20 * k, top, k, about=(0, 0))


def arrow_up():
    """45-degree arrow, stem and arms of equal weight, ends cut square."""
    w = 16
    tip = 6 + w / math.sqrt(2)
    return add(line(f"M17,{tip + 33}L50,{tip}L83,{tip + 33}", w),
               rect(50 - w / 2, tip, 50 + w / 2, 94))


def lift_arrow(x):
    """Solid arrow for the two gravity signs."""
    return add(rect(x - 7, 36, x + 7, 74), poly((x - 20, 40), (x + 20, 40), (x, 10)))


def triangle():
    """Warning plate: equilateral, corners just broken."""
    t = poly((50, 14), (90, 83), (10, 83))
    return add(t, line("M50,14L90,83L10,83Z", 8, round_join=True))


def bolt():
    return poly((60, 6), (22, 56), (46, 56), (38, 94), (78, 40), (53, 40))


def flame():
    return path("M54,6C58,24 82,36 82,62C82,81 68,94 50,94C32,94 18,81 18,63"
                "C18,50 25,41 32,32C33,40 36,45 41,47C39,31 43,16 54,6Z")


def drop(cx, top, r, height):
    """Pointed top meeting a circle of radius r on its tangents."""
    cy = top + height - r
    a = math.acos(r / (cy - top))
    dx, dy = r * math.sin(a), r * math.cos(a)
    return add(disc(cx, cy, r), poly((cx, top), (cx + dx, cy - dy), (cx - dx, cy - dy)))


def snowflake(w, reach, barb, at):
    s = barb * math.sin(math.radians(60))
    c = barb * math.cos(math.radians(60))
    y = 50 - at
    arm = add(line(f"M50,50L50,{50 - reach}", w),
              line(f"M{50 - s},{y - c}L50,{y}L{50 + s},{y - c}", w))
    return spin(arm, 6)


def skull_parts():
    """GHS skull, filled in: silhouette and cut-outs. The shapes follow the official
    outline drawing and are plotted in its own 1017-unit field."""
    head = path("M513,218C560,218 592,235 620,262L655,293C668,305 669,320 664,338"
                 "C660,358 650,374 638,392C641,405 643,420 641,434C639,456 626,464 604,478"
                 "L604,524C598,562 545,586 513,592C481,586 428,562 422,524L422,478"
                 "C400,464 387,456 385,434C383,420 385,405 388,392C376,374 366,358 362,338"
                 "C357,320 358,305 371,293L406,262C434,235 466,218 513,218Z")
    eye = path("M545,386L605,386C614,390 614,402 607,413C597,431 590,443 573,443"
               "C551,443 533,420 533,403C533,393 538,388 545,386Z")
    mirrored = pathops.Path()
    eye.draw(TransformPen(mirrored.getPen(), (-1, 0, 0, 1, 1026, 0)))
    nose = path("M513,444C522,444 529,451 533,463C538,478 547,482 547,491C547,500 538,503 527,502"
                "L499,502C488,503 479,500 479,491C479,482 488,478 493,463C497,451 504,444 513,444Z")
    jaw = line("M400,461L450,488C458,494 459,500 459,512C463,530 488,542 513,542"
               "C538,542 563,530 567,512C567,500 568,494 576,488L626,461", 20)
    return head, (eye, mirrored, nose, jaw)


def skull():
    """The skull alone, about 54 wide, centred in the field."""
    head, holes = skull_parts()
    return place(cut(head, *holes), 50 - 513, 50 - 405, 0.1755, about=(513, 405))


# --- pack v1 --------------------------------------------------------------

def airlock():
    door = add(rect(20, 6, 88, 94, 34), rect(10, 27, 28, 39), rect(10, 61, 28, 73))
    wheel = add(ring(54, 50, 26, 18), spin(rect(51, 26, 57, 50), 3, (54, 50)), disc(54, 50, 8))
    return cut(door, wheel)


def atmosphere():
    return add(
        line("M8,36L56,36C64,36 69,31 69,24C69,17 64,12 57,12C51,12 47,15 45,20", LINE),
        line("M8,54L78,54C85,54 89,49 89,43C89,37 85,32 79,32", LINE),
        line("M8,72L62,72C69,72 73,76 73,81C73,87 69,90 63,90C58,90 55,88 53,84", LINE))


def comms():
    handset = add(line("M42,15C16,24 16,76 42,85", 16),
                  rect(30, 6, 49, 32, 2), rect(30, 68, 49, 94, 2))
    wedge = poly((44, 50), (114, -20), (114, 120))
    waves = add(ring(44, 50, 29, 19), ring(44, 50, 49, 39))
    return add(handset, clip(waves, wedge))


def coolant():
    return cut(drop(50, 4, 32, 90),
               place(snowflake(7.5, 34, 12, 18), 0, 12, 0.68))


def docking():
    probe = add(rect(6, 18, 28, 82), poly((28, 34), (40, 34), (56, 45), (56, 55), (40, 66), (28, 66)))
    port = cut(rect(40, 18, 94, 82), grow(probe, 7))
    return add(probe, port)


def electrical():
    return bolt()


def eva():
    helmet = cut(rect(32, 5, 68, 35, 14), rect(39, 13, 61, 27, 6))
    suit = add(rect(21, 39, 79, 54, (10, 10, 0, 0)),
               rect(21, 50, 32, 72, (0, 0, 5, 5)), rect(68, 50, 79, 72, (0, 0, 5, 5)),
               rect(36, 39, 64, 66), rect(36, 62, 47.5, 95), rect(52.5, 62, 64, 95),
               rect(30, 88, 47.5, 95, (3, 0, 0, 0)), rect(52.5, 88, 70, 95, (0, 3, 0, 0)))
    return add(helmet, cut(suit, rect(43, 47, 57, 55)))


def fire():
    inner = path("M51,52C54,61 63,65 63,75C63,83 57,88 50,88C43,88 37,83 37,75C37,66 47,62 51,52Z")
    return cut(flame(), inner)


def food():
    fork = add(rect(18, 6, 24, 34), rect(29.5, 6, 35.5, 34), rect(41, 6, 47, 34),
               rect(18, 30, 47, 46, (0, 0, 12, 12)), rect(27, 40, 38, 94, (0, 0, 5, 5)))
    knife = add(path("M66,6C78,10 82,26 82,54L66,54Z"), rect(66, 50, 77, 94, (0, 0, 5, 5)))
    return add(fork, knife)


def hazard():
    mark = add(poly((44, 33), (56, 33), (53.5, 60), (46.5, 60)), disc(50, 70.5, 5.8))
    return cut(triangle(), mark)


def ladder():
    return add(rect(22, 6, 33, 94), rect(67, 6, 78, 94),
               *(rect(30, y, 70, y + 9) for y in (15, 35.5, 56, 76.5)))


def medbay():
    return add(rect(37, 11, 63, 89), rect(11, 37, 89, 63))


def no_gravity():
    # Counterpart of gravity(): arrow reversed, the same figure off the floor.
    return add(place(man(31, 6, 66), 0, 0, turn=24, about=(31, 39)), rect(6, 84, 94, 94),
               lift_arrow(74))


def oxygen():
    letter = cut(ellipse(36, 44, 30, 36), ellipse(36, 44, 16.5, 23.5))
    two = line("M70,70C70,63 74,60 80,60C86,60 90,63 90,69C90,77 73,82 71,90L94,90", 8)
    return add(letter, two)


def reactor():
    orbit = cut(ellipse(50, 50, 45, 18), ellipse(50, 50, 38.5, 11.5))
    return add(spin(orbit, 3), disc(50, 50, 8))


def stairs():
    steps = poly((6, 94), (6, 84), (35, 84), (35, 71), (54, 71), (54, 58), (74, 58),
                 (74, 45), (94, 45), (94, 94))
    walker = add(disc(47, 11.5, 7.5),
                 line("M44,26L41,42", 14, True),
                 line("M42,43L57,48L57,63.5", 7.5, True, True),
                 line("M40,43L33,60L24,75.5", 7.5, True, True),
                 line("M47,25L55,36L65,37", 6, True, True),
                 line("M40,25L30,33L27,44", 6, True, True))
    return add(cut(steps, grow(walker, 3.5)), walker)


def waste():
    body = cut(poly((18, 30), (82, 30), (76, 94), (24, 94)),
               poly((32, 40), (38, 40), (40, 84), (34.5, 84)), rect(47, 40, 53, 84),
               poly((62, 40), (68, 40), (65.5, 84), (60, 84)))
    return add(body, rect(12, 15, 88, 25), rect(38, 6, 62, 20))


def water():
    tap = add(rect(6, 30, 18, 62), rect(14, 36, 62, 56),
              path("M56,36L64,36C78,36 86,44 86,58L86,64L66,64L66,60C66,57 64,56 61,56L56,56Z"),
              rect(36, 18, 46, 40), rect(22, 8, 60, 19, 3))
    return add(tap, drop(76, 69, 8.5, 25))


# --- pack v2 --------------------------------------------------------------

def biohazard():
    def polar(r, k):
        a = math.radians(-90 + 120 * k)
        return r * math.cos(a), r * math.sin(a)
    horns = add(*(disc(*polar(11, k), 15) for k in range(3)))
    holes = [disc(*polar(15, k), 10.5) for k in range(3)]
    slots = [place(rect(-2, -30, 2, -20), turn=120 * k, about=(0, 0)) for k in range(3)]
    seams = [place(rect(-1, -7, 1, 0), turn=120 * k, about=(0, 0)) for k in range(3)]
    body = cut(horns, disc(0, 0, 3.2), *holes, *slots, *seams)
    inside = add(*(disc(*polar(15, k), 8.6) for k in range(3)))
    band = clip(ring(0, 0, 14.5, 10.6), inside)
    return place(add(body, band), 50, 54.5, 1.75, about=(0, 0))


def cargo():
    h, v = 38, 22           # half width and half height of the lid (30 degrees)
    top = poly((50, 6), (50 + h, 6 + v), (50, 6 + 2 * v), (50 - h, 6 + v))
    left = poly((50 - h, 6 + v), (50, 6 + 2 * v), (50, 94), (50 - h, 94 - v))
    right = poly((50 + h, 6 + v), (50, 6 + 2 * v), (50, 94), (50 + h, 94 - v))
    seams = line(f"M{50 - h},{6 + v}L50,{6 + 2 * v}L{50 + h},{6 + v}M50,{6 + 2 * v}L50,96", CUT)
    tape = poly((64, 14.1), (74, 19.9), (36, 41.9), (26, 36.1))
    return cut(add(top, left, right), seams, tape)


def coffee():
    mug = add(rect(8, 38, 70, 94, (0, 0, 7, 7)),
              cut(rect(60, 45, 94, 82, 8), rect(66, 55, 84, 72, 2)))
    steam = [line(f"M{x + 4},31L{x - 4},23L{x + 4},15L{x - 4},7", FINE) for x in (21, 39, 57)]
    return add(mug, *steam)


def crew_quarters():
    return add(rect(6, 22, 17, 86), rect(6, 62, 94, 74), rect(83, 62, 94, 86),
               disc(31, 46, 10), rect(46, 36, 94, 57, (12, 12, 0, 0)))


def cryogenics():
    return snowflake(8.5, 44, 14, 26)


def direction_up():
    return arrow_up()


def direction_right():
    return place(arrow_up(), turn=90)


def direction_down():
    return place(arrow_up(), turn=180)


def direction_left():
    return place(arrow_up(), turn=270)


def engineering():
    tooth = poly((41, 20), (43.5, 6), (56.5, 6), (59, 20))
    return cut(add(disc(50, 50, 33), spin(tooth, 8)), disc(50, 50, 14))


def explosive():
    # A casing bursting open: blast wedges cut it and throw fragments clear.
    c = (40, 60)

    def ray(angle, r0, r1, half0, half1):
        shape = poly((c[0] - half0, c[1] - r0), (c[0] + half0, c[1] - r0),
                     (c[0] + half1, c[1] - r1), (c[0] - half1, c[1] - r1))
        return place(shape, turn=angle, about=c)
    casing = cut(disc(*c, 34), *(ray(a, 8, 40, 0, 8) for a in (5, 45, 85)))
    blast = [ray(a, r0, r1, 1.5, 6) for a, r0, r1 in ((5, 26, 52), (45, 26, 66), (85, 26, 52))]
    shards = [ray(a, 44, 58, 5, 3) for a in (25, 65)]
    return add(casing, *blast, *shards)


def flammable():
    # ISO 7010 W021: a flame standing on a line.
    return cut(triangle(), place(flame(), 0, 0.5, 0.47), rect(31, 74.5, 69, 80))


def fuel():
    pump = cut(rect(10, 6, 60, 86, (7, 7, 0, 0)), rect(20, 17, 50, 40))
    hose = line("M58,54L64,54C69,54 71,57 71,61L71,76C71,89 88,89 88,76L88,36L70,16", 8,
                round_join=True)
    return add(pump, rect(6, 84, 64, 94), hose)


def gravity():
    down = place(lift_arrow(74), turn=180, about=(74, 42))
    return add(man(31, 6, 74), rect(6, 84, 94, 94), down)


def high_voltage():
    # IEC 60417-5036, the arrow of ISO 7010 W012, in the standard's proportions.
    # It is cut 0.5 wider all round so the narrow shaft holds at small sizes.
    flash = poly((48.6, 26.5), (57.1, 26.5), (46.8, 50.4), (61.2, 42.2),
                 (53.2, 71.2), (57.6, 68.8), (49.6, 80.5), (46.9, 66.9),
                 (50.1, 70.9), (52.9, 50.4), (39.5, 57.5))
    return cut(triangle(), grow(flash, 0.5))


def laser():
    rays = spin(rect(35.5, 18, 40.5, 50), 12, (38, 50))
    return add(disc(38, 50, 13), rays, rect(38, 45, 94, 55))


def power():
    gap = rect(37, 0, 63, 46)
    return add(cut(ring(50, 54, 40, 27), gap), rect(43.5, 6, 56.5, 52))


def radiation():
    # Standard trefoil: disc R, blades from 1.5R to 5R, 60 degrees each.
    r = 8.8
    blade = clip(ring(50, 50, 5 * r, 1.5 * r),
                 poly((50, 50), (50 - 57.735, -50), (50 + 57.735, -50)))
    return place(add(disc(50, 50, r), spin(blade, 3)), turn=180, dy=-5)


def reception():
    clerk = add(disc(50, 19, 13), rect(26, 37, 74, 60, (17, 17, 0, 0)))
    return add(clerk, rect(6, 60, 94, 71), rect(13, 76, 87, 94))


def toxic_gas():
    # OSHA/GHS skull and crossbones (acute toxicity).
    head, holes = skull_parts()
    bone = add(line("M300,438L726,618", 50), disc(313, 425, 30), disc(294, 462, 29),
               disc(713, 631, 30), disc(732, 594, 29))
    other = pathops.Path()
    bone.draw(TransformPen(other.getPen(), (-1, 0, 0, 1, 1026, 0)))
    sign = add(cut(head, *holes), cut(add(bone, other), grow(head, 24)))
    return place(sign, 50 - 513, 50 - 440, 0.1755, about=(513, 440))


PACKS = {
    "v1": (airlock, atmosphere, comms, coolant, docking, electrical, eva, fire, food,
           hazard, ladder, medbay, no_gravity, oxygen, reactor, stairs, waste, water),
    "v2": (biohazard, cargo, coffee, crew_quarters, cryogenics, direction_down,
           direction_left, direction_right, direction_up, engineering, explosive,
           flammable, fuel, gravity, high_voltage, laser, power, radiation, reception,
           toxic_gas),
}


def main():
    for pack, icons in PACKS.items():
        for draw in icons:
            shape = pathops.simplify(draw(), fix_winding=True)
            pen = SVGPathPen(None, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
            shape.draw(pen)
            (OUT / pack / f"{draw.__name__}.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" '
                'width="100" height="100">\n'
                f'  <path fill="currentColor" d="{pen.getCommands()}"/>\n</svg>\n',
                encoding="utf-8")
            x0, y0, x1, y1 = shape.bounds
            flag = "" if min(x0, y0) >= 3.9 and max(x1, y1) <= 96.1 else "  OUTSIDE FIELD"
            print(f"{pack}/{draw.__name__:16s} {x0:5.1f} {y0:5.1f} {x1:5.1f} {y1:5.1f}{flag}")


if __name__ == "__main__":
    main()
