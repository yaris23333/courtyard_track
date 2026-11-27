"""底板 25000 × 16000 mm，内嵌一个 3500 × 2500 mm 的矩形，外加一个「槛」。

- 天井：25000 × 16000，左下角在原点；
- 管道间（原烟囱间）：3500 × 2500，左下角同样在原点，嵌在天井左下角内侧；
- 槛：500 × 16000，左下角在 (16500, 0)，距天井右侧短边 8000–8500 mm；
- 操控台：宽 13000（管道间右边界到 sill 左边界）× 进深 2000，左下角 (3500, 0)，由 rect() 推导生成；
- 赛车整备台：操控台与赛道之间的 13000 × 500 条带，左下角 (3500, 2000)；
- 地漏：3 块 300×300 方块，中心落在短边中点连线 y=8000，贴左墙内侧 / sill 西侧 / 贴右墙内侧；
- RC 赛道：sill 左侧的闭合环线，中心线与车道参数见 track.py。

一个脚本、两个 document：
- board      → 2D 俯视平面（可导 DXF）
- board_3d   → 3D 拉伸实体（可导 STEP/STL；DXF 会被拒绝，因为含实体）

    cad run board_25000x16000.py          # 两个文档一起重建
    cad model export <2d-id> board.dxf
    cad model export <3d-id> board.step
"""

from enum import Enum

import build123d as bd

from cad import model

from annotations import dimension_annotation
from circulation import corridor_group, entry_group, outer_walls
from fixtures import FAN_DIAMETER, FAN_HEIGHT, fan_positions, fixture_group
from resources import text, theme
from track import track_parts


# ---------------------------------------------------------------- 布局小工具
class Anchor(str, Enum):
    """矩形定位锚点：用哪个角/边中点去对齐给定的坐标。

    LT CT RT
    LC CC RC
    LB CB RB
    """

    LT = "LT"; CT = "CT"; RT = "RT"
    LC = "LC"; CC = "CC"; RC = "RC"
    LB = "LB"; CB = "CB"; RB = "RB"


_ALIGN: dict[Anchor, tuple] = {
    Anchor.LT: (bd.Align.MIN, bd.Align.MAX),
    Anchor.CT: (bd.Align.CENTER, bd.Align.MAX),
    Anchor.RT: (bd.Align.MAX, bd.Align.MAX),
    Anchor.LC: (bd.Align.MIN, bd.Align.CENTER),
    Anchor.CC: (bd.Align.CENTER, bd.Align.CENTER),
    Anchor.RC: (bd.Align.MAX, bd.Align.CENTER),
    Anchor.LB: (bd.Align.MIN, bd.Align.MIN),
    Anchor.CB: (bd.Align.CENTER, bd.Align.MIN),
    Anchor.RB: (bd.Align.MAX, bd.Align.MIN),
}


def rect(w: float, h: float, *, at: tuple[float, float], anchor: Anchor = Anchor.LB,
         label: str | None = None) -> bd.Sketch:
    """生成一个轴对齐矩形（不旋转），w 沿 X，h 沿 Y。

    w / h 既可以是常量，也可以是从其它零件推导出来的表达式（如 span(...)）。
    at 是 anchor 指定的那个点落在的坐标。
    """
    if w <= 0 or h <= 0:
        raise ValueError(f"rect: w/h 必须为正，收到 w={w}, h={h}")
    shape = bd.Pos(at[0], at[1]) * bd.Rectangle(w, h, align=_ALIGN[anchor])
    if label is not None:
        shape.label = label
    return shape


def span(a: float, b: float) -> float:
    """两个同轴边界值之间的距离（与顺序无关）。"""
    return abs(b - a)


def bbox(shape):
    """shape 的轴对齐包围盒；取 .min.X/.max.X/.min.Y/.max.Y 用。"""
    return shape.bounding_box()


