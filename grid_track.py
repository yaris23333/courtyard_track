"""网格场地，默认单图，GRID_TRACK=compare 对照原三图。单位 mm。"""

import os
from math import atan2, degrees, hypot, sqrt

import build123d as bd
from cad import model

from grid_layout import make_region_glyphs, site_grid

WIDTH = 13755
NAVY = "#12354A"
WALL = 50
EXIT_DX = sqrt(1500**2 - 1150**2)
EXIT_X = 10255 - EXIT_DX
SLOPE = 900 / 1600
MITER = (hypot(1, SLOPE) - 1) / SLOPE
LOW_X = 5200 - 1625 * MITER
NOSE_X = LOW_X - 960

# 两端朝内的围挡沿底边连接，中间保留连续的加速段。
INNER = [
    (6200, 5680), (1800, 5680), (1800, 1580), (12000, 1580), (12000, 4720), (9950, 4720),
]
# 中间横板从维修区左侧立板引出，右端低于左端。
CROSS = [(8155, 3150), (10220, 3150)]
STEM = [(8155, 6275), (8155, 3150)]
PERIMETER = [
    (25, 25), (13730, 25), (13730, 6275), (8130, 6275),
    (8130, 7375), (7730, 7375), (7730, 7725),
    (550, 7725), (550, 7315), (25, 7315), (25, 25),
]

# 斜边仅用于岛的轮廓，直板全部沿网格轴向放置。
ISLANDS = [
    [(1825, 1605), (2730, 1605), (1825, 2510)],
    [(1825, 5655), (1825, 4840), (2690, 5655)],
    [(5340, 5655), (5670, 5420), (6050, 5420), (6225, 5655)],
    [(3655, 3500), (4050, 3500), (4500, 3630), (4050, 3920), (3655, 3920)],
]


def layer(shapes, name, color, z):
    faces = [face for shape in shapes for face in shape.faces()]
    group = bd.Pos(Z=z) * bd.Compound(faces)
    group.label = name
    group.color = color
    return group


