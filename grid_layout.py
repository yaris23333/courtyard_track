"""以 600 mm 网格定位的场地，尺寸单位为毫米。"""

import build123d as bd
from cad import model
from carpet_layout import CUTS, WHOLE, ROLL_WIDTH, ROLL_HEIGHT, outline
from indoor.onroad_island_layout import make_region_glyphs

CELL_SIZE = 600
STROKE_WIDTH = 10
SITE_COLOR = "#17365D"
DIMENSION_COLOR = "#1768CF"


def site_boundary(left, bottom, width, height):
    line_width = 72
    lower_left = (bd.Align.MIN, bd.Align.MIN)
    outer = bd.Rectangle(width, height, align=lower_left)
    opening = bd.Pos(line_width, line_width) * bd.Rectangle(
        width - 2 * line_width, height - 2 * line_width, align=lower_left
    )
    # 抬高边框显示面，避免它在穿过网格线时和背景争抢显示。
    outline = bd.Pos(left, bottom, 1) * (outer - opening)
    outline.label = "场地边界"
    outline.color = SITE_COLOR
    return outline


def site_dimensions(left, bottom, right, top):
    offset = 600
    line_width = 24
    draft = bd.Draft(
        font_size=420,
        arrow_length=260,
        line_width=line_width,
        pad_around_text=120,
        display_units=True,
        decimal_precision=0,
    )
    with bd.BuildSketch() as drawing:
        bd.DimensionLine([(left, top + offset), (right, top + offset)], draft)
        for x in (left, right):
            with bd.Locations((x, top)):
                bd.Rectangle(line_width, offset, align=(bd.Align.CENTER, bd.Align.MIN))

        bd.DimensionLine([(left - offset, bottom), (left - offset, top)], draft)
        for y in (bottom, top):
            with bd.Locations((left, y)):
                bd.Rectangle(offset, line_width, align=(bd.Align.MAX, bd.Align.CENTER))

    dimensions = drawing.sketch
    dimensions.label = "场地宽高标注"
    dimensions.color = DIMENSION_COLOR
    return dimensions


def upper_corner_regions(left, right, top):
    upper_left = bd.Pos(left, top, 2) * bd.Rectangle(
        525, 460, align=(bd.Align.MIN, bd.Align.MAX)
    )
    upper_left.label = "左上角矩形"
    upper_left.color = "#59351F"

    repair = bd.Pos(right, top, 2) * bd.Rectangle(
        5600, 1500, align=(bd.Align.MAX, bd.Align.MAX)
    )
    repair.label = "维修区"
    repair.color = "#FF922B"

    square = bd.Pos(repair.bounding_box().min.X, top, 2) * bd.Rectangle(
        400, 400, align=(bd.Align.MAX, bd.Align.MAX)
    )
    square.label = "维修区左侧方块"
    square.color = upper_left.color

    glyphs = make_region_glyphs(("维修区",), 480)[0]
    center = repair.bounding_box().center() - glyphs.bounding_box().center()
    caption = bd.Pos(center.X, center.Y, 3) * glyphs
    caption.label = "维修区文字"
    caption.color = "#302010"
    return upper_left, square, repair, caption


