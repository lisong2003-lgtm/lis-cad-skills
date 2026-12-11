---
name: cad-suite
slug: cad-suite
displayName: CAD 综合识图与批量证据提取
summary: "CAD 综合识图、批量图纸证据提取、跨图聚合、碰撞提示、专业派发与候选台账；final_quantity 恒 false。"
version: 0.4.11
platforms: [macos, windows, linux]
author: lis
license: CC-BY-NC-SA-4.0
description: "CAD 综合识图、批量证据提取、跨图聚合、碰撞提示与候选台账，不替代结算。"
i18n:
  en: README.en.md
  zh: README.md
locale: zh-CN
locales: [zh-CN, en-US]
---

# cad-suite

## 下载、执行与收费

- **下载/安装免费**：SkillHub 下载和本机安装不收费，方便先检查安装状态。
- **正式识图按图收费**：正式识图、批量识图、跨图核对、碰撞候选和专业派发，按每张输入图的 402 账单收费；单图标准价 0.5 元，以支付页面账单为准。
- **本机执行**：图纸只在本机/NAS处理，不上传字节；`license-probe` 只发送类型、大小和 SHA-256，付款后取得短期 License 票据，`suite_run.py` / `cad_pipeline.py` 校验票据后才开始。
- **云端执行**：可选，仅处理用户明确允许上传的文件；`probe` 只发文件名、大小和 SHA-256，`complete` 才上传文件。公司图纸、施工资料禁止走云端。
- **免费预检**：`--dry-run` 只输出计费清单和指纹，不执行正式识图，不收费。
- 所有输出固定 `final_quantity=false`，只是候选、估算带或概算底稿，不能用于结算、对量或正式报价。

## 发布包与安装

SkillHub 发布包不带十二个模块源码。无模块时 `check_install.py` 返回 `PARTIAL` 且退出 0，这是合法起始状态；`--strict` 才要求十二个齐全。

```bash
python3 scripts/check_install.py          # PARTIAL / READY，发布包可先装
python3 scripts/check_install.py --strict # 发布/验收前要求 READY
```

模块可以装在普通目录、SkillHub `@namespace/<slug>` 或任意 `SKILLS_HOME` 根目录；定位器按模块独立解析，不再假设十二模块共享同一父目录。安装与三种目录示例见 `references/module-install.md`。

最小核心：`cad-file-reader`、`tujian-suanliang`、`lis-skill-bus`、`cad-clash-check`，以及要派发的算量模块。可选扩展：`cad-block-explode`、`industrial-drawing-reader`。

## 本机正式执行最小命令

```bash
# 合成样例，不需要真实项目图
python3 scripts/make_sample_dxf.py --out /tmp/cad-suite-sample.dxf

# 1) 免费预检：只生成计费清单
python3 scripts/suite_run.py --inputs /tmp/cad-suite-sample.dxf --out-dir /tmp/cad-suite-out --drawing-unit mm --dry-run

# 2) 按图付款并取得本机 License 票据（不发送图纸字节）
node scripts/pay-driver.mjs license-probe --files /tmp/cad-suite-sample.dxf
node scripts/pay-driver.mjs license-pay --order <out_trade_no>
node scripts/pay-driver.mjs license-complete --files /tmp/cad-suite-sample.dxf --proof '<payment_proof>'

# 3) 正式执行；票据校验通过后才开始识图
python3 scripts/suite_run.py --inputs /tmp/cad-suite-sample.dxf --out-dir /tmp/cad-suite-out \
  --drawing-unit mm --license-ticket ~/.cad-suite/pay-state/meta.json

# 4) 成功后确认履约；命令本身会尝试自动确认
node scripts/pay-driver.mjs license-ack
```

`$INSUNITS` 读不到时必须给 `--drawing-unit`，否则契约缺单位，算量入口按闸门 22/24 降级。已有 `*_detail.json` 时用 `--prebuilt`，不要重扫大图。批量入口与产物见 `README.md`。

## 云端可选流程

```bash
node scripts/pay-driver.mjs probe --file synthetic.dxf
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --file synthetic.dxf --proof '<payment_proof>'
node scripts/pay-driver.mjs ack --order <out_trade_no>
```

本机收费票据绑定订单、文件指纹、张数和到期时间；同一订单用原请求和原凭证重试不重复扣费，票据过期或文件变更会拒绝。云端 `complete` 必须带 `--proof`，且上传文件必须与 `probe` 绑定的 SHA-256 一致。密钥、token、Payment-Proof 不入日志或回复。完整协议见 `references/pay-protocol.md`。

## 状态怎么读

| 状态 | 含义 |
|---|---|
| `ok` | 本阶段已完成且产物存在 |
| `skipped` | 用户未要求或上游输入不适用，不算失败 |
| `degraded` | 跑了但结果不完整，原因必须写清 |
| `unavailable` | 缺模块/缺前置产物，本阶段没跑 |
| `PARTIAL` | 综合识图层正常，模块尚未装齐 |
| `INCOMPLETE` | 发布包损坏，或已开始安装但缺核心模块 |

算量入口退出码 `20/21/22/23/24` 分别表示依赖缺失、bus 缺失、契约无效、直接传图、证据不足；综合识图层只翻译为 `unavailable/degraded/skipped`，绝不写成通过。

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

1. 本机正式执行不上传图纸字节；云端模式只上传用户明确允许的文件，公司图纸与施工资料禁止上传。
2. 不编造牌号、楼层、截面、轴号、管长或碰撞位置；取不到就降级。
3. `inferred_candidate` / `review_required` 不升级为 `confirmed_evidence`。
4. 不复制算法：领域实现由外部模块提供，本层只做契约、调度与审计。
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
