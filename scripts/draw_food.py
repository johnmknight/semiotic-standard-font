"""
draw_food.py
Draws the 16 Food & Dining glyphs, framed and ready for the font.

Output: svg/mono/extended/ss-{name}.svg (one nonzero-winding path each)

Same drawing rules, field and Cobb frame as the icon packs: see draw_packs.py.
This replaces the traced versions made by step1_extract.py .. step6_fix_winding.py.
"""
import pathops
from fontTools.pens.transformPen import TransformPen

from build_pack_mono import ART_DX, ART_DY, ART_SCALE, ROOT, VIEWBOX, frame_path, svg_d
from draw_packs import (CUT, FINE, add, clip, cut, disc, drop, ellipse, flame, grow, line,
                        path, place, poly, rect, skull, snowflake, triangle)

OUT = ROOT / "svg" / "mono" / "extended"


# --- shared parts ---------------------------------------------------------

def flip(shape, about=50):
    """Mirror left to right."""
    out = pathops.Path()
    shape.draw(TransformPen(out.getPen(), (-1, 0, 0, 1, 2 * about, 0)))
    return out


def leaf(x0, y0, x1, y1, belly):
    """Pointed leaf between two tips; belly is how far each side bows out."""
    dx, dy = x1 - x0, y1 - y0
    n = (dx * dx + dy * dy) ** 0.5
    nx, ny = -dy / n * belly * 4 / 3, dx / n * belly * 4 / 3
    a, b = (x0 + dx * .25, y0 + dy * .25), (x0 + dx * .75, y0 + dy * .75)
    return path(f"M{x0},{y0}C{a[0] + nx},{a[1] + ny} {b[0] + nx},{b[1] + ny} {x1},{y1}"
                f"C{b[0] - nx},{b[1] - ny} {a[0] - nx},{a[1] - ny} {x0},{y0}Z")


def fork():
    """Fork, 26 wide and 88 tall, centred on x = 50."""
    return add(*(rect(x, 6, x + 5.5, 32) for x in (37, 47.25, 57.5)),
               rect(37, 29, 63, 44, (0, 0, 11, 11)), rect(45, 40, 55, 94, (0, 0, 5, 5)))


def knife():
    return add(path("M43,6C55,10 59,26 59,54L43,54Z"), rect(43, 50, 54, 94, (0, 0, 5, 5)))


def pouch():
    """Sealed ration pouch: crimped bands top and bottom."""
    body = path("M18,24L82,24C79,40 79,60 82,76L18,76C21,60 21,40 18,24Z")
    return add(rect(14, 6, 86, 18, 2), body, rect(14, 82, 86, 94, 2))


# --- icons ----------------------------------------------------------------

def alcohol():
    bottle = add(rect(18, 6, 34, 14, 2), rect(20, 12, 32, 36),
                 path("M20,30C20,40 10,42 10,54L10,90C10,92 12,94 14,94L38,94C40,94 42,92 42,90"
                      "L42,54C42,42 32,40 32,30Z"))
    glass = add(path("M54,36L90,36L90,48C90,62 82,68 72,68C62,68 54,62 54,48Z"),
                rect(68.5, 64, 75.5, 90), rect(56, 87, 88, 94))
    return add(cut(bottle, rect(10, 60, 42, 78)), rect(16, 65, 36, 73),
               cut(glass, rect(60, 36, 84, 44)))


def allergen_warning():
    # A peanut in its shell.
    peanut = path("M50,38C58,38 63,44 63,51C63,56 60,58 60,62C60,66 65,69 65,75"
                  "C65,83 58,89 50,89C42,89 35,83 35,75C35,69 40,66 40,62"
                  "C40,58 37,56 37,51C37,44 42,38 50,38Z")
    ridges = [rect(x, y, x + 3, y + 8, 1.5) for x, y in ((43.5, 46), (53.5, 46), (48.5, 58),
                                                          (42.5, 71), (54.5, 71))]
    return cut(triangle(), place(cut(peanut, *ridges), 0, -1, 0.9, 42, about=(50, 63)))


def beverage_dispenser():
    machine = add(rect(8, 6, 34, 94), rect(8, 6, 92, 30, (4, 4, 0, 0)), rect(8, 84, 92, 94),
                  rect(56, 28, 70, 38))
    cup = poly((45, 52), (81, 52), (76, 79), (50, 79))
    return add(cut(machine, disc(21, 18, 5)), cup, rect(60.5, 41, 65.5, 49))


def contaminated():
    # The poisoned apple: fresh_produce() with the GHS skull set into it.
    mark = place(skull(), 0, 11, 0.76)
    return add(cut(fresh_produce(), grow(mark, 4)), mark)


