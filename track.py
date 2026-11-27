"""RC 赛道（P1 平面）：闭合路面环 + 边线 + 起终点格。

走线（逆时针，单位 mm，z=0）：

    下直道 y=4000，到 x≈14400 转北
      → SW1 沿 sill 西侧上行（x=14400）
      → 顶部 R1800 回头弯（跨 sill 到东侧，SW2 x=18000）
      → SW2 下行到 y≈5800
      → 底部 R1800 回头弯（到 SW3 x=21600）
      → SW3 上行，在 (21600,14500) 以 90° 弯接回上直道
      → 上直道向西，经 D/E 两个 45° 弯、F 和 A 两个 90° 弯回到起点

- 可建造区 x 0–23500 / y 2500–16000；外缘净距左/下/上 0、右 400；
- 车道 3000，中心线：下直道 y=4000，上直道 y=14500；
- 右侧三条折返车道 SW1/SW2/SW3 = 14400 / 18000 / 21600，间距 3600，回头弯 R1800；
  其余大弯 R2500；
- 起终点在操控台正前方（x 9500–10000），12×2 黑白格。

几何做法
- 中心线用直线段 + 圆弧段顺序拼接，再按 50 mm / 2° 采样成闭合多边形；
  这样 180° 回头弯和混合半径都能表达，不依赖 `bd.fillet`（它做不了 180°）。
- 采样后的闭合多边形 `make_face`，再向内外各 offset 1500 得到 3 m 路面环。
- 边线、白格与原来一致：内场 offset 出两条 100 宽条带，白格 250。
"""

import math

import build123d as bd

from cad import model

from resources import text, theme

# ---------------------------------------------------------------- 赛道参数
LANE_WIDTH_MIN = 2400.0      # 任意路段允许的最窄车道
LANE_WIDTH_MAX = 3000.0      # 当前上限
LANE_WIDTH = 3000.0          # 当前统一车道宽（未来可分段取值）

R_MAIN = 2500.0              # 左上 D/E/F/A 与上直道的弯
R_SWITCH = 1800.0            # 右侧三个折返弯（两条 180° + 上下 90°）
BOTTOM_Y = 4000.0            # 下直道中心线
TOP_Y = 14500.0              # 上直道中心线

# 折返车道中心线：SW1 西侧、SW2 跨 sill、SW3 东侧；间距 = 2×R_SWITCH。
SW1_X = 14400.0
SW2_X = 18000.0
SW3_X = 21600.0
TOP_TURN_X = 21600.0         # SW3 与上直道的 90° 弯顶点
TOP_TURN_Y = TOP_Y
HAIRPIN_TOP_Y = 9300.0       # 顶部回头弯圆心高度
HAIRPIN_BOTTOM_Y = 5800.0    # 底部回头弯圆心高度

EDGE_LINE_WIDTH = 100.0      # 边线宽
EDGE_LINE_INSET = 100.0      # 边线距路面外缘的内缩量
START_X = 9500.0             # 起终点格起点（沿行进方向）
START_Y = BOTTOM_Y - LANE_WIDTH / 2   # 下直道外缘 y=2500
START_SQUARE = 250.0
START_ROWS = 2
LABEL_SIZE = 600.0          # 赛段标注字高（Latin，可出字形）

# 赛段标注：L = 直道，T = 弯道，按行驶顺序编号。
# T1 从 L1→L2 之间的下转 90° 开始；左侧 D/E/F/A 连续弯暂不编号。
TRACK_LABELS = (
    ("L1", 6500.0, 4000.0, 0.0),       # 下直道（含起终点）
    ("T1", 13873.0, 4527.0, 0.0),      # L1→L2 下转 90°
    ("L2", SW1_X, 7500.0, 90.0),       # 折返西侧 SW1 上行
    ("T2", 16200.0, 11100.0, 0.0),     # L2→L3 顶部 180°
    ("L3", SW2_X, 7500.0, 90.0),       # 折返东侧 SW2 下行
    ("T3", 19800.0, 4000.0, 0.0),      # L3→L4 底部 180°
    ("L4", SW3_X, 9000.0, 90.0),       # 折返东侧 SW3 上行
    ("T4", 21073.0, 13973.0, 0.0),     # L4→L5 顶部 90°
    ("L5", 14000.0, TOP_Y, 0.0),       # 上直道
)

# 赛道可建造 / 可覆盖区域（P1 平面）：x 0–23500，y 2500–16000。
# 区域包含 sill（x 16500–17000）：P1 允许路面压在 sill 上，3D 阶段再做桥/坡。
BUILD_AREA = (0.0, 2500.0, 23500.0, 16000.0)   # x0, y0, x1, y1

