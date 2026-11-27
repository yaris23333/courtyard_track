"""RC 赛道（P1 平面）：闭合路面环 + 边线 + 起终点格。

走线（逆时针，单位 mm，z=0）：

    下直道 y=4000，到 x≈15300 转北
      → SW1 沿 sill 西侧上行（x=15300，右缘离 sill 300）
      → 顶部 R1050 回头弯（跨 sill 到东侧，SW2 x=17400，slot 300）
      → SW2 下行到 y≈5800
      → 底部 R1800 回头弯（到 SW3 x=21000）
      → SW3 上行，在 (21000,14500) 以 90° 弯接回上直道
      → 上直道向西，经 D/E 两个 45° 弯、F 和 A 两个 90° 弯回到起点

- 可建造区 x 0–22500 / y 2500–16000；外缘净距四边 0；
- 车道宽分段：**L1 / L5 / T4 保持 3000**；其余路段 2400；内边固定按 3 m 车道的边界
  （弯道内缘 R300 不变），宽度变化只动外边；**T1 外缘是一条与 L1/L2 相切的 R3300 单圆弧**，
  车道 3.0→2.4 渐变；其余宽窄交界 1500 smootherstep；
- 中心线：下直道 y=4000，上直道 y=14500；
- 折返车道 SW1/SW2/SW3 = 15300 / 17400 / 21000；SW1–SW2 间距 2100（T2 半径 1050，
  两腿 slot 300），SW2–SW3 间距 3600（T3 半径 1800）；其余大弯 R2500；
- 起终点在操控台正前方（x 9500–10000），12×2 黑白格。

几何做法
- 中心线用直线段 + 圆弧段顺序拼接，再按 50 mm / 2° 采样成闭合多边形；
  这样 180° 回头弯和混合半径都能表达，不依赖 `bd.fillet`（它做不了 180°）。
- 每个采样点带自己的车道宽；按法线向两侧偏移得到外/内两条闭合边界，各自 `make_face`
  后相减得到路面（不再用统一 offset，所以能分段变宽）。
- 边线：外边界内缩 100/200、内边界外扩 100/200，各得一条 100 宽条带；白格 250。
"""

import math

import build123d as bd

from cad import model

from resources import text, theme

# ---------------------------------------------------------------- 赛道参数
LANE_WIDTH_MIN = 2400.0      # 任意路段允许的最窄车道
LANE_WIDTH_MAX = 3000.0      # 当前上限
LANE_WIDTH_WIDE = 3000.0     # L1 / T1 / L5 / T4
LANE_WIDTH_NARROW = 2400.0   # 其余路段
WIDTH_TAPER = 2000.0         # 宽窄过渡段的中心线长度（smootherstep）

R_MAIN = 2500.0              # 左上 D/E/F/A 与上直道的弯
R_SWITCH = 1800.0            # 右侧三个折返弯（两条 180° + 上下 90°）
BOTTOM_Y = 4000.0            # 下直道中心线
TOP_Y = 14500.0              # 上直道中心线

# 折返车道中心线：SW1 西侧、SW2 跨 sill、SW3 东侧；间距 = 2×R_SWITCH。
SW1_X = 14700.0        # L2 3 m 车道：左 13200 / 右 16200（离 sill 左缘 300）
SW2_X = 18200.0        # L3：左 17300 / 右 19700（2.4 m，左缘离 sill 右缘 300）
SW3_X = 21600.0        # L4：左 20100 / 右 22500（2.4 m，右缘贴通道 0）
TOP_TURN_X = 21600.0         # SW3 与上直道的 90° 弯顶点
TOP_TURN_Y = TOP_Y
HAIRPIN_TOP_Y = 9300.0       # 顶部回头弯圆心高度
HAIRPIN_BOTTOM_Y = 5800.0    # 底部回头弯圆心高度
R_T2 = (SW2_X - SW1_X) / 2   # 顶部回头弯半径
R_T3 = (SW3_X - SW2_X) / 2   # 底部回头弯半径
BAND_IN = 8150.0                                # T2 内侧 = L2 右侧地漏 top（7850–8150）
T2_W = LANE_WIDTH_NARROW                        # T2 带宽 2.4（保持不变）
BAND_OUT = BAND_IN + T2_W                       # T2 外侧（10550）
T2_MID_Y = (BAND_IN + BAND_OUT) / 2             # T2 中心线（9350）

