"""星河广场二层 2F-01/02。单位毫米，运行 cad run indoor/indoor_floor_plan.py。

本文件可独立运行。建模入口在上方，铺位内外轮廓、柱位和原图细节坐标在下方。
局部原点对应 DXF 模型空间 (4476237, -2550201)，轴向沿用原图。
"""

from decimal import Decimal, ROUND_HALF_UP
from math import atan2, ceil, cos, degrees, hypot, radians, sin, sqrt

import build123d as bd
from cad import model
from cad.build123d import closest_points, memo


EXPECTED_AREA_M2 = 355.030103
SERVICE_STRIP_DEPTH_MM = 1000
EQUIPMENT_DOOR_OFFSET_FROM_NORTH_MM = 1415.397
COLUMN_PASSAGE_CORNER_DISTANCE_MM = 1200
COLUMN_PASSAGE_WIDTH_MM = COLUMN_PASSAGE_CORNER_DISTANCE_MM / sqrt(2)
COLUMN_PASSAGE_FILLET_MM = 300
DETAIL_STROKE_MM = 14
EXTERIOR_STROKE_MM = 55
OUTLET_REACH_MM = 320

# 各显示面略微错开，避免俯视时线条与铺位面相互遮挡。
DETAIL_Z = 0.2
PARTITION_Z = 0.25
EXTERIOR_Z = 0.3
REGION_LABEL_Z = 0.35
COLUMN_Z = 0.4
COLUMN_NUMBER_Z = 0.5
COLUMN_NUMBER_SIZE_MM = 420
REGION_LABEL_SIZE_MM = 650
REGION_LABEL_FONT_PATH = "/System/Library/Fonts/Hiragino Sans GB.ttc"
CIRCULATION_COLOR = "#dce3eb"
ONROAD_LANE_WIDTH_MM = model.param("onroad_lane_width", 1500, unit="mm", step=50)
ONROAD_PLAN_GAP_MM = 2500
ONROAD_CURB_WIDTH_MM = 45
ONROAD_CURB_SEGMENT_MM = 400
ONROAD_DIVIDER_STROKE_MM = 40

# 谷田部参考方案的平滑轮廓节点。X、Y 同以参考场地短边为单位，Y 向下。
ONROAD_ISLAND_REFERENCE_ASPECT = 2.377836
ONROAD_ISLAND_OUTLINES = (
    (  # 1
        (.4930, .2240), (.4730, .1970), (.4360, .1800), (.3890, .1800),
        (.3380, .2010), (.2860, .2470), (.2400, .3050), (.2060, .3720),
        (.1840, .4300), (.1890, .4620), (.2070, .4770), (.2290, .4720),
        (.2460, .4520), (.2720, .4060), (.3100, .3530), (.3590, .3040),
        (.4150, .2650), (.4700, .2420),
    ),
    None,  # 2 号岛按毫米尺寸建圆角三角形。
    (  # 3
        (.5488, .5723), (.5401, .5732), (.5307, .5708), (.5209, .5655),
        (.5113, .5576), (.5027, .5477), (.4959, .5362), (.4917, .5240),
        (.4907, .5117), (.4933, .5001), (.4994, .4899), (.5084, .4819),
        (.5195, .4767), (.5316, .4748), (.5436, .4763), (.5543, .4814),
        (.5629, .4896), (.5690, .5003), (.5724, .5128), (.5732, .5261),
        (.5716, .5392), (.5681, .5511), (.5630, .5609), (.5565, .5682),
    ),
    (  # 4
        (1.0972, .1974), (1.1010, .2081), (1.1000, .2221), (1.0944, .2390),
        (1.0848, .2578), (1.0716, .2770), (1.0556, .2948), (1.0373, .3097),
        (1.0178, .3200), (.9980, .3246), (.9791, .3231), (.9626, .3157),
        (.9499, .3033), (.9422, .2873), (.9405, .2693), (.9450, .2509),
        (.9557, .2336), (.9717, .2184), (.9916, .2058), (1.0136, .1963),
        (1.0360, .1899), (1.0568, .1868), (1.0746, .1869), (1.0883, .1904),
    ),
    (  # 5
        (1.0334, .5509), (1.0285, .5657), (1.0529, .5749), (1.0859, .5762),
        (1.1292, .5696), (1.1730, .5549), (1.2106, .5316), (1.2402, .5026),
        (1.2633, .4674), (1.2783, .4293), (1.2788, .4064), (1.2695, .4010),
        (1.2562, .4153), (1.2343, .4436), (1.2055, .4743), (1.1720, .5020),
        (1.1352, .5237), (1.0967, .5393), (1.0664, .5461), (1.0445, .5474),
    ),
    (  # 6
        (1.4510, .3270), (1.4760, .2820), (1.5220, .2320), (1.5800, .1860),
        (1.6510, .1490), (1.7260, .1250), (1.7990, .1120), (1.8670, .1110),
        (1.9270, .1210), (1.9660, .1430), (1.9790, .1670), (1.9690, .1840),
        (1.9450, .1860), (1.9070, .1780), (1.8570, .1770), (1.7950, .1840),
        (1.7310, .1990), (1.6630, .2200), (1.5960, .2510), (1.5380, .2860),
        (1.4930, .3220), (1.4660, .3460), (1.4530, .3440),
    ),
    (  # 7
        (1.7436, .5072), (1.7441, .5207), (1.7398, .5338), (1.7308, .5454),
        (1.7179, .5545), (1.7018, .5606), (1.6838, .5636), (1.6652, .5638),
        (1.6473, .5616), (1.6315, .5575), (1.6189, .5520), (1.6102, .5452),
        (1.6060, .5372), (1.6065, .5283), (1.6115, .5185), (1.6207, .5081),
        (1.6334, .4978), (1.6488, .4884), (1.6658, .4808), (1.6834, .4761),
        (1.7005, .4749), (1.7161, .4778), (1.7290, .4846), (1.7384, .4947),
    ),
    None,  # 8 号岛按毫米尺寸建圆角三角形。
)
ONROAD_ISLAND_LABEL_POSITIONS = (
    (.105, .401), (.522, .773), (.663, .521), (1.014, .110),
    (1.140, .350), (1.460, .440), (1.830, .400), (2.100, .807),
)
ONROAD_ISLAND_BOTTOM_GAPS_MM = {2: 2000, 8: 2000}
ONROAD_ISLAND_LEFT_GAPS_MM = {1: 1600, 2: 1600}
# 2 号岛底边压成水平边，与场地底边平行；底角沿原左边线落到 y=0（160×1447.557/1317.557），
# 左边线方向不变，1–2 号岛的 2 米净距也不受影响。
ONROAD_ISLAND_2_TRIANGLE_MM = ((0, 1447.557), (175.7868, 0), (1650, 0))
ONROAD_ISLAND_2_CORNER_RADIUS_MM = 80
ONROAD_ISLAND_8_RIGHT_GAP_MM = 1661
ONROAD_ISLAND_8_BASE_MM = 1100
ONROAD_ISLAND_8_HEIGHT_MM = 1450
ONROAD_ISLAND_8_CORNER_RADIUS_MM = 120
# 保留 1 号岛的上端纵向基准，压缩轮廓以校准与 2 号岛的 2 米净距。
ONROAD_ISLAND_1_DEPTH_SCALE = 0.498886728

# 6 号岛是贴着上边和右边的 L 形：臂宽 750，两条臂的长度各取所在场边的 1/2。
ONROAD_ISLAND_6_ARM_MM = 750
ONROAD_ISLAND_6_LENGTH_SCALE = 0.5
ONROAD_ISLAND_6_CORNER_RADIUS_MM = 120


@model
def floor_2f_01_02():
    """组装铺位面积、连续外围、门窗墙体细节和 14 根柱子。"""
    column_data = BOUNDARY_COLUMNS + INTERIOR_COLUMNS
    column_faces = {entry[0]: make_column(*entry) for entry in column_data}
    area_wire = closed_outline(AREA_POINTS, AREA_ARC_START, AREA_STOREFRONT_ARC)
    floor_face = bd.Face(area_wire).cut(make_column_gap_08_09(column_faces))
    assert floor_face.is_valid
    actual_area_m2 = floor_face.area / 1_000_000
    assert abs(actual_area_m2 - EXPECTED_AREA_M2) < 0.001, actual_area_m2

    repair_area = make_repair_area(area_wire, column_faces)
    onroad = make_onroad(area_wire, column_faces, repair_area)
    onroad_1_24 = make_onroad_1_24(area_wire, column_faces)
    lower_left = make_lower_left_area(floor_face, onroad_1_24)
    regions = (onroad, onroad_1_24, lower_left, repair_area)
    remaining_floor = floor_face.cut(*regions)
    assert remaining_floor.is_valid
    assert abs(remaining_floor.area + sum(region.area for region in regions) - floor_face.area) < 1
    _, small_room = split_remaining_floor(remaining_floor, onroad_1_24)
    small_room_bounds = small_room.bounding_box()
    small_room_center = small_room_bounds.center()
    small_room_east = small_room_bounds.max.X
    small_room_door_south, small_room_door_north = small_room_center.Y - 400, small_room_center.Y + 400
    small_room_door = make_entry_symbol(
        "小房间入口", (small_room_east, small_room_door_north), (small_room_east, small_room_door_south),
    )
    rooms, (repair_room, equipment_room), partitions, (safety_exit, entry_symbols), column_margin = (
        make_lower_left_layout(lower_left, column_faces[9], column_faces[11])
    )
    assert abs(equipment_room.bounding_box().max.X - repair_area.bounding_box().min.X) < 1e-6
    service_room_details, repair_label_center = make_service_room_details(repair_room, equipment_room)

    column_footprint = bd.Pos(Z=-COLUMN_Z) * column_faces[14]
    passage_outline = make_column_passage_outline(column_footprint)
    track_extension = column_footprint.bounding_box().max.Y - onroad_1_24.bounding_box().min.Y
    passage_1_24_outline = make_column_passage_outline(column_footprint, west_extension=track_extension)
    onroad = trim_onroad_at_passage(onroad, passage_outline)
    onroad_1_24 = trim_onroad_at_passage(onroad_1_24, passage_1_24_outline)
    occupied_regions = (
        onroad, onroad_1_24, repair_room, equipment_room, repair_area, small_room, *rooms,
        column_margin, column_footprint,
    )
    (circulation,) = floor_face.cut(*occupied_regions).faces()
    circulation.label = "走廊通道"
    circulation.color = CIRCULATION_COLOR
    assert circulation.is_valid
    assert abs(circulation.area + sum(region.area for region in occupied_regions) - floor_face.area) < 1

    lower_left_layout = bd.Compound(
        children=[*rooms, column_margin, partitions, safety_exit, entry_symbols],
        label=lower_left.label,
    )
    floor_regions = bd.Compound(
        children=[
            onroad, onroad_1_24, circulation, small_room, repair_room, equipment_room, repair_area, lower_left_layout,
        ],
        label="铺位面积",
    )
    region_labels = make_region_labels((onroad, onroad_1_24), REGION_LABEL_SIZE_MM, "场地标注")
    room_labels = make_region_labels(
        (*rooms, circulation, small_room, equipment_room, repair_area, safety_exit), 360, "房间与走廊标注",
        {
            circulation.label: (-5910, -690),
            small_room.label: (
                small_room_center.X, (small_room_bounds.min.Y + OUTLET_REACH_MM + small_room_door_south) / 2,
            ),
            "安全通道门": (safety_exit.center().X + 200, -1000),
        },
        without_area=(safety_exit.label,),
    )
    repair_room_labels = make_region_labels(
        (repair_room,), 270, "独立维修间标注", {repair_room.label: repair_label_center},
    )
    exterior = make_exterior()
    # 细节放在一个父组下，保留门窗墙体图层原有的颜色和开关。
    details = bd.Compound(
        children=[make_detail_layer(*layer) for layer in DXF_DETAILS],
        label="图纸细节",
    )
    columns = make_column_group(column_data, column_faces)
    outlets = make_power_outlets((*rooms, repair_room), small_room, onroad, repair_area, column_faces, area_wire)
    floor_parts = [
        floor_regions, exterior, details, columns, region_labels, room_labels, repair_room_labels,
        small_room_door, service_room_details, outlets,
    ]
    floor_bounds = bd.Compound(floor_parts).bounding_box()
    outline_plan, barrier_plan, island_plan = make_onroad_plans(onroad)
    plan_x = floor_bounds.max.X + ONROAD_PLAN_GAP_MM
    plan_y = floor_face.bounding_box().min.Y
    outline_plan = bd.Pos(plan_x, plan_y) * outline_plan
    barrier_plan = bd.Pos(outline_plan.bounding_box().max.X + ONROAD_PLAN_GAP_MM, plan_y) * barrier_plan
    island_plan = bd.Pos(barrier_plan.bounding_box().max.X + ONROAD_PLAN_GAP_MM, plan_y) * island_plan
    return bd.Compound(
        children=[*floor_parts, outline_plan, barrier_plan, island_plan],
        label="星河广场 · 二层 2F-01/02",
    )