# 赛道外缘到可建造区四边的最小净距：左/下/上 0，右侧 400（通道一侧）。
EDGE_CLEARANCE = {"left": 0.0, "bottom": 0.0, "right": 400.0, "top": 0.0}


# ---------------------------------------------------------------- 校验
def check_lane_width(width: float) -> None:
    """任意路段的车道净宽都必须落在允许范围内。"""
    if not LANE_WIDTH_MIN <= width <= LANE_WIDTH_MAX:
        raise ValueError(
            f"车道宽须在 {LANE_WIDTH_MIN:.0f}–{LANE_WIDTH_MAX:.0f} mm 之间，收到 {width:.0f}"
        )


check_lane_width(LANE_WIDTH)


def check_build_area(shape) -> None:
    """赛道包围盒必须落在可建造区，并满足四边最小净距。"""
    x0, y0, x1, y1 = BUILD_AREA
    x_min = x0 + EDGE_CLEARANCE["left"]
    y_min = y0 + EDGE_CLEARANCE["bottom"]
    x_max = x1 - EDGE_CLEARANCE["right"]
    y_max = y1 - EDGE_CLEARANCE["top"]
    bb = shape.bounding_box()
    tol = 0.01
    if (bb.min.X < x_min - tol or bb.min.Y < y_min - tol
            or bb.max.X > x_max + tol or bb.max.Y > y_max + tol):
        raise ValueError(
            f"赛道越出允许范围 x {x_min:.0f}–{x_max:.0f} / y {y_min:.0f}–{y_max:.0f}："
            f"bounds {bb.min.X:.1f},{bb.min.Y:.1f} – {bb.max.X:.1f},{bb.max.Y:.1f}"
        )


# ---------------------------------------------------------------- 中心线
def _fillet(vertex, d1, d2, radius):
    """圆角几何：(T1, T2, 圆心, 起始角°, 扫角°)。

    d1/d2 为入/出方向的单位向量；十字积 >0 为左转、<0 为右转。
    """
    cross = d1[0] * d2[1] - d1[1] * d2[0]
    phi = math.acos(max(-1.0, min(1.0, d1[0] * d2[0] + d1[1] * d2[1])))
    t = radius * math.tan(phi / 2)
    t1 = (vertex[0] - d1[0] * t, vertex[1] - d1[1] * t)
    t2 = (vertex[0] + d2[0] * t, vertex[1] + d2[1] * t)

    def normal(d):
        return (-d[1], d[0]) if cross > 0 else (d[1], -d[0])

    n1, n2 = normal(d1), normal(d2)
    bx, by = n1[0] + n2[0], n1[1] + n2[1]
    blen = math.hypot(bx, by)
    cx = vertex[0] + bx / blen * radius / math.cos(phi / 2)
    cy = vertex[1] + by / blen * radius / math.cos(phi / 2)
    a0 = math.degrees(math.atan2(t1[1] - cy, t1[0] - cx))
    sweep = math.degrees(phi) * (1 if cross > 0 else -1)
    return t1, t2, (cx, cy), a0, sweep


def _centerline_points(step: float = 50.0, arc_step: float = 2.0):
    """把直线/圆弧路径采样成闭合多边形点列（不重复首点）。"""
    pts: list[tuple[float, float]] = []

    def add(p):
        if not pts or math.dist(pts[-1], p) > 1e-9:
            pts.append(p)

    def line(p0, p1):
        n = max(1, math.ceil(math.dist(p0, p1) / step))
        for i in range(n + 1):
            add((p0[0] + (p1[0] - p0[0]) * i / n,
                 p0[1] + (p1[1] - p0[1]) * i / n))

    def arc(center, radius, start_deg, sweep_deg):
        n = max(1, math.ceil(abs(sweep_deg) / arc_step))
        for i in range(n + 1):
            a = math.radians(start_deg + sweep_deg * i / n)
            add((center[0] + radius * math.cos(a),
                 center[1] + radius * math.sin(a)))

    def corner(vertex, d1, d2, radius):
        t1, _, center, a0, sweep = _fillet(vertex, d1, d2, radius)
        line(pts[-1], t1)
        arc(center, radius, a0, sweep)

    s = math.sqrt(0.5)
    d_sw = (-s, -s)          # 西南（D→E）
    d_w = (-1.0, 0.0)        # 西
    d_s = (0.0, -1.0)        # 南
    d_e = (1.0, 0.0)         # 东
    d_n = (0.0, 1.0)         # 北

    # 起点：A 弯结束、下直道开始处
    pts.append((4000.0, BOTTOM_Y))

    # 下直道 → 90° 北转（R_SWITCH），进入 SW1
    corner((14400.0, BOTTOM_Y), d_e, d_n, R_SWITCH)
    # SW1 上行
    line(pts[-1], (SW1_X, HAIRPIN_TOP_Y))
    # 顶部 180° 回头弯：SW1 北 → SW2 南
    arc((SW1_X + R_SWITCH, HAIRPIN_TOP_Y), R_SWITCH, 180.0, -180.0)
    # SW2 下行
    line(pts[-1], (SW2_X, HAIRPIN_BOTTOM_Y))
    # 底部 180° 回头弯：SW2 南 → SW3 北
    arc((SW2_X + R_SWITCH, HAIRPIN_BOTTOM_Y), R_SWITCH, 180.0, 180.0)
    # SW3 上行 → 90° 西转，进入上直道
    line(pts[-1], (TOP_TURN_X, TOP_TURN_Y - R_SWITCH))
    corner((TOP_TURN_X, TOP_TURN_Y), d_n, d_w, R_SWITCH)

    # 上直道向西 → D（45° 左）→ E（45° 右）→ F（90° 左）→ A（90° 左）
    dt1, dt2, _, _, _ = _fillet((11000.0, TOP_Y), d_w, d_sw, R_MAIN)
    corner((11000.0, TOP_Y), d_w, d_sw, R_MAIN)
    et1, et2, _, _, _ = _fillet((7500.0, 11000.0), d_sw, d_w, R_MAIN)
    line(dt2, et1)
    corner((7500.0, 11000.0), d_sw, d_w, R_MAIN)
    ft1, ft2, _, _, _ = _fillet((1500.0, 11000.0), d_w, d_s, R_MAIN)
    line(et2, ft1)
    corner((1500.0, 11000.0), d_w, d_s, R_MAIN)
    at1, at2, _, _, _ = _fillet((1500.0, BOTTOM_Y), d_s, d_e, R_MAIN)
    line(ft2, at1)
    corner((1500.0, BOTTOM_Y), d_s, d_e, R_MAIN)

    if math.dist(pts[-1], pts[0]) < 1e-6:
        pts.pop()
    return pts