EDGE_LINE_WIDTH = 100.0      # 边线宽
EDGE_LINE_INSET = 100.0      # 边线距路面外缘的内缩量
START_X = 9500.0             # 起终点格起点（沿行进方向）
START_Y = BOTTOM_Y - LANE_WIDTH_WIDE / 2   # 下直道外缘 y=2500
START_SQUARE = 250.0
START_ROWS = 2
LABEL_SIZE = 600.0          # 赛段标注字高（Latin，可出字形）

# 赛段标注：L = 直道，T = 弯道，按行驶顺序编号。
# T1 从 L1→L2 之间的下转 90° 开始；左侧 D/E/F/A 连续弯暂不编号。
TRACK_LABELS = (
    ("L1", 6500.0, 4000.0, 0.0),       # 下直道（含起终点）
    ("T1", 14173.0, 4527.0, 0.0),      # L1→L2 下转 90°
    ("L2", SW1_X, 7500.0, 90.0),       # 折返西侧 SW1 上行（3 m）
    ("T2", 16450.0, T2_MID_Y, 0.0),     # L2→L3 顶部水平段
    ("L3", SW2_X, 7500.0, 90.0),       # 折返东侧 SW2 下行
    ("T3", 19900.0, 4000.0, 0.0),      # L3→L4 底部 180°
    ("L4", SW3_X, 9000.0, 90.0),       # 折返东侧 SW3 上行
    ("T4", 21073.0, 13973.0, 0.0),     # L4→L5 顶部 90°
    ("L5", 14000.0, TOP_Y, 0.0),       # 上直道
)

# 赛道可建造 / 可覆盖区域（P1 平面）：x 0–22500，y 2500–16000。
# 右侧边界 22500 = 通道竖段左边线（通道宽 2500）；区域包含 sill（x 16500–17000），
# P1 允许路面压在 sill 上，3D 阶段再做桥/坡。
BUILD_AREA = (0.0, 2500.0, 22500.0, 16000.0)   # x0, y0, x1, y1

# 赛道外缘到可建造区四边的最小净距：左/下/上 0，右侧 0（通道一侧，允许贴边）。
EDGE_CLEARANCE = {"left": 0.0, "bottom": 0.0, "right": 0.0, "top": 0.0}


# ---------------------------------------------------------------- 校验
def check_lane_width(width: float) -> None:
    """任意路段的车道净宽都必须落在允许范围内。"""
    if not LANE_WIDTH_MIN <= width <= LANE_WIDTH_MAX:
        raise ValueError(
            f"车道宽须在 {LANE_WIDTH_MIN:.0f}–{LANE_WIDTH_MAX:.0f} mm 之间，收到 {width:.0f}"
        )


check_lane_width(LANE_WIDTH_WIDE)
check_lane_width(LANE_WIDTH_NARROW)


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