def xyz(point, z=0):
    """把平面坐标转为 CAD 三维坐标。"""
    return (*point, z)


def closed_outline(points, arc_start, arc_midpoint):
    """依次连接顶点，并用原图圆弧替换店面开间对应的直线段。"""
    edges = []
    for index, (start, end) in enumerate(zip(points, points[1:] + points[:1])):
        if index == arc_start:
            edge = bd.Edge.make_three_point_arc(xyz(start), xyz(arc_midpoint), xyz(end))
        else:
            edge = bd.Edge.make_line(xyz(start), xyz(end))
        edges.append(edge)
    wire = bd.Wire(edges)
    assert wire.is_closed
    return wire


def make_column_gap_08_09(columns):
    """取 08 和 09 号柱相对柱面之间的整个平面净空。"""
    column_08 = columns[8].bounding_box()
    column_09 = columns[9].bounding_box()
    west = max(column_08.min.X, column_09.min.X)
    east = min(column_08.max.X, column_09.max.X)
    south, north = column_08.max.Y, column_09.min.Y
    corners = [(west, south, 0), (east, south, 0), (east, north, 0), (west, north, 0)]
    return bd.Face(bd.Wire.make_polygon(corners, close=True))


def make_column_passage_outline(footprint, *, west_extension=0):
    """从 14 号柱向外放出通道，并倒圆两片赛道相接的角。"""
    bounds = footprint.bounding_box()
    center = bounds.center()
    outline = bd.Pos(center.X - west_extension / 2, center.Y) * bd.Face.make_rect(
        bounds.size.X + 2 * COLUMN_PASSAGE_WIDTH_MM + west_extension, bounds.size.Y + 2 * COLUMN_PASSAGE_WIDTH_MM,
    )
    # 西北和东南两个角分别嵌在 1:24 场地和室内 onroad 的凹角处。
    track_corners = [
        vertex for vertex in outline.vertices() if (vertex.X - center.X) * (vertex.Y - center.Y) < 0
    ]
    return outline.fillet_2d(COLUMN_PASSAGE_FILLET_MM, track_corners)


def trim_onroad_at_passage(region, outline):
    """用通道裁出赛道凹口，并倒圆凹口与赛道原边线的两个接角。"""
    (notched,) = region.cut(outline).faces()
    junctions = region.outer_wire().intersect(outline.outer_wire(), include_touched=True)
    assert junctions is not None and len(junctions) == 2
    corners = [
        vertex for vertex in notched.vertices()
        if any(vertex.distance_to(junction) < 1e-6 for junction in junctions)
    ]
    assert len(corners) == 2
    trimmed = notched.fillet_2d(COLUMN_PASSAGE_FILLET_MM, corners)
    trimmed.label = region.label
    trimmed.color = region.color
    assert trimmed.is_valid and trimmed.area > 0
    return trimmed


def make_repair_area(area_wire, columns):
    """取 07 号柱左边至 06 号柱右边、从南侧内墙向北 1000 mm。"""
    column_07 = columns[7].bounding_box()
    west, east = column_07.min.X, columns[6].bounding_box().max.X
    midpoint = (west + east) / 2
    wall_probe = bd.Edge.make_line((midpoint, column_07.min.Y, 0), (midpoint, column_07.max.Y, 0))
    (wall_point,) = wall_probe.intersect(area_wire)
    south, north = wall_point.Y, wall_point.Y + SERVICE_STRIP_DEPTH_MM
    corners = [(west, south, 0), (east, south, 0), (east, north, 0), (west, north, 0)]
    region = bd.Face(bd.Wire.make_polygon(corners, close=True))
    region.label = "维修区"
    region.color = "#f2cc68"
    return region


def make_service_room_details(repair_room, equipment_room):
    """画出房间隔断，独立维修间东侧及设备间北侧各留一道小门。"""
    bounds = repair_room.bounding_box()
    equipment_bounds = equipment_room.bounding_box()
    west, door_wall_x = bounds.min.X, bounds.max.X
    south, north = bounds.min.Y, bounds.max.Y
    equipment_west, east = equipment_bounds.min.X, equipment_bounds.max.X
    strip_north = equipment_bounds.max.Y
    door_center_y = north - EQUIPMENT_DOOR_OFFSET_FROM_NORTH_MM
    hinge, jamb = (door_wall_x, door_center_y + 400), (door_wall_x, door_center_y - 400)
    equipment_hinge = (equipment_west + 300, strip_north)
    equipment_jamb = (equipment_hinge[0] + 800, strip_north)
    walls = [
        ((west, north), (door_wall_x, north)), ((door_wall_x, north), hinge),
        (jamb, (door_wall_x, south)),
        ((equipment_west, strip_north), equipment_hinge), (equipment_jamb, (east, strip_north)),
        ((east, strip_north), (east, south)),
    ]
    partitions = bd.Compound([
        detail_stroke(bd.Vector(*start), bd.Vector(*end), width=60, z=PARTITION_Z)
        for start, end in walls
    ], label="独立维修间与设备间隔断")
    partitions.color = "#465260"
    repair_door = make_entry_symbol("独立维修间入口", hinge, jamb)
    equipment_door = make_entry_symbol("设备间入口", equipment_hinge, equipment_jamb)
    details = bd.Compound(children=[partitions, repair_door, equipment_door], label="独立维修间与设备间隔断及门")
    return details, (bounds.center().X, (south + jamb[1]) / 2)


def make_onroad(area_wire, columns, repair_area):
    """从 14 号柱南侧向南延至内墙，并扣除维修区。"""
    upper_left = columns[14].bounding_box().min
    upper_edge = min(columns[4].edges(), key=lambda edge: edge.center().Y)
    (upper_right,) = (bd.Pos(Z=-COLUMN_Z) * upper_edge).intersect(area_wire)
    south = area_wire.bounding_box().min.Y

    assert abs(upper_left.Y - upper_right.Y) < 1e-6
    corners = [
        (upper_left.X, upper_left.Y, 0), (upper_left.X, south, 0),
        (upper_right.X, south, 0), (upper_right.X, upper_right.Y, 0),
    ]
    wire = bd.Wire.make_polygon(corners, close=True)
    (region,) = bd.Face(wire).cut(repair_area).faces()
    region.label = "室内onroad"
    region.color = "#a6d6c4"
    return region


def make_onroad_plans(onroad):
    """以同一个旋转后的场地生成可并排对照的平面。"""
    original_bounds = onroad.bounding_box()
    site = bd.Rot(Z=180) * bd.Pos(-original_bounds.max.X, -original_bounds.max.Y) * onroad
    assert abs(site.area - onroad.area) < 0.01

    centerline = make_onroad_centerline()
    half_width = ONROAD_LANE_WIDTH_MM / 2
    outer = centerline.offset_2d(half_width, kind=bd.Kind.ARC)
    inner = centerline.offset_2d(-half_width, kind=bd.Kind.ARC)
    road = bd.Face(outer, [inner])
    assert road.is_valid and outer.is_closed and inner.is_closed
    assert abs(road.area - ONROAD_LANE_WIDTH_MM * centerline.length) < 0.01, "赛道路缘相交"
    assert sum(face.area for face in road.cut(site).faces()) < 0.01, "路面超出室内 onroad 场地"

    barrier_plan = make_onroad_barrier_plan(bd.Pos() * site, ONROAD_LANE_WIDTH_MM)
    island_plan = make_onroad_island_plan(bd.Pos() * site)
    outline_plan = make_onroad_track_plan(site, road, centerline, half_width)
    return outline_plan, barrier_plan, island_plan


def make_onroad_track_plan(site, road, centerline, half_width):
    site.label = "室内 onroad 场地"
    site.color = "#f7dc52"
    road = bd.Pos(Z=0.1) * road
    road.label = "室内 onroad 路面"
    road.color = "#242a32"

    return bd.Compound(
        children=[
            site, road, *make_onroad_curbs(centerline, half_width), make_onroad_start_grid(half_width),
            make_onroad_plan_title(site, "室内 onroad 图名"),
        ],
        label="室内 onroad 赛道平面",
    )


def make_onroad_barrier_plan(site, lane_width):
    """在原场地里摆岛、连线，由剩余地面形成一条能绕行的闭环。"""
    island_outlines, segments = make_onroad_barrier_layout(site, lane_width)
    islands = [bd.Face(bd.Wire.make_polygon([xyz(point) for point in outline], close=True))
               for outline in island_outlines]
    lines = [bd.Edge.make_line(xyz(start), xyz(end)) for start, end in segments]
    strokes = [detail_stroke(line @ 0, line @ 1, width=ONROAD_DIVIDER_STROKE_MM, z=0) for line in lines]
    assert all(not piece.cut(site).faces() for piece in (*islands, *strokes)), "围挡超出场地"
    (lane,) = site.cut(*islands, *strokes).faces()
    assert lane.is_valid and len(lane.inner_wires()) == 1, "围挡须留出一条可绕内岛的闭环"

    boundary = bd.Pos(Z=0.15) * site.outer_wire()
    boundary.label = "场地边界"
    boundary.color = "#263743"
    dividers = bd.Pos(Z=0.2) * bd.Compound([*lines, *(stroke.cut(*islands) for stroke in strokes)])
    dividers.label = "围挡线段"
    dividers.color = "#263743"
    island_group = bd.Pos(Z=0.2) * bd.Compound(islands)
    island_group.label = "隔离岛"
    island_group.color = "#e0a354"
    site.label = "室内 onroad · 围挡方案"
    site.color = "#e4ebf0"
    grid = make_onroad_start_grid(
        lane_width / 2, center_y=lane_width / 2, color="#263743", label="围挡方案发车线",
    )
    return bd.Compound(
        children=[site, boundary, dividers, island_group, grid, make_onroad_plan_title(site, "围挡方案图名")],
        label="室内 onroad 围挡平面",
    )


