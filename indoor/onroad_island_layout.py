"""室内 onroad · 岛式布局。单位毫米，运行 cad run indoor/onroad_island_layout.py。

当前入口输出场地底面、场地外轮廓、按 1800/2000 mm 内缩的虚线及各段全长标注，
以及七座 D500 定位圆岛（1–5、7、8 号，圆心由虚线端点/边长与既定圆心推导，各带同号文字）和
标准槽形岛（6 号，3900 × 500、端部 R250，左侧直边与 x=1800 虚线共线，顶部与 1 号岛齐平）。
旧的岛式布局定义与参考轮廓常量保留在下方，可随时恢复。

场地轮廓直接取自 indoor/indoor_floor_plan.py 的同一处 site（8 段直线 + 3 段 R300
圆角），按边逐段抄录为 SITE_EDGES，几何与总图里第三张图完全一致（面积核对见 build）。
局部原点在原总图中位于 (61513.863, -7946.994)，这里平移回 0,0 单独出图。
"""

from decimal import Decimal, ROUND_HALF_UP
from math import hypot, sqrt

import build123d as bd
from cad import model
from cad.build123d import closest_points, memo

SITE_AREA_MM2 = 128_524_216.139
SITE_SIZE_MM = (17_050.0, 8_150.0)
# 场地内缩虚线：左右各内缩 1800、主下边与两段局部上边各内缩 2000；短划 200、留空 120。
INSET_SIDE_MM = 1800.0
INSET_TOP_BOTTOM_MM = 2000.0
DASH_LENGTH_MM = 200.0
DASH_GAP_MM = 120.0
DASH_STROKE_MM = 12.0
DASH_Z = 0.2
# 三座定位圆岛：D500（R250），橙色，略高于虚线；圆心由内缩虚线端点/边长推导。
CIRCLE_ISLAND_Z = 0.25
# 圆岛编号：深色字形，放在岛面之上（z 高于橙色圆面）。
CIRCLE_NUMBER_Z = 0.35
CIRCLE_NUMBER_SIZE_MM = 300.0
# 1 号圆岛整体上移 500；6 号槽形岛顶部与 1 号顶部齐平（1 号圆心 + 半径）。
CIRCLE_1_RISE_MM = 500.0
# 连线层：在虚线（0.2）之上、岛面（0.25）之下，实体岛会遮住进岛段。
CONNECTOR_Z = 0.22
ONROAD_DIVIDER_STROKE_MM = 40
DETAIL_STROKE_MM = 14
DETAIL_Z = 0.2
REGION_LABEL_Z = 0.35
REGION_LABEL_FONT_PATH = "/System/Library/Fonts/Hiragino Sans GB.ttc"

# 旋转后场地的外轮廓，逆时针 8 段直线 + 3 段 R300 圆角，首尾相接。
SITE_EDGES = (
    ("L", ((0.0, 8150.0), (0.0, 0.0))),
    ("L", ((0.0, 0.0), (15201.471863, 0.0))),
    ("A", ((15201.471863, 0.0), (15413.603897, 87.867966), (15501.471863, 300.0))),
    ("L", ((15501.471863, 300.0), (15501.471863, 548.528137))),
    ("A", ((15501.471863, 548.528137), (15589.339828, 760.660172), (15801.471863, 848.528137))),
    ("L", ((15801.471863, 848.528137), (16750.0, 848.528137))),
    ("A", ((16750.0, 848.528137), (16962.132034, 936.396103), (17050.0, 1148.528137))),
    ("L", ((17050.0, 1148.528137), (17050.0, 7150.0))),
    ("L", ((17050.0, 7150.0), (7950.0, 7150.0))),
    ("L", ((7950.0, 7150.0), (7950.0, 8150.0))),
    ("L", ((7950.0, 8150.0), (0.0, 8150.0))),
)