def _infield() -> "bd.Face":
    """采样中心线 → 闭合内场 face；路面环由它的正负 offset 得到。"""
    points = _centerline_points()
    outline = bd.Polyline(*points, close=True)
    return bd.make_face(outline)


# ---------------------------------------------------------------- 两个 part
def _surface(infield: "bd.Face") -> "bd.Sketch":
    """路面环：内场向外扩半宽、向内缩半宽，两 face 相减。"""
    half = LANE_WIDTH / 2
    band = bd.offset(infield, half) - bd.offset(infield, -half)
    band.label = text.TRACK
    band.color = theme.TRACK
    return band


def _start_grid() -> "bd.Sketch":
    """起终点黑白格里的白格（黑格就是沥青路面本身）。"""
    cols = round(LANE_WIDTH / START_SQUARE)

    grid = None
    for row in range(START_ROWS):
        for col in range(cols):
            if (row + col) % 2:
                continue
            piece = bd.Pos(START_X + row * START_SQUARE,
                           START_Y + col * START_SQUARE) * bd.Rectangle(
                START_SQUARE, START_SQUARE, align=(bd.Align.MIN, bd.Align.MIN))
            grid = piece if grid is None else grid + piece
    return grid


def _marking(infield: "bd.Face") -> "bd.Sketch":
    """标线：内外两条闭合边线 + 起终点白格，合成一个 part。"""
    half = LANE_WIDTH / 2
    line_out = half - EDGE_LINE_INSET
    line_in = line_out - EDGE_LINE_WIDTH

    outer = bd.offset(infield, line_out) - bd.offset(infield, line_in)
    inner = bd.offset(infield, -line_in) - bd.offset(infield, -line_out)

    marking = outer + inner + _start_grid()
    marking.label = text.TRACK_MARKING
    marking.color = theme.TRACK_MARKING
    return marking


def _labels() -> "bd.Sketch":
    """赛段标注：直道 L1–L5、弯道 T1–T4，白字压在路面上，合成一个 part。"""
    merged = None
    for txt, x, y, angle in TRACK_LABELS:
        piece = bd.Pos(x, y) * bd.Rotation(0, 0, angle) * bd.Text(
            txt, font_size=LABEL_SIZE,
            align=(bd.Align.CENTER, bd.Align.CENTER))
        merged = piece if merged is None else merged + piece
    merged.label = text.TRACK_SECTOR
    merged.color = theme.TRACK_LABEL
    return merged


def track_parts() -> list["bd.Sketch"]:
    """赛道拆成三个 part，供 board() 直接摊平追加。"""
    infield = _infield()
    surface = _surface(infield)
    check_build_area(surface)
    return [surface, _marking(infield), _labels()]


# ---------------------------------------------------------------- 单独查看
@model
def track():
    """赛道单独一张图（坐标与 board 一致），方便只改赛道时迭代。"""
    return bd.Compound(children=track_parts())


if __name__ == "__main__":
    track()