def carpet_plan(left, bottom, right, top):
    pieces = [(str(i), x, y, ROLL_WIDTH, ROLL_HEIGHT)
              for i, (x, y) in enumerate(WHOLE, 1)]
    pieces.extend(CUTS)
    labels = make_region_glyphs(tuple(str(i) for i in range(1, len(pieces) + 1)), 240)
    faces = []
    strokes = []
    letters = []
    for number, ((name, x, y, w, h), glyph) in enumerate(zip(pieces, labels), 1):
        anchor = bd.Pos(left + x, bottom + y)
        tile = anchor * bd.Polygon(*outline(name, w, h), align=None)
        tile.label = str(number)
        tile.color = "#A5D7CB" if name.isdigit() else "#F6D08D"
        faces.append(tile)
        inside = anchor * bd.Polygon(*outline(name, w, h, 8), align=None)
        seam = bd.Pos(Z=1) * (tile - inside)
        strokes.extend(seam.faces())
        label_x = {"F": 447.5, "J": 1472.5}.get(name, w / 2)
        center = anchor * bd.Pos(label_x, h / 2)
        box = glyph.bounding_box()
        scale = min(1, (w - 32) / box.size.X, (h - 32) / box.size.Y)
        glyph = glyph.scale(scale)
        origin = glyph.bounding_box().center()
        text = center * bd.Pos(-origin.X, -origin.Y, 2) * glyph
        letters.extend(text.faces())
    seams = bd.Compound(strokes, label="拼缝")
    seams.color = "#315260"
    numbers = bd.Compound(letters, label="铺设编号")
    numbers.color = "#102E3C"
    return bd.Compound(
        children=[*faces, seams, numbers, *upper_corner_regions(left, right, top)],
        label="横铺地毯",
    )


def site_grid():
    left_margin, right_margin = 390, 165
    bottom_margin, top_margin = 460, 140
    site_columns, site_rows = 22, 12
    width = left_margin + site_columns * CELL_SIZE + right_margin
    height = bottom_margin + site_rows * CELL_SIZE + top_margin
    left = CELL_SIZE - left_margin
    bottom = CELL_SIZE - bottom_margin
    right, top = left + width, bottom + height
    grid_x = range(CELL_SIZE, right, CELL_SIZE)
    grid_y = range(CELL_SIZE, top, CELL_SIZE)

    vertical_lines = [
        bd.Edge.make_line((x, bottom, 0), (x, top, 0)) for x in grid_x
    ]
    horizontal_lines = [
        bd.Edge.make_line((left, y, 0), (right, y, 0)) for y in grid_y
    ]
    geometry = bd.Compound(vertical_lines + horizontal_lines, label="Construction grid")

    # CAD 查看器的实体模式需要面才能显示网格笔画。
    lower_left = (bd.Align.MIN, bd.Align.MIN)
    half_stroke = STROKE_WIDTH / 2
    vertical_strokes = [
        bd.Pos(x - half_stroke, bottom)
        * bd.Rectangle(STROKE_WIDTH, height, align=lower_left)
        for x in grid_x
    ]
    horizontal_strokes = [
        bd.Pos(left, y - half_stroke)
        * bd.Rectangle(width, STROKE_WIDTH, align=lower_left)
        for y in grid_y
    ]
    interior = bd.Compound(vertical_strokes + horizontal_strokes, label="黑色网格线")
    interior.color = "#000000"

    cell_fills = []
    for x in range(0, right, CELL_SIZE):
        cell_left = max(left, x + half_stroke)
        cell_right = min(right, x + CELL_SIZE - half_stroke)
        for y in range(0, top, CELL_SIZE):
            cell_bottom = max(bottom, y + half_stroke)
            cell_top = min(top, y + CELL_SIZE - half_stroke)
            cell_fills.append(
                bd.Pos(cell_left, cell_bottom) * bd.Rectangle(
                    cell_right - cell_left, cell_top - cell_bottom, align=lower_left
                )
            )
    fills = bd.Compound(cell_fills, label="浅蓝色方格填充")
    fills.color = "#D6E9FA"

    return bd.Compound(
        children=[
            geometry, fills, interior,
            site_boundary(left, bottom, width, height),
            site_dimensions(left, bottom, right, top),
            *upper_corner_regions(left, right, top),
        ],
        label="600 mm 网格与场地",
    )


@model
def grid_layout():
    grid = site_grid()
    carpet = carpet_plan(15465, 140, 29220, 7940)
    return bd.Compound(children=[*grid.children, carpet], label=grid.label)


if __name__ == "__main__":
    grid_layout()
