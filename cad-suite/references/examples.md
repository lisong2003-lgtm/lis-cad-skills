# 命令与输出样例

以下均使用合成 DXF，不使用真实项目图。

## 生成样例并本地运行

```bash
python3 scripts/make_sample_dxf.py --out /tmp/cad-suite-sample.dxf
python3 scripts/suite_run.py \
  --inputs /tmp/cad-suite-sample.dxf \
  --out-dir /tmp/cad-suite-out \
  --drawing-unit mm
```

预期目录：

```text
/tmp/cad-suite-out/
├── drawings.json
├── scan/sample_detail.json
├── contracts/sample.contract.json
├── relation.json
├── relation.md
├── aggregate.json
├── aggregate.md
├── aggregate.csv
├── compare-plan.json
├── qty-handoff.json
├── SUITE-REPORT.md
└── run-summary.json
```

合成样例可能在 s1b/s5 因证据不足而 `degraded` 或 `unavailable`；这表示链路可见，不代表合成图应有完整工程量。

## `run-summary.json` 关键字段

这是对合成 DXF 实跑结果的节选，不是完整文件：

```json
{
  "schema": "cad-suite-run/v1",
  "out_dir": "/tmp/cad-suite-out",
  "report": "/tmp/cad-suite-out/SUITE-REPORT.md",
  "stages": [
    {"stage": "s1a-scan", "status": "ok", "detail": "解图成功 1/1 张", "elapsed": 2.06, "reused": 0},
    {"stage": "s4-compare", "status": "degraded", "detail": "无可用配对（缺建筑图 1 处），对照未进行"},
    {"stage": "s5-qty", "status": "degraded", "detail": "没有可算量的图（图框都定位不到）"}
  ],
  "ok": false,
  "degraded": ["s4-compare", "s5-qty"]
}
```

`ok=false` 不一定表示进程崩溃；若只有 `degraded` 阶段，表示融合链已运行但证据不足。先看 `SUITE-REPORT.md` 和每个阶段的 `detail`。

## `contracts/*.contract.json` 关键字段

```json
{
  "_id": "cad::::bda200ce90",
  "schema": "cad-contract/v1",
  "spec": "cad-file-reader/v0",
  "version": "1",
  "contract_id": "cadc1-9e816cf653c80c25",
  "provenance": "reader",
  "coordinate_unit": "mm",
  "producer": {
    "skill": "cad-file-reader",
    "schema": "cad-file-reader/v0",
    "produced_at": "2026-12-10T17:20:19+0800",
    "final_quantity": false
  },
  "source": {
    "file": "synthetic.dxf",
    "sha256": "bda200ce90a11906d459101d2419ddef75fd77267b9b97fd6e57cac589446901",
    "page": null,
    "evidence": ["candidate_total=7", "review_required=7"]
  },
  "review": {
    "review_required": true,
    "tier": "review_required",
    "reason": ["含低置信或需人工复核的候选，下游引用前需核对"]
  }
}
```

完整契约还包含 `contract`（构件、钢筋、图层、几何与候选）和 `project_key`；下游只应把 `cad-contract/v1` 作为输入，不自行解图。

## `qty-handoff.json` 关键字段

```json
{
  "schema": "cad-suite-qty-handoff/v2",
  "clearance": "本单为提取结果与算量入口，不是可结算工程量；final_quantity=false",
  "floors": ["unknown"],
  "drawings": ["synthetic"],
  "clusters": ["suite-049-sample"],
  "member_table": [
    {
      "floor": "unknown",
      "category": "柱",
      "spec": "KZ1",
      "count": 1,
      "status": "candidate",
      "confidence": 0.72
    }
  ],
  "rebar_table": [],
  "rebar_by_floor": [],
  "targets": [
    {"skill": "tujian-suanliang", "status": "pending", "entry": "modules/tujian-suanliang/SKILL.md"}
  ],
  "note": "算量由专项技能按自身流水线执行；本单给出图框标题、板厚、构件与钢筋表。",
  "qty_runs": []
}
```

`qty_runs` 只在综合识图层实际调用专项技能后追加；合成样例证据不足时通常为空。`targets` 是派发意图，不等于已完成算量。

## 付费调用

```bash
node scripts/pay-driver.mjs probe --file /tmp/cad-suite-sample.dxf
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --file /tmp/cad-suite-sample.dxf --proof '<payment_proof>'
node scripts/pay-driver.mjs ack --order <out_trade_no>
```

不要把输出示例中的 `...`、`<payment_proof>` 或订单号当成真实凭证；也不要上传公司图纸。
