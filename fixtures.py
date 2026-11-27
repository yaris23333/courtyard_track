"""天井附属设施（P1 平面）：地漏、排气扇等，只算坐标，一个函数 = 一个 part。

分工与 circulation.py 一致：
- 图形画法 → `resources/asset.py`（与坐标无关的通用图形）
- 颜色 → `resources/theme.py`
- part 名称 → `resources/text.py`
- 本文件：只负责位置推导与组合。
"""

import build123d as bd

from resources import text, theme

SITE_MIDLINE = 0.5           # 短边中点连线的高度系数：y = site_h × 0.5

DRAIN_SIZE = 300.0           # 地漏：300 × 300 方块
FAN_DIAMETER = 400.0         # 排气扇：圆柱直径 40 cm
FAN_HEIGHT = 600.0           # 排气扇：圆柱高 60 cm（P1 只画圆，P2 拉伸用）
FAN_INSET_RIGHT = 3600.0     # 距天井右边界向 -x 3.6 m
FAN_INSET_TOP = 1200.0       # 距天井上边界 1.2 m
FAN_INSET_BOTTOM = 1200.0    # 距天井下边界 1.2 m
FAN_X_FRACTION = 1.0 / 3.0   # 另一列的 x = 长边 / 3


def drain_positions(*, site_w: float, site_h: float,
                    sill_x0: float) -> list[tuple[float, float]]:
    """三块地漏的定位角（每块的左下角），中心都在短边中点的连线上。

    - 1：贴左短边内侧（方块左边 = 天井左边界）；
    - 2：贴 sill 西侧面（方块右边 = sill 左边界）；
    - 3：贴右短边内侧（方块右边 = 天井右边界）。
    """
    y0 = site_h * SITE_MIDLINE - DRAIN_SIZE / 2
    lefts = [0.0, sill_x0 - DRAIN_SIZE, site_w - DRAIN_SIZE]
    return [(x0, y0) for x0 in lefts]


def fan_positions(*, site_w: float, site_h: float) -> list[tuple[float, float]]:
    """五台排气扇的圆心，分两列。

    右列（x = 右边界 − 3.6 m）：离上边界 1.2 m、离下边界 1.2 m 各一台；
    左列（x = 长边 / 3）：同样上下各一台，中间一台落在短边中点连线上。
    """
    x_right = site_w - FAN_INSET_RIGHT
    x_third = site_w * FAN_X_FRACTION
    y_top = site_h - FAN_INSET_TOP
    y_bottom = FAN_INSET_BOTTOM
    y_middle = site_h * SITE_MIDLINE
    return [
        (x_right, y_top), (x_right, y_bottom),
        (x_third, y_top), (x_third, y_middle), (x_third, y_bottom),
    ]


def fixture_group(*, site_w: float, site_h: float, sill_x0: float) -> "bd.Sketch":
    """排气扇和地漏：地漏 + 排气扇画在同一个 sketch 里，合成一个 part。

    一个 part 只能有一种颜色，所以地漏也取排气扇的亮黄色（见 docs/待办.md）。
    """
    with bd.BuildSketch() as builder:
        for x0, y0 in drain_positions(site_w=site_w, site_h=site_h, sill_x0=sill_x0):
            with bd.Locations((x0, y0)):
                bd.Rectangle(DRAIN_SIZE, DRAIN_SIZE,
                             align=(bd.Align.MIN, bd.Align.MIN))
        for cx, cy in fan_positions(site_w=site_w, site_h=site_h):
            with bd.Locations((cx, cy)):
                bd.Circle(FAN_DIAMETER / 2)

    sketch = builder.sketch
    sketch.label = text.FIXTURES
    sketch.color = theme.FIXTURE
    return sketch