def _centerline(step: float = 50.0, arc_step: float = 2.0):
    """采样成闭合多边形点列 + 每点的车道宽（不重复首点）。"""
    pts: list[tuple[float, float]] = []
    widths: list[float] = []

    def add(p, width):
        if not pts or math.dist(pts[-1], p) > 1e-9:
            pts.append(p)
            widths.append(width)

    def line(p0, p1, width):
        n = max(1, math.ceil(math.dist(p0, p1) / step))
        for i in range(n + 1):
            add((p0[0] + (p1[0] - p0[0]) * i / n,
                 p0[1] + (p1[1] - p0[1]) * i / n), width)

    def arc(center, radius, start_deg, sweep_deg, width):
        n = max(1, math.ceil(abs(sweep_deg) / arc_step))
        for i in range(n + 1):
            a = math.radians(start_deg + sweep_deg * i / n)
            add((center[0] + radius * math.cos(a),
                 center[1] + radius * math.sin(a)), width)

    def corner(vertex, d1, d2, radius, line_width, arc_width):
        t1, _, center, a0, sweep = _fillet(vertex, d1, d2, radius)
        line(pts[-1], t1, line_width)
        arc(center, radius, a0, sweep, arc_width)

    s = math.sqrt(0.5)
    d_sw = (-s, -s)          # 西南（D→E）
    d_w = (-1.0, 0.0)        # 西
    d_s = (0.0, -1.0)        # 南
    d_e = (1.0, 0.0)         # 东
    d_n = (0.0, 1.0)         # 北

    # 起点：A 弯结束、下直道 L1 开始处
    add((4000.0, BOTTOM_Y), LANE_WIDTH_WIDE)

    # 下直道 L1（宽）→ 90° 北转 T1：外缘由单圆弧从 L1 切到 L2，宽度 3.0 → 2.4
    corner((SW1_X, BOTTOM_Y), d_e, d_n, R_SWITCH,
           LANE_WIDTH_WIDE, LANE_WIDTH_WIDE)
    # SW1 上行 L2（3 m）→ T2 水平段中点
    line(pts[-1], (SW1_X, T2_MID_Y), LANE_WIDTH_WIDE)
    # 顶部 T2：水平段（L2 → L3）
    line(pts[-1], (SW2_X, T2_MID_Y), LANE_WIDTH_NARROW)
    # SW2 下行 L3（窄）
    line(pts[-1], (SW2_X, HAIRPIN_BOTTOM_Y), LANE_WIDTH_NARROW)
    # 底部 180° 回头弯 T3（窄）：SW2 南 → SW3 北
    arc((SW2_X + R_T3, HAIRPIN_BOTTOM_Y), R_T3, 180.0, 180.0,
        LANE_WIDTH_NARROW)
    # SW3 上行 L4（窄）→ 90° 西转 T4（宽）
    line(pts[-1], (TOP_TURN_X, TOP_TURN_Y - R_SWITCH), LANE_WIDTH_NARROW)
    corner((TOP_TURN_X, TOP_TURN_Y), d_n, d_w, R_SWITCH,
           LANE_WIDTH_NARROW, LANE_WIDTH_WIDE)

    # 上直道 L5（宽）向西 → D（45° 左，窄）→ E（45° 右，窄）
    #   → F（90° 左，窄）→ A（90° 左，窄）
    dt1, dt2, _, _, _ = _fillet((11000.0, TOP_Y), d_w, d_sw, R_MAIN)
    corner((11000.0, TOP_Y), d_w, d_sw, R_MAIN,
           LANE_WIDTH_WIDE, LANE_WIDTH_NARROW)
    et1, et2, _, _, _ = _fillet((7500.0, 11000.0), d_sw, d_w, R_MAIN)
    line(dt2, et1, LANE_WIDTH_NARROW)
    corner((7500.0, 11000.0), d_sw, d_w, R_MAIN,
           LANE_WIDTH_NARROW, LANE_WIDTH_NARROW)
    ft1, ft2, _, _, _ = _fillet((1500.0, 11000.0), d_w, d_s, R_MAIN)
    line(et2, ft1, LANE_WIDTH_NARROW)
    corner((1500.0, 11000.0), d_w, d_s, R_MAIN,
           LANE_WIDTH_NARROW, LANE_WIDTH_NARROW)
    at1, at2, _, _, _ = _fillet((1500.0, BOTTOM_Y), d_s, d_e, R_MAIN)
    line(ft2, at1, LANE_WIDTH_NARROW)
    corner((1500.0, BOTTOM_Y), d_s, d_e, R_MAIN,
           LANE_WIDTH_NARROW, LANE_WIDTH_NARROW)

    if math.dist(pts[-1], pts[0]) < 1e-6:
        pts.pop()
        widths.pop()
    return pts, widths


