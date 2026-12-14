"""横竖混排备选。坐标以场地左下角为原点，单位 mm。"""

import build123d as bd
from cad import model

from grid_layout import make_region_glyphs, upper_corner_regions

# 每行对应一张原毯。坐标依次为左、右、下、上。
PIECES = [
    (    0,  1200,    0, 1200),
    (    0,  1200, 1200, 2960),
    (    0,  1200, 2960, 5380),
    (    0,  1200, 5380, 7800),
    ( 1200,  3355,    0, 1200),
    ( 1200,  3355, 1200, 2400),
    ( 1200,  3355, 2400, 3600),
    ( 1200,  3355, 3600, 4800),
    ( 1200,  3355, 4800, 6000),
    ( 1200,  2155, 6000, 7800),
    ( 2155,  3355, 6000, 7800),
    ( 3355,  5755,    0, 1200),
    ( 3355,  4555, 1200, 2960),
    ( 3355,  4555, 2960, 5380),
    ( 3355,  4555, 5380, 7800),
    ( 4555,  5755, 1200, 2960),
    ( 4555,  5755, 2960, 5380),
    ( 4555,  5755, 5380, 7800),
    ( 5755,  8155,    0, 1200),
    ( 5755,  6955, 1200, 2960),
    ( 5755,  6955, 2960, 5380),
    ( 5755,  6955, 5380, 7800),
    ( 6955,  8155, 1200, 2960),
    ( 6955,  8155, 2960, 5380),
    ( 6955,  8155, 5380, 7800),
    ( 8155,  9355,    0, 1460),
    ( 8155,  9355, 1460, 3880),
    ( 8155,  9355, 3880, 6300),
    ( 9355, 10555,    0, 1460),
    ( 9355, 10555, 1460, 3880),
    ( 9355, 10555, 3880, 6300),
    (10555, 11755,    0, 1460),
    (10555, 11755, 1460, 3880),
    (10555, 11755, 3880, 6300),
    (11755, 13755,    0, 1200),
    (11755, 13755, 1200, 2400),
    (11755, 13755, 2400, 3600),
    (11755, 13755, 3600, 4800),
    (11755, 12555, 4800, 6300),
    (12555, 13755, 4800, 6300),
]

# 两处障碍出现在铺片毛坯的上角。
NOTCHES = {4: (525, 460), 25: (400, 400)}


def tile_outline(number, width, height, inset=0):
    left, right, bottom, top = inset, width - inset, inset, height - inset
    if number == 4:
        notch_w, notch_h = NOTCHES[number]
        step = height - notch_h - inset
        corner = notch_w + inset
        return [(left, bottom), (right, bottom), (right, top),
                (corner, top), (corner, step), (left, step)]
    if number == 25:
        notch_w, notch_h = NOTCHES[number]
        step = height - notch_h - inset
        corner = width - notch_w - inset
        return [(left, bottom), (right, bottom), (right, step),
                (corner, step), (corner, top), (left, top)]
    return [(left, bottom), (right, bottom), (right, top), (left, top)]


@model
def carpet_mixed():
    left, bottom, width, height = 210, 140, 13755, 7800
    tiles, joints, captions = [], [], []
    labels = make_region_glyphs(tuple(str(i) for i in range(1, len(PIECES) + 1)), 240)
    for i, ((x0, x1, y0, y1), glyph) in enumerate(zip(PIECES, labels), 1):
        w, h = x1 - x0, y1 - y0
        anchor = bd.Pos(left + x0, bottom + y0)
        tile = anchor * bd.Polygon(*tile_outline(i, w, h), align=None)
        inner = anchor * bd.Polygon(*tile_outline(i, w, h, 8), align=None)
        tile.label = f"{i:02d} | {w} × {h} mm"
        tile.color = "#B2D9CA" if h <= 1200 else "#EFC788"
        tiles.append(tile)
        joints.extend((bd.Pos(Z=1) * (tile - inner)).faces())

        center = glyph.bounding_box().center()
        caption = anchor * bd.Pos(w / 2 - center.X, h / 2 - center.Y, 2) * glyph
        captions.extend(caption.faces())

    seams = bd.Compound(joints, label="拼缝")
    seams.color = "#315260"
    numbers = bd.Compound(captions, label="编号")
    numbers.color = "#102E3C"
    return bd.Compound(children=[
        *tiles, seams, numbers, *upper_corner_regions(left, left + width, bottom + height)
    ], label="横竖混排备选")


if __name__ == "__main__":
    carpet_mixed()
