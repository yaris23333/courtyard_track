"""通行系统的项目布局：每个元素放在哪里、由哪几块拼成。

分工
- 图形画法 → `resources/asset.py`（门符号、楼梯符号、阴影，与坐标无关）
- 颜色 → `resources/theme.py`
- part 名称 → `resources/text.py`
- 本文件：只负责坐标、尺寸推导与组合，一个函数 = 一个 part。

合并策略（减少侧栏条目）
- `entry_group()`：两扇玄关门符号 → 一个 part「入口」（不含落脚区方块）
- `corridor_group()`：L 形通道 + 楼梯符号 → 一个 part「通道」
- 注意：并集会把"小的"吞进"大的"。操控台的斜线阴影因此改成**从橘色块上切槽**，
  而不是叠一层线（叠加会被并集吞掉）。
"""

import build123d as bd

from resources import asset, text, theme


def outer_walls(
    *,
    site_w: float,
    site_h: float,
    wall: float = 300,
    entry_w: float = 1500,
    entry_offset_from_right: float = 0,
) -> "bd.Sketch":
    """四面外墙，画在场地外侧；上下墙的右侧开玄关洞口。

    用「外矩形 − 内矩形」得到环形面，再在洞口位置减去两个小矩形。
    不拼接四段墙，避免共边产生重复线段，导致 DXF 的重复图元检查报错。
    """
    entry_x0 = site_w - entry_w - entry_offset_from_right

    with bd.BuildSketch() as builder:
        with bd.Locations((-wall, -wall)):
            bd.Rectangle(site_w + 2 * wall, site_h + 2 * wall,
                         align=(bd.Align.MIN, bd.Align.MIN))
        bd.Rectangle(site_w, site_h, align=(bd.Align.MIN, bd.Align.MIN),
                     mode=bd.Mode.SUBTRACT)
        for y0 in (-wall, site_h):
            with bd.Locations((entry_x0, y0)):
                bd.Rectangle(entry_w, wall, align=(bd.Align.MIN, bd.Align.MIN),
                             mode=bd.Mode.SUBTRACT)

    sketch = builder.sketch
    sketch.label = text.WALL
    sketch.color = theme.WALL
    return sketch


def entry_group(
    *,
    site_w: float,
    site_h: float,
    entry_w: float = 1500,
    line_width: float = 40,
) -> "bd.Sketch":
    """入口：只有上下两扇玄关门符号，合成一个 part（不要落脚区方块）。"""
    x0 = site_w - entry_w
    bottom = asset.entry_symbol(hinge_x=x0, hinge_y=0.0, opening=entry_w,
                                direction=1.0, line_width=line_width)
    top = asset.entry_symbol(hinge_x=x0, hinge_y=site_h, opening=entry_w,
                             direction=-1.0, line_width=line_width)

    merged = bottom + top
    merged.label = text.ENTRY
    merged.color = theme.ENTRY
    return merged


def _corridor_floor(*, site_w: float, site_h: float, entry_w: float,
                    width: float, stair_x1: float) -> "bd.Sketch":
    """L 形通道地面：贴右墙的竖段（一直伸到上下墙的洞口）+ 贴下墙的横段。"""
    x0 = site_w - entry_w            # 23500
    run = x0 - stair_x1              # 4500

    with bd.BuildSketch() as builder:
        # 竖段：y 从 0 到 site_h，两端直接接到墙上的玄关洞口
        with bd.Locations((x0, 0)):
            bd.Rectangle(entry_w, site_h, align=(bd.Align.MIN, bd.Align.MIN))
        with bd.Locations((stair_x1, 0)):
            bd.Rectangle(run, width, align=(bd.Align.MIN, bd.Align.MIN))
    return builder.sketch


def corridor_group(
    *,
    site_w: float,
    site_h: float,
    entry_w: float = 1500,
    width: float = 1500,
    stair_x1: float = 19000,
    panel_x: float = 16500,
    tread: float = 250,
    count: int = 10,
    line_width: float = 40,
) -> "bd.Sketch":
    """通道：L 形通道地面 + 楼梯符号，合成一个 part。

    竖段从 y=0 直通 y=site_h，两端接墙上的玄关洞口，
    横段从楼梯右端 stair_x1 铺到竖段，不侵入梯段占位。
    """
    floor = _corridor_floor(site_w=site_w, site_h=site_h, entry_w=entry_w,
                            width=width, stair_x1=stair_x1)
    steps = asset.stair_symbol(origin_x=panel_x, width=width, tread=tread,
                               count=count, line_width=line_width)

    merged = floor + steps
    merged.label = text.CORRIDOR
    merged.color = theme.CORRIDOR
    return merged