# 参考岛布置：1/3/4/5/6/7 用 indoor/indoor_floor_plan.py 的参考控制点，2 号用
# yatabe-island-layout.html 的 planeOutline。归一化坐标（参考场地短边为 1）按统一
# 比例放大、平移进场，保持参考里的编号、轮廓朝向与相对位置。
ONROAD_ISLAND_REFERENCE_OUTLINES = {
    1: (
        (0.493, 0.224), (0.473, 0.197), (0.436, 0.18), (0.389, 0.18),
        (0.338, 0.201), (0.286, 0.247), (0.24, 0.305), (0.206, 0.372),
        (0.184, 0.43), (0.189, 0.462), (0.207, 0.477), (0.229, 0.472),
        (0.246, 0.452), (0.272, 0.406), (0.31, 0.353), (0.359, 0.304),
        (0.415, 0.265), (0.47, 0.242),
    ),
    2: (
        (0.434, 0.759), (0.441, 0.77), (0.425, 0.783), (0.386, 0.789),
        (0.338, 0.778), (0.293, 0.752), (0.249, 0.715), (0.216, 0.675),
        (0.197, 0.638), (0.193, 0.617), (0.208, 0.607), (0.229, 0.613),
        (0.248, 0.637), (0.272, 0.663), (0.307, 0.693), (0.345, 0.718),
        (0.388, 0.741), (0.42, 0.752),
    ),
    3: (
        (0.5488, 0.5723), (0.5401, 0.5732), (0.5307, 0.5708), (0.5209, 0.5655),
        (0.5113, 0.5576), (0.5027, 0.5477), (0.4959, 0.5362), (0.4917, 0.524),
        (0.4907, 0.5117), (0.4933, 0.5001), (0.4994, 0.4899), (0.5084, 0.4819),
        (0.5195, 0.4767), (0.5316, 0.4748), (0.5436, 0.4763), (0.5543, 0.4814),
        (0.5629, 0.4896), (0.569, 0.5003), (0.5724, 0.5128), (0.5732, 0.5261),
        (0.5716, 0.5392), (0.5681, 0.5511), (0.563, 0.5609), (0.5565, 0.5682),
    ),
    4: (
        (1.0972, 0.1974), (1.101, 0.2081), (1.1, 0.2221), (1.0944, 0.239),
        (1.0848, 0.2578), (1.0716, 0.277), (1.0556, 0.2948), (1.0373, 0.3097),
        (1.0178, 0.32), (0.998, 0.3246), (0.9791, 0.3231), (0.9626, 0.3157),
        (0.9499, 0.3033), (0.9422, 0.2873), (0.9405, 0.2693), (0.945, 0.2509),
        (0.9557, 0.2336), (0.9717, 0.2184), (0.9916, 0.2058), (1.0136, 0.1963),
        (1.036, 0.1899), (1.0568, 0.1868), (1.0746, 0.1869), (1.0883, 0.1904),
    ),
    5: (
        (1.0334, 0.5509), (1.0285, 0.5657), (1.0529, 0.5749), (1.0859, 0.5762),
        (1.1292, 0.5696), (1.173, 0.5549), (1.2106, 0.5316), (1.2402, 0.5026),
        (1.2633, 0.4674), (1.2783, 0.4293), (1.2788, 0.4064), (1.2695, 0.401),
        (1.2562, 0.4153), (1.2343, 0.4436), (1.2055, 0.4743), (1.172, 0.502),
        (1.1352, 0.5237), (1.0967, 0.5393), (1.0664, 0.5461), (1.0445, 0.5474),
    ),
    6: (
        (1.451, 0.327), (1.476, 0.282), (1.522, 0.232), (1.58, 0.186),
        (1.651, 0.149), (1.726, 0.125), (1.799, 0.112), (1.867, 0.111),
        (1.927, 0.121), (1.966, 0.143), (1.979, 0.167), (1.969, 0.184),
        (1.945, 0.186), (1.907, 0.178), (1.857, 0.177), (1.795, 0.184),
        (1.731, 0.199), (1.663, 0.22), (1.596, 0.251), (1.538, 0.286),
        (1.493, 0.322), (1.466, 0.346), (1.453, 0.344),
    ),
    7: (
        (1.7436, 0.5072), (1.7441, 0.5207), (1.7398, 0.5338), (1.7308, 0.5454),
        (1.7179, 0.5545), (1.7018, 0.5606), (1.6838, 0.5636), (1.6652, 0.5638),
        (1.6473, 0.5616), (1.6315, 0.5575), (1.6189, 0.552), (1.6102, 0.5452),
        (1.606, 0.5372), (1.6065, 0.5283), (1.6115, 0.5185), (1.6207, 0.5081),
        (1.6334, 0.4978), (1.6488, 0.4884), (1.6658, 0.4808), (1.6834, 0.4761),
        (1.7005, 0.4749), (1.7161, 0.4778), (1.729, 0.4846), (1.7384, 0.4947),
    ),
}

ONROAD_ISLAND_REFERENCE_SCALE_MM = 4500.0
# 本轮定位：1/6 到各自局部上边正好 2000（8150/7150 − 2000），2/8 到下边正好 2000；
# 1/2 左侧 1700、6/8 右侧 1800（都在 1600–1800 内）；3/4/5/7 是内侧岛，只守净距下限。
ONROAD_ISLAND_PLACEMENTS_MM = {
    1: {"left": 1700.0, "top": 6150.0},
    2: {"left": 1700.0, "bottom": 2000.0},
    3: {"left": 3300.0, "bottom": 3400.0},
    4: {"left": 6800.0, "bottom": 4200.0},
    5: {"left": 7900.0, "bottom": 2500.0},
    6: {"right": 15250.0, "top": 5150.0},
    7: {"left": 11080.0, "bottom": 3100.0},
}
# 净距下限：到局部上/下边至少 2000 mm，到左/右墙至少 1600 mm（按真实轮廓量）。
ONROAD_ISLAND_TOP_CLEARANCE_MM = 2000.0
ONROAD_ISLAND_SIDE_CLEARANCE_MM = 1600.0
# 岛间硬门禁：任意两岛平面轮廓最短净距 ≥1200 mm（含中央圆岛，隔板不计）。
ONROAD_ISLAND_MIN_GAP_MM = 1200.0