def _taper_widths(points, widths, taper):
    """宽窄过渡：默认放在交界前；L4→T4 放在 T4 圆弧里（避免外缘越过通道边界）。"""
    n = len(points)
    s = [0.0]
    for i in range(1, n):
        s.append(s[-1] + math.dist(points[i - 1], points[i]))
    total = s[-1] + math.dist(points[-1], points[0])

    out = list(widths)

    def smooth(t):
        return t * t * t * (t * (t * 6 - 15) + 10)

    def ramp(index, before, after, after_side=False):
        s0 = s[index]
        for i in range(n):
            d = s[i] - s0
            if d > total / 2:
                d -= total
            elif d < -total / 2:
                d += total
            if after_side:
                if 0 <= d <= taper:
                    out[i] = before + (after - before) * smooth(d / taper)
            else:
                if -taper <= d <= 0:
                    out[i] = before + (after - before) * smooth((d + taper) / taper)

    t4_tangent = (TOP_TURN_X, TOP_TURN_Y - R_SWITCH)
    for i in range(1, n):
        if math.dist(points[i - 1], (SW1_X, T2_MID_Y)) < 1e-6:
            continue        # L2→T2：宽度在 90° 转角处收，不做斜向 taper
        if widths[i] != widths[i - 1]:
            after_side = (widths[i] > widths[i - 1]
                          and math.dist(points[i - 1], t4_tangent) < 1e-6)
            ramp(i, widths[i - 1], widths[i], after_side=after_side)
    if widths[0] != widths[-1]:
        ramp(0, widths[-1], widths[0])
    return out


T1_INNER_R = 600.0               # T1 内缘圆角半径
T2_OUTER_R = 600.0               # T2 外侧圆角半径


