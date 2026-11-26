"""通用平面标识：参数化的图形，与项目坐标系无关，可以在别的项目里复用。

约定
- 每个函数只画几何，**不设 label、不设颜色**：由调用方（circulation.py / board）决定；
- 所有线都用细长矩形，不用 `bd.Line` / `bd.CenterArc`：开放边会让 DXF 的闭合轮廓检查报错；
- `bd.` 的属性只在函数体内读（模块级读属性会让脚本进程自己加载内核）。
"""

import math

import build123d as bd


def _swing_arc_points(hinge_x: float, hinge_y: float, radius: float, thickness: float,
                      sign: float, segments: int = 24) -> list[tuple[float, float]]:
    """90° 环扇形轮廓点（门开启弧的墨线），sign=+1 向上张、-1 向下张。"""
    outer = radius + thickness
    points: list[tuple[float, float]] = []
    for i in range(segments + 1):
        angle = (math.pi / 2) * i / segments
        points.append((hinge_x + outer * math.cos(angle),
                       hinge_y + sign * outer * math.sin(angle)))
    for i in range(segments, -1, -1):
        angle = (math.pi / 2) * i / segments
        points.append((hinge_x + radius * math.cos(angle),
                       hinge_y + sign * radius * math.sin(angle)))
    return points


def entry_symbol(
    *,
    hinge_x: float,
    hinge_y: float,
    opening: float,
    direction: float = 1.0,
    line_width: float = 40,
) -> "bd.Sketch":
    """一个玄关（门）符号：门扇 + 90° 开启弧 + 门槛线 + 铰点。

    建筑平面图惯例：门扇贴一侧门垛、垂直于墙、向场内开 90°，开启弧扫过洞口宽度。
    - `direction=+1` 门向 +y 打开，`-1` 向 -y；
    - 门槛线画在 `hinge_y` 这一侧（即墙内沿）；
    - 门扇长取 `opening - 100`，避免尖端顶到另一侧门垛。
    """
    radius = opening - 100
    leaf_y = hinge_y if direction > 0 else hinge_y - radius
    sill_y = hinge_y if direction > 0 else hinge_y - line_width

    with bd.BuildSketch() as builder:
        # 门扇
        with bd.Locations((hinge_x, leaf_y)):
            bd.Rectangle(line_width, radius, align=(bd.Align.MIN, bd.Align.MIN))
        # 开启弧
        bd.Polygon(*_swing_arc_points(hinge_x, hinge_y, radius, line_width, direction),
                   align=None)
        # 门槛线
        with bd.Locations((hinge_x, sill_y)):
            bd.Rectangle(opening, line_width, align=(bd.Align.MIN, bd.Align.MIN))
        # 铰点
        with bd.Locations((hinge_x, hinge_y)):
            bd.Circle(line_width * 2)
    return builder.sketch


def stair_symbol(
    *,
    origin_x: float,
    width: float = 1500,
    tread: float = 250,
    count: int = 10,
    line_width: float = 40,
) -> "bd.Sketch":
    """平面楼梯符号：边梁 + 封边 + 踏步线 + 上行箭头 + 起点圆点 + 剖断斜线。

    梯段从 `origin_x` 起向 +x 伸出 `count × tread`，占 `width` 宽；
    上行方向为 -x（朝 `origin_x` 那一端）。
    """
    length = count * tread
    cut_index = count // 2

    with bd.BuildSketch() as builder:
        # 梯段轮廓：两侧边梁 + 两端封边，保证平面占位正好 length × width
        for y in (0.0, width - line_width):
            with bd.Locations((origin_x, y)):
                bd.Rectangle(length, line_width, align=(bd.Align.MIN, bd.Align.MIN))
        for x in (origin_x, origin_x + length - line_width):
            with bd.Locations((x, 0)):
                bd.Rectangle(line_width, width, align=(bd.Align.MIN, bd.Align.MIN))

        # 踏步线（跳过剖断的那一级）
        for i in range(1, count):
            if i == cut_index:
                continue
            with bd.Locations((origin_x + i * tread - line_width / 2, 0)):
                bd.Rectangle(line_width, width, align=(bd.Align.MIN, bd.Align.MIN))

        mid_y = width / 2

        # 上行箭头：杆 + 三角头（朝 -x）
        with bd.Locations((origin_x + length * 0.48, mid_y - line_width / 2)):
            bd.Rectangle(length * 0.32, line_width, align=(bd.Align.MIN, bd.Align.MIN))
        with bd.Locations((origin_x + length * 0.48, mid_y)):
            bd.Polygon(
                (0, 0),
                (length * 0.16, length * 0.16),
                (length * 0.16, -length * 0.16),
                align=None,
            )

        # 起点圆点
        with bd.Locations((origin_x + length * 0.82, mid_y)):
            bd.Circle(line_width * 1.5)

        # 剖断斜线
        with bd.Locations((origin_x + cut_index * tread, mid_y)):
            bd.Rectangle(line_width, width * 0.95, rotation=30,
                         align=(bd.Align.CENTER, bd.Align.CENTER))
    return builder.sketch


def hatch_in_rect(
    *,
    x0: float,
    y0: float,
    width: float,
    height: float,
    spacing: float = 600,
    line_width: float = 40,
    angle: float = 45.0,
    cut: bool = False,
) -> "bd.Sketch":
    """在矩形内画等距斜线阴影：先铺长斜线，再与矩形求交裁剪。

    `cut=True` 时不返回阴影线本身，而是返回「矩形减去阴影线」的结果 ——
    即把阴影做成从面里挖掉的斜槽。用途：阴影与面必须合成同一个 part、
    又只能有一种颜色时，叠加的画法会被并集吞掉，只能改成挖槽。
    """
    panel = bd.Pos(x0, y0) * bd.Rectangle(width, height, align=(bd.Align.MIN, bd.Align.MIN))

    cx, cy = x0 + width / 2, y0 + height / 2
    half_diagonal = math.hypot(width, height) / 2
    steps = int(half_diagonal / spacing) + 1
    radians = math.radians(angle)
    normal_x, normal_y = -math.sin(radians), math.cos(radians)
    length = 2 * half_diagonal + 2 * spacing

    lines = None
    for k in range(-steps, steps + 1):
        piece = bd.Pos(cx + k * spacing * normal_x, cy + k * spacing * normal_y) * bd.Rectangle(
            length, line_width, rotation=angle,
            align=(bd.Align.CENTER, bd.Align.CENTER),
        )
        lines = piece if lines is None else lines + piece

    clipped = panel & lines
    return panel - clipped if cut else clipped
