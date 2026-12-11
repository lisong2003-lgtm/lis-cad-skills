# cad-suite · CAD 综合识图与批量证据提取

> [English](./README.en.md) | 中文

一个入口完成 CAD 综合识图、批量图纸证据提取、跨图聚合、碰撞候选、专业派发与候选台账。识图和算量算法由外部模块执行；本层只负责契约、调度、审计和收费闸口。

## 下载、执行与收费

| 场景 | 方式 | 收费与数据去向 |
|---|---|---|
| 下载、安装、安装状态检查 | SkillHub 包或源码包 | 免费；不执行正式识图 |
| 本机正式识图、批量识图、跨图核对、碰撞候选、专业派发 | 本机/NAS 执行 | 按图收费，单图标准价 0.5 元；只向服务端发送类型、大小和 SHA-256，不上传图纸字节 |
| 可公开的个人样例、需要云端统一运行 | 云端可选执行 | 按 `probe`/`complete` 的 402 账单收费；`complete` 才上传用户明确允许的文件 |
| 公司图纸、施工资料、客户图纸 | 只能本机执行 | 可正式执行，但必须通过本机 License 闸口；禁止上传云端 |
| 需要结算、翻样、下料、正式报价 | 本工具都不够 | 交专项人工流程复核 |

下载和安装不收费；正式识图入口按每张输入图计费。所有输出固定 `final_quantity=false`，只是候选、估算带或概算底稿。

## 安装顺序

1. 先安装本发布包：`python3 scripts/check_install.py`。
2. 无模块时显示 `PARTIAL` 且退出 0，说明发布包本身正常，不是坏包。
3. 按需安装十个核心模块与两个可选扩展。
4. 最终用 `python3 scripts/check_install.py --strict` 验收，必须 `READY`。

```bash
python3 scripts/check_install.py
python3 scripts/check_install.py --strict
```

模块定位支持三种真实形态：

```text
# A. 普通技能目录
<skills-root>/cad-file-reader

# B. SkillHub 命名空间安装
<skills-root>/@user_43faedd6/cad-file-reader

# C. 多个根目录
SKILLS_HOME=/path/a:/path/b python3 scripts/check_install.py --strict
```

也可用 `CAD_FILE_READER_HOME`、`SKILLBUS_HOME`、`CAD_CLASH_CHECK_HOME` 单独覆盖。发布包不再假设十二模块共用一个父目录。详见 [references/module-install.md](references/module-install.md)。

目标配套版本：

| 模块 | 版本 |
|---|---:|
| `cad-file-reader` | 0.62.2 |
| `tujian-suanliang` | 0.9.47 |
| `zhuangshi-suanliang` | 0.9.39 |
| `anzhuang-suanliang` | 0.4.41 |
| `yuanlin-suanliang` | 0.4.43 |
| `shizheng-suanliang` | 1.1.3 |
| `gangjiegou-suanliang` | 0.4.6 |
| `lis-skill-bus` | 0.1.14 |
| `cad-clash-check` | 0.3.6 |
| `tufang-suanliang` | 0.15.2 |
| `cad-block-explode`（可选） | 0.5.1 |
| `industrial-drawing-reader`（可选） | 0.1.5 |

## 本机正式执行

先用合成 DXF 验证，不要拿真实项目图做发布测试。`--dry-run` 免费生成计费清单；正式执行必须取得 License 票据：

```bash
python3 scripts/make_sample_dxf.py --out /tmp/cad-suite-sample.dxf
python3 scripts/suite_run.py --inputs /tmp/cad-suite-sample.dxf \
  --out-dir /tmp/cad-suite-out --drawing-unit mm --dry-run

node scripts/pay-driver.mjs license-probe --files /tmp/cad-suite-sample.dxf
node scripts/pay-driver.mjs license-pay --order <out_trade_no>
node scripts/pay-driver.mjs license-complete --files /tmp/cad-suite-sample.dxf --proof '<payment_proof>'
python3 scripts/suite_run.py --inputs /tmp/cad-suite-sample.dxf \
  --out-dir /tmp/cad-suite-out --drawing-unit mm \
  --license-ticket ~/.cad-suite/pay-state/meta.json
node scripts/pay-driver.mjs license-ack
```

多专业派发和批量入口使用同一个 License 票据规则：

```bash
python3 scripts/suite_run.py --inputs 图.dwg --out-dir 输出 \
  --targets tujian-suanliang shizheng-suanliang gangjiegou-suanliang \
             yuanlin-suanliang anzhuang-suanliang \
  --drawing-unit mm --license-ticket ~/.cad-suite/pay-state/meta.json

python3 scripts/cad_pipeline.py 图纸目录 -o 汇总目录 --recursive --resume \
  --license-ticket ~/.cad-suite/pay-state/meta.json
```

- 结构图默认派发土建。
- 装饰只收房间表 + 做法表 CSV，综合识图层标 `needs_table`，不代造表。
- 土方需要原地面测绘点或地勘孔口标高；缺数据只能降级。
- 图纸读不到 `$INSUNITS` 时必须给 `--drawing-unit`。
- 已有 `*_detail.json` 时用 `--prebuilt` 复用，不重新解图。