def make_onroad_island_plan(site):
    """在旋转后的场地中布置八座隔离岛。"""
    bounds = site.bounding_box()
    center = bounds.center()
    scale = min(bounds.size.X / ONROAD_ISLAND_REFERENCE_ASPECT, bounds.size.Y)

    def place(point):
        x, y = point
        return center.X + (x - ONROAD_ISLAND_REFERENCE_ASPECT / 2) * scale, center.Y + (0.5 - y) * scale

    islands = []
    positions = {}
    outlines_and_labels = zip(ONROAD_ISLAND_OUTLINES, ONROAD_ISLAND_LABEL_POSITIONS, strict=True)
    for number, (outline, label_position) in enumerate(outlines_and_labels, 1):
        if number == 1:
            north = min(y for _, y in outline)
            outline = [(x, north + (y - north) * ONROAD_ISLAND_1_DEPTH_SCALE) for x, y in outline]
            x, y = label_position
            label_position = (x, north + (y - north) * ONROAD_ISLAND_1_DEPTH_SCALE)
        if number == 2:
            left = bounds.min.X + ONROAD_ISLAND_LEFT_GAPS_MM[number]
            bottom = bounds.min.Y + ONROAD_ISLAND_BOTTOM_GAPS_MM[number]
            corners = [(left + x, bottom + y) for x, y in ONROAD_ISLAND_2_TRIANGLE_MM]
            triangle = bd.Face(bd.Wire.make_polygon([xyz(point) for point in corners], close=True))
            face = triangle.fillet_2d(ONROAD_ISLAND_2_CORNER_RADIUS_MM, triangle.vertices())
        elif number == 6:
            face = make_island_6_l(site)
        elif outline is None:
            right = bounds.max.X - ONROAD_ISLAND_8_RIGHT_GAP_MM
            bottom = bounds.min.Y + ONROAD_ISLAND_BOTTOM_GAPS_MM[number]
            corners = [
                (right - ONROAD_ISLAND_8_BASE_MM, bottom),
                (right, bottom),
                (right, bottom + ONROAD_ISLAND_8_HEIGHT_MM),
            ]
            triangle = bd.Face(bd.Wire.make_polygon([xyz(point) for point in corners], close=True))
            face = triangle.fillet_2d(ONROAD_ISLAND_8_CORNER_RADIUS_MM, triangle.vertices())
        else:
            face = bd.Face(make_closed_island_wire([place(point) for point in outline]))
        bottom_gap = ONROAD_ISLAND_BOTTOM_GAPS_MM.get(number)
        left_gap = ONROAD_ISLAND_LEFT_GAPS_MM.get(number)
        dx = dy = 0
        if bottom_gap is not None or left_gap is not None:
            island_bounds = face.bounding_box()
            if left_gap is not None:
                dx = bounds.min.X + left_gap - island_bounds.min.X
            if bottom_gap is not None:
                dy = bounds.min.Y + bottom_gap - island_bounds.min.Y
            face = bd.Pos(dx, dy) * face
        assert face.outer_wire().is_closed and face.is_valid, f"{number} 号岛轮廓不闭合或无效"
        assert not face.cut(site).faces(), f"{number} 号岛超出场地"
        assert all(face.distance_to(other) > 0 for other in islands), f"{number} 号岛与其他岛接触"
        face.label = str(number)
        islands.append(face)
        label_x, label_y = place(label_position)
        positions[face.label] = (label_x + dx, label_y + dy)
        if number == 6:
            island_bounds = face.bounding_box()
            positions[face.label] = (
                (island_bounds.min.X + island_bounds.max.X) / 2,
                island_bounds.max.Y - ONROAD_ISLAND_6_ARM_MM / 2,
            )

    numbers = make_region_labels(
        islands, 340, "岛编号", positions, without_area=tuple(positions),
    )
    for island in islands:
        island.color = "#e0a354"
    island_group = bd.Pos(Z=0.2) * bd.Compound(children=islands, label="隔离岛")

    endpoints = closest_points(islands[1], islands[7])
    start, end = endpoints.point_a, endpoints.point_b
    connector_face = detail_stroke(start, end, width=ONROAD_DIVIDER_STROKE_MM, z=0)
    connector = bd.Pos(Z=0.22) * bd.Compound([
        bd.Edge.make_line(start, end),
        connector_face,
    ])
    connector.label = "2–8 黄色连线"
    connector.color = "#efbf19"

    boundary = bd.Pos(Z=0.15) * site.outer_wire()
    boundary.label = "场地边界"
    boundary.color = "#263743"
    site.label = "岛式布局"
    site.color = "#e4ebf0"
    return bd.Compound(
        children=[site, boundary, island_group, connector, numbers, make_onroad_plan_title(site, "岛式布局图名")],
        label="室内 onroad · 岛式布局",
    )



def make_island_6_l(site):
    """贴着上边和右边的 L 形岛：上臂从左端（台阶）到右墙，右臂下到右墙下端。"""
    bounds = site.bounding_box()
    top_edge = right_edge = None
    for edge in site.outer_wire().edges():
        start, end = edge @ 0, edge @ 1
        if abs(start.Y - end.Y) < 1e-6 and max(start.X, end.X) > bounds.max.X - 1e-6:
            top_edge = edge
        elif abs(start.X - end.X) < 1e-6 and abs(start.X - bounds.max.X) < 1e-6:
            right_edge = edge
    assert top_edge is not None and right_edge is not None, "找不到右上角的场边"
    left_x = min((top_edge @ 0).X, (top_edge @ 1).X)
    right_x = max((top_edge @ 0).X, (top_edge @ 1).X)
    top_y = (top_edge @ 0).Y
    bottom_y = min((right_edge @ 0).Y, (right_edge @ 1).Y)
    arm = ONROAD_ISLAND_6_ARM_MM
    top_length = (right_x - left_x) * ONROAD_ISLAND_6_LENGTH_SCALE
    right_length = (top_y - bottom_y) * ONROAD_ISLAND_6_LENGTH_SCALE
    corners = [
        (right_x - top_length, top_y), (right_x, top_y), (right_x, top_y - right_length),
        (right_x - arm, top_y - right_length), (right_x - arm, top_y - arm),
        (right_x - top_length, top_y - arm),
    ]
    polygon = bd.Face(bd.Wire.make_polygon([xyz(point) for point in corners], close=True))
    return polygon.fillet_2d(ONROAD_ISLAND_6_CORNER_RADIUS_MM, polygon.vertices())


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


def make_onroad_barrier_layout(site, lane_width):
    """以岛和隔板的端点布置折返。坐标系原点位于旋转场地的左下角。"""
    bounds = site.bounding_box()
    east = bounds.max.X
    east_endpoints = [vertex.Y for vertex in site.vertices() if abs(vertex.X - east) < 1e-6]
    edge_spacing = lane_width + ONROAD_DIVIDER_STROKE_MM / 2
    divider_spacing = lane_width + ONROAD_DIVIDER_STROKE_MM
    west_end = lane_width
    east_spine = east - edge_spacing
    high_spine = bounds.max.Y - edge_spacing
    low_spine = max(east_endpoints) - edge_spacing
    bottom_spine = edge_spacing

    step_x, middle_x, south_spur_x = 6200, 8150, 11900
    upper_west_end, lower_west_end, middle_tip = 4100, 3160, 10000
    lower_island_top = bottom_spine + 680
    west_spur_y = lower_island_top + divider_spacing
    west_cap_top = low_spine - divider_spacing
    east_island_bottom = min(east_endpoints) + edge_spacing + 35
    east_island_top = east_island_bottom + 600
    east_island_left = east_spine - 1130
    south_cap_left = middle_x + divider_spacing
    south_cap_right = east_island_left - divider_spacing

    islands = [
        # 中央连通的四个岛。右下岛只在朝向场地缺口的一角切 400。
        [(west_end, west_spur_y + divider_spacing), (upper_west_end, west_spur_y + divider_spacing),
         (upper_west_end, high_spine), (west_end, high_spine)],
        [(west_end, bottom_spine), (lower_west_end, bottom_spine),
         (lower_west_end, lower_island_top), (west_end, lower_island_top)],
        [(middle_x, bottom_spine), (middle_tip, bottom_spine),
         (middle_tip, lower_island_top), (middle_x, lower_island_top)],
        [(east_island_left, east_island_bottom), (east_spine - 400, east_island_bottom),
         (east_spine, east_island_bottom + 400), (east_spine, east_island_top),
         (east_island_left, east_island_top)],
        # 从西边和南边伸入的两条隔板各接一个岛头。
        [(5300, west_spur_y), (middle_x - divider_spacing, west_spur_y),
         (middle_x - divider_spacing, west_cap_top), (5300, west_cap_top)],
        [(south_cap_left, west_spur_y), (south_cap_right, west_spur_y),
         (south_cap_right, west_cap_top), (south_cap_left, west_cap_top)],
    ]
    segments = [
        ((upper_west_end, high_spine), (step_x, high_spine)),
        ((step_x, high_spine), (step_x, low_spine)),
        ((step_x, low_spine), (east_spine, low_spine)),
        ((east_spine, low_spine), (east_spine, east_island_top)),
        ((middle_x, low_spine), (middle_x, lower_island_top)),
        ((middle_x, bottom_spine), (lower_west_end, bottom_spine)),
        ((bounds.min.X, west_spur_y), (5300, west_spur_y)),
        ((south_spur_x, bounds.min.Y), (south_spur_x, west_spur_y)),
    ]
    return islands, segments


def make_onroad_plan_title(site, label):
    bounds = site.bounding_box()
    return make_region_labels(
        (site,), 550, label, {site.label: (bounds.center().X, bounds.max.Y + 620)},
        without_area=(site.label,),
    )


def make_onroad_centerline():
    """沿图 1 的上直道、右侧连续折返、下直道及左侧 S 弯依次闭合。"""
    # 坐标是倒圆前的切线交点。右下角加大半径，为柱旁凹口让位。
    lower_right = (16100, 1250)
    west_rise = (4800 + 250 * sqrt(3), 4500)
    corners = [
        (1000, 6200), (16100, 6200), lower_right,
        (12700, 1250), (12700, 2875), (14400, 2875), (14400, 4500), (9300, 4500),
        (9300, 2800), (11000, 2800), (11000, 1000), (1000, 1000),
        (1000, 2650), (7600, 2650), (7600, 4500), west_rise, (4800, 4250), (1000, 4250),
    ]
    wire = bd.Wire.make_polygon([xyz(point) for point in corners], close=True)
    large_corner = [vertex for vertex in wire.vertices() if vertex.distance_to(xyz(lower_right)) < 1e-6]
    other_corners = [vertex for vertex in wire.vertices() if vertex.distance_to(xyz(lower_right)) >= 1e-6]
    rounded = wire.fillet_2d(800, other_corners)
    return rounded.fillet_2d(2100, large_corner)


def make_onroad_curbs(centerline, half_width):
    """沿每段中心线法向画出红白路缘，弯道标线沿用同心圆弧。"""
    white, red = [], []
    for edge in centerline.edges():
        for side in (-1, 1):
            outer = side * half_width
            inner = side * (half_width - ONROAD_CURB_WIDTH_MM)
            curb_length = onroad_parallel_edge(edge, outer, 0, 1).length
            count = max(1, ceil(curb_length / ONROAD_CURB_SEGMENT_MM))
            for index in range(count):
                start, end = index / count, (index + 1) / count
                rail = onroad_parallel_edge(edge, outer, start, end)
                inset = onroad_parallel_edge(edge, inner, start, end)
                ends = [bd.Edge.make_line(rail @ t, inset @ t) for t in (0, 1)]
                strip = bd.Face(bd.Wire([rail, inset, *ends]))
                (white if index % 2 else red).append(strip)

    curbs = []
    for name, color, faces in (("白色路缘", "#fffaf1", white), ("红色路缘", "#ea372f", red)):
        curb = bd.Pos(Z=0.2) * bd.Compound(faces)
        curb.label = name
        curb.color = color
        curbs.append(curb)
    return curbs


def onroad_parallel_edge(edge, offset, start, end):
    """从直线或圆弧取一段等距的边线。"""
    points = []
    for t in (start, (start + end) / 2, end):
        tangent = edge.tangent_at(t)
        points.append(edge.position_at(t) + bd.Vector(-tangent.Y, tangent.X) * offset)
    if edge.geom_type == bd.GeomType.LINE:
        return bd.Edge.make_line(points[0], points[-1])
    return bd.Edge.make_three_point_arc(*points)


