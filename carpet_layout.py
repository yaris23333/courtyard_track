"""横铺坐标（mm）。每个编号对应一块连续铺片，缺口从毛坯上角切除。"""

ROLL_WIDTH = 2420
ROLL_HEIGHT = 1200
WHOLE = [
    (column * ROLL_WIDTH, row * ROLL_HEIGHT)
    for row in range(6)
    for column in range(5 if row < 4 else 3)
]

# 编号、场地左下角 x/y、毛坯宽高
CUTS = [
    (letter, 12100, row * 1200, 1655, 1200)
    for row, letter in enumerate("ABCD")
] + [
    ("E", 7260, 4800, 895, 1200),
    ("F", 7260, 6000, 895, 1800),
    *((f"G{i + 1}", 8155 + i * 1120, 4800, 1120, 1500) for i in range(5)),
    ("J", 0, 7200, 2420, 600),
    ("K", 2420, 7200, 2420, 600),
    ("L", 4840, 7200, 2420, 600),
]
# 缺口按铺设方向标注。J 切左上角，F 切右上角。
NOTCHES = {"F": (400, 400), "J": (525, 460)}
VERTICAL = {"F", "G1", "G2", "G3", "G4", "G5"}

# 前 26 张整铺。竖铺片逆时针旋转 90°，F 的缺口在就位后裁切。
SOURCES = {letter: (i, 0, 0) for i, letter in enumerate("ABCDEF", 27)}
SOURCES.update({f"G{i + 1}": (33 + i, 0, 0) for i in range(5)})
SOURCES.update({"J": (38, 0, 0), "K": (38, 0, 600), "L": (39, 0, 0)})


def outline(name, w, h, inset=0):
    """沿轮廓向内偏移，供拼缝和裁剪图共用。"""
    a, b, c = inset, w - inset, h - inset
    if name not in NOTCHES:
        return [(a, a), (b, a), (b, c), (a, c)]
    nw, nh = NOTCHES[name]
    step = h - nh - inset
    if name == "J":
        x = nw + inset
        return [(a, a), (b, a), (b, c), (x, c), (x, step), (a, step)]
    x = w - nw - inset
    return [(a, a), (b, a), (b, step), (x, step), (x, c), (a, c)]