# 8 号岛：保留圆角直角三角形的形态与尺寸，右侧留 1800、下边留 2000。
ONROAD_ISLAND_8_RIGHT_GAP_MM = 1800
ONROAD_ISLAND_8_BASE_MM = 1100.0 * sqrt(0.5)
ONROAD_ISLAND_8_HEIGHT_MM = 1450.0 * sqrt(0.5)
ONROAD_ISLAND_8_CORNER_RADIUS_MM = 120.0 * sqrt(0.5)
ONROAD_ISLAND_8_BOTTOM_MM = 2000.0

# 中央圆岛：直径 500 mm。先试四座围合岛面心的算术平均 (8383, 3771)，那里离 5 号岛只有
# 589 mm，不满足岛间 1200 mm 门禁；最近的可行圆心是 (9100, 4850)，与最近岛仍有约 1.3 m。
ONROAD_ISLAND_CENTER_MM = (9100.0, 4850.0)
ONROAD_ISLAND_CENTER_DIAMETER_MM = 500.0
ONROAD_ISLAND_CENTER_RADIUS_MM = ONROAD_ISLAND_CENTER_DIAMETER_MM / 2

# 岛编号位置：按新布置人工避让岛面、隔板和净距标注（单位 mm）。
ONROAD_ISLAND_NUMBER_POSITIONS_MM = {
    1: (3300.0, 5700.0),
    2: (3000.0, 2420.0),
    3: (3900.0, 3620.0),
    4: (7800.0, 5060.0),
    5: (9250.0, 2700.0),
    6: (12600.0, 5460.0),
    7: (12000.0, 3300.0),
    8: (14900.0, 1800.0),
}

# 岛到场边净距标注：尺寸线高度、线宽、端点短线、数字大小与避让间距。
DIMENSION_Z = 0.45
DIMENSION_STROKE_MM = 12
DIMENSION_TICK_MM = 200
DIMENSION_TEXT_MM = 220
DIMENSION_TEXT_GAP_MM = 260
DIMENSION_INSET_MM = 10


@model
def onroad_island_layout():
    """当前入口输出场地、外轮廓、内缩虚线、虚线全长标注和三座 D500 定位圆岛。

    旧的岛式布局定义（make_onroad_island_plan、make_clearance_labels 及其常量）保留在下方，
    需要恢复时把这里的返回改回 make_onroad_island_plan(make_site()) 即可。
    """
    site = make_site()
    site.label = "场地"
    site.color = "#e4ebf0"
    boundary = bd.Pos(Z=0.15) * site.outer_wire()
    boundary.label = "场地外轮廓"
    boundary.color = "#263743"
    guides, guide_lengths, anchors = make_inset_guides(site)
    return bd.Compound(
        children=[
            site, boundary, guides, guide_lengths,
            make_circle_islands(anchors), make_slot_island(anchors), make_connectors(anchors),
        ],
        label="室内 onroad · 场地",
    )


def make_site():
    """按 SITE_EDGES 复原旋转后的场地边界，核对面积与外包尺寸。"""
    edges = []
    for kind, points in SITE_EDGES:
        placed = [xyz(point) for point in points]
        edges.append(
            bd.Edge.make_line(*placed) if kind == "L" else bd.Edge.make_three_point_arc(*placed)
        )
    site = bd.Face(bd.Wire(edges))
    assert site.is_valid and not site.inner_wires()
    assert abs(site.area - SITE_AREA_MM2) < 0.01, site.area
    bounds = site.bounding_box()
    assert abs(bounds.size.X - SITE_SIZE_MM[0]) < 0.01 and abs(bounds.size.Y - SITE_SIZE_MM[1]) < 0.01
    return site


def make_dashed_line(start, end, label):
    """用等长短划与等距留空画一条可见虚线（沿用 detail_stroke 的二维描边）。"""
    first = bd.Vector(start[0], start[1], DASH_Z)
    second = bd.Vector(end[0], end[1], DASH_Z)
    direction = (second - first).normalized()
    length = (second - first).length
    parts = []
    offset = 0.0
    while offset < length - 1e-9:
        dash_end = min(offset + DASH_LENGTH_MM, length)
        dash_start_point = first + direction * offset
        dash_end_point = first + direction * dash_end
        parts.append(bd.Edge.make_line(dash_start_point, dash_end_point))
        parts.append(detail_stroke(dash_start_point, dash_end_point, width=DASH_STROKE_MM, z=DASH_Z))
        offset += DASH_LENGTH_MM + DASH_GAP_MM
    return bd.Compound(parts, label=label)


