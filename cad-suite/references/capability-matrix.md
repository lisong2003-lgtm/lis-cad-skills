# 十二模块能力 × 综合识图阶段

| 模块 | 目标版本 | 核心能力 | 在综合识图流程里的位置 | 边界 |
|---|---:|---|---|---|
| `cad-file-reader` | 0.62.2 | DWG/DXF/DWT/PDF 本机解析；图层、文字、块、图框、几何、20 类专业识图包；`cad-contract/v1` 封装与证据坐标 | s0 发现、s1a 解图、s1b 专业识图、s1c 契约、s2 关系、s3 聚合、s5a 图框 | 只识图，不算量，不造价 |
| `tujian-suanliang` | 0.9.47 | 混凝土、钢筋估算带、构件校对、扣减与标号分账；入口 `qty_core.py floor <契约>` | s5 土建派发 | 不替代翻样、下料、结算 |
| `zhuangshi-suanliang` | 0.9.39 | 房间表/做法表映射、洞口扣减、损耗、材料台账；`input_channel=table` | s5b 装饰，CSV 人工准备 | 不吃 DWG 自动造表；不做结构算量 |
| `anzhuang-suanliang` | 0.4.41 | 安装管线分档、电线芯线、桥架/给排水/喷淋/支吊架概算；`mep_scan --contract → mep_plan` | s5b 安装派发 | 不出金额，不替代结算 |
| `yuanlin-suanliang` | 0.4.43 | 苗木图例统计、苗木表、闭合铺装面积、块内铺装展开、P0-P3 置信分层 | s5b 园林派发 | 不替代设计复核、放线、竣工计量 |
| `shizheng-suanliang` | 1.1.3 | 管道延米估算带、管径分档、井类计数、道路面积带 | s5b 市政派发 | 无井-管段-井拓扑；不做土方 |
| `gangjiegou-suanliang` | 0.4.6 | 钢结构截面/材质/连接件统计与吨位估算带 | s5b 钢结构派发 | 无长度只出计数，不出吨位 |
| `lis-skill-bus` | 0.1.14 | 本地契约缓存、项目/楼栋/楼层溯源、同图复用 | s1c 可选 bus 推送/拉取 | 不解析图纸、不算量 |
| `cad-clash-check` | 0.3.6 | 构件三分类、轴格、2D 空间候选、属性冲突、穿墙语义 | s4 碰撞校对与批量 `--with-clash` | 2D 提示，不是 BIM 碰撞 |
| `tufang-suanliang` | 0.15.2 | 原地面+设计面装配、挖填量、土类分账、平衡方案 | 独立土方入口；缺原地面不进自动派发 | 没有测绘点/地勘孔口标高时不编量 |
| `cad-block-explode` | 0.5.1 | 按 reader `block_geometry` 炸开指定块，输出可编辑副本 | 可选扩展 | 不识字、不修改源图、不做设计变更 |
| `industrial-drawing-reader` | 0.1.5 | 工业 P&ID 符号、管线拓扑、位号与介质提取 | 可选独立识图入口 | 不进建筑算量链；需人工复核 |

## 阶段入口

| 阶段 | 执行者 | 主要产出 |
|---|---|---|
| s0 发现 | `cad-file-reader/scripts/drawing_source.py` | `drawings.json` |
| s1a 解图 | `cad-file-reader/scripts/cad_scan.py` | `scan/*_detail.json` |
| s1b 专业识图 | `cad_*_geometry.py` 等 reader pack | 各专业候选 JSON |
| s1c 契约 | `qty_dispatch.py` 调 `cad_statesync.wrap_v1()` | `contracts/*.contract.json` |
| s2 关系 | `drawing_relation.py` | `relation.json/.md` |
| s3 聚合 | `project_aggregate.py` | `aggregate.json/.md/.csv` |
| s4 对照 | 按 `relation.json` 配对并核对轴网 | `compare-plan.json` |
| s5a 图框 | `qty_prepare.py` | `qty-prepare.json` |
| s5 土建 | `qty_dispatch.qty_tujian()` | 土建结果与 `qty-handoff.json` |
| s5b 其它专业 | `qty_dispatch` 专业派发 | 市政/钢结构/园林/安装结果 |
| s6 报告 | `suite_run.py` | `SUITE-REPORT.md` / `run-summary.json` |

模块目录不是固定单一父目录：综合识图层通过 `skill_locator.py` 按模块独立定位，支持普通目录、`@namespace/<slug>` 和多个 `SKILLS_HOME` 根目录。

## 为什么不复制算法

五个算量模块各自维护自己的归并、闭合、去重、扣减、损耗和台账流水线。复制进来会产生第二份实现并很快分叉。综合识图层只做契约封装、入口参数、子进程派发、状态翻译与审计。

## 统一口径

- 所有结果 `final_quantity=false`。
- 缺单位、缺证据、缺模块或契约无效必须降级，不得伪造通过。
- `review_required` 不进入默认汇总主线。
- 2D 配对/轴网一致只能说明图面关系，不能证明构件级碰撞或同一栋楼。
