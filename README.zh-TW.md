# cad2swmm

[English](README.md) | [中文](README.zh.md) | **繁體中文** | [한국어](README.ko.md) | [日本語](README.ja.md)

我是做建築給排水設計的。每個專案到最後都一樣：CAD 圖畫完了，然後坐到
SWMM 裡，把檢查井、管道、管徑、井底標高再敲一遍——這些資料明明都在圖裡。
敲煩了，就寫了這個小東西。

cad2swmm 讀一張 DXF 排水圖紙，生成一個能在 EPA SWMM 5 裡直接開啟、能跑的
`.inp` 檔案。它只幹這一件事，但省掉的是最煩的那一個小時。GitHub 上其他
SWMM 工具都從 GIS 資料開始，可工程師畫管網不用 GIS，CAD 這一步一直沒人補。

給水那邊同樣的煩惱也搬進來了。`cad2epanet.py` 對 EPANET 幹同樣的事：
DXF 給水圖紙進，能跑的 EPANET 2.2 `.inp` 出。它原來是獨立倉庫
（cad2epanet），現已併入本倉庫——兩個轉換器共用的部分（讀圖、端點吸附、
標註匹配）抽到了一個共享模組 `dxfnet.py` 裡，各自只留自己模型的語義。

```bash
pip install ezdxf
python cad2swmm.py my_network.dxf -o my_network.inp
```

## 它從圖裡讀什麼

- 檢查井：節點圖層上的塊、點、圓，生成節點和排放口
- 井名和井底標高：來自塊屬性（`ID`、`INV` / `IL` / `ELEV`），或 `IL=12.34`
  這樣的文字
- 管道：管線圖層上的直線、多段線，生成管道，長度按幾何實測
- 管徑：管道附近的 `DN300` / `D300` / `Φ300` / `300mm` 標註
- 流向：按標高自動定向，高往低流

管端點吸附不到井時，它會自己補一個節點。凡是猜出來的值——缺管徑標註、
缺標高——都會逐條列印警告，寫明是哪根管、哪口井，不會悶聲瞎填。

## 先跑個例子

`examples` 裡有個 5 節點、4 根管的小管網，按平時畫圖的樣子畫的（DXF 是
指令碼生成的，先跑第一條命令）：

```bash
python examples/make_example.py
python cad2swmm.py examples/example.dxf -o examples/example.inp

# 图纸单位是毫米时，再加一个 50 L/s 的测试入流
python cad2swmm.py site.dxf -o site.inp --scale 0.001 --design-flow 50
```

示例轉換結果：

```
nodes: 5 (junctions 4 + outfall OUT1)
conduits: 4, total length 115.0 m
```

倉庫裡有三個測試指令碼，因為我要的是證據，不是截圖。`tests/validate.py`
查結構（管長、管徑、流向）；`tests/run_swmm.py` 用 pyswmm 調真正的 EPA
SWMM 引擎實跑生成的模型：50 L/s 設計入流從頭輸到尾，出水口峰值約 54 L/s
（含動力波效應），流量演算連續性誤差小於 0.1%；`tests/run_pipeline.py`
驗下面這條一條龍流程，三件產物齊全、報告數字與 .rpt 原文對得上才算過。

## 一條龍：圖紙 → 模擬 → 中文校核報告

轉換隻是第一步。加上 `--pipeline`，同一個指令碼會把流程走完：轉出
`.inp` 後用 pyswmm 調真正的 SWMM 引擎實跑，再把 `.rpt` 變成一份中文
校核報告（Markdown）——連續性誤差判定、出口流量彙總、節點溢流/超載、
管道滿流比，結論逐條給出，數值全部取自 .rpt 原文。

```bash
pip install pyswmm
python cad2swmm.py examples/example.dxf --pipeline --outdir examples/pipeline --design-flow 50
```

`examples/pipeline/` 裡就是上面這條命令的真實產物：`example.inp`、
`example.rpt`、`example_校核报告.md`。分步開關也有：`--run` 只跑模擬、
`--report` 只出報告。已經有 `.inp` 或 `.rpt` 時，把檔案直接當輸入傳
進來就能用後半段：

```bash
python cad2swmm.py model.inp --run --report
python cad2swmm.py model.rpt            # 只出校核报告
```

報告生成用的是倉庫內建的 `swmm_report_cn/` 包（源自 swmm-report-cn，
MIT，純標準庫、零第三方依賴），不用另外安裝。

## 給水版：cad2epanet

```bash
python cad2epanet.py my_water_network.dxf -o my_water_network.inp
```

它從圖裡讀什麼：

