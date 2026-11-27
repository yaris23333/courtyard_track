# 项目约定（DSH 每次会话自动加载）

## 截图：只在交付产物时出图

- **默认不截图。** 改尺寸、改颜色、加标注、拆分代码这类日常改动，只用 `cad run` 的输出核对（parts / bounds / volume），不要生成 PNG。
- **只有用户明确要交付产物时才截图**：说要导出、出图、要"看看成品/效果"、要附进文档或交付包时，才用 `cad model snapshot` 生成图并附在回复里。
- 需要让人看模型时，优先给 viewer 链接（`cad run` 输出里的 `view:` 那一行），不要为了"给人看"而截图。
- 万一确实需要过程图，写到 `tmp/` 且用完即删，不要留在工作区根目录。根目录只放源码和最终交付物。

## 核对几何的优先顺序

1. `cad run` 的输出 —— parts、bounds、volume，零文件。
2. `cad model inspect $ID [ref]` —— 零文件，能给到具体面/边的数值。
3. `cad model snapshot` —— 会写文件，只按上面的截图规则使用。

数字必须来自几何（`inspect`），不能来自图片。

## Git：不要自动提交

- **不要自动 `git add` / `git commit` / `git push`。** 改完代码 ≠ 要提交，每次改动后都先停在这里；
- 是否提交、提交信息写什么、要不要推送，一律等用户明确指令，或由用户手动提交；
- 可以用 `git status` / `git diff` 汇报改了什么，但把提交动作留给用户。

## 代码结构

- `board_25000x16000.py`：**一个脚本、两个 document** ——
  `board()` = 2D 俯视平面（可导 DXF），`board_3d()` = 3D 拉伸实体（可导 STEP/STL）。
  一条 `cad run` 同时重建两者；导出能力按 document 判定，与脚本无关。
- `circulation.py`：通行系统的**布局**（外墙、入口、通道），只算坐标；
  入口 = 两扇门符号（无落脚区方块），通道 = 通道地面 + 楼梯符号，各自合成一个 part；
  操控台只保留纯色面，斜线阴影暂时不做（并集会把叠加的细线吞掉）。
- `track.py`：RC 赛道的**布局**（直线/圆弧中心线 → 50 mm / 2° 采样 → 2D offset 出路面/边线），
  车道宽范围 **2400–3000**；可建造区 **x 0–23500 / y 2500–16000**，
  外缘净距**左/下/上 0、右 400**；右侧折返段 R1800、其余 R2500；
  `check_lane_width()` / `check_build_area()` 校验；P1 允许压 sill；
  赛道单独一个 document；`board()` 里摊平追加「赛道」「赛道标线」「赛段」三个 part。
- `annotations.py`：所有尺寸标注。新增尺寸写进 `dimension_annotation()` 里的**同一个** `BuildSketch`，
  保证侧栏始终只有 1 个「标注」part（各自独立 Sketch 会各占 1 个 part）。
- `resources/theme.py`：**唯一的颜色来源**，每个常量后面写含义（相当于图例）。
- `resources/text.py`：part 名称与文案，是代码里**唯一**能安全用中文的地方。
- `resources/asset.py`：通用图形（门符号、楼梯符号、斜线阴影），参数化、不设 label/颜色。
- 标注值与布局从几何推导（`bbox` / `span`），不写死数字。
- 一次性探针脚本用 `_` 前缀，用完立刻删除。

`resources` 目录名不能叫 `resource`：那是 Python 标准库模块，而 `cad run` 把脚本目录放在
`sys.path` 最后，`import resource.theme` 会命中标准库并报 `'resource' is not a package`（已实测）。

## 过程产物不进仓库

`__pycache__/`、`tmp/`、`preview*.png` 由运行时或临时验证产生，不提交、不长期保留。