def make_onroad_start_grid(half_width, *, center_y=1000, color="#fffaf1", label="发车线"):
    """在下直道画一道横跨净宽的棋盘格发车线。"""
    rows = 10
    cell = 2 * half_width / rows
    faces = [
        bd.Pos(3500 + (column + 0.5) * cell, center_y - half_width + (row + 0.5) * cell, 0.3) * (
            bd.Face.make_rect(cell, cell)
        )
        for row in range(rows) for column in range(2) if (row + column) % 2 == 0
    ]
    grid = bd.Compound(faces, label=label)
    grid.color = color
    return grid


def make_onroad_1_24(area_wire, columns):
    """以 14 号柱左侧为东界，南边与 13 号柱右侧的墙下边齐平。"""
    column_14 = columns[14].bounding_box()
    west_probe_start = bd.Vector(column_14.min.X, column_14.max.Y)
    column_2_left = min(columns[2].edges(), key=lambda edge: edge.center().X)
    (upper_right,) = (bd.Pos(Z=-COLUMN_Z) * column_2_left).intersect(area_wire)

    # 内墙在更北处向西退让，矩形宽度取 14 号柱左上角所在横截面。
    west_end = bd.Vector(area_wire.bounding_box().min.X, west_probe_start.Y)
    westward = bd.Edge.make_line(west_probe_start, west_end)
    (west_wall,) = westward.intersect(area_wire)
    assert abs(upper_right.X - west_probe_start.X) < 1e-6
    corners = [
        (west_probe_start.X, COLUMN_13_WALL_SOUTH_Y, 0),
        (upper_right.X, upper_right.Y, 0),
        (west_wall.X, upper_right.Y, 0),
        (west_wall.X, COLUMN_13_WALL_SOUTH_Y, 0),
    ]
    region = bd.Face(bd.Wire.make_polygon(corners, close=True))
    region.label = "1:24 室内onroad"
    region.color = "#a6c9eb"
    return region


def split_remaining_floor(remaining_floor, onroad_1_24):
    """从 1:24 场地两侧各取一个独立的铺位面。"""
    track_bounds = onroad_1_24.bounding_box()
    faces_and_bounds = [(face, face.bounding_box()) for face in remaining_floor.faces()]
    (entrance,) = [
        face for face, bounds in faces_and_bounds
        if bounds.min.X >= track_bounds.max.X - 1e-6 and bounds.max.Y > track_bounds.min.Y
    ]
    (small_room,) = [
        face for face, bounds in faces_and_bounds
        if bounds.max.X <= track_bounds.min.X + 1e-6 and bounds.min.Y > track_bounds.min.Y
    ]
    entrance.label = "正门区"
    entrance.color = CIRCULATION_COLOR
    small_room.label = "小房间"
    small_room.color = "#eef1f5"
    assert abs(remaining_floor.area - entrance.area - small_room.area) < 1
    return entrance, small_room


def make_lower_left_area(floor_face, onroad_1_24):
    """以 1:24 场地南边和 14 号柱左边的延长线截取左下区域。"""
    floor_min = floor_face.bounding_box().min
    track_bounds = onroad_1_24.bounding_box()
    east, north = track_bounds.max.X, track_bounds.min.Y
    corners = [
        (floor_min.X, floor_min.Y, 0),
        (east, floor_min.Y, 0),
        (east, north, 0),
        (floor_min.X, north, 0),
    ]
    clip = bd.Face(bd.Wire.make_polygon(corners, close=True))
    # 柱间扣除可能在柱底留下独立的铺位面，将截取结果作为同一区域汇总。
    region = bd.Compound(floor_face.intersect(clip).faces(), label="左下角不规则区域")
    return region


def make_lower_left_layout(lower_left, column_09, column_11):
    """以安全通道门左门框为教学区东界，门框东侧接走廊及办公室。"""
    bounds = lower_left.bounding_box()
    east = bounds.max.X
    west = bounds.min.X
    office_south = SOUTHWEST_SLOPE_END[1]
    column_09_bounds = column_09.bounding_box()
    office_north = column_11.bounding_box().max.Y
    # 教学区分界对齐原 DXF 的安全通道门左门框。
    classroom_east, safety_door_east, safety_door_y = -9736.137, -8136.137, 203.006

    # 多功能区域北边与办公室对齐，南边贴墙段的西端确定办公室东边。
    area_west, area_south = column_09_bounds.max.X, bounds.min.Y
    area_corners = [
        (area_west, area_south), (east, area_south), (east, office_north), (area_west, office_north),
    ]
    area_wire = bd.Wire.make_polygon([xyz(point) for point in area_corners], close=True)
    (south_outline,) = lower_left.intersect(bd.Face(area_wire)).faces()
    office_east = min(
        vertex.X for vertex in south_outline.vertices() if abs(vertex.Y - area_south) < 1e-6
    )

    room_outlines = [
        ("办公室（洽谈区）", "#efc8a7", [
            (classroom_east, office_south), (office_east, office_south),
            (office_east, office_north), (classroom_east, office_north),
        ]),
        ("教学区", "#ffe36b", [
            (west, office_south), (classroom_east, office_south),
            (classroom_east, safety_door_y), (west, safety_door_y),
        ]),
    ]
    rooms = []
    for name, color, points in room_outlines:
        mask = bd.Face(bd.Wire.make_polygon([xyz(point) for point in points], close=True))
        room = bd.Compound(lower_left.intersect(mask).faces(), label=name)
        room.color = color
        assert room.is_valid and room.area > 0
        rooms.append(room)

    (multipurpose_outline,) = south_outline.cut(*rooms).faces()
    multipurpose_bounds = multipurpose_outline.bounding_box()
    bar_west, bar_north = multipurpose_bounds.min.X, multipurpose_bounds.max.Y
    bar_east, bar_south = bar_west + 1500, bar_north - 2000
    bar_corners = [(bar_west, bar_south), (bar_east, bar_south), (bar_east, bar_north), (bar_west, bar_north)]
    bar = bd.Face(bd.Wire.make_polygon([xyz(point) for point in bar_corners], close=True))
    bar.label = "吧台区"
    bar.color = "#82b6a8"

    # 维修间在吧台下方，设备间沿南墙延至 07 号柱左侧。
    strip_north = area_south + SERVICE_STRIP_DEPTH_MM
    repair_corners = [
        (bar_west, area_south), (bar_east, area_south), (bar_east, bar_south), (bar_west, bar_south),
    ]
    repair_room = bd.Face(bd.Wire.make_polygon([xyz(point) for point in repair_corners], close=True))
    repair_room.label = "独立维修间"
    repair_room.color = "#e3c482"
    equipment_corners = [
        (bar_east, area_south), (east, area_south), (east, strip_north), (bar_east, strip_north),
    ]
    equipment_room = bd.Face(bd.Wire.make_polygon([xyz(point) for point in equipment_corners], close=True))
    equipment_room.label = "设备间"
    equipment_room.color = "#f6e3aa"
    service_rooms = (repair_room, equipment_room)
    (multipurpose,) = multipurpose_outline.cut(bar, *service_rooms).faces()
    multipurpose.label = "多功能区域"
    multipurpose.color = "#c4e2d7"
    assert bar.is_valid and all(room.is_valid for room in service_rooms) and multipurpose.is_valid
    service_room_area = sum(room.area for room in service_rooms)
    assert abs(multipurpose.area + bar.area + service_room_area - multipurpose_outline.area) < 1
    rooms.extend((multipurpose, bar))

    corridor_faces = lower_left.cut(*rooms, *service_rooms).faces()
    corridor = max(corridor_faces, key=lambda face: face.area)
    # 08、09 号柱底下的独立面计入铺位面积，留作柱底余量。
    column_margin = bd.Compound([face for face in corridor_faces if face is not corridor], label="柱底余量")
    column_margin.color = "#eef1f5"
    assert corridor.is_valid and column_margin.is_valid
    assert abs(sum(room.area for room in rooms) + corridor.area + service_room_area + column_margin.area - lower_left.area) < 1

    # 教学区与办公室均向走廊开门，保留通往安全通道门的净空。
    classroom_hinge, classroom_jamb = (classroom_east, -250), (classroom_east, -1450)
    office_hinge, office_jamb = (-9450, office_north), (-8450, office_north)
    walls = [
        ((classroom_east, safety_door_y), classroom_hinge),
        (classroom_jamb, (classroom_east, office_south)),
        ((classroom_east, office_north), office_hinge),
        (office_jamb, (office_east, office_north)),
        ((office_east, office_north), (office_east, office_south)),
    ]
    strokes = [
        detail_stroke(bd.Vector(*start), bd.Vector(*end), width=60, z=0)
        for start, end in walls
    ]
    partition_faces = lower_left.intersect(bd.Compound(strokes)).faces()
    partitions = bd.Pos(Z=PARTITION_Z) * bd.Compound(partition_faces)
    partitions.label = "分隔线及门洞"
    partitions.color = "#465260"

    safety_exit = make_route_arrow((classroom_east + safety_door_east) / 2, -260, 180, "安全通道门")
    entry_symbols = bd.Compound([
        make_entry_symbol("教学区入口", classroom_hinge, classroom_jamb),
        make_entry_symbol("办公室入口", office_hinge, office_jamb),
    ], label="单扇平开门符号")
    return rooms, service_rooms, partitions, (safety_exit, entry_symbols), column_margin


def make_power_outlets(rooms, small_room, onroad, repair_area, columns, area_wire):
    """沿房间边界、柱边及南墙布置电源插座。"""
    rooms_by_label = {room.label: room for room in rooms}
    office_edges = rooms_by_label["办公室（洽谈区）"].edges()
    office_south = min(office_edges, key=lambda edge: edge.center().Y).center()
    office_west = min(office_edges, key=lambda edge: edge.center().X).center()
    office_east = max(office_edges, key=lambda edge: edge.center().X).center()
    office_north = max(office_edges, key=lambda edge: edge.center().Y).bounding_box()
    repair_west = min(rooms_by_label["独立维修间"].edges(), key=lambda edge: edge.center().X)
    # 从北向南沿维修间左边，内墙轮廓第一次接上该边的位置。
    repair_wall_contact = max(
        (vertex for vertex in area_wire.vertices() if repair_west.distance_to(vertex) < 1e-6),
        key=lambda vertex: vertex.Y,
    )
    classroom_north = max(rooms_by_label["教学区"].edges(), key=lambda edge: edge.center().Y).center()
    slope_x0, slope_y0 = SOUTHWEST_SLOPE_START
    slope_x1, slope_y1 = SOUTHWEST_SLOPE_END
    slope_angle = degrees(atan2(slope_x1 - slope_x0, slope_y0 - slope_y1))

    bar = rooms_by_label["吧台区"].bounding_box()
    small_room_bounds = small_room.bounding_box()
    column_14 = columns[14].bounding_box()
    onroad_east = max(onroad.edges(), key=lambda edge: edge.center().X).bounding_box()
    wall_west, wall_east = columns[7].bounding_box().max.X, columns[6].bounding_box().min.X
    work_south = repair_area.bounding_box().min.Y
    points = (
        ("吧台电源插座", bar.max.X, bar.center().Y, 0),
        ("办公室底边插座", office_south.X, office_south.Y, 90),
        ("办公室左边插座", office_west.X, office_west.Y, 0),
        ("办公室右边插座", office_east.X, office_east.Y, 180),
        ("办公室上边插座", office_north.max.X - office_north.size.X / 4, office_north.max.Y, -90),
        ("独立维修间左边插座", repair_wall_contact.X, repair_wall_contact.Y, 0),
        ("小房间底边插座", small_room_bounds.center().X, small_room_bounds.min.Y, 90),
        ("14 号柱上边插座", column_14.center().X, column_14.max.Y, 90),
        ("室内 onroad 右边插座", onroad_east.max.X, onroad_east.min.Y + onroad_east.size.Y / 3, 180),
        ("06–07 号柱间插座", wall_west + (wall_east - wall_west) / 3, work_south, 90),
        ("教学区斜边插座", (slope_x0 + slope_x1) / 2, (slope_y0 + slope_y1) / 2, slope_angle),
        ("教学区上边插座", classroom_north.X, classroom_north.Y, -90),
    )
    return bd.Compound(children=[make_power_outlet(*point) for point in points], label="电源插座")