- 節點：節點圖層上的塊、點、圓，生成普通節點、水源和水池
- 節點名和地面標高：來自塊屬性（`ID`、`ELEV` / `EL` / `INV` / `IL`），或
  `EL=52.30` 這樣的文字；需水量來自塊屬性 `DEMAND`（L/s）
- 水源：塊屬性 `TYPE=RESERVOIR` 的節點。總水頭取塊屬性 `HEAD`；沒有
  `HEAD` 時用水頭 = 標高 + `--source-head`，並列印警告，不藏著。圖上一
  個水源都沒標時，取標高最高的節點當水源，同樣警告
- 水池：塊屬性 `TYPE=TANK` 的節點，水位和直徑用 `--tank-*` 引數
- 管道和管徑：讀法和排水版完全一樣

和排水有一點本質區別：給水是壓力流，**管道不按標高定向**。一根管就是連
兩個點，水往哪流由 EPANET 算。

給水這邊也有同一個 5 節點示例（`examples/make_example_epanet.py` 生成
`example_epanet.dxf`）：

```bash
python examples/make_example_epanet.py
python cad2epanet.py examples/example_epanet.dxf -o examples/example_epanet.inp
```

```
nodes: 5 (junctions 4 + reservoir R1)
pipes: 4, total length 115.0 m
total base demand: 16 L/s
```

給水這邊另有兩個測試指令碼。`tests/validate_epanet.py` 查結構，並驗證每個
節點都連通回水源；`tests/run_epanet.py` 用 WNTR（自帶 EPANET 引擎）實跑
生成的模型：水源出流正好 16.00 L/s，與全部基準需水量嚴絲合縫；四個節點
壓力在 11.95～14.93 m 之間，就是 115 m 管道在這個流量下該有的那一點沿程
損失。

和 cad2swmm 不同的引數（`--scale`、`--snap`、`--node-layers`、
`--pipe-layers`、`--default-diameter` 用法相同）：

```
--default-elevation 0.0    找不到标高时的默认地面标高（米）
--roughness-c 130          Hazen-Williams C 值（130 = 新铸铁管/球铁管）
--reservoir J9             水源节点名（不给则用 TYPE=RESERVOIR 的块；
                           再没有取标高最高点，并警告）
--source-head 10           水源块没有 HEAD 属性时，用标高加这个数（米）
                           作为总水头
--tank-diameter 10         TYPE=TANK 节点的水池直径（米）
--tank-init-level 2        TYPE=TANK 节点的初始水位（米）
--tank-max-level 5         TYPE=TANK 节点的最高水位（米）
```

## 主要引數

```
--scale 0.001         图纸单位 → 米（图纸是毫米时用 0.001）
--node-layers 井,MANHOLE   放检查井/节点的图层
--pipe-layers 管线,PIPE    放管道的图层
--default-diameter 0.3     找不到 DN 标注时的默认管径（米）
--default-invert 0.0       找不到标高时的默认井底标高（米）
--outfall J9               排放口井名（不给则取标高最低的井）
--roughness 0.013          糙率（默认混凝土管）
--design-flow 50           在最高点井加恒定入流（L/s），用于冒烟测试
--snap 2.0                 管端点到井的吸附容差（图纸单位）
--pipeline                 一条龙：转换 → 实跑 → 中文校核报告（等同 --run --report）
--run                      转换后用 pyswmm 实跑 .inp，产出 .rpt
--report                   由 .rpt 生成中文校核报告（.md）
--outdir DIR               一条龙产物目录（.inp / .rpt / 报告）
--report-output PATH       校核报告的指定输出路径
```

## 圖要怎麼畫

按你平時的畫法就行，預設同時認英文和中文圖層名：

- 節點：塊參照、點或圓，圖層如 `MANHOLE`、`NODE`、`检查井`、`井`
- 管道：直線 / 多段線，圖層如 `PIPE`、`SEWER`、`管线`、`管道`、`排水`
- 排放口：井塊帶屬性 `TYPE=OUTFALL`，或用 `--outfall` 指定
- DWG 檔案：先在 CAD 裡另存為 DXF（或用 ODA File Converter 批次轉）

## 還做不到的

- 直接讀 DWG
- 匯水區和降雨——這部分還得你自己劃
- 水泵、閥門、雨汙雙系統
- EPANET 側：需水量模式和延時模擬——生成的模型是單個穩態快照；也沒有
  水泵曲線、控制閥、消防流量和水質（水齡/餘氯）模擬

它也能當 Agent Skill 用（見 `SKILL.md`）：裝進支援 SKILL.md 的工具
（Claude Code、DeepSeek Harness 等），直接說「把這張 CAD 圖轉成 SWMM
模型」就行。

## License

MIT