def emergency_rations():
    return cut(pouch(), rect(44, 31, 56, 69), rect(31, 44, 69, 56))


def food_heating():
    pot = add(rect(44, 6, 56, 14, 2), rect(20, 12, 80, 21, (6, 6, 0, 0)),
              rect(18, 26, 82, 60, (0, 0, 10, 10)), rect(6, 31, 94, 40, 3))
    flames = [place(flame(), x - 50, 30, 0.32) for x in (24, 50, 76)]
    return add(pot, *flames)


def fresh_produce():
    half = path("M50,34C42,27 30,25 21,31C9,39 8,58 16,74C23,88 34,97 43,93C46,91.5 48,91 50,91Z")
    stem = line("M50,40C50,24 52,18 57,12", FINE)
    return add(half, flip(half), stem, leaf(58, 25, 84, 8, 7))


def frozen_goods():
    carton = cut(rect(8, 6, 92, 94, 5), rect(8, 22, 92, 27))
    return cut(carton, place(snowflake(9, 44, 15, 26), 0, 10.5, 0.62))


def grain():
    pairs = []
    for y in (32, 49, 66):
        kernel = leaf(53.5, y + 9, 74, y - 13, 7)
        pairs += [kernel, flip(kernel)]
    return add(leaf(50, 28, 50, 4, 7.5), *pairs, rect(47, 72, 53, 95))


def hydroponic():
    big = leaf(50, 40, 88, 10, 11)
    shoot = add(big, flip(big), rect(46, 34, 54, 58))
    roots = add(line("M50,52L50,84", CUT), line("M50,60L32,82", CUT), line("M50,60L68,82", CUT))
    return add(shoot, cut(rect(8, 54, 92, 94, (0, 0, 8, 8)), roots))


def organic_waste():
    body = cut(poly((18, 30), (82, 30), (76, 94), (24, 94)), leaf(35, 79, 65, 41, 11.5))
    vein = line("M33,82L57,51", CUT)
    return add(body, clip(vein, leaf(35, 79, 65, 41, 11.5)),
               rect(12, 15, 88, 25), rect(38, 6, 62, 20))


def potable_water():
    glint = clip(cut(disc(50, 62, 25), disc(50, 62, 19)), poly((50, 62), (0, 66), (0, 120), (46, 120)))
    return cut(drop(50, 5, 32, 89), glint)


def protein():
    meat = path("M43,66C30,58 22,46 22,32C22,17 34,6 50,6C66,6 78,17 78,32C78,46 70,58 57,66Z")
    bone = add(rect(44, 71, 56, 88), disc(43, 89, 8), disc(57, 89, 8))
    glint = line("M33,34C33,25 39,18 47,17", 6)
    return place(add(cut(meat, glint), bone), 0, 0, 1, 45, about=(50, 51))


def rations():
    small = [place(fork(), -10.5, 0, 0.42), place(knife(), 11, 0, 0.42)]
    return cut(pouch(), *small)


def utensils():
    f = place(fork(), turn=-45)
    k = place(knife(), turn=45)
    return place(add(cut(f, grow(k, 4)), k), 2, 2, 1.08)


def water_filtration():
    dirty = cut(drop(50, 4, 17, 44), disc(44, 32, 3), disc(55, 36, 3), disc(50, 24, 2.7))
    mesh = cut(rect(6, 53, 94, 65), *(rect(x, 53, x + 5, 65) for x in (18, 33, 47.5, 62, 77)))
    return add(dirty, mesh, drop(50, 69, 9, 26))


ICONS = (alcohol, allergen_warning, beverage_dispenser, contaminated, emergency_rations,
         food_heating, fresh_produce, frozen_goods, grain, hydroponic, organic_waste,
         potable_water, protein, rations, utensils, water_filtration)


def main():
    frame = frame_path()
    view = " ".join(str(v) for v in VIEWBOX)
    for draw in ICONS:
        art = draw()
        x0, y0, x1, y1 = art.bounds
        placed = pathops.Path()
        art.draw(TransformPen(placed.getPen(), (ART_SCALE, 0, 0, ART_SCALE, ART_DX, ART_DY)))
        glyph = pathops.simplify(add(placed, frame), fix_winding=True)
        name = "ss-" + draw.__name__.replace("_", "-")
        (OUT / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}">'
            f'<path d="{svg_d(glyph)}"/></svg>\n', encoding="utf-8")
        flag = "" if min(x0, y0) >= 3.9 and max(x1, y1) <= 96.1 else "  OUTSIDE FIELD"
        print(f"{name:24s} {x0:5.1f} {y0:5.1f} {x1:5.1f} {y1:5.1f}{flag}")


if __name__ == "__main__":
    main()