def make_inset_guides(site):
    """场地内缩虚线：左右墙各 1800，主下边与两段局部上边各 2000，按各边有效投影修剪。"""
    horizontal = []
    vertical = []
    for edge in site.outer_wire().edges():
        start, end = edge @ 0, edge @ 1
        if abs(start.Y - end.Y) < 1e-6:
            horizontal.append((start.Y, min(start.X, end.X), max(start.X, end.X)))
        elif abs(start.X - end.X) < 1e-6:
            vertical.append((start.X, min(start.Y, end.Y), max(start.Y, end.Y)))
    left_x, _, _ = min(vertical, key=lambda item: item[0])
    right_x, _, _ = max(vertical, key=lambda item: item[0])
    bottom_y, _, bottom_x1 = min(horizontal, key=lambda item: item[0])
    top_left = max(horizontal, key=lambda item: item[0])
    top_right = max((item for item in horizontal if item[0] < top_left[0]), key=lambda item: item[0])
    side, depth = INSET_SIDE_MM, INSET_TOP_BOTTOM_MM

    lines = (
        ("左墙内缩 1800", (left_x + side, bottom_y + depth), (left_x + side, top_left[0] - depth), -1),
        ("右墙内缩 1800", (right_x - side, bottom_y + depth), (right_x - side, top_right[0] - depth), 1),
        ("主下边内缩 2000", (left_x + side, bottom_y + depth), (min(bottom_x1, right_x - side), bottom_y + depth), 1),
        ("左段上边内缩 2000", (left_x + side, top_left[0] - depth), (top_left[2], top_left[0] - depth), -1),
        ("右段上边内缩 2000", (top_right[1], top_right[0] - depth), (right_x - side, top_right[0] - depth), -1),
    )
    guides = []
    lengths = []
    for label, start, end, label_side in lines:
        guides.append(make_dashed_line(start, end, label))
        first, last = bd.Vector(xyz(start)), bd.Vector(xyz(end))
        span = last - first
        length = f"{span.length:.1f}".removesuffix(".0") + " mm"
        glyphs = make_region_glyphs((length,), DIMENSION_TEXT_MM)[0]
        if abs(span.X) < 1e-6:
            glyphs = bd.Rot(Z=90) * glyphs
        normal = bd.Vector(-span.Y, span.X, 0).normalized()
        position = (first + last) / 2 + normal * (label_side * DIMENSION_TEXT_GAP_MM)
        center = glyphs.bounding_box().center()
        text = bd.Pos(position.X - center.X, position.Y - center.Y, DIMENSION_Z) * glyphs
        text.label = f"{label.split()[0]}全长 {length}"
        lengths.append(text)

    guide_group = bd.Compound(children=guides, label="场地内缩虚线")
    guide_group.color = "#7a8a99"
    length_group = bd.Compound(children=lengths, label="虚线长度标注")
    length_group.color = "#263b53"
    # 圆心推导用的锚点：全部来自上面同一次边线识别，避免以后坐标失配。
    anchors = {
        "top_right_start": (top_right[1], top_right[0] - depth),
        "left_guide_x": left_x + side,
        "bottom_guide_y": bottom_y + depth,
        "top_left_guide_y": top_left[0] - depth,
        "top_left_guide_x1": top_left[2],
        "right_guide_x": right_x - side,
        "right_guide_y0": bottom_y + depth,
        "right_guide_y1": top_right[0] - depth,
        "left_edge_x": left_x,
        "right_edge_x": right_x,
        "bottom_edge_y": bottom_y,
        "top_left_edge_y": top_left[0],
        "top_right_edge_y": top_right[0],
    }
    return guide_group, length_group, anchors


def circle_one_center(anchors):
    """1 号圆心：右段上虚线左起点再上移 500 mm，供 6 号顶部齐平推导。"""
    start_x, start_y = anchors["top_right_start"]
    return (start_x, start_y + CIRCLE_1_RISE_MM)


def circle_island_centers(anchors):
    """七座圆岛的圆心：全部由虚线锚点、1 号圆心与既有推导关系给出。"""
    right_side = anchors["right_guide_y1"] - anchors["right_guide_y0"]
    first = circle_one_center(anchors)
    second = (
        (anchors["left_guide_x"] + anchors["top_left_guide_x1"]) / 2,
        (anchors["bottom_guide_y"] + anchors["top_left_guide_y"]) / 2,
    )
    third = (
        anchors["right_guide_x"] - right_side / 2,
        (anchors["right_guide_y0"] + anchors["right_guide_y1"]) / 2,
    )
    # 7 号：以 3150 右虚线为右边、向左展开的正方形里与 5 号对角的左上角。
    seventh = (anchors["right_guide_x"] - right_side, anchors["right_guide_y1"])
    # 8 号：X 取 7 号与 1 号圆心的平均，Y 与 3 号圆心一致。
    eighth = ((seventh[0] + first[0]) / 2, third[1])
    return {
        "1 号": first,
        "2 号": second,
        "3 号": third,
        "4 号": (anchors["right_guide_x"], anchors["right_guide_y1"]),
        "5 号": (anchors["right_guide_x"], anchors["right_guide_y0"]),
        "7 号": seventh,
        "8 号": eighth,
    }