def make_power_outlet(label, x, y, angle):
    """在边线定位通用插座符号，方向角指向半圆的开口。"""
    radius = 180
    arc_tip = OUTLET_REACH_MM - radius
    symbol = make_detail_layer(label, "#263b53", (
        ("L", (0, 0, arc_tip, 0)),
        ("A", (OUTLET_REACH_MM, -radius, arc_tip, 0, OUTLET_REACH_MM, radius)),
    ), width=45, z=REGION_LABEL_Z)
    return bd.Pos(x, y) * bd.Rot(Z=angle) * symbol


def make_entry_symbol(label, hinge, jamb):
    """以门洞两端定位门槛、铰点和顺时针开启 90° 的门扇及开启弧。"""
    x, y = hinge
    dx, dy = jamb[0] - x, jamb[1] - y
    open_tip = (x + dy, y - dx)
    arc_midpoint = (x + (dx + dy) * sqrt(0.5), y + (dy - dx) * sqrt(0.5))
    color = "#047c6d"
    linework = make_detail_layer("门扇及开启弧", color, (
        ("L", (*hinge, *open_tip)),
        ("A", (*jamb, *arc_midpoint, *open_tip)),
        ("L", (*hinge, *jamb)),
    ), width=40, z=PARTITION_Z)
    pivot = bd.Pos(x, y, PARTITION_Z) * bd.Face(bd.Wire.make_circle(80))
    symbol = bd.Compound([linework, pivot], label=label)
    symbol.color = color
    return symbol


def make_route_arrow(x, y, angle, label):
    """标出入口或安全通道门的行进方向。"""
    points = [(-45, 305), (45, 305), (45, -125), (165, -125), (0, -305), (-165, -125), (-45, -125)]
    face = bd.Face(bd.Wire.make_polygon([xyz(point) for point in points], close=True))
    arrow = bd.Pos(x, y, PARTITION_Z) * bd.Rot(Z=angle) * face
    arrow.label = label
    arrow.color = "#465260"
    return arrow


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


def make_exterior():
    """用同一闭合线生成连续等宽线面，同时保留可测量的线。"""
    wire = closed_outline(EXTERIOR_POINTS, EXTERIOR_ARC_START, EXTERIOR_STOREFRONT_ARC)
    half_width = EXTERIOR_STROKE_MM / 2
    outer = wire.offset_2d(half_width, kind=bd.Kind.ARC)
    inner = wire.offset_2d(-half_width, kind=bd.Kind.ARC)
    assert outer.is_closed and inner.is_closed
    stroke = bd.Pos(Z=EXTERIOR_Z) * bd.Face(outer, [inner])
    assert stroke.is_valid and len(stroke.inner_wires()) == 1
    part = bd.Compound([wire, stroke], label="连续外围边线")
    part.color = "#263b53"
    return part


def make_detail_layer(label, color, entities, *, width=DETAIL_STROKE_MM, z=DETAIL_Z):
    """保留精确的线段和圆弧，另生成俯视时可见的细线面。"""
    edges = []
    strokes = []
    for kind, coords in entities:
        points = [xyz(coords[i:i + 2]) for i in range(0, len(coords), 2)]
        if kind == "L":
            edge = bd.Edge.make_line(*points)
            subdivisions = 1
        else:
            edge = bd.Edge.make_three_point_arc(*points)
            subdivisions = 16
        edges.append(edge)
        samples = [edge.position_at(i / subdivisions) for i in range(subdivisions + 1)]
        for start, end in zip(samples, samples[1:]):
            strokes.append(detail_stroke(start, end, width=width, z=z))
    layer = bd.Compound([*edges, *strokes], label=label)
    layer.color = color
    return layer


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


def make_column(number, name, x, y, angle):
    """以柱心定位正方形，角度用于斜边柱。"""
    column = bd.Face.make_rect(COLUMN_SIDE_MM, COLUMN_SIDE_MM)
    column = bd.Pos(x, y, COLUMN_Z) * bd.Rot(Z=angle) * column
    assert abs(column.area - COLUMN_SIDE_MM**2) < 0.001
    column.label = f"{number:02d} {name}"
    column.color = COLUMN_COLOR
    return column


def make_column_group(data, column_faces):
    """柱面和编号分别合成图元，侧边栏按整组收纳。"""
    columns = bd.Compound(list(column_faces.values()), label="柱面")
    columns.color = COLUMN_COLOR
    numbers = []
    for number, _, x, y, _ in data:
        text = bd.Text(f"{number:02d}", COLUMN_NUMBER_SIZE_MM, font="Arial", font_style=bd.FontStyle.BOLD)
        numbers.extend((bd.Pos(x, y, COLUMN_NUMBER_Z) * text).faces())
    labels = bd.Compound(numbers, label="柱编号")
    labels.color = "#ffffff"
    return bd.Compound(children=[columns, labels], label="柱子")


# 以下为图纸坐标与柱位，可按原图复核或修改。
SOUTHWEST_SLOPE_START = (-15536.137, -3088.415)
SOUTHWEST_SLOPE_END = (-12177.558, -6446.994)
COLUMN_13_WALL_SOUTH_Y = 453.006
AREA_POINTS = [
    SOUTHWEST_SLOPE_START,
    (-15536.137, 203.006),
    (-7136.137, 203.006),
    (-7136.137, COLUMN_13_WALL_SOUTH_Y),
    (-4086.137, COLUMN_13_WALL_SOUTH_Y),
    (-4086.137, 6053.006),
    (-5535.188, 6053.006),
    (-5535.188, 8753.006),
    (2413.863, 8753.006),
    (3050.339, 8600.775),
    (10811.606, 818.177),
    (19463.863, 818.006),
    (19463.863, -7946.994),  # 5–6 柱间向东延续 6–7 柱间的南侧内边线
    (9963.863, -7946.994),
    (-4086.137, -7946.994),
    (-4086.137, -6247.005),
    (-4986.137, -6247.005),
    (-4986.137, -7946.994),
    (-5486.137, -7946.994),
    (-5486.137, -6446.994),
    SOUTHWEST_SLOPE_END,
]
# 内侧店面弧从第 10 个顶点出发。中点由原 DXF 多段线的凸度换算。
AREA_ARC_START = 9
AREA_STOREFRONT_ARC = (5652.405860630587, 3434.4137308915706)

# 外围按顺时针录入。沿外墙、店面门楣及南侧幕墙结构线走，
# 在门洞、窗洞及图层交界处用短线接通，形成独立的外围轮廓。
EXTERIOR_POINTS = [
    (-15736.137, -3171.258),    # 西侧斜边上端
    (-15736.137, 403.006),      # 西侧入口
    (-7136.137, 403.006),
    (-7036.137, 653.006),
    (-4286.137, 653.006),       # 设备间靠铺位一侧的外墙
    (-4286.137, 5853.006),
    (-5635.188, 5853.006),
    (-5635.188, 8953.006),
    (2413.863, 8953.006),
    (3134.395, 8613.405),       # 店面门楣圆弧起点
    (10824.452, 902.201),
    (11513.863, 903.006),
    (19663.863, 903.006),       # 东侧分隔墙
    (19663.863, -8146.994),     # 南侧幕墙与外墙
    (-5686.137, -8146.994),
    (-5686.137, -6646.994),
    (-12260.401, -6646.994),    # 西南斜边下端
]
EXTERIOR_ARC_START = 9
EXTERIOR_STOREFRONT_ARC = (5712.587, 3494.440)

# 填充色取自用户提供的原图截图。柱心由截图与 DXF 中两处方柱对齐后换算。
COLUMN_COLOR = "#857a4f"
COLUMN_SIDE_MM = 700.0
# (编号, 名称, 柱心 X, 柱心 Y, 逆时针角度)。截图换算的柱心允许少量像素误差。
BOUNDARY_COLUMNS = [
    (1, "上侧设备间外角柱", -7000.0, 8953.006, 0),
    (2, "弧形店面上端柱", 2763.863, 8953.006, 0),
    (3, "弧形与直线交接柱", 11163.863, 553.006, 0),
    (4, "东侧店面柱", 19563.863, 553.006, 0),
    (5, "东南角柱", 19563.863, -7796.994, 0),
    (6, "南侧幕墙接点柱", 11163.863, -7796.994, 0),
    (7, "南侧中柱", 2763.863, -7796.994, 0),
    (8, "西南管井旁下柱", -5336.137, -7796.994, 0),  # 原图闭合轮廓 15E2F7
    (9, "西南管井旁上柱", -5336.137, -6290.0, 0),
    (10, "西南斜边柱", -12230.6, -6135.6, -45),
    (11, "西侧斜边转角柱", -15350.0, -2816.2, 0),
    (12, "西侧入口边柱", -15350.0, 553.006, 0),
    (13, "设备间下端柱", -7000.0, 553.006, 0),
]
INTERIOR_COLUMNS = [
    (14, "铺位内部独立柱", 2763.863, 553.006, 0),
]

