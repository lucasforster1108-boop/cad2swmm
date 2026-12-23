---
name: cad2swmm
description: Convert CAD DXF drainage networks to EPA SWMM or water supply networks to EPANET INP files. Use for CAD 给排水建模、排水管网转 SWMM、给水管网转 EPANET and SWMM report generation. Export DWG to DXF first.
---

# CAD 给排水管网建模

先确认是排水还是给水。两个转换器都生成 .inp 文件，建议分别用 drainage.inp 和 supply.inp，避免同名覆盖。运行前检查输出路径，不覆盖原图和已有成果。

- 图纸坐标以米为单位时用 `--scale 1`，毫米用 `--scale 0.001`。吸附距离 `--snap` 始终使用图纸单位，0 表示仅匹配重合点。例如 0.2 米在毫米图中应填 200。
- 支持普通 XY 平面多段线的圆弧长度和弧中点标注匹配。输出模型按端点连接，不保留弧形显示。三维线只计算平面投影，特殊坐标系需先核查。
- 给水图使用 `python cad2epanet.py supply.dxf -o supply.inp`，用 `--node-layers`、`--pipe-layers` 指定图层，核对水源、水头、节点标高和用水量。可用 `--reservoir` 指定水源节点。交付时附节点数、管数、总长、总需求和全部警告。以下排水参数仅用于 SWMM。

## 排水工作流

1. **先看图层**：确认节点图层（检查井块/点/圆）和管线图层（LINE/LWPOLYLINE）的名字。
   图层名与默认值（MANHOLE/检查井、PIPE/管线 等）对不上时，用 `--node-layers` / `--pipe-layers` 指定，不要改图。
2. **确认单位**：图纸是米用 `--scale 1.0`（默认），是毫米用 `--scale 0.001`。单位错了，管长全错，先向用户确认。
3. **运行转换**：
   `python cad2swmm.py 图纸.dxf -o 模型.inp`
   需要冒烟测试时加 `--design-flow 50`（在最高点节点加 50 L/s 恒定入流）。
4. **读警告再交付**：脚本会逐条报告用默认值顶替的地方（未找到管径标注的管、未找到标高的井、端点无井自动建的节点）。
   **这些警告必须原样转告用户**，并指出在图上对应哪个位置——这是模型可信度的一部分，禁止吞掉。
5. **验证**：需要实跑时安装 pyswmm，在转换命令中加 `--run`。需要同时生成中文核查报告时用 `--pipeline`。检查运行错误和流量结果，确认入流条件后再解释出流。仅生成文件时注明未做水力模拟。

## 输入约定（脚本自动识别）

| 元素 | 图上画法 | 备注 |
|---|---|---|
| 检查井/节点 | 节点图层上的块参照、点或圆 | 井名取块属性 ID/NAME/编号，无则自动编号 J1… |
| 井底标高 | 块属性 INV/IL/ELEV，或井边 `IL=12.34` 文字 | 无则用 `--default-invert` 并给出警告 |
| 管道 | 管线图层上的 LINE / LWPOLYLINE | 多段线中间顶点自动成井 |
| 管径 | 管中点附近文字 DN300 / D300 / Φ300 / 300mm | 无则用 `--default-diameter` 并给出警告 |
| 排放口 | 块属性 TYPE=OUTFALL，或 `--outfall 井名` | 无则取标高最低的井 |

流向按标高自动定向（高→低）；管长按图纸几何 × scale 计算；糙率默认 0.013（混凝土）。

## 红线

- 不编造标高和管径：识别不到就用默认值并明确警告，绝不假装是从图上读出来的。
- 单位（米/毫米）没确认前不转换。
- 只读用户提供的图纸文件，不改原图。
- 交付物 = .inp 文件 + 转换报告（节点数、管数、总长、警告清单），缺一不可。

## 依赖

`pip install ezdxf`（转换）；`pip install pyswmm`（可选，实跑验证）。
DWG 文件先在 CAD 里另存为 DXF（或用 ODA File Converter 批量转）。