批量入口：

```bash
python3 scripts/cad_pipeline.py 图纸目录 -o 汇总目录 --recursive --resume
python3 scripts/cad_pipeline.py 图纸目录 -o 汇总目录 --with-clash
```

## 云端可选调用

`probe` 只发送文件名、大小和 SHA-256，`complete` 才上传用户指定的文件。默认服务端是 IP + `sslip.io` 泛域名；公司图纸不要走云端。

```bash
node scripts/pay-driver.mjs probe --file synthetic.dxf
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --file synthetic.dxf --proof '<payment_proof>'
node scripts/pay-driver.mjs ack --order <out_trade_no>
```

`complete` 必须带 `--proof`，且文件需与 `probe` 指纹一致。付款后原请求重试，同一订单不重复扣费。本机 License 票据、云端取货和异常处理见 [references/pay-protocol.md](references/pay-protocol.md)。

## 云端留存与“阅后即焚”

0.4.11 的云端链路按请求创建独立工作区。请求结束时删除原始上传、DWG/DXF 转换件、中间文件和报告目录；派生报告默认保留 30 分钟，到期清空，保留金额、币种、资源、交易号和履约时间用于财务审计。过期同单重放返回 `410 RESULT_EXPIRED`，不重复收费、不重跑。本机 License 流程只发送元数据，不创建云端图纸副本。

准确边界：这是应用层短暂留存与删除，不是 SSD 物理擦除或密码学销毁；服务器 root、快照、备份和云基础设施层仍可能存在可恢复副本。公司图纸仍应只走本机正式执行路径。

## Windows 与生产工具链

- Windows CI 已配置 GitHub Actions `windows-latest` 真实 Windows VM，运行合成 DXF、`.cmd` launcher 和跨平台 lint；当前以 Actions 实际 PASS 为准，不使用 Wine，不把公司真图送入 GitHub。
- 生产服务器已实测 ODAFileConverter 27.11.0.0 与 LibreDWG 0.15 `dwg2dxf`，用一张经授权的真图跑通转换、`cad_scan` 与综合识图流程。
- ODA 只完成技术实测，商业 SaaS 授权仍需单独核验。TeighaFileConverter 未安装，不采用来源不明包。
- 当前域名 `https://43-132-217-234.sslip.io` 可用，但属于泛域名，归属不可核验；正式商业化建议迁自有域名。生产已部署、订单库可查、真实授权图曾在服务器用时，才可称为生产可用；商用授权和税务对账仍按独立闸口核验。

## 产物

| 文件 | 内容 |
|---|---|
| `SUITE-REPORT.md` | 阶段状态、降级项、复核清单 |
| `run-summary.json` | 机器可读状态，适合 CI/验收 |
| `contracts/*.contract.json` | `cad-contract/v1`，下游算量唯一输入 |
| `relation.json/.md` | 单体、楼层序列、专业、配对、缺图 |
| `aggregate.json/.md/.csv` | 跨图楼层、规格、钢筋分布 |
| `compare-plan.json` | 配对与轴网核对，不等于构件级碰撞 |
| `qty-handoff.json` | 土建与其它专业派发结果 |
| `pipeline.json` / `一本账.md` | 批量入口台账 |

完整 JSON 字段样例见 [references/examples.md](references/examples.md)。

## 状态与退出码

| 状态/退出码 | 含义 |
|---|---|
| `PARTIAL` / 0 | 综合识图层正常，模块未装齐；默认可继续安装 |
| `INCOMPLETE` / 1 | 已开始安装但缺核心模块，或包/模块有硬错误 |
| `READY` / 0 | 十二模块齐全，版本门槛与自检通过 |
| `20` | 缺 `cad-file-reader` 或版本过低 |
| `21` | 缺 `lis-skill-bus` 或版本过低 |
| `22` | 契约无效/缺来源/哈希/单位 |
| `23` | 算量入口收到 DWG/DXF/DWT，应改为传契约 |
| `24` | 证据不足或手工来源未放行 |

综合识图层把失败写进 `degraded` / `unavailable` / `skipped`，不写成 `ok`。详见 [references/stage-contract.md](references/stage-contract.md)。

## 边界

- 识图结果不是工程量；算量结果是估算带/概算底稿。
- 2D 轴网/构件对照不是 BIM 碰撞检测。
- `probe` 只上传文件名、大小和 SHA-256；`complete` 才上传整份图纸，且服务端会复核哈希。
- 默认公网入口与域名归属可能触发安全扫描 `suspicious`。
- 真实大图只在授权本机/经明确授权的环境回归；发布包和公开平台只使用合成 DXF 或脱敏样例。

更多内容：[FAQ](references/faq.md) · [能力矩阵](references/capability-matrix.md) · [已知缺陷](references/boundaries.md) · [变更记录](CHANGELOG.md)