def make_circle_islands(anchors):
    """七座 D500 定位圆岛：圆心统一由 circle_island_centers 给出，1–5、7、8 号，橙色。"""
    centers = tuple(circle_island_centers(anchors).items())
    circles = []
    for label, (center_x, center_y) in centers:
        circle = bd.Pos(center_x, center_y, CIRCLE_ISLAND_Z) * bd.Face(
            bd.Wire.make_circle(ONROAD_ISLAND_CENTER_RADIUS_MM),
        )
        circle.label = label
        circle.color = "#e0a354"
        circles.append(circle)

    # 岛编号：复用项目字形函数，字形同心放在橙色岛面之上。
    glyphs = make_region_glyphs(tuple(label.split()[0] for label, _ in centers), CIRCLE_NUMBER_SIZE_MM)
    number_faces = []
    for (_, (center_x, center_y)), glyph in zip(centers, glyphs):
        glyph_center = glyph.bounding_box().center()
        text = bd.Pos(center_x - glyph_center.X, center_y - glyph_center.Y, CIRCLE_NUMBER_Z) * glyph
        number_faces.extend(text.faces())
    numbers = bd.Compound(number_faces, label="圆岛编号")
    numbers.color = "#263b53"
    return bd.Compound(children=[*circles, numbers], label="定位圆岛")


def slot_island_points(anchors):
    """6 号槽形岛的关键点：中心线 x、上下端、两个半圆端圆心高度。"""
    radius = ONROAD_ISLAND_CENTER_RADIUS_MM
    bottom = anchors["bottom_guide_y"]
    top = circle_one_center(anchors)[1] + radius
    return {
        "center_x": anchors["left_guide_x"] + radius,
        "top": top,
        "bottom": bottom,
        "top_contact": top - radius,
        "bottom_contact": bottom + radius,
    }


def make_slot_island(anchors):
    """标准槽形岛：两段平行直边 + 两个相切半圆端；左侧直边与 x=1800 虚线共线，顶部与 1 号岛齐平。"""
    radius = ONROAD_ISLAND_CENTER_RADIUS_MM
    points = slot_island_points(anchors)
    center_x = points["center_x"]
    top = points["top"]
    bottom = points["bottom"]
    top_contact = points["top_contact"]
    bottom_contact = points["bottom_contact"]
    edges = [
        bd.Edge.make_line((center_x - radius, bottom_contact, 0), (center_x - radius, top_contact, 0)),
        bd.Edge.make_three_point_arc(
            (center_x - radius, top_contact, 0), (center_x, top, 0), (center_x + radius, top_contact, 0),
        ),
        bd.Edge.make_line((center_x + radius, top_contact, 0), (center_x + radius, bottom_contact, 0)),
        bd.Edge.make_three_point_arc(
            (center_x + radius, bottom_contact, 0), (center_x, bottom, 0), (center_x - radius, bottom_contact, 0),
        ),
    ]
    slot = bd.Pos(0, 0, CIRCLE_ISLAND_Z) * bd.Face(bd.Wire(edges))
    slot.label = "6 号"
    slot.color = "#e0a354"
    glyph = make_region_glyphs(("6",), CIRCLE_NUMBER_SIZE_MM)[0]
    glyph_center = glyph.bounding_box().center()
    text = bd.Pos(
        center_x - glyph_center.X, (top + bottom) / 2 - glyph_center.Y, CIRCLE_NUMBER_Z,
    ) * glyph
    number = bd.Compound(text.faces(), label="槽形岛编号")
    number.color = "#263b53"
    return bd.Compound(children=[slot, number], label="标准槽形岛")


def make_connectors(anchors):
    """七条黄色连线（40 mm）：岛与岛、岛与场边；z 在虚线之上、岛面之下。"""
    centers = circle_island_centers(anchors)
    slot = slot_island_points(anchors)
    segments = (
        ("6 底点–5", (slot["center_x"], slot["bottom"]), centers["5 号"]),
        ("3–右场边", centers["3 号"], (anchors["right_edge_x"], centers["3 号"][1])),
        ("4–7", centers["4 号"], centers["7 号"]),
        ("7–下虚线", centers["7 号"], (centers["7 号"][0], anchors["bottom_guide_y"])),
        ("8–2", centers["8 号"], centers["2 号"]),
        ("8–上边", centers["8 号"], (centers["8 号"][0], anchors["top_right_edge_y"])),
        ("1–6 顶弧心", centers["1 号"], (slot["center_x"], slot["top_contact"])),
    )
    parts = []
    for label, start, end in segments:
        first = bd.Vector(start[0], start[1], CONNECTOR_Z)
        second = bd.Vector(end[0], end[1], CONNECTOR_Z)
        parts.append(bd.Compound([
            bd.Edge.make_line(first, second),
            detail_stroke(first, second, width=ONROAD_DIVIDER_STROKE_MM, z=CONNECTOR_Z),
        ], label=label))
    group = bd.Compound(children=parts, label="岛间连线")
    group.color = "#efbf19"
    return group


