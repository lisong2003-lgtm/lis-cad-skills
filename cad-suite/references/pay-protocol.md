# 收费与 License 协议（cad-suite）

## 收费口径

- SkillHub 下载、安装和 `check_install.py` 免费。
- 正式识图、批量识图、跨图核对、碰撞候选和专业派发按图收费；服务端以 HTTP 402 账单为准，生产标准单价 0.5 元/张。
- `--dry-run` 只输出计费清单和指纹，不执行正式识图、不收费。
- 本机正式执行不发送图纸字节，只发送文件类型、大小和 SHA-256；云端执行是可选路径。

## 本机 License 五步

服务端端点：`POST /v1/license`。

```bash
node scripts/pay-driver.mjs license-probe --files 图纸或目录
node scripts/pay-driver.mjs license-pay --order <out_trade_no>
node scripts/pay-driver.mjs license-complete --files 图纸或目录 --proof '<payment_proof>'
python3 scripts/suite_run.py --inputs 图纸 --out-dir 输出 \
  --license-ticket ~/.cad-suite/pay-state/meta.json
node scripts/pay-driver.mjs license-ack
```

1. `license-probe` 展开输入文件，计算类型、大小和 SHA-256；同一内容只算一次。请求体不含文件名、路径或图纸字节。
2. 服务端按去重后的输入张数返回 402，账单包含 `out_trade_no`、`amount`、`currency`、`pay_before`、`resource_id` 和 `Payment-Needed`。
3. 用户本人完成支付宝付款。`license-complete` 只提交原元数据和 Payment-Proof；服务端验付、核对订单指纹与张数后签发短期 License 票据。
4. `suite_run.py` / `cad_pipeline.py` 在开始扫描前调用 `validate`；票据无效、过期、张数变化或文件指纹变化时直接拒绝，不把失败写成通过。
5. 正式流程成功后才调用 `ack` 确认履约；中途失败保留订单，可修复后使用同一票据/凭证重试。

票据绑定订单号、交易号、文件指纹、张数和过期时间；默认 TTL 为 3600 秒。票据只以 `0600` 状态文件保存，不写入图纸目录，不含文件名或路径。

## 幂等、重试与异常

- 同一订单用原文件、原张数和原凭证重试，不重复扣费。
- 不同文件、不同张数或不同订单不能复用票据；返回 409 `FINGERPRINT_MISMATCH` 或 `AMOUNT_MISMATCH`。
- 票据篡改、过期或已履约返回 410；已履约票据的重复 `ack` 可幂等确认，但不会重新放行执行。
- 支付凭证无效返回 402；不要新建订单或重复付款，先核对账单、金额和订单状态。
- 本机路径的票据是在线入口收费闸口，不是 DRM；本地源码的绝对防破解不在能力承诺范围内。

## 云端可选四步

服务端端点：`POST /v1/run`。

```bash
node scripts/pay-driver.mjs probe --file synthetic.dxf
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --file synthetic.dxf --proof '<payment_proof>'
node scripts/pay-driver.mjs ack --order <out_trade_no>
```

1. `probe` 只发送文件名、大小和 SHA-256。
2. 402 账单绑定文件指纹；用户付款后，`complete` 才上传文件。
3. 服务端验付后复核 SHA-256，再运行识图链路；文件不一致返回 409，坏图返回 422，未做履约确认。
4. 成功结果短期保留；TTL 过期后同单重放返回 410，不重复扣费、不重跑图纸。

公司图纸、施工资料、客户信息只能走本机正式执行路径；不要上传云端。

## 结果留存与“阅后即焚”

- 云端原始上传、转换件、中间文件和请求级 HOME/缓存目录在请求结束时删除。
- 派生报告默认保留 30 分钟，到期清空；订单号、金额、币种、资源、交易号和履约时间保留用于财务审计。
- 这是应用层短暂留存与删除，不是 SSD 物理擦除或密码学销毁；服务器 root、快照、备份和云基础设施层仍可能存在可恢复副本。
- 本机 License 流程不产生云端图纸副本。

## 已知风险

- 默认入口是 IP + `sslip.io` 泛域名，域名归属不可核验；安全扫描仍可能标记可疑。
- ODA/LibreDWG 的技术实测不等于商业 SaaS 授权完成；正式商用前仍需独立核验。
- 退款、税务、对账和 SLA 是运营闸口，代码测试不能替代。