def _boundaries(points, widths):
    """内缘 T1 用更大的 R600 圆角；外缘是与两条外边相切的 R2400 圆角。"""
    n = len(points)
    outer, inner = [], []
    inner_half = LANE_WIDTH_WIDE / 2

    corner_x = SW1_X + (LANE_WIDTH_WIDE - inner_half)               # L2 右边 16200
    corner_y = BOTTOM_Y - LANE_WIDTH_WIDE / 2                      # L1 底边 2500
    rf = 2400.0                                                    # T1 外缘圆角
    acx, acy = corner_x - rf, corner_y + rf                        # 圆心 (13800,4900)
    t_hx, t_hy = acx, corner_y                                     # 切点 (13800,2500)
    t_vx, t_vy = corner_x, acy                                     # 切点 (16200,4900)

    ifx = SW1_X - inner_half                                       # L2 内边 13800
    ify = BOTTOM_Y + inner_half                                    # L1 内边 5500
    icx, icy = ifx - T1_INNER_R, ify + T1_INNER_R                  # 内圆角圆心 (13200,6100)
    i_hx, i_hy = icx, ify                                          # 内切点 (13200,5500)
    i_vx, i_vy = ifx, icy                                          # 内切点 (13800,6100)

    t1_cx, t1_cy = SW1_X - R_SWITCH, BOTTOM_Y + R_SWITCH

    prev_leg = None
    prev_leg_i = None
    for i in range(n):
        px, py = points[i]
        qx, qy = points[(i - 1) % n]
        rx, ry = points[(i + 1) % n]
        tx, ty = rx - qx, ry - qy
        norm = math.hypot(tx, ty)
        nx, ny = ty / norm, -tx / norm      # 右法线 = 路外

        on_arc = (abs(math.dist((px, py), (t1_cx, t1_cy)) - R_SWITCH) < 1e-6
                  and px >= t1_cx - 1e-6 and py <= t1_cy + 1e-6)
        in_t1 = 12400.0 <= px <= 15600.0 and 3900.0 <= py <= 6300.0

        # ---------------- 外缘 ----------------
        l3_out = SW2_X - (LANE_WIDTH_NARROW - inner_half)      # L3 外边
        on_t2 = (abs(py - T2_MID_Y) < 1e-6 and SW1_X + 1e-6 < px < SW2_X - 1e-6)
        at_t2_w = abs(px - SW1_X) < 1e-6 and abs(py - T2_MID_Y) < 1e-6
        at_t2_e = abs(px - SW2_X) < 1e-6 and abs(py - T2_MID_Y) < 1e-6
        near_l2 = abs(px - SW1_X) < 1e-6 and py > BAND_IN
        near_l3 = abs(px - SW2_X) < 1e-6 and py > BAND_IN

        if on_t2:
            ox = min(max(px, corner_x), l3_out)
            oy = BAND_IN
        elif at_t2_w or near_l2:
            ox, oy = corner_x, BAND_IN
        elif at_t2_e or near_l3:
            ox, oy = l3_out, BAND_IN
        elif on_arc:
            cand = []
            if ny < -1e-9:
                t = (corner_y - py) / ny
                hx = px + t * nx
                if t > 0 and hx <= t_hx + 1e-6:
                    cand.append((t, hx, corner_y, "h"))
            if nx > 1e-9:
                t = (corner_x - px) / nx
                vy = py + t * ny
                if t > 0 and vy >= t_vy - 1e-6:
                    cand.append((t, corner_x, vy, "v"))
            dx, dy = px - acx, py - acy
            b = dx * nx + dy * ny
            c = dx * dx + dy * dy - rf * rf
            disc = b * b - c
            if disc >= 0:
                t = -b + math.sqrt(disc)
                ax, ay = px + t * nx, py + t * ny
                if t > 0 and ax >= t_hx - 1e-6 and ay <= t_vy + 1e-6:
                    cand.append((t, ax, ay, "a"))
            if cand:
                _, ox, oy, leg = min(cand)
                if prev_leg is not None and leg != prev_leg:
                    if {prev_leg, leg} == {"h", "a"}:
                        if math.dist(outer[-1], (t_hx, t_hy)) > 1e-6:
                            outer.append((t_hx, t_hy))
                    elif {prev_leg, leg} == {"a", "v"}:
                        if math.dist(outer[-1], (t_vx, t_vy)) > 1e-6:
                            outer.append((t_vx, t_vy))
                prev_leg = leg
            else:
                ox = px + nx * (widths[i] - inner_half)
                oy = py + ny * (widths[i] - inner_half)
                prev_leg = None
        else:
            ox = px + nx * (widths[i] - inner_half)
            oy = py + ny * (widths[i] - inner_half)
        outer.append((ox, oy))

        # ---------------- 内缘 ----------------
        if at_t2_w:
            inner.append((SW1_X - inner_half, T2_MID_Y))
            inner.append((SW1_X - inner_half, BAND_OUT - T2_OUTER_R))
            cx, cy = SW1_X - inner_half + T2_OUTER_R, BAND_OUT - T2_OUTER_R
            for deg in range(180, 89, -10):
                a = math.radians(deg)
                inner.append((cx + T2_OUTER_R * math.cos(a), cy + T2_OUTER_R * math.sin(a)))
        elif at_t2_e:
            cx, cy = SW2_X + inner_half - T2_OUTER_R, BAND_OUT - T2_OUTER_R
            for deg in range(90, -1, -10):
                a = math.radians(deg)
                inner.append((cx + T2_OUTER_R * math.cos(a), cy + T2_OUTER_R * math.sin(a)))
            inner.append((SW2_X + inner_half, BAND_OUT - T2_OUTER_R))
            inner.append((SW2_X + inner_half, T2_MID_Y))
        elif on_t2:
            inner.append((px, BAND_OUT))
        elif not on_t2:
            if in_t1:
                cand_i = []
                if ny < -1e-9:
                    t = (py - ify) / ny
                    hx = px - t * nx
                    if t > 0 and hx <= i_hx + 1e-6:
                        cand_i.append((t, hx, ify, "h"))
                if nx > 1e-9:
                    t = (px - ifx) / nx
                    vy = py - t * ny
                    if t > 0 and vy >= i_vy - 1e-6:
                        cand_i.append((t, ifx, vy, "v"))
                dx, dy = px - icx, py - icy
                b = dx * nx + dy * ny
                c = dx * dx + dy * dy - T1_INNER_R * T1_INNER_R
                disc = b * b - c
                if disc >= 0:
                    t = b - math.sqrt(disc)
                    ax, ay = px - t * nx, py - t * ny
                    if t > 0 and ax <= ifx + 1e-6 and ay >= ify - 1e-6:
                        cand_i.append((t, ax, ay, "a"))
                if cand_i:
                    _, ix, iy, leg_i = min(cand_i)
                    if prev_leg_i is not None and leg_i != prev_leg_i:
                        if {prev_leg_i, leg_i} == {"h", "a"}:
                            if math.dist(inner[-1], (i_hx, i_hy)) > 1e-6:
                                inner.append((i_hx, i_hy))
                        elif {prev_leg_i, leg_i} == {"a", "v"}:
                            if math.dist(inner[-1], (i_vx, i_vy)) > 1e-6:
                                inner.append((i_vx, i_vy))
                    prev_leg_i = leg_i
                else:
                    ix, iy = px - nx * inner_half, py - ny * inner_half
                    prev_leg_i = None
            else:
                ix, iy = px - nx * inner_half, py - ny * inner_half
            inner.append((ix, iy))

    def _clean(pts):
        out = []
        for p in pts:
            if not out or math.dist(out[-1], p) > 1e-9:
                out.append(p)
        return out

    return _clean(outer), _clean(inner)