def make_onroad_island_plan(site):
    """按参考岛布置排布 1–7 号岛，保留 8 号岛和中央圆岛，接回可用隔板。"""
    bounds = site.bounding_box()
    scale = ONROAD_ISLAND_REFERENCE_SCALE_MM

    islands = {}
    # 参考轮廓按统一比例放大，再按各自目标边（左/右、上/下）平移到定位点。
    for number, outline in ONROAD_ISLAND_REFERENCE_OUTLINES.items():
        face = bd.Face(make_closed_island_wire([(scale * x, -scale * y) for x, y in outline]))
        target = ONROAD_ISLAND_PLACEMENTS_MM[number]
        face_bounds = face.bounding_box()
        dx = target["left"] - face_bounds.min.X if "left" in target else target["right"] - face_bounds.max.X
        dy = target["bottom"] - face_bounds.min.Y if "bottom" in target else target["top"] - face_bounds.max.Y
        islands[str(number)] = bd.Pos(dx, dy) * face

    # 8 号岛：保留圆角直角三角形形态与尺寸，右侧留 1800、下边留 2000。
    right = bounds.max.X - ONROAD_ISLAND_8_RIGHT_GAP_MM
    bottom = bounds.min.Y + ONROAD_ISLAND_8_BOTTOM_MM
    triangle = bd.Face(bd.Wire.make_polygon([
        (right - ONROAD_ISLAND_8_BASE_MM, bottom, 0),
        (right, bottom, 0),
        (right, bottom + ONROAD_ISLAND_8_HEIGHT_MM, 0),
    ], close=True))
    islands["8"] = triangle.fillet_2d(ONROAD_ISLAND_8_CORNER_RADIUS_MM, triangle.vertices())

    # 中央圆岛：直径 500，圆心沿用上一版四岛面心的算术平均。
    center_x, center_y = ONROAD_ISLAND_CENTER_MM
    islands["中央圆岛"] = bd.Pos(center_x, center_y) * bd.Face(
        bd.Wire.make_circle(ONROAD_ISLAND_CENTER_RADIUS_MM),
    )

    # 场地的局部边界：上边台阶、右下缺口都按真实边量，不用外包。
    walls = {}
    for edge in site.outer_wire().edges():
        start, end = edge @ 0, edge @ 1
        if abs(start.Y - end.Y) < 1e-6:
            walls[("H", round(start.Y, 3))] = edge
        elif abs(start.X - end.X) < 1e-6:
            walls[("V", round(start.X, 3))] = edge
    top_left, top_right = walls[("H", 8150.0)], walls[("H", 7150.0)]
    bottom_edge = walls[("H", 0.0)]
    left_wall, right_wall = walls[("V", 0.0)], walls[("V", 17050.0)]

    for label, face in islands.items():
        assert face.outer_wire().is_closed and face.is_valid, f"{label} 号岛轮廓无效或未闭合"
        assert not face.cut(site).faces(), f"{label} 号岛超出场地"
        assert min(face.distance_to(top_left), face.distance_to(top_right)) >= ONROAD_ISLAND_TOP_CLEARANCE_MM - 1e-6, (
            f"{label} 号岛到上边净距不足"
        )
        assert face.distance_to(bottom_edge) >= ONROAD_ISLAND_TOP_CLEARANCE_MM - 1e-6, f"{label} 号岛到下边净距不足"
        assert face.distance_to(left_wall) >= ONROAD_ISLAND_SIDE_CLEARANCE_MM - 1e-6, f"{label} 号岛到左边净距不足"
        assert face.distance_to(right_wall) >= ONROAD_ISLAND_SIDE_CLEARANCE_MM - 1e-6, f"{label} 号岛到右边净距不足"
        face.label = label
    labels = sorted(islands)
    for index, first in enumerate(labels):
        for second in labels[index + 1:]:
            gap = islands[first].distance_to(islands[second])
            assert gap >= ONROAD_ISLAND_MIN_GAP_MM - 1e-6, f"{first}/{second} 号岛净距 {gap:.1f} 小于 1200"

    # 本轮定位门禁：1/6 上边正好 2000；2/8 下边正好 2000；1/2 左、6/8 右在 1600–1800。

    def island_box(label):
        return islands[label].bounding_box()

    assert abs((8150.0 - island_box("1").max.Y) - 2000.0) < 1e-6, "1 号岛上边净距不是 2000"
    assert abs((7150.0 - island_box("6").max.Y) - 2000.0) < 1e-6, "6 号岛上边净距不是 2000"
    assert abs(island_box("2").min.Y - 2000.0) < 1e-6, "2 号岛下边净距不是 2000"
    assert abs(island_box("8").min.Y - 2000.0) < 1e-6, "8 号岛下边净距不是 2000"
    for label in ("1", "2"):
        assert 1600.0 <= island_box(label).min.X <= 1800.0, f"{label} 号岛左侧净距不在 1600–1800"
    for label in ("6", "8"):
        assert 1600.0 <= 17050.0 - island_box(label).max.X <= 1800.0, f"{label} 号岛右侧净距不在 1600–1800"

    ordered = [islands[str(number)] for number in (1, 2, 3, 4, 5, 6, 7, 8)]
    positions = {str(number): point for number, point in ONROAD_ISLAND_NUMBER_POSITIONS_MM.items()}
    numbers = make_region_labels(ordered, 340, "岛编号", positions, without_area=tuple(positions))
    island_members = [*ordered, islands["中央圆岛"]]
    for face in island_members:
        face.color = "#e0a354"
    island_group = bd.Pos(Z=0.2) * bd.Compound(children=island_members, label="隔离岛")

    # 沿用隔板：2–8、2–1、6–8 不穿过任何岛，保留；1–6 会穿过 4 号岛，去掉。
    connectors = []
    for first, second in (("2", "8"), ("2", "1"), ("6", "8")):
        endpoints = closest_points(islands[first], islands[second])
        start, end = endpoints.point_a, endpoints.point_b
        connector_face = detail_stroke(start, end, width=ONROAD_DIVIDER_STROKE_MM, z=0)
        connector = bd.Pos(Z=0.22) * bd.Compound([bd.Edge.make_line(start, end), connector_face])
        connector.label = f"{first}–{second} 黄色连线"
        connector.color = "#efbf19"
        connectors.append(connector)

    clearance_labels = make_clearance_labels(site, islands)

    boundary = bd.Pos(Z=0.15) * site.outer_wire()
    boundary.label = "场地边界"
    boundary.color = "#263743"
    site.label = "岛式布局"
    site.color = "#e4ebf0"
    return bd.Compound(
        children=[
            site, boundary, island_group, *connectors, numbers, clearance_labels,
            make_onroad_plan_title(site, "岛式布局图名"),
        ],
        label="室内 onroad · 岛式布局",
    )


