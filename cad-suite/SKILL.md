---
name: cad-suite
slug: cad-suite
displayName: CAD 融合流程 · 图纸证据、碰撞与算量一体化底稿
summary: "十二模块融合编排：本地识图、cad-contract/v1、跨图聚合、碰撞校对、专业派发与统一台账；final_quantity 恒 false。"
version: 0.4.10
platforms: [macos, windows, linux]
author: lis
license: CC-BY-NC-SA-4.0
description: "十二模块融合编排：识图、碰撞与算量出候选台账，不替代结算。"
i18n:
  en: README.en.md
  zh: README.md
locale: zh-CN
locales: [zh-CN, en-US]
---

# cad-suite

## 先选链路

- **本地免费**：图纸只在本机/NAS 处理，先装 `cad-file-reader` 与所需专业模块，再运行 `suite_run.py`。公司图纸、施工资料必须走这条。
- **云端付费**：`probe` 只发文件名、大小和 SHA-256；`complete` 才上传图纸字节。只处理用户主动允许上传的文件。默认入口 `https://43-132-217-234.sslip.io`，单价 0.5 元/次，以 402 账单为准。
- 两条链路都只出候选底稿：`final_quantity=false`，不能用于结算、对量或正式报价。

## 发布包与安装

SkillHub 融合包不带十二个模块源码。无模块时 `check_install.py` 返回 `PARTIAL` 且退出 0，这是合法起始状态；`--strict` 才要求十二个齐全。

```bash
python3 scripts/check_install.py          # PARTIAL / READY，融合包可先装
python3 scripts/check_install.py --strict # 发布/验收前要求 READY
```

模块可以装在普通目录、SkillHub `@namespace/<slug>` 或任意 `SKILLS_HOME` 根目录；定位器按模块独立解析，不再假设十二模块共享同一父目录。安装与三种目录示例见 `references/module-install.md`。

最小核心：`cad-file-reader`、`tujian-suanliang`、`lis-skill-bus`、`cad-clash-check`，以及要派发的算量模块。可选扩展：`cad-block-explode`、`industrial-drawing-reader`。

## 本地最小命令

```bash
# 合成样例，不需要真实项目图
python3 scripts/make_sample_dxf.py --out /tmp/cad-suite-sample.dxf
python3 scripts/suite_run.py --inputs /tmp/cad-suite-sample.dxf --out-dir /tmp/cad-suite-out --drawing-unit mm

# 多专业派发；装饰只收房间表+做法表，由用户准备 CSV
python3 scripts/suite_run.py --inputs 图.dwg --out-dir 输出 \
  --targets tujian-suanliang shizheng-suanliang gangjiegou-suanliang yuanlin-suanliang anzhuang-suanliang \
  --drawing-unit mm
```

`$INSUNITS` 读不到时必须给 `--drawing-unit`，否则契约缺单位，算量入口按闸门 22/24 降级。已有 `*_detail.json` 时用 `--prebuilt`，不要重扫大图。批量入口与产物见 `README.md`。

## 云端付费最小流程

```bash
node scripts/pay-driver.mjs probe --file synthetic.dxf
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --file synthetic.dxf --proof '<payment_proof>'
node scripts/pay-driver.mjs ack --order <out_trade_no>
```

`complete` 必须带 `--proof`，且上传文件必须与 `probe` 绑定的 SHA-256 一致。同一订单用原请求和原凭证重试，不重复付款。密钥、token、Payment-Proof 不入日志或回复。完整协议与异常处理见 `references/pay-protocol.md`。

## 状态怎么读

| 状态 | 含义 |
|---|---|
| `ok` | 本阶段已完成且产物存在 |
| `skipped` | 用户未要求或上游输入不适用，不算失败 |
| `degraded` | 跑了但结果不完整，原因必须写清 |
| `unavailable` | 缺模块/缺前置产物，本阶段没跑 |
| `PARTIAL` | 融合层正常，模块尚未装齐 |
| `INCOMPLETE` | 融合包损坏，或已开始安装但缺核心模块 |

算量入口退出码 `20/21/22/23/24` 分别表示依赖缺失、bus 缺失、契约无效、直接传图、证据不足；融合层只翻译为 `unavailable/degraded/skipped`，绝不写成通过。

先看 `SUITE-REPORT.md` 与 `run-summary.json`；再核对 `contracts/*.contract.json`、`qty-handoff.json`、`aggregate.*`、`compare-plan.json`。完整样例见 `references/examples.md`。

## 输出清单

- `scan/*_detail.json`：识图证据
- `contracts/*.contract.json`：`cad-contract/v1`
- `relation.json/.md`：楼层、专业、配对与缺图
- `aggregate.json/.md/.csv`：跨图聚合
- `compare-plan.json`：配对与轴网核对，不等于构件级碰撞
- `qty-handoff.json`：土建与其它专业派发结果
- `SUITE-REPORT.md` / `run-summary.json`：阶段状态与复核清单
- `pipeline.json` / `一本账.md`：批量入口台账

## 红线

1. 本地模式不上传；云端模式只上传用户明确允许的文件，公司图纸与施工资料禁止上传。
2. 不编造牌号、楼层、截面、轴号、管长或碰撞位置；取不到就降级。
3. `inferred_candidate` / `review_required` 不升级为 `confirmed_evidence`。
4. 不复制算法：领域实现由外部模块提供，融合层只做契约、调度与审计。
5. 真图、项目路径、测试产物、公司文档不得进发布包。

## 按需读取

- 安装与定位：`references/module-install.md`
- 能力边界矩阵：`references/capability-matrix.md`
- 已知缺陷与红线：`references/boundaries.md`
- 阶段契约：`references/stage-contract.md`
- 付费协议：`references/pay-protocol.md`
- FAQ：`references/faq.md`
- 命令与 JSON 样例：`references/examples.md`
- 中文完整说明：`README.md`；English：`README.en.md`
