# FAQ

## SkillHub 下载了 24 次，为什么只有少量收费成功？

下载/安装不是一次正式识图，也不产生订单。只有用户实际发起正式识图、完成付款并履约成功，才会计入 `PAID/FULFILLED`。生产订单库里的 `PENDING_PAYMENT/UNFULFILLED` 是未支付账单，不是收入。下载量、账单数和到账收入是三个不同口径。

## 下载后 `check_install.py` 显示 PARTIAL，是坏包吗？

不是。发布包不含外部模块，`PARTIAL` 表示综合识图层正常、模块未装齐。安装至少一个核心模块后若缺核心才可能转为 `INCOMPLETE`。发布验收用 `--strict`。

## 下载免费吗？正式使用怎么收费？

下载、安装和安装状态检查免费。正式识图、批量识图、跨图核对、碰撞候选和专业派发按输入图张数收费；本机执行也必须先取得 License 票据，必须有有效付款凭证，不能绕过计费。票据只提交类型、大小和 SHA-256，图纸字节留在本机/NAS。

## 为什么本机正式执行也要收费？

本机只是数据处理位置，不代表正式识图服务免费。收费入口是本机 License 闸口：付款后签发短期票据，`suite_run.py` / `cad_pipeline.py` 校验票据和文件指纹后才执行。它是入口收费闸口，不是 DRM；技术用户修改本地源码仍可能绕过，不能把入口控制说成绝对防破解。

## 为什么 `complete` 报缺少 `--proof`？

`complete` 是付款后的取货步骤，必须同时给出原文件与 `Payment-Proof`：

```bash
node scripts/pay-driver.mjs complete --file synthetic.dxf --proof '<payment_proof>'
```

没有付款就先执行 `probe` 和 `pay`。不要把凭证写进日志、文档或公开仓库。

## 模块装在 `@namespace/<slug>` 下，为什么旧版找不到？

0.4.7 假设十二模块共享固定父目录，无法识别 SkillHub 命名空间目录。0.4.9 改为每模块独立定位，支持 `<root>/@namespace/<slug>`、多个 `SKILLS_HOME` 根目录和模块专属环境变量。升级后先跑 `check_install.py` 看实际解析路径。

## 为什么算量入口退出 23？

算量技能只吃 `cad-contract/v1`，直接给 DWG/DXF/DWT 会按闸门 23 停止。用 `suite_run.py` 让 reader 先出契约，或把已有契约路径传给算量入口。

## 为什么契约缺 `coordinate_unit`？

图纸未声明 `$INSUNITS`。调用 `suite_run.py` 时显式给 `--drawing-unit mm`（或图上实际单位）。综合识图层不猜单位。

## 装饰为什么没有自动出结果？

装饰输入是房间表 + 做法表 CSV，不是单张 CAD 图。综合识图层标 `needs_table` 并跳过；准备好表格后调用装饰模块的 `decor_qty.py --input <csv>`。

## 土方为什么经常 `degraded`？

土方需要原地面数据（测绘点或地勘孔口标高）。只有设计面或普通平面图时不能算出挖填量，工具应如实降级而不是编造。

## 碰撞结果能当 BIM 碰撞报告吗？

不能。这里做的是 2D 轴网、构件候选、属性冲突与穿墙语义提示，不是三维 BIM 碰撞检测。`compare-plan.json` 配对成功也不等于构件级对照完成。

## 云端识图是否“阅后即焚”？

0.4.11 云端链路仍按请求创建独立工作区：原始上传、转换件、中间文件和请求级 HOME/缓存目录在请求结束时删除；派生报告默认保留 30 分钟，到期清空，同单重放返回 `410 RESULT_EXPIRED`。订单号、金额、币种、交易号与时间保留用于财务审计。该能力是应用层删除，不是硬盘物理擦除或密码学销毁，不能消除服务器 root、快照、备份或云基础设施层的可恢复副本。本机 License 流程不上传图纸字节。

## Windows 没有真机怎么验证？

使用 GitHub Actions 的 `windows-latest` 真 Windows VM 跑跨平台 launcher、合成 DXF 和综合识图流程，不用 Wine；当前状态以 Actions 实际 PASS 为准。公司真图和施工资料不得进入 Actions；真图只在授权本机或经明确授权且脱敏的环境回归。

## 为什么没安装 TeighaFileConverter？

未发现可信的独立官方安装包，不能装来源不明的软件。服务器当前用官方 ODAFileConverter 27.11.0.0 作为等价转换后端；LibreDWG 0.15 `dwg2dxf` 已从官方源码构建。ODA 商业 SaaS 授权仍需单独核验。

## 付费扫描被判 suspicious 怎么办？

0.4.10 起 `probe` 只发文件名、大小和 SHA-256，`complete` 才上传图纸并复核哈希；当前默认入口仍是 IP + `sslip.io` 泛域名，安全扫描仍可能标记可疑。按次付费用户应先确认外发范围；公司图纸不要使用云端链路。彻底消除域名归属风险仍需自有域名。

## 能用真实项目图做发布验收吗？

不能。发布测试只用 `make_sample_dxf.py` 生成的合成 DXF 或已明确授权的脱敏样例。真实大图回归在用户本机执行，图和产物都不进发布包。

## 结果能直接报量或结算吗？

不能。所有结果 `final_quantity=false`。候选、估算带和概算底稿必须经过专项翻样、扣减、损耗、人工复核与正式审批。