def make_clearance_dimension(start, end, text, label, *, side=1, rotated=False):
    """一条净距标注：尺寸线 + 两端短线 + 毫米数字。"""
    first = bd.Vector(start[0], start[1], DIMENSION_Z)
    second = bd.Vector(end[0], end[1], DIMENSION_Z)
    direction = (second - first).normalized()
    first = first + direction * DIMENSION_INSET_MM
    second = second - direction * DIMENSION_INSET_MM
    normal = bd.Vector(-direction.Y, direction.X, 0)
    edges = [bd.Edge.make_line(first, second)]
    strokes = [detail_stroke(first, second, width=DIMENSION_STROKE_MM, z=DIMENSION_Z)]
    for point in (first, second):
        tick_start = point - normal * (DIMENSION_TICK_MM / 2)
        tick_end = point + normal * (DIMENSION_TICK_MM / 2)
        edges.append(bd.Edge.make_line(tick_start, tick_end))
        strokes.append(detail_stroke(tick_start, tick_end, width=DIMENSION_STROKE_MM, z=DIMENSION_Z))
    glyphs = make_region_glyphs((text,), DIMENSION_TEXT_MM)[0]
    if rotated:
        glyphs = bd.Rot(Z=90) * glyphs
    middle = (first + second) / 2 + normal * (side * DIMENSION_TEXT_GAP_MM)
    center = glyphs.bounding_box().center()
    placed = bd.Pos(middle.X - center.X, middle.Y - center.Y, DIMENSION_Z) * glyphs
    part = bd.Compound([*edges, *strokes, *placed.faces()], label=label)
    part.color = "#263b53"
    return part


def make_clearance_labels(site, islands):
    """四座岛到各自相邻直线场边的净距，共八条；数值取自岛面到该场边的距离。"""
    walls = {}
    for edge in site.outer_wire().edges():
        start, end = edge @ 0, edge @ 1
        if abs(start.Y - end.Y) < 1e-6:
            walls[("H", round(start.Y, 3))] = edge
        elif abs(start.X - end.X) < 1e-6:
            walls[("V", round(start.X, 3))] = edge
    left_wall, right_wall = walls[("V", 0.0)], walls[("V", 17050.0)]
    bottom, top_left, top_right = walls[("H", 0.0)], walls[("H", 8150.0)], walls[("H", 7150.0)]

    def extreme_vertex(label, axis, sign):
        return min(islands[label].vertices(), key=lambda vertex: sign * getattr(vertex, axis))

    def text(label, edge):
        return f"{islands[label].distance_to(edge):.0f}"

    def box(label):
        return islands[label].bounding_box()

    leftmost_1 = extreme_vertex("1", "X", 1)
    topmost_1 = extreme_vertex("1", "Y", -1)
    leftmost_2 = extreme_vertex("2", "X", 1)
    bottommost_2 = extreme_vertex("2", "Y", 1)
    rightmost_6 = extreme_vertex("6", "X", -1)
    topmost_6 = extreme_vertex("6", "Y", -1)
    rightmost_8 = extreme_vertex("8", "X", -1)
    eight_bottom_edge = min(islands["8"].edges(), key=lambda item: (item @ 0.5).Y)
    bottom_a, bottom_b = eight_bottom_edge @ 0, eight_bottom_edge @ 1
    eight_bottom_x = min(bottom_a.X, bottom_b.X) + 18.0

    specs = [
        ("1", "左墙", (0.0, leftmost_1.Y), (box("1").min.X, leftmost_1.Y), left_wall, 1, False),
        ("1", "上墙", (topmost_1.X, box("1").max.Y), (topmost_1.X, 8150.0), top_left, 1, True),
        ("2", "左墙", (0.0, leftmost_2.Y), (box("2").min.X, leftmost_2.Y), left_wall, -1, False),
        ("2", "下墙", (bottommost_2.X, box("2").min.Y), (bottommost_2.X, 0.0), bottom, -1, True),
        ("6", "右墙", (box("6").max.X, rightmost_6.Y), (17050.0, rightmost_6.Y), right_wall, 1, False),
        ("6", "上墙", (topmost_6.X, box("6").max.Y), (topmost_6.X, 7150.0), top_right, 1, True),
        ("8", "右墙", (box("8").max.X, rightmost_8.Y), (17050.0, rightmost_8.Y), right_wall, 1, False),
        ("8", "下墙", (eight_bottom_x, box("8").min.Y), (eight_bottom_x, 0.0), bottom, -1, True),
    ]
    dimensions = []
    for label, side_name, start, end, edge, text_side, rotated in specs:
        value = text(label, edge)
        dimensions.append(make_clearance_dimension(
            start, end, value, f"{label} 号·{side_name} {value}", side=text_side, rotated=rotated,
        ))
    group = bd.Compound(children=dimensions, label="岛到边净距")
    group.color = "#263b53"
    return group


