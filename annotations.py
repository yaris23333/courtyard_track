"""尺寸标注：把若干条尺寸画成**一个** Sketch，交给模型作为一个 part。

为什么单独一个文件：
- 标注是纯绘图层的东西，和板的几何无关，改字号、间距不该碰到 board 的代码；
- 所有尺寸线塞进同一个 BuildSketch、只取一次 .sketch，这样侧栏里始终只有「标注」一个条目，
  加几条尺寸都不会让 parts 变多（实测：各自独立 Sketch 会各算 1 个 part，嵌套 Compound 也不会合并）。

注意：`bd.` 的属性（bd.Draft、bd.Rectangle、bd.Align…）只能在函数体内读。
在模块顶层读（哪怕是默认参数里的 bd.Align.MIN）会让脚本进程自己加载内核，每次运行多 2–3 秒。
"""

import build123d as bd

from resources import text, theme


def dimension_annotation(
    *,
    site_w: float,
    site_h: float,
    panel_x1: float,
    panel_x2: float,
    gap: float = 1100,
    wall: float = 300,
    entry_w: float = 1500,
    corridor_w: float = 2500,
    label: str = text.DIMENSION,
    color: str = theme.DIMENSION,
    font_size: float = 900,
    arrow_length: float = 650,
    line_width: float = 40,
) -> "bd.Sketch":
    """天井宽/高、操控台宽，外加通行系统的通道宽与玄关宽，合并成一个 Sketch。

    参数：
        site_w, site_h      天井内空尺寸（尺寸值由几何路径长度决定，这里只决定线画多长）
        panel_x1, panel_x2  操控台左右边界
        gap                 标注线离图形的距离
        wall                外墙厚度（玄关尺寸标在墙外侧）
        entry_w             玄关（墙洞）宽度
        corridor_w          通道宽度（竖段，从右墙量）
    """
    draft = bd.Draft(
        font_size=font_size,
        arrow_length=arrow_length,
        line_width=line_width,
        pad_around_text=200,
        display_units=False,      # 不显示 "mm"，只留数字
        decimal_precision=0,
        extension_gap=150,
    )
    x_left, y_bottom = 0.0, 0.0
    x_right, y_top = site_w, site_h
    entry_x0 = site_w - entry_w            # 23500
    entry_x1 = site_w                      # 25000
    corridor_x0 = site_w - corridor_w      # 22500

    with bd.BuildSketch() as builder:
        # 操控台宽度（图下方）
        bd.DimensionLine([(panel_x1, -gap), (panel_x2, -gap)], draft)
        for x in (panel_x1, panel_x2):
            with bd.Locations((x, 0)):
                bd.Rectangle(line_width, gap, align=(bd.Align.MIN, bd.Align.MAX))

        # 天井宽度（图上方）
        bd.DimensionLine([(x_left, y_top + gap), (x_right, y_top + gap)], draft)
        for x in (x_left, x_right):
            with bd.Locations((x, y_top)):
                bd.Rectangle(line_width, gap, align=(bd.Align.MIN, bd.Align.MIN))

        # 天井高度（图左侧）
        bd.DimensionLine([(x_left - gap, y_bottom), (x_left - gap, y_top)], draft)
        for y in (y_bottom, y_top):
            with bd.Locations((x_left, y)):
                bd.Rectangle(gap, line_width, align=(bd.Align.MAX, bd.Align.CENTER))

        # 通道宽度（竖段内部，从右墙量 corridor_w）
        bd.DimensionLine([(corridor_x0, y_top / 2), (entry_x1, y_top / 2)], draft)

        # 玄关宽度（上墙外侧）
        entry_dim_y = y_top + wall + gap * 2
        bd.DimensionLine([(entry_x0, entry_dim_y), (entry_x1, entry_dim_y)], draft)
        for x in (entry_x0, entry_x1):
            with bd.Locations((x, y_top + wall)):
                bd.Rectangle(line_width, gap * 2, align=(bd.Align.MIN, bd.Align.MIN))

    sketch = builder.sketch
    sketch.label = label
    sketch.color = color
    return sketch