# ---------------------------------------------------------------- 三个 part
def _surface(points, widths) -> "bd.Sketch":
    """路面：外边界 face − 内边界 face。"""
    outer, inner = _boundaries(points, widths)
    band = (bd.make_face(bd.Polyline(*outer, close=True))
            - bd.make_face(bd.Polyline(*inner, close=True)))
    band.label = text.TRACK
    band.color = theme.TRACK
    return band


def _start_grid() -> "bd.Sketch":
    """起终点黑白格里的白格（黑格就是沥青路面本身）。"""
    cols = round(LANE_WIDTH_WIDE / START_SQUARE)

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


def _marking(points, widths) -> "bd.Sketch":
    """标线：外边界内缩、内边界外扩各一条 100 宽边线，再加起终点白格。"""
    outer, inner = _boundaries(points, widths)
    outer_face = bd.make_face(bd.Polyline(*outer, close=True))
    inner_face = bd.make_face(bd.Polyline(*inner, close=True))

    inset_0 = EDGE_LINE_INSET
    inset_1 = EDGE_LINE_INSET + EDGE_LINE_WIDTH
    outer_line = bd.offset(outer_face, -inset_0) - bd.offset(outer_face, -inset_1)
    inner_line = bd.offset(inner_face, inset_1) - bd.offset(inner_face, inset_0)

    marking = outer_line + inner_line + _start_grid()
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
    points, widths = _centerline()
    widths = _taper_widths(points, widths, WIDTH_TAPER)
    surface = _surface(points, widths)
    check_build_area(surface)
    return [surface, _marking(points, widths), _labels()]


# ---------------------------------------------------------------- 单独查看
@model
def track():
    """赛道单独一张图（坐标与 board 一致），方便只改赛道时迭代。"""
    return bd.Compound(children=track_parts())


if __name__ == "__main__":
    track()