@model
def board():
    # 天井场地
    site = bd.Rectangle(25000, 16000, align=(bd.Align.MIN, bd.Align.MIN))
    site.label = text.SITE

    # 管道间（原烟囱维修房），不可利用的位置
    pad = bd.Rectangle(3500, 2500, align=(bd.Align.MIN, bd.Align.MIN))
    pad.label = text.PIPE_ROOM
    pad.color = theme.PIPE_ROOM

    # sill（原「槛」）：500 × 16000，左下角在 (16500, 0)
    sill = bd.Pos(16500, 0) * bd.Rectangle(500, 16000, align=(bd.Align.MIN, bd.Align.MIN))
    sill.label = text.SILL
    sill.color = theme.SILL

    # 操控台：宽度 = 管道间右边界 ~ sill 左边界（两个平行竖边之间的距离）
    #         进深 2000（原 2500，前留 500 作整备台）
    #         底边贴天井下侧底边（y = 0），左下角落在管道间右边界上
    pb, sb = bbox(pad), bbox(sill)
    PANEL_DEPTH = 2000
    PREP_DEPTH = 500
    controlPanel = rect(
        w=span(pb.max.X, sb.min.X),
        h=PANEL_DEPTH,
        at=(pb.max.X, 0),
        anchor=Anchor.LB,
        label=text.PANEL,
    )

    controlPanel.color = theme.PANEL      # 橘色填充（暂不加斜线阴影）

    # 赛车整备台：操控台与赛道之间的条带，宽度同操控台
    prepArea = rect(
        w=span(pb.max.X, sb.min.X),
        h=PREP_DEPTH,
        at=(pb.max.X, PANEL_DEPTH),
        anchor=Anchor.LB,
        label=text.PREP,
    )
    prepArea.color = theme.PREP

    # ---------------- RC 赛道：路面 + 标线，各一个 part ----------------
    track = track_parts()

    # ---------------- 尺寸推导：天井 0..25000 × 0..16000 ----------------
    gb = bbox(site)
    site_w, site_h = span(gb.min.X, gb.max.X), span(gb.min.Y, gb.max.Y)

    # ---------------- 排气扇和地漏：同一个 sketch、同一个 part ----------------
    fixtures = fixture_group(site_w=site_w, site_h=site_h, sill_x0=sb.min.X)

    # ---------------- 尺寸标注：整个标注只有一个 part ----------------
    WALL = 300                           # 外墙厚
    ENTRY_W = 1500                       # 玄关（墙洞）宽度
    CORRIDOR_W = 2500                    # L 形通道宽（竖段与横段同宽）
    annotation = dimension_annotation(
        site_w=site_w,
        site_h=site_h,
        panel_x1=pb.max.X,                   # 操控台左边界 3500
        panel_x2=sb.min.X,                   # 操控台右边界 16500
        gap=1100,
        wall=WALL,
        entry_w=ENTRY_W,
        corridor_w=CORRIDOR_W,
    )

    # ---------------- 通行系统：外墙 / 入口 / 通道 各一个 part ----------------
    STAIR_WIDTH = 2000                   # 楼梯宽（比通道窄，沿 y=0 对齐）
    STAIR_LEN = 2500                     # 10 级 × 踏面 250
    walls = outer_walls(site_w=site_w, site_h=site_h, wall=WALL, entry_w=ENTRY_W)
    entry = entry_group(site_w=site_w, site_h=site_h, entry_w=ENTRY_W)
    path = corridor_group(site_w=site_w, site_h=site_h, corridor_w=CORRIDOR_W,
                          stair_width=STAIR_WIDTH,
                          stair_x1=sb.min.X + STAIR_LEN,   # 横段从 19000 起
                          panel_x=sb.min.X)                # 楼梯从 16500 起

    # 用 Compound 而不是相加：相加会做布尔并集，小的会被大的吞掉。
    # 组 = 带 label 的中间层 Compound（viewer 侧栏可折叠），叶子仍是 part；
    # 组的顺序即绘制顺序：赛道区在设施之前，地漏/排气扇才压得住路面。
    return bd.Compound(children=[
        bd.Compound(children=[site, pad, sill, controlPanel, walls, fixtures],
                    label=text.GROUP_SITE),
        bd.Compound(children=[path, entry], label=text.GROUP_CIRCULATION),
        bd.Compound(children=[*track, prepArea], label=text.GROUP_TRACK),
        bd.Compound(children=[annotation], label=text.GROUP_DRAWING),
    ])