def make_closed_island_wire(points):
    """用每个节点的共线控制柄连接三次贝塞尔曲线，保持切线连续。"""
    anchors = [bd.Vector(xyz(point)) for point in points]
    previous = anchors[-1:] + anchors[:-1]
    following = anchors[1:] + anchors[:1]
    handles = []
    for before, anchor, after in zip(previous, anchors, following):
        span = min((anchor - before).length, (after - anchor).length) / 3
        handles.append((after - before).normalized() * span)

    return bd.Wire([
        bd.Edge.make_bezier(start, start + outgoing, end - incoming, end)
        for start, end, outgoing, incoming in zip(anchors, following, handles, handles[1:] + handles[:1])
    ])


def make_onroad_plan_title(site, label):
    bounds = site.bounding_box()
    return make_region_labels(
        (site,), 550, label, {site.label: (bounds.center().X, bounds.max.Y + 620)},
        without_area=(site.label,),
    )


def make_region_labels(regions, size, layer_name, positions=None, *, without_area=()):
    """在区域面心或指定点放置名称和面积，面积单列在名称下方。"""
    positions = positions or {}
    names = tuple(region.label for region in regions)
    name_glyphs = make_region_glyphs(names, size)
    measured_regions = tuple(region for region in regions if region.label not in without_area)
    area_texts = tuple(f"{format_region_area(region.area)} m²" for region in measured_regions)
    area_glyphs = dict(zip(
        (region.label for region in measured_regions),
        make_region_glyphs(area_texts, round(size * 0.72)),
    ))
    faces = []
    for region, name in zip(regions, name_glyphs):
        center = region.center()
        x, y = positions.get(region.label, (center.X, center.Y))
        area = area_glyphs.get(region.label)
        if area is None:
            lines = [(name, y)]
        else:
            gap = size * 0.20
            name_height = name.bounding_box().size.Y
            area_height = area.bounding_box().size.Y
            lines = [(name, y + (gap + area_height) / 2), (area, y - (gap + name_height) / 2)]
        for glyphs, line_y in lines:
            glyph_center = glyphs.bounding_box().center()
            placement = bd.Pos(x - glyph_center.X, line_y - glyph_center.Y, REGION_LABEL_Z)
            faces.extend((placement * glyphs).faces())

    labels = bd.Compound(faces, label=layer_name)
    labels.color = "#263b53"
    return labels


def format_region_area(area_mm2):
    """毫米平方转换为平方米，消除 CAD 浮点误差后四舍五入。"""
    area_m2 = Decimal(str(round(area_mm2 / 1_000_000, 6)))
    return area_m2.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@memo
def make_region_glyphs(names, size):
    """直接载入中文字体文件，将区域名转为独立的 CAD 字形面。"""
    from OCP.NCollection import NCollection_String
    from OCP.StdPrs import StdPrs_BRepFont, StdPrs_BRepTextBuilder
    from OCP.gp import gp_Ax3

    # 直接按路径初始化，避免按字体名称查找时回退到缺少中文字形的字体。
    font = StdPrs_BRepFont()
    if not font.Init(NCollection_String(REGION_LABEL_FONT_PATH), float(size), 0):
        raise RuntimeError(f"无法加载区域标注字体 {REGION_LABEL_FONT_PATH}")

    builder = StdPrs_BRepTextBuilder()
    glyph_sets = tuple(
        bd.Compound(builder.Perform(font, NCollection_String(name), gp_Ax3())) for name in names
    )
    return glyph_sets


def detail_stroke(start, end, *, width=DETAIL_STROKE_MM, z=DETAIL_Z):
    """沿单段细线的法向扩出固定线宽。"""
    dx, dy = end.X - start.X, end.Y - start.Y
    half_ratio = width / (2 * hypot(dx, dy))
    u, v = -dy * half_ratio, dx * half_ratio
    corners = [
        (start.X + u, start.Y + v, z),
        (end.X + u, end.Y + v, z),
        (end.X - u, end.Y - v, z),
        (start.X - u, start.Y - v, z),
    ]
    return bd.Face(bd.Wire.make_polygon(corners, close=True))


def xyz(point, z=0):
    """把平面坐标转为 CAD 三维坐标。"""
    return (*point, z)


if __name__ == "__main__":
    onroad_island_layout()