# 原 DXF 细部图元。L 为两个端点，A 为起点、弧上中点和终点。
DXF_DETAILS = [
    ('窗与幕墙', '#087a99', [
        ('L', (-7786.137, -6446.994, -5886.137, -6446.994)),
        ('L', (-5886.137, -6576.994, -7786.137, -6576.994)),
        ('L', (-5886.137, -6516.994, -7786.137, -6516.994)),
        ('L', (-7786.137, -6446.994, -7786.137, -6646.994)),
        ('L', (-5886.137, -6446.994, -5886.137, -6646.994)),
        ('L', (11513.863, -8096.994, 19788.863, -8096.994)),
        ('L', (11513.863, -8046.994, 19788.863, -8046.994)),
    ]),
    ('邻接管井', '#7c627e', [
        ('L', (-4286.137, -7647.005, -4409.411, -6606.555)),
        ('L', (-4409.411, -6606.555, -4986.137, -6447.005)),
        ('L', (-4986.137, -6447.005, -4286.137, -6447.005)),
        ('L', (-4286.137, -6447.005, -4286.137, -7647.005)),
        ('L', (-4986.137, -7446.994, -4986.137, -7746.994)),
        ('L', (-4986.137, -7746.994, -4286.137, -7746.994)),
        ('L', (-4286.137, -7746.994, -4286.137, -6447.005)),
        ('L', (-4986.137, -6447.005, -4986.137, -6646.994)),
        ('L', (-4986.137, -6646.994, -5286.137, -6646.994)),
        ('L', (-5286.137, -6646.994, -5286.137, -7446.994)),
        ('L', (-5286.137, -7446.994, -4986.137, -7446.994)),
        ('L', (-15036.137, 603.501, -15036.137, 903.501)),
        ('L', (-15036.137, 903.501, -15336.137, 903.501)),
        ('L', (-15336.137, 903.501, -15336.137, 1053.501)),
        ('L', (-15336.137, 1053.501, -12276.137, 1053.501)),
        ('L', (-12276.137, 1053.501, -12276.137, 603.501)),
        ('L', (-12276.137, 603.501, -15036.137, 603.501)),
        ('L', (-15336.137, 1053.501, -12429.298, 936.098)),
        ('L', (-12429.298, 936.098, -12276.137, 603.501)),
    ]),
    ('幕墙结构线', '#4d7993', [
        ('L', (11513.863, -8146.994, 19788.863, -8146.994)),
    ]),
    ('墙体', '#25354a', [
        ('L', (19663.863, 203.006, 19663.863, -7496.994)),
        ('L', (19463.863, 203.006, 19463.863, -7496.994)),
        ('L', (-15536.137, 528.006, -15536.137, -3088.415)),
        ('L', (-15736.137, 528.006, -15736.137, -3171.258)),
        ('L', (-12260.401, -6646.994, -7786.137, -6646.994)),
        ('L', (-7786.137, -6646.994, -7786.137, -6446.994)),
        ('L', (-7786.137, -6446.994, -12177.558, -6446.994)),
        ('L', (-5486.137, -6446.994, -5886.137, -6446.994)),
        ('L', (-5886.137, -6446.994, -5886.137, -6646.994)),
        ('L', (-5886.137, -6646.994, -5686.137, -6646.994)),
        ('L', (-5486.137, -6446.994, -5486.137, -7946.994)),
        ('L', (-5686.137, -6646.994, -5686.137, -8146.994)),
        ('L', (-15536.137, -3088.415, -12177.558, -6446.994)),
        ('L', (-15736.137, -3171.258, -12260.401, -6646.994)),
        ('L', (-15036.137, 203.006, -14135.856, 203.006)),
        ('L', (-14135.856, 203.006, -14135.856, 403.006)),
        ('L', (-14135.856, 403.006, -15036.137, 403.006)),
        ('L', (-15036.137, 403.006, -15036.137, 203.006)),
        ('L', (-12176.137, 403.006, -13335.856, 403.006)),
        ('L', (-13335.856, 403.006, -13335.856, 203.006)),
        ('L', (-13335.856, 203.006, -12176.137, 203.006)),
        ('L', (-7036.137, 3353.006, -4286.137, 3353.006)),
        ('L', (-7036.137, 3153.006, -4286.137, 3153.006)),
        ('L', (-7036.137, 653.006, -4286.137, 653.006)),
        ('L', (-7036.137, 453.006, -4086.137, 453.006)),
        ('L', (-7036.137, 6053.006, -5735.188, 6053.006)),
        ('L', (-7036.137, 5853.006, -5635.188, 5853.006)),
        ('L', (-7236.137, 3253.006, -7236.137, 2553.006)),
        ('L', (-7236.137, 2553.006, -7036.137, 2553.006)),
        ('L', (-7036.137, 2553.006, -7036.137, 3253.006)),
        ('L', (-7036.137, 553.006, -7036.137, 1553.006)),
        ('L', (-7036.137, 1553.006, -7236.137, 1553.006)),
        ('L', (-7236.137, 1553.006, -7236.137, 553.006)),
        ('L', (-7236.137, 5953.006, -7236.137, 5103.006)),
        ('L', (-7236.137, 5103.006, -7036.137, 5103.006)),
        ('L', (-7036.137, 5103.006, -7036.137, 5953.006)),
        ('L', (-7036.137, 3253.006, -7036.137, 4103.006)),
        ('L', (-7036.137, 4103.006, -7236.137, 4103.006)),
        ('L', (-7236.137, 4103.006, -7236.137, 3253.006)),
        ('L', (-4086.137, 6053.006, -4086.137, 3253.006)),
        ('L', (-4286.137, 5853.006, -4286.137, 3353.006)),
        ('L', (-7036.137, 553.006, -7036.137, 453.006)),
        ('L', (-7236.137, 553.006, -7236.137, 453.006)),
        ('L', (-7036.137, 453.006, -7236.137, 453.006)),
        ('L', (-4086.137, -6247.005, -4086.137, -7946.994)),
        ('L', (-4286.137, -6447.005, -4286.137, -7946.994)),
        ('L', (-4986.137, -6247.005, -4086.137, -6247.005)),
        ('L', (-4986.137, -6447.005, -4286.137, -6447.005)),
        ('L', (-4986.137, -6247.005, -4986.137, -6447.005)),
        ('L', (-4186.137, -8146.994, -5686.137, -8146.994)),
        ('L', (-4286.137, -7946.994, -5486.137, -7946.994)),
        ('L', (-4086.137, 3253.006, -4086.137, 453.006)),
        ('L', (-4286.137, 3153.006, -4286.137, 653.006)),
        ('L', (-12076.137, 528.006, -12076.137, 403.006)),
        ('L', (-12276.137, 528.006, -12276.137, 403.006)),
        ('L', (-12176.137, 203.006, -9736.137, 203.006)),
        ('L', (-9736.137, 203.006, -9736.137, 403.006)),
        ('L', (-9736.137, 403.006, -12176.137, 403.006)),
        ('L', (-7136.137, 403.006, -8136.137, 403.006)),
        ('L', (-8136.137, 403.006, -8136.137, 203.006)),
        ('L', (-8136.137, 203.006, -7136.137, 203.006)),
        ('L', (-7136.137, 203.006, -7136.137, 403.006)),
        ('L', (-5535.188, 8753.006, -5535.188, 6053.006)),
        ('L', (-5735.188, 8753.006, -5735.188, 6053.006)),
        ('L', (-7036.137, 8853.006, -7036.137, 5953.006)),
        ('L', (-7236.137, 8853.006, -7236.137, 5953.006)),
        ('L', (-7036.137, 8953.006, -5635.188, 8953.006)),
        ('L', (-7036.137, 8753.006, -5735.188, 8753.006)),
        ('L', (-5635.188, 8953.006, 113.863, 8953.006)),
        ('L', (-5535.188, 8753.006, 213.863, 8753.006)),
        ('L', (-5535.188, 6053.006, -4086.137, 6053.006)),
        ('L', (-5635.188, 5853.006, -4286.137, 5853.006)),
        ('L', (313.863, 8953.006, 313.863, 9078.006)),
        ('L', (113.863, 9078.006, 113.863, 8953.006)),
        ('L', (10063.863, -8146.994, -4186.137, -8146.994)),
        ('L', (9963.863, -7946.994, -4086.137, -7946.994)),
        ('L', (313.863, 8953.006, 2413.863, 8953.006)),
        ('L', (213.863, 8753.006, 2413.863, 8753.006)),
        ('L', (2413.863, 8953.006, 2413.863, 8753.006)),
    ]),
    ('铺位分割线', '#50637a', [
        ('A', (3065.172, 8603.006, 5663.022, 3445.011, 10813.863, 833.006)),
        ('L', (11513.863, 833.006, 19213.863, 833.006)),
        ('A', (3050.339, 8600.775, 5652.406, 3434.414, 10811.606, 818.177)),
        ('L', (11513.849, 818.006, 19213.849, 818.006)),
    ]),
    ('门及开启弧', '#047c6d', [
        ('L', (-14135.856, 303.006, -14135.856, -86.994)),
        ('L', (-14115.856, 303.006, -14115.856, -86.994)),
        ('L', (-14135.856, 303.006, -14115.856, 303.006)),
        ('L', (-14115.856, -86.994, -14135.856, -86.994)),
        ('A', (-13735.856, 303.006, -13846.571, 30.793, -14115.856, -86.866)),
        ('A', (-13355.856, -86.866, -13625.141, 30.793, -13735.856, 303.006)),
        ('L', (-13355.856, 303.006, -13355.856, -86.994)),
        ('L', (-13335.856, 303.006, -13335.856, -86.994)),
        ('L', (-13355.856, -86.994, -13335.856, -86.994)),
        ('L', (-13335.856, 303.006, -13355.856, 303.006)),
        ('L', (-14135.856, 203.006, -13335.856, 203.006)),
        ('L', (-14135.856, 403.006, -13335.856, 403.006)),
        ('A', (-8242.804, 1054.507, -8735.974, 818.515, -8936.137, 309.748)),
        ('A', (-8936.137, 309.748, -9136.3, 818.515, -9629.47, 1054.507)),
        ('L', (-9602.804, 936.934, -9602.804, 678.308)),
        ('L', (-9709.47, 936.934, -9709.47, 678.308)),
        ('L', (-9629.47, 1056.414, -9629.47, 309.748)),
        ('L', (-9736.137, 309.748, -9629.47, 309.748)),
        ('L', (-9736.137, 309.748, -9736.137, 203.081)),
        ('L', (-9682.804, 1056.414, -9682.804, 203.081)),
        ('L', (-9736.137, 203.081, -9682.804, 203.081)),
        ('L', (-8162.804, 936.934, -8162.804, 678.308)),
        ('L', (-8269.47, 936.934, -8269.47, 678.308)),
        ('L', (-8189.47, 1056.414, -8189.47, 203.081)),
        ('L', (-8136.137, 309.748, -8136.137, 203.081)),
        ('L', (-8136.137, 309.748, -8242.804, 309.748)),
        ('L', (-8136.137, 203.081, -8189.47, 203.081)),
        ('L', (-8242.804, 1056.414, -8242.804, 309.748)),
        ('L', (-8189.47, 1056.414, -8242.804, 1056.414)),
        ('L', (-9682.804, 1056.414, -9629.47, 1056.414)),
        ('L', (-9709.47, 936.934, -9682.804, 936.934)),
        ('L', (-9602.804, 936.934, -9629.47, 936.934)),
        ('L', (-9709.47, 678.308, -9682.804, 678.308)),
        ('L', (-9602.804, 678.308, -9629.47, 678.308)),
        ('L', (-8269.47, 936.934, -8242.804, 936.934)),
        ('L', (-8162.804, 936.934, -8189.47, 936.934)),
        ('L', (-8269.47, 678.308, -8242.804, 678.308)),
        ('L', (-8162.804, 678.308, -8189.47, 678.308)),
        ('A', (-8041.399, 1640.128, -7814.965, 2250.019, -7216.838, 2505.917)),
        ('L', (-7216.838, 1598.9, -8041.399, 1598.9)),
        ('L', (-8041.399, 1640.128, -7216.838, 1640.128)),
        ('L', (-7216.838, 1640.128, -7216.838, 1598.9)),
        ('L', (-7134.381, 1557.672, -7216.838, 1557.672)),
        ('L', (-7216.838, 1557.672, -7216.838, 1598.9)),
        ('L', (-7216.838, 1598.9, -7175.61, 1598.9)),
        ('L', (-7175.61, 1598.9, -7175.61, 1640.128)),
        ('L', (-7134.381, 1640.128, -7134.381, 1557.672)),
        ('L', (-7175.61, 1640.128, -7134.381, 1640.128)),
        ('L', (-7918.294, 1675.002, -7759.645, 1675.002)),
        ('L', (-7918.294, 1564.025, -7759.645, 1564.025)),
        ('L', (-8041.399, 1598.9, -8041.399, 1640.128)),
        ('L', (-7134.381, 2464.689, -7134.381, 2547.145)),
        ('L', (-7175.61, 2464.689, -7134.381, 2464.689)),
        ('L', (-7175.61, 2505.917, -7175.61, 2464.689)),
        ('L', (-7216.838, 2505.917, -7175.61, 2505.917)),
        ('L', (-7216.838, 2547.145, -7216.838, 2505.917)),
        ('L', (-7134.381, 2547.145, -7216.838, 2547.145)),
        ('L', (-7918.294, 1564.025, -7918.294, 1598.9)),
        ('L', (-7759.645, 1564.025, -7759.645, 1598.9)),
        ('L', (-7918.294, 1640.128, -7918.294, 1675.002)),
        ('L', (-7759.645, 1640.128, -7759.645, 1675.002)),
        ('L', (-7236.137, 2553.006, -7236.137, 1553.006)),
        ('L', (-7036.137, 2553.006, -7036.137, 1553.006)),
        ('A', (-8041.399, 4190.128, -7814.965, 4800.019, -7216.838, 5055.917)),
        ('L', (-7216.838, 4148.9, -8041.399, 4148.9)),
        ('L', (-8041.399, 4190.128, -7216.838, 4190.128)),
        ('L', (-7216.838, 4190.128, -7216.838, 4148.9)),
        ('L', (-7134.381, 4107.672, -7216.838, 4107.672)),
        ('L', (-7216.838, 4107.672, -7216.838, 4148.9)),
        ('L', (-7216.838, 4148.9, -7175.61, 4148.9)),
        ('L', (-7175.61, 4148.9, -7175.61, 4190.128)),
        ('L', (-7134.381, 4190.128, -7134.381, 4107.672)),
        ('L', (-7175.61, 4190.128, -7134.381, 4190.128)),
        ('L', (-7918.294, 4225.002, -7759.645, 4225.002)),
        ('L', (-7918.294, 4114.025, -7759.645, 4114.025)),
        ('L', (-8041.399, 4148.9, -8041.399, 4190.128)),
        ('L', (-7134.381, 5014.689, -7134.381, 5097.145)),
        ('L', (-7175.61, 5014.689, -7134.381, 5014.689)),
        ('L', (-7175.61, 5055.917, -7175.61, 5014.689)),
        ('L', (-7216.838, 5055.917, -7175.61, 5055.917)),
        ('L', (-7216.838, 5097.145, -7216.838, 5055.917)),
        ('L', (-7134.381, 5097.145, -7216.838, 5097.145)),
        ('L', (-7918.294, 4114.025, -7918.294, 4148.9)),
        ('L', (-7759.645, 4114.025, -7759.645, 4148.9)),
        ('L', (-7918.294, 4190.128, -7918.294, 4225.002)),
        ('L', (-7759.645, 4190.128, -7759.645, 4225.002)),
        ('L', (-7236.137, 5103.006, -7236.137, 4103.006)),
        ('L', (-7036.137, 5103.006, -7036.137, 4103.006)),
        ('L', (14463.825, 818.006, 16263.825, 818.006)),
        ('L', (16263.825, 818.006, 16263.825, 833.006)),
        ('L', (16263.825, 833.006, 14463.825, 833.006)),
        ('L', (14463.825, 833.006, 14463.825, 818.006)),
        ('L', (16248.825, 1725.506, 16248.825, 825.506)),
        ('L', (16248.825, 825.506, 16263.825, 825.506)),
        ('L', (16263.825, 825.506, 16263.825, 1725.506)),
        ('L', (16263.825, 1725.506, 16248.825, 1725.506)),
        ('A', (16296.373, 1634.372, 16310.322, 1648.321, 16324.271, 1634.372)),
        ('A', (16324.271, 1634.372, 16310.322, 1620.422, 16296.373, 1634.372)),
        ('L', (16248.825, 1641.346, 16214.408, 1641.346)),
        ('L', (16248.825, 1627.397, 16214.408, 1627.397)),
        ('A', (16188.379, 1634.372, 16202.328, 1648.321, 16216.277, 1634.372)),
        ('A', (16216.277, 1634.372, 16202.328, 1620.422, 16188.379, 1634.372)),
        ('L', (16263.825, 1641.346, 16298.242, 1641.346)),
        ('L', (16263.825, 1627.397, 16298.242, 1627.397)),
        ('L', (16248.825, -74.494, 16248.825, 825.506)),
        ('L', (16263.825, 825.506, 16263.825, -74.494)),
        ('L', (16263.825, -74.494, 16248.825, -74.494)),
        ('A', (16296.373, 16.641, 16310.322, 30.59, 16324.271, 16.641)),
        ('A', (16324.271, 16.641, 16310.322, 2.692, 16296.373, 16.641)),
        ('L', (16248.825, 9.666, 16214.408, 9.666)),
        ('L', (16248.825, 23.615, 16214.408, 23.615)),
        ('A', (16188.379, 16.641, 16202.328, 30.59, 16216.277, 16.641)),
        ('A', (16216.277, 16.641, 16202.328, 2.692, 16188.379, 16.641)),
        ('L', (16263.825, 9.666, 16298.242, 9.666)),
        ('L', (16263.825, 23.615, 16298.242, 23.615)),
        ('A', (15363.825, 825.506, 15625.21, 1464.121, 16263.825, 1725.506)),
        ('A', (16263.825, -74.494, 15625.21, 186.891, 15363.825, 825.506)),
        ('L', (14478.825, 1725.506, 14478.825, 825.506)),
        ('L', (14478.825, 825.506, 14463.825, 825.506)),
        ('L', (14463.825, 825.506, 14463.825, 1725.506)),
        ('L', (14463.825, 1725.506, 14478.825, 1725.506)),
        ('A', (14403.379, 1634.372, 14417.328, 1648.321, 14431.277, 1634.372)),
        ('A', (14431.277, 1634.372, 14417.328, 1620.422, 14403.379, 1634.372)),
        ('L', (14478.825, 1641.346, 14513.242, 1641.346)),
        ('L', (14478.825, 1627.397, 14513.242, 1627.397)),
        ('A', (14511.373, 1634.372, 14525.322, 1648.321, 14539.271, 1634.372)),
        ('A', (14539.271, 1634.372, 14525.322, 1620.422, 14511.373, 1634.372)),
        ('L', (14463.825, 1641.346, 14429.408, 1641.346)),
        ('L', (14463.825, 1627.397, 14429.408, 1627.397)),
        ('L', (14478.825, -74.494, 14478.825, 825.506)),
        ('L', (14463.825, 825.506, 14463.825, -74.494)),
        ('L', (14463.825, -74.494, 14478.825, -74.494)),
        ('A', (14403.379, 16.641, 14417.328, 30.59, 14431.277, 16.641)),
        ('A', (14431.277, 16.641, 14417.328, 2.692, 14403.379, 16.641)),
        ('L', (14478.825, 9.666, 14513.242, 9.666)),
        ('L', (14478.825, 23.615, 14513.242, 23.615)),
        ('A', (14511.373, 16.641, 14525.322, 30.59, 14539.271, 16.641)),
        ('A', (14539.271, 16.641, 14525.322, 2.692, 14511.373, 16.641)),
        ('L', (14463.825, 9.666, 14429.408, 9.666)),
        ('L', (14463.825, 23.615, 14429.408, 23.615)),
        ('A', (14463.825, 1725.506, 15102.44, 1464.121, 15363.825, 825.506)),
        ('A', (15363.825, 825.506, 15102.44, 186.891, 14463.825, -74.494)),
        ('L', (14613.825, 818.006, 16113.825, 818.006)),
        ('L', (16113.825, 818.006, 16113.825, 833.006)),
        ('L', (16113.825, 833.006, 14613.825, 833.006)),
        ('L', (14613.825, 833.006, 14613.825, 818.006)),
        ('L', (16098.825, 1575.506, 16098.825, 825.506)),
        ('L', (16098.825, 825.506, 16113.825, 825.506)),
        ('L', (16113.825, 825.506, 16113.825, 1575.506)),
        ('L', (16113.825, 1575.506, 16098.825, 1575.506)),
        ('A', (16146.373, 1484.372, 16160.322, 1498.321, 16174.271, 1484.372)),
        ('A', (16174.271, 1484.372, 16160.322, 1470.422, 16146.373, 1484.372)),
        ('L', (16098.825, 1491.346, 16064.408, 1491.346)),
        ('L', (16098.825, 1477.397, 16064.408, 1477.397)),
        ('A', (16038.379, 1484.372, 16052.328, 1498.321, 16066.277, 1484.372)),
        ('A', (16066.277, 1484.372, 16052.328, 1470.422, 16038.379, 1484.372)),
        ('L', (16113.825, 1491.346, 16148.242, 1491.346)),
        ('L', (16113.825, 1477.397, 16148.242, 1477.397)),
        ('L', (16098.825, 75.506, 16098.825, 825.506)),
        ('L', (16113.825, 825.506, 16113.825, 75.506)),
        ('L', (16113.825, 75.506, 16098.825, 75.506)),
        ('A', (16146.373, 166.641, 16160.322, 180.59, 16174.271, 166.641)),
        ('A', (16174.271, 166.641, 16160.322, 152.692, 16146.373, 166.641)),
        ('L', (16098.825, 159.666, 16064.408, 159.666)),
        ('L', (16098.825, 173.615, 16064.408, 173.615)),
        ('A', (16038.379, 166.641, 16052.328, 180.59, 16066.277, 166.641)),
        ('A', (16066.277, 166.641, 16052.328, 152.692, 16038.379, 166.641)),
        ('L', (16113.825, 159.666, 16148.242, 159.666)),
        ('L', (16113.825, 173.615, 16148.242, 173.615)),
        ('A', (16113.825, 75.506, 15581.271, 292.953, 15363.825, 825.506)),
        ('A', (15363.825, 825.506, 15581.271, 1358.06, 16113.825, 1575.506)),
        ('L', (14628.825, 1575.506, 14628.825, 825.506)),
        ('L', (14628.825, 825.506, 14613.825, 825.506)),
        ('L', (14613.825, 825.506, 14613.825, 1575.506)),
        ('L', (14613.825, 1575.506, 14628.825, 1575.506)),
        ('A', (14553.379, 1484.372, 14567.328, 1498.321, 14581.277, 1484.372)),
        ('A', (14581.277, 1484.372, 14567.328, 1470.422, 14553.379, 1484.372)),
        ('L', (14628.825, 1491.346, 14663.242, 1491.346)),
        ('L', (14628.825, 1477.397, 14663.242, 1477.397)),
        ('A', (14661.373, 1484.372, 14675.322, 1498.321, 14689.271, 1484.372)),
        ('A', (14689.271, 1484.372, 14675.322, 1470.422, 14661.373, 1484.372)),
        ('L', (14613.825, 1491.346, 14579.408, 1491.346)),
        ('L', (14613.825, 1477.397, 14579.408, 1477.397)),
        ('L', (14628.825, 75.506, 14628.825, 825.506)),
        ('L', (14613.825, 825.506, 14613.825, 75.506)),
        ('L', (14613.825, 75.506, 14628.825, 75.506)),
        ('A', (14553.379, 166.641, 14567.328, 180.59, 14581.277, 166.641)),
        ('A', (14581.277, 166.641, 14567.328, 152.692, 14553.379, 166.641)),
        ('L', (14628.825, 159.666, 14663.242, 159.666)),
        ('L', (14628.825, 173.615, 14663.242, 173.615)),
        ('A', (14661.373, 166.641, 14675.322, 180.59, 14689.271, 166.641)),
        ('A', (14689.271, 166.641, 14675.322, 152.692, 14661.373, 166.641)),
        ('L', (14613.825, 159.666, 14579.408, 159.666)),
        ('L', (14613.825, 173.615, 14579.408, 173.615)),
        ('A', (15363.825, 825.506, 15146.379, 292.953, 14613.825, 75.506)),
        ('A', (14613.825, 1575.506, 15146.379, 1358.06, 15363.825, 825.506)),
        ('L', (4537.793, 4763.102, 5688.914, 3379.295)),
        ('L', (5688.914, 3379.295, 5700.445, 3388.888)),
        ('L', (5700.445, 3388.888, 4549.325, 4772.695)),
        ('L', (4549.325, 4772.695, 4537.793, 4763.102)),
        ('L', (6376.99, 3971.184, 5685.087, 3395.623)),
        ('L', (5685.087, 3395.623, 5694.68, 3384.091)),
        ('L', (5694.68, 3384.091, 6386.583, 3959.652)),
        ('L', (6386.583, 3959.652, 6376.99, 3971.184)),
        ('A', (6337.335, 3876.348, 6356.98, 3874.545, 6355.177, 3854.9)),
        ('A', (6355.177, 3854.9, 6335.532, 3856.703, 6337.335, 3876.348)),
        ('L', (6312.29, 3917.362, 6290.28, 3943.821)),
        ('L', (6301.566, 3908.442, 6279.556, 3934.901)),
        ('A', (6268.272, 3959.372, 6287.916, 3957.569, 6286.113, 3937.924)),
        ('A', (6286.113, 3937.924, 6266.468, 3939.727, 6268.272, 3959.372)),
        ('L', (6321.882, 3905.831, 6343.892, 3879.371)),
        ('L', (6311.158, 3896.91, 6333.168, 3870.451)),
        ('L', (4993.184, 2820.063, 5685.087, 3395.623)),
        ('L', (5694.68, 3384.091, 5002.776, 2808.531)),
        ('L', (5002.776, 2808.531, 4993.184, 2820.063)),
        ('A', (5093.654, 2841.79, 5113.298, 2839.987, 5111.495, 2820.343)),
        ('A', (5111.495, 2820.343, 5091.85, 2822.146, 5093.654, 2841.79)),
        ('L', (5057.884, 2873.884, 5035.874, 2900.343)),
        ('L', (5068.608, 2882.805, 5046.598, 2909.264)),
        ('A', (5024.59, 2924.814, 5044.234, 2923.011, 5042.431, 2903.367)),
        ('A', (5042.431, 2903.367, 5022.787, 2905.17, 5024.59, 2924.814)),
        ('L', (5067.477, 2862.352, 5089.487, 2835.893)),
        ('L', (5078.201, 2871.273, 5100.211, 2844.814)),
        ('A', (5119.119, 4075.995, 5777.233, 4283.449, 6386.583, 3959.652)),
        ('A', (5002.776, 2808.531, 4795.322, 3466.645, 5119.119, 4075.995)),
        ('L', (5245.055, 5331.927, 4553.152, 4756.366)),
        ('L', (4553.152, 4756.366, 4543.559, 4767.898)),
        ('L', (4543.559, 4767.898, 5235.462, 5343.459)),
        ('L', (5235.462, 5343.459, 5245.055, 5331.927)),
        ('A', (5126.744, 5331.647, 5146.388, 5329.844, 5144.585, 5310.199)),
        ('A', (5144.585, 5310.199, 5124.94, 5312.003, 5126.744, 5331.647)),
        ('L', (5180.354, 5278.106, 5202.364, 5251.647)),
        ('L', (5169.63, 5269.185, 5191.64, 5242.726)),
        ('A', (5195.807, 5248.623, 5215.452, 5246.82, 5213.649, 5227.175)),
        ('A', (5213.649, 5227.175, 5194.004, 5228.978, 5195.807, 5248.623)),
        ('L', (5170.762, 5289.637, 5148.752, 5316.096)),
        ('L', (5160.038, 5280.717, 5138.028, 5307.176)),
        ('L', (3861.248, 4180.806, 4553.152, 4756.366)),
        ('L', (4543.559, 4767.898, 3851.655, 4192.338)),
        ('L', (3851.655, 4192.338, 3861.248, 4180.806)),
        ('A', (3883.062, 4297.09, 3902.706, 4295.286, 3900.903, 4275.642)),
        ('A', (3900.903, 4275.642, 3881.259, 4277.445, 3883.062, 4297.09)),
        ('L', (3925.949, 4234.627, 3947.959, 4208.168)),
        ('L', (3936.673, 4243.548, 3958.683, 4217.089)),
        ('A', (3952.126, 4214.065, 3971.77, 4212.262, 3969.967, 4192.618)),
        ('A', (3969.967, 4192.618, 3950.322, 4194.421, 3952.126, 4214.065)),
        ('L', (3916.356, 4246.159, 3894.346, 4272.618)),
        ('L', (3927.08, 4255.08, 3905.07, 4281.539)),
        ('A', (5235.462, 5343.459, 5442.916, 4685.344, 5119.119, 4075.995)),
        ('A', (5119.119, 4075.995, 4461.005, 3868.541, 3851.655, 4192.338)),
        ('L', (4633.72, 4647.785, 5592.987, 3494.612)),
        ('L', (5592.987, 3494.612, 5604.519, 3504.205)),
        ('L', (5604.519, 3504.205, 4645.251, 4657.377)),
        ('L', (4645.251, 4657.377, 4633.72, 4647.785)),
        ('L', (6165.746, 3990.574, 5589.16, 3510.94)),
        ('L', (5589.16, 3510.94, 5598.753, 3499.409)),
        ('L', (5598.753, 3499.409, 6175.339, 3979.042)),
        ('L', (6175.339, 3979.042, 6165.746, 3990.574)),
        ('A', (6126.091, 3895.738, 6145.736, 3893.935, 6143.933, 3874.291)),
        ('A', (6143.933, 3874.291, 6124.288, 3876.094, 6126.091, 3895.738)),
        ('L', (6101.046, 3936.753, 6079.036, 3963.212)),
        ('L', (6090.322, 3927.832, 6068.312, 3954.291)),
        ('A', (6057.028, 3978.763, 6076.672, 3976.959, 6074.869, 3957.315)),
        ('A', (6074.869, 3957.315, 6055.224, 3959.118, 6057.028, 3978.763)),
        ('L', (6110.638, 3925.221, 6132.648, 3898.762)),
        ('L', (6099.915, 3916.3, 6121.924, 3889.841)),
        ('L', (5012.574, 3031.307, 5589.16, 3510.94)),
        ('L', (5598.753, 3499.409, 5022.167, 3019.775)),
        ('L', (5022.167, 3019.775, 5012.574, 3031.307)),
        ('A', (5113.044, 3053.034, 5132.689, 3051.231, 5130.885, 3031.587)),
        ('A', (5130.885, 3031.587, 5111.241, 3033.39, 5113.044, 3053.034)),
        ('L', (5077.275, 3085.128, 5055.265, 3111.587)),
        ('L', (5087.998, 3094.049, 5065.988, 3120.508)),
        ('A', (5043.98, 3136.058, 5063.625, 3134.255, 5061.822, 3114.611)),
        ('A', (5061.822, 3114.611, 5042.177, 3116.414, 5043.98, 3136.058)),
        ('L', (5086.867, 3073.596, 5108.877, 3047.137)),
        ('L', (5097.591, 3082.517, 5119.601, 3056.058)),
        ('A', (5022.167, 3019.775, 4848.761, 3568.252, 5119.119, 4075.995)),
        ('A', (5119.119, 4075.995, 5667.596, 4249.4, 6175.339, 3979.042)),
        ('L', (5225.664, 5120.683, 4649.078, 4641.049)),
        ('L', (4649.078, 4641.049, 4639.486, 4652.581)),
        ('L', (4639.486, 4652.581, 5216.072, 5132.215)),
        ('L', (5216.072, 5132.215, 5225.664, 5120.683)),
        ('A', (5107.353, 5120.403, 5126.998, 5118.6, 5125.194, 5098.955)),
        ('A', (5125.194, 5098.955, 5105.55, 5100.759, 5107.353, 5120.403)),
        ('L', (5160.964, 5066.862, 5182.974, 5040.403)),
        ('L', (5150.24, 5057.941, 5172.25, 5031.482)),
        ('A', (5176.417, 5037.379, 5196.061, 5035.576, 5194.258, 5015.931)),
        ('A', (5194.258, 5015.931, 5174.614, 5017.734, 5176.417, 5037.379)),
        ('L', (5151.371, 5078.393, 5129.361, 5104.852)),
        ('L', (5140.647, 5069.473, 5118.637, 5095.932)),
        ('L', (4072.492, 4161.416, 4649.078, 4641.049)),
        ('L', (4639.486, 4652.581, 4062.899, 4172.947)),
        ('L', (4062.899, 4172.947, 4072.492, 4161.416)),
        ('A', (4094.306, 4277.699, 4113.95, 4275.896, 4112.147, 4256.251)),
        ('A', (4112.147, 4256.251, 4092.503, 4258.054, 4094.306, 4277.699)),
        ('L', (4137.193, 4215.237, 4159.203, 4188.778)),
        ('L', (4147.917, 4224.158, 4169.927, 4197.698)),
        ('A', (4163.37, 4194.675, 4183.014, 4192.872, 4181.211, 4173.227)),
        ('A', (4181.211, 4173.227, 4161.566, 4175.03, 4163.37, 4194.675)),
        ('L', (4127.6, 4226.769, 4105.59, 4253.228)),
        ('L', (4138.324, 4235.689, 4116.314, 4262.148)),
        ('A', (5119.119, 4075.995, 4570.642, 3902.59, 4062.899, 4172.947)),
        ('A', (5216.072, 5132.215, 5389.477, 4583.738, 5119.119, 4075.995)),
    ]),
    ('装饰完成面', '#64748b', [
        ('L', (2313.863, 9053.006, 413.863, 9053.006)),
        ('L', (2313.863, 9053.006, 2313.863, 9078.006)),
        ('L', (413.863, 9078.006, 413.863, 9053.006)),
        ('L', (-9736.137, 403.006, -9736.137, 453.006)),
        ('L', (-9736.137, 453.006, -12026.137, 453.006)),
        ('L', (-12026.137, 453.006, -12026.137, 528.006)),
        ('L', (-8136.137, 453.006, -7436.137, 453.006)),
        ('L', (-7436.137, 453.006, -7436.137, 778.006)),
        ('L', (-5860.188, 9003.006, 63.87, 9003.006)),
        ('L', (63.87, 9003.006, 63.88, 9078.006)),
        ('L', (10813.863, 511.945, 11513.863, 511.945)),
        ('L', (2887.169, 8576.266, 2887.169, 8603.006)),
    ]),
    ('店面收边', '#77618c', [
        ('L', (19163.863, 853.006, 19163.863, 1023.006)),
        ('L', (19163.863, 1023.006, 19183.863, 1023.006)),
        ('L', (19183.863, 1023.006, 19183.863, 1003.006)),
        ('L', (19183.863, 1003.006, 19788.863, 1003.006)),
        ('L', (19163.863, 853.006, 19163.863, 782.944)),
        ('L', (19163.863, 782.944, 19213.863, 782.944)),
        ('L', (11563.863, 653.006, 11563.863, 1023.006)),
        ('L', (11563.863, 1023.006, 11543.863, 1023.006)),
        ('L', (11543.863, 1023.006, 11543.863, 1003.006)),
        ('L', (11543.863, 1003.006, 10783.863, 1003.006)),
        ('L', (10783.863, 1003.006, 10783.863, 1023.006)),
        ('L', (10783.863, 1023.006, 10763.863, 1023.006)),
        ('L', (10763.863, 1023.006, 10763.863, 653.006)),
        ('L', (11563.863, 653.006, 11563.863, 511.945)),
        ('L', (11563.863, 511.945, 11513.863, 511.945)),
        ('L', (10813.863, 511.945, 10763.863, 511.945)),
        ('L', (10763.863, 511.945, 10763.863, 653.006)),
        ('L', (3063.863, 8553.006, 3233.863, 8553.006)),
        ('L', (3233.863, 8553.006, 3233.863, 8573.006)),
        ('L', (3233.863, 8573.006, 3213.863, 8573.006)),
        ('L', (3213.863, 8573.006, 3213.863, 9383.006)),
        ('L', (3213.863, 9383.006, 3233.863, 9383.006)),
        ('L', (3233.863, 9383.006, 3233.863, 9403.006)),
        ('L', (3233.863, 9403.006, 3063.863, 9403.006)),
        ('L', (3063.863, 8553.006, 2993.801, 8553.006)),
        ('L', (2993.801, 8553.006, 2993.801, 8603.006)),
        ('L', (2993.801, 9353.006, 2993.801, 9403.006)),
        ('L', (2993.801, 9403.006, 3063.863, 9403.006)),
    ]),
    ('门楣', '#77859b', [
        ('A', (3134.395, 8613.405, 5712.587, 3494.44, 10824.452, 902.201)),
        ('A', (2887.169, 8576.266, 5535.568, 3317.907, 10786.634, 655.078)),
        ('L', (19788.863, 653.006, 11513.863, 653.006)),
        ('L', (19788.863, 903.006, 11513.863, 903.006)),
    ]),
]


if __name__ == "__main__":
    floor_2f_01_02()