# ---------------------------------------------------------------- 三维实验
# 拉伸：天井地面 + 管道间、操控台、sill、楼梯 + 五台排气扇。
# 外墙/通道/玄关仍在平面阶段。
SITE_W, SITE_H, FLOOR_T = 25000, 16000, 100      # 天井地面：向 -z 100
ROOM_W, ROOM_D, ROOM_H = 3500, 2500, 2000
PANEL_W, PANEL_D, PANEL_H = 13000, 2000, 2000
SILL_W, SILL_D, SILL_H = 500, 16000, 500
STAIR_X0, STAIR_W, STAIR_TREAD, STAIR_RISE, STAIR_COUNT = 16500, 2000, 250, 200, 10


def solid(w: float, d: float, h: float, *, at=(0.0, 0.0, 0.0)) -> bd.Solid:
    """一个轴对齐长方体，at 是它的最小角。"""
    return bd.Pos(*at) * bd.Box(w, d, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))


@model
def board_3d():
    """三维：天井地面（板底 -100）+ 四件按标高拉伸 + 五台排气扇圆柱。

    楼梯每级做成 200 厚的踏面板，而不是实心到地 —— 后者在 x 16500–17000 段
    会和 500 高的 sill 穿模，把 sill 整个包进去。
    排气扇立在板面上（z 0–600），平面坐标与 `fan_positions()` 共用。
    """
    floor = solid(SITE_W, SITE_H, FLOOR_T, at=(0.0, 0.0, -FLOOR_T))
    floor.label = text.SITE
    floor.color = theme.FLOOR

    room = solid(ROOM_W, ROOM_D, ROOM_H)
    room.label = text.PIPE_ROOM
    room.color = theme.PIPE_ROOM

    panel = solid(PANEL_W, PANEL_D, PANEL_H, at=(ROOM_W, 0, 0))
    panel.label = text.PANEL
    panel.color = theme.PANEL

    sill3d = solid(SILL_W, SILL_D, SILL_H, at=(STAIR_X0, 0, 0))
    sill3d.label = text.SILL
    sill3d.color = theme.SILL

    steps = None
    for k in range(1, STAIR_COUNT + 1):
        x = STAIR_X0 + (STAIR_COUNT - k) * STAIR_TREAD      # 第 k 级的位置
        z = (k - 1) * STAIR_RISE                            # 踏面板下皮
        step = solid(STAIR_TREAD, STAIR_W, STAIR_RISE, at=(x, 0, z))
        steps = step if steps is None else steps + step
    steps.label = text.STAIR
    steps.color = theme.STAIR

    # 已知问题（docs/待办.md #1）：第 5 台 (8333.3, 1200) 整根圆柱落在操控台体内，
    # interference 报重叠 75,398,224 mm³；按用户指示 3D 暂保留，后续再定。
    fans = None
    for cx, cy in fan_positions(site_w=SITE_W, site_h=SITE_H):
        fan = bd.Pos(cx, cy, 0) * bd.Cylinder(
            FAN_DIAMETER / 2, FAN_HEIGHT,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        fans = fan if fans is None else fans + fan
    fans.label = text.FAN
    fans.color = theme.FIXTURE

    return bd.Compound(children=[
        bd.Compound(children=[floor, room, panel, sill3d, fans],
                    label=text.GROUP_SITE),
        bd.Compound(children=[steps], label=text.GROUP_CIRCULATION),
    ])


if __name__ == "__main__":
    board()
    board_3d()
