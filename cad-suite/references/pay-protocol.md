# Pay Skill 协议（cad-suite）

## 数据流向

默认资源 URL：`https://43-132-217-234.sslip.io/v1/run`。

- `probe`：只发送 JSON 元数据（文件名、字节数、SHA-256），返回 HTTP 402 与 `Payment-Needed`；不上传图纸字节。
- `complete`：multipart 上传文件，并带 `Payment-Proof` 与 `X-Order-No`；服务端先验付，再复核文件 SHA-256。
- 公司图纸、施工资料、客户信息禁止上传云端。

## 四步

```bash
node scripts/pay-driver.mjs probe --file synthetic.dxf
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --file synthetic.dxf --proof '<payment_proof>'
node scripts/pay-driver.mjs ack --order <out_trade_no>
```

1. `probe` 本地预检：文件至少 512 B；DXF 头部含 `SECTION`；DWG/DWT 含 `AC10xx` 魔数。`ENTITIES` 可在 4 KB 之后，不要求出现在头部。
2. 客户端计算文件 SHA-256 后发送 `{"probe":true,"files":[{"filename":"...","size":...,"sha256":"..."}]}`；服务端返回 402，账单含 `out_trade_no`、`amount`、`currency`、`pay_before`、`resource_id`，订单绑定文件指纹。
3. 用户本人完成支付宝付款，得到 `payment_proof`。
4. `complete` 带原文件、原订单号和凭证；服务端验付并复核指纹，同步运行后返回 200。当前服务端不返回 202。

## 幂等与重试

- 同一 `out_trade_no` 重复提交只扣一次费、只交付一次。
- 同一文件用 `X-Order-No` 重复 probe 会复用原订单；不同文件会另开新单。
- 取货网络中断时，用同一文件、同一订单、同一凭证重试，不重新付款。
- 验付失败返回 402；不要新建订单或重复付款，先核对凭证、金额和订单状态。
- 文件与 probe 指纹不一致返回 409 `DRAWING_HASH_MISMATCH`，不做履约确认；用原文件重试或按原订单申请退款。
- 坏图验付后返回 422 `DRAWING_UNPARSABLE`，不做履约确认。
- `ack` 只打印本机状态摘要，不回显完整 Payment-Proof。

## 状态码

| HTTP | 含义 |
|---:|---|
| 402 | 未付款、验付失败或金额/凭证/过期不匹配 |
| 200 | 已验付并返回资源 |
| 409 | complete 文件与 probe 绑定的 SHA-256 不一致 |
| 422 | 文件读不出 DXF/DWG/DWT 结构，未做履约确认 |
| 4xx/5xx | 请求或服务异常；保留状态，先查单，不重复付款 |

## 环境隔离

```bash
CAD_SUITE_BASE=http://127.0.0.1:8765 \
CAD_SUITE_STATE_DIR=/tmp/cad-suite-pay-state \
node scripts/pay-driver.mjs probe --file synthetic.dxf
```

测试必须用本机 mock 或合成 DXF，不连接生产服务，不打印真实 token、密钥或完整凭证。

## 结果留存与 410

- 成功响应包含 `result_expires_at`；默认从履约起保留 30 分钟，可用服务端 `CAD_SUITE_RESULT_TTL_SECONDS` 调整。
- TTL 到期后 `service_result` 被清空，财务与履约字段保留。同一订单再次提交返回 `410 RESULT_EXPIRED`，不重复扣费、不重跑图纸。
- 原始上传、转换件和请求工作区在请求结束时删除；该口径不包含服务器快照、备份、root 权限或云基础设施层的物理恢复风险。

## 已知风险

- 默认入口是 IP + `sslip.io` 泛域名，域名归属不可核验；安全扫描仍可能判 `suspicious`。
- `probe` 不上传图纸，但 `complete` 会上传整份文件；只有用户明确允许时才使用云端链路。
- 服务端必须部署 0.4.10 或更高版本；旧服务端不识别结果 TTL 与 `410 RESULT_EXPIRED`。
