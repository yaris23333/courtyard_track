"""RC 赛道（P1 平面）：闭合路面环 + 边线 + 起终点格。

布局（逆时针，单位 mm，全部在 z=0）：

    A (2000, 4500) ───────────────────────────── B (14000, 4500)
    │                                                        │
    │                                                        │
    E (2000, 14000) ───────────────────── D (11000, 14000)   │
                                         ╲                   │
                                          ╲                  │
                                           C (14000, 11000) ─┘

- 中心线 5 个折点，转角统一 R=2500；车道宽 3000（半宽 1500）；
- 路面外缘 500..15500 × 3000..15500，距左/上墙内沿、操控台前沿各 500，
  距 sill（x=16500）1000；
- 起终点在操控台中心正前方（x 9500–10000），12×2 黑白格；
- 边线：沿整圈内缩 100、宽 100 的两条白色闭合条带。

part 划分
- `赛道`：路面环（深灰）；
- `赛道标线`：两条边线 + 起终点白格（白），并成一个 part。

几何做法：先把中心线折成闭合 Wire、对所有顶点倒圆，得到内场 Face；
再对它做 ±1500 的 2D offset，外层减内层即路面环。边线同理，
取 [1300, 1400] 与 [-1400, -1300] 两个薄环。这样圆弧全部由 kernel 生成，
不用手写采样多边形。
"""

import build123d as bd

from cad import model

from resources import text, theme

# ---------------------------------------------------------------- 赛道参数
# 中心线折点：左下 → 右下 → 右侧上行 → 右上斜切 → 左上 → 回到左下。
# 逆时针；第一个点正好在起终点直道下方。
CENTERLINE: tuple[tuple[float, float], ...] = (
    (2000.0, 4500.0),
    (14000.0, 4500.0),
    (14000.0, 11000.0),
    (11000.0, 14000.0),
    (2000.0, 14000.0),
)
LANE_WIDTH = 3000.0          # 车道宽（1/10 RC 房车/越野）
CORNER_RADIUS = 2500.0       # 中心线转角半径；内缘最小 1000
EDGE_LINE_WIDTH = 100.0      # 边线宽
EDGE_LINE_INSET = 100.0      # 边线距路面外缘的内缩量
START_X = 9500.0             # 起终点格起点（沿行进方向）
START_SQUARE = 250.0         # 格边长
START_ROWS = 2               # 沿行进方向的格数


# ---------------------------------------------------------------- 内场
def _infield() -> "bd.Face":
    """中心线倒圆后的闭合内场 face（路面环由它的正负 offset 得到）。"""
    outline = bd.Polyline(*CENTERLINE, close=True)
    rounded = bd.fillet(outline.vertices(), CORNER_RADIUS)
    return bd.make_face(rounded)


# ---------------------------------------------------------------- 两个 part
def _surface(infield: "bd.Face") -> "bd.Sketch":
    """路面环：内场向外扩半宽、向内缩半宽，两 face 相减。"""
    half = LANE_WIDTH / 2
    band = bd.offset(infield, half) - bd.offset(infield, -half)
    band.label = text.TRACK
    band.color = theme.TRACK
    return band


def _start_grid() -> "bd.Sketch":
    """起终点黑白格里的白格（黑格就是沥青路面本身）。

    白格沿 y 铺满车道宽，沿 x 铺 START_ROWS 行；相邻白格在角上相接，
    因此每块单独生成后并入同一个 Sketch。
    """
    cols = round(LANE_WIDTH / START_SQUARE)
    start_y = CENTERLINE[0][1] - LANE_WIDTH / 2

    grid = None
    for row in range(START_ROWS):
        for col in range(cols):
            if (row + col) % 2:
                continue
            piece = bd.Pos(START_X + row * START_SQUARE,
                           start_y + col * START_SQUARE) * bd.Rectangle(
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


def track_parts() -> list["bd.Sketch"]:
    """赛道拆成两个 part，供 board() 直接摊平追加。"""
    infield = _infield()
    return [_surface(infield), _marking(infield)]


# ---------------------------------------------------------------- 单独查看
@model
def track():
    """赛道单独一张图（坐标与 board 一致），方便只改赛道时迭代。"""
    return bd.Compound(children=track_parts())


if __name__ == "__main__":
    track()