def stroke(a, b, width, extension=0):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    mid = bd.Pos((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return mid * bd.Rot(Z=degrees(atan2(dy, dx))) * bd.Rectangle(length + 2 * extension, width)


def rails(points):
    # 每段在接头处向两端各搭接半个板厚。
    return [stroke(a, b, WALL, WALL / 2) for a, b in zip(points, points[1:])]


def apex_marks(with_islands, technical=False):
    # 平面色带与板边平行，独立于实际围挡。
    runs = [
        ((12065, 1740), (12065, 2380)),
        ((10620, 4785), (9980, 4785)),
        ((9550, 3215), (10190, 3215)),
        ((4330, 3565), (3690, 3565)),
        ((5520, 5745), (6160, 5745)),
        ((1735, 2470), (1735, 1830)),
    ]
    if technical:
        runs = [
            ((11945, 3985), (11945, 4625)),
            ((10920, 4690), (10280, 4690)),
            ((10255, 4520), (10255 + 575, 4520 - 0.5 * EXIT_DX)),
            ((EXIT_X, 3360), (EXIT_X - 640, 3360)),
            ((NOSE_X + 440, 4340), (NOSE_X + 40, 4040)),
            ((5640, 6140), (6280, 6140)),
            ((LOW_X + 30, 2850), (LOW_X + 590, 2535)),
            ((5680, 5960), (6180, 5678.75)),
            ((1810, 2765), (1810, 2125)),
        ]
    elif with_islands:
        runs[3] = ((4290, 3460), (3650, 3460))
    return mark_layers(runs)


def mark_layers(runs):
    colors = [[], []]
    for a, b in runs:
        step_x, step_y = (b[0] - a[0]) / 4, (b[1] - a[1]) / 4
        points = [(a[0] + i * step_x, a[1] + i * step_y) for i in range(5)]
        for i, (start, end) in enumerate(zip(points, points[1:])):
            colors[i % 2].append(stroke(start, end, 80))
    return [layer(colors[0], "弯道内缘标记 · 红", "#D63935", 7),
            layer(colors[1], "弯道内缘标记 · 白", "#FFFFFF", 7)]


def arrow_layer(positions):
    symbol = bd.Polygon((-245, -45), (30, -45), (30, -145), (255, 0),
                        (30, 145), (30, 45), (-245, 45), align=None)
    return layer([bd.Pos(x, y) * bd.Rot(Z=angle) * symbol for x, y, angle in positions],
                 "行驶方向", "#115890", 8)


def arrows(technical=False):
    positions = [
        (2500, 890, 0), (6770, 840, 0), (10800, 805, 0),
        (12860, 3080, 90), (11190, 5490, 180), (9040, 4740, -90),
        (9980, 3890, 0), (11110, 3150, -90), (9060, 2370, 180),
        (7150, 2640, 180), (5400, 2670, 180), (2820, 3880, 90),
        (4790, 4660, 0), (7070, 5570, 90), (5720, 6850, 180),
        (2550, 6860, 180), (910, 4160, -90),
    ]
    if technical:
        positions = [
            (6770, 950, 0), (12805, 3450, 90), (9850, 5450, 180),
            (10420, 3490, -40), (10200, 2390, 180), (5750, 3160, 151),
            (2700, 4030, 90), (4460, 5250, 0), (7205, 5510, 90),
            (5720, 6900, 180), (910, 4160, -90),
        ]
    return arrow_layer(positions)


def number_layers():
    # 赛段从底边向东依次编号。区域编号独立，末项是小目标的引线落点。
    sections = [
        (4700, 950), (12730, 1100), (12800, 2330), (12750, 5350),
        (10930, 5410), (9355, 5250), (11100, 2700), (8320, 2650),
        (4870, 3420), (2790, 3100), (2740, 4700), (5200, 5100),
        (6880, 4430), (7020, 6330), (4060, 6880), (1030, 6550),
        (910, 3020), (1140, 980),
    ]
    areas = [
        (9110, 7040), None,  # A02 已并入赛道，保留空号。
        (2800, 2420, (2120, 2180)), (2890, 5540, (2110, 5770)),
        (4610, 2220), (4860, 5680, (5800, 6020)),
        (3580, 4710, (3800, 4250)), (1080, 7480, (260, 7570)),
        (7190, 7480, (7955, 7600)),
        (11380, 4200),
    ]
    layers = []
    for prefix, title, points, bg, fg in [
        ("S", "赛段", sections, "#FFFFFF", "#133A75"),
        ("A", "区域", areas, "#84204E", "#FFFFFF"),
    ]:
        names = tuple(f"{prefix}{i:02d}" for i, point in enumerate(points, 1) if point)
        badges, letters, leaders = [], [], []
        for (x, y, *target), glyph in zip(filter(None, points), make_region_glyphs(names, 300)):
            if target:
                leaders.append(stroke((x, y), target[0], 26))
            badges.append(bd.Pos(x, y) * bd.Rectangle(620, 330))
            center = glyph.bounding_box().center()
            letters.append(bd.Pos(x - center.X, y - center.Y) * glyph)
        if leaders:
            layers.append(layer(leaders, title + "引线", bg, 9))
        layers.append(layer(badges, title + "编号底色", bg, 10))
        layers.append(layer(letters, title + "编号", fg, 11))
    return layers


def plan(name, with_islands, technical=False):
    grid = bd.Pos(-210, -140) * site_grid()
    title = make_region_glyphs((name,), 390)[0]
    center = title.bounding_box().center()
    caption = bd.Pos(WIDTH / 2 - center.X, -550 - center.Y) * title
    inner = INNER
    middle = [stroke((3655, 3630), (8155, 3630), WALL)]
    connections = rails(CROSS) + rails(STEM)
    islands = ISLANDS
    if technical:
        inner = [(6280, 6075), (1875, 6075), (1875, 1875), (11880, 1875),
                 (11880, 4625), (10280, 4625)]
        # 共用两条斜接缝，避免板端突出到相邻车道。
        m = 25 * MITER
        left = ((5200 - m, 4400), (5200 + m, 4450))
        right = ((6800 - m, 3500), (6800 + m, 3550))
        middle = [
            bd.Polygon((3675, 4400), *left, (3675, 4450), align=None),
            bd.Polygon(left[0], *right, left[1], align=None),
            bd.Polygon(right[0], (8455, 3500), (8455, 3550), right[1], align=None),
        ]
        # 上段保留 S14 开口，下段与 A10 同向移动。
        connections = rails([(8130, 6275), (8130, 5625), (8430, 5625),
                             (8430, 3425), (EXIT_X - 25, 3425)])
        # A06 的斜面按中隔板法向偏移，左侧两角按 45° 斜边留净宽。
        top_x = 5200 + 1625 * MITER
        top_y = 6050 - SLOPE * (6200 - top_x)
        corner_offset = 1800 * sqrt(2)
        low_leg = 3900 - corner_offset
        high_leg = 3300 - corner_offset
        islands = [
            [(1900, 1900), (1900 + low_leg, 1900), (1900, 1900 + low_leg)],
            [(1900, 6050), (1900, 6050 - high_leg), (1900 + high_leg, 6050)],
            [(LOW_X - 1200, 1900), (LOW_X, 2800), (LOW_X + 1600, 1900)],
            [(top_x, 6050), (6200, top_y), (6305, top_y), (6305, 6050)],
            [(3500, 4200), (NOSE_X, 4080), (NOSE_X + 320 / .75, 4400), (3700, 4400), (3500, 4350)],
            # A10 斜边垂直于右下开口的端头连线。
            [(10255, 4600), (11855, 4600), (11855, 3500), (10255 + 1100 * 1150 / EXIT_DX, 3500)],
        ]
    parts = [
        grid, layer(rails(PERIMETER), "外围直板", NAVY, 5),
        layer(rails(inner), "内围挡", NAVY, 6),
        layer([*middle, *connections], "接边围挡", NAVY, 6),
    ]
    if with_islands:
        blocks = [bd.Polygon(*points, align=None) for points in islands]
        parts.append(layer(blocks, "分隔岛", "#126D63", 6.5))
    parts.extend([*apex_marks(with_islands, technical), arrows(technical), layer([caption], "方案名称", NAVY, 8)])
    if technical:
        parts.extend(number_layers())
    return bd.Compound(children=parts, label=name)


def wide_plan():
    # 维修区下方改为纵向绕行。两条立板之间留 1750 mm。
    name = "直板围挡 · 2 米主直道"
    perimeter = [
        (25, 25), (13730, 25), (13730, 6275), (8130, 6275),
        (8130, 7375), (7730, 7375), (7730, 7625),
        (550, 7625), (550, 7315), (25, 7315), (25, 25),
    ]
    inner = [
        (6350, 5775), (1875, 5775), (1875, 2075),
        (11880, 2075), (11880, 4550),
    ]
    # 两条接边板之间封闭的区域在赛道外，供维修区前方留空。
    outer = [(8130, 6275), (8130, 3925), (10080, 3925), (10080, 6275)]
    middle = [(3650, 3925), (8130, 3925)]
    positions = [
        (2450, 1050, 0), (6900, 1050, 0), (10700, 1050, 0),
        (12805, 3450, 90), (11880, 5410, 180), (10980, 4070, -90),
        (9590, 3000, 180), (6500, 3000, 180), (2760, 3925, 90),
        (4850, 4850, 0), (7240, 5700, 90), (5300, 6700, 180),
        (2420, 6700, 180), (950, 3940, -90),
    ]
    marks = [
        ((11945, 3910), (11945, 4550)),
        ((10015, 3860), (9375, 3860)),
        ((4290, 3860), (3650, 3860)),
        ((5710, 5840), (6350, 5840)),
        ((1810, 2720), (1810, 2080)),
    ]
    title = make_region_glyphs((name,), 390)[0]
    center = title.bounding_box().center()
    caption = bd.Pos(WIDTH / 2 - center.X, -550 - center.Y) * title
    return bd.Compound(children=[
        bd.Pos(-210, -140) * site_grid(),
        layer(rails(perimeter), "外围直板", NAVY, 5),
        layer(rails(inner), "内围挡", NAVY, 6),
        layer(rails(outer) + rails(middle), "接边围挡", NAVY, 6),
        *mark_layers(marks), arrow_layer(positions), layer([caption], "方案名称", NAVY, 8),
    ], label=name)


@model
def grid_track():
    islands = plan("岛式布局", True)
    barriers = bd.Pos(WIDTH + 2000, 0) * plan("直板围挡布局", False)
    wide = bd.Pos(2 * (WIDTH + 2000), 0) * wide_plan()
    return bd.Compound(children=[islands, barriers, wide], label="网格赛道")


@model
def technical_track():
    return plan("错位 S 弯 · 偏心折返", True, technical=True)


if __name__ == "__main__":
    if os.getenv("GRID_TRACK") == "compare":
        grid_track()
    else:
        technical_track()
