# Changelog

## 0.4.11（2026-12-11）— 综合识图命名与按图 License 闸口

- **产品定位重写**：从“融合编排”改为“CAD 综合识图与批量证据提取”，简介突出综合识图、批量识图、跨图聚合、碰撞提示、专业派发和候选台账。
- **收费叙事修正**：下载/安装免费；正式识图、批量识图、跨图核对、碰撞候选和专业派发按图收费。本机执行仍不上传图纸字节，但必须取得短期 License 票据；云端为可选路径。
- **新增 `/v1/license`**：License 票据绑定订单、文件指纹、张数和有效期；支持 probe、complete、validate、ack，按图数计费，重复订单不重复扣费。
- **收费闸口收紧**：`suite_run.py`、`cad_pipeline.py` 无条件要求票据，删除 `CAD_SUITE_TEST_MODE` / `CAD_SUITE_PAYMENT_ALREADY_VERIFIED` 免费旁路；合成回归改走绑定样本指纹的临时本地授权桩，云端则使用服务端内存态短时内部票据。
- **文档同步**：README、FAQ、边界、协议和能力矩阵统一为“下载免费、正式使用按图收费”，并保留应用层阅后即焚与物理擦除的边界说明。
- **验证**：suite 单元测试 123 项通过；支付服务自测 27/27 通过；真实子进程回调 `/v1/license` 烟测通过；生产 health 报 0.4.11，license 未付款返回 402/0.50 元、伪造票据返回 410；发布完整性与脱敏扫描通过。下载量不冒充收入。

## 0.4.10（2026-12-11）— 生产 TTL、临时工作区隔离与工具链实测

- **Windows 修复与 0.62.2**：`cad-file-reader` 修复 `cad_batch.py` 在 Windows 调用 bash 的缺陷，发布脱敏扫描支持 `/media/`、`/mnt/`；安装脚本的 `ezdwg` 版本与依赖声明统一为 0.17.3。GitHub Actions 使用真实 `windows-latest` VM，只有实际 PASS 才记录验证通过。
- **云端结果短期留存**：新增 `CAD_SUITE_RESULT_TTL_SECONDS`（默认 1800 秒）；到期清空派生报告，保留订单号、金额、币种、资源、交易号、状态及支付/履约时间。过期订单重放返回 `410 RESULT_EXPIRED`，不重复收费、不重跑。
- **请求级目录隔离**：DWG/DXF 转换、Python 缓存、HOME、MPLCONFIGDIR 等子进程目录全部固定到本次请求工作区；请求结束时清理原始上传、转换件、中间件和报告工作目录。
- **最小权限加固**：服务端 systemd 单元使用 `UMask=0077`、`PrivateTmp=true`、`ProtectSystem=strict`、`ReadOnlyPaths` 等约束；SQLite 开 `secure_delete`，数据库权限收紧至 600。
- **准确边界**：上述能力是应用层阅后即焚，不是 SSD 物理擦除、密码学销毁，也不能消除 root、快照、备份或云基础设施层副本。
- **工具链实测**：生产服务器安装 ODAFileConverter 27.11.0.0 与 LibreDWG 0.15 `dwg2dxf`，均用一张经授权的真图完成 DWG→DXF 技术转换，并串行跑通 `cad_scan` 与 `cad_suite`。ODA 商业 SaaS 授权仍需单独核验；Teigha 不装来源不明包。
- **依赖门槛**：生产 `ezdwg` 从 0.12.6 升到 0.17.3，满足 `cad-file-reader` 0.62.2 的下限，合成样例与真图回归通过。
- **Windows 验证**：通过 GitHub Actions `windows-latest` 运行跨平台 launcher、合成 DXF 与综合识图流程；不使用 Wine，不让公司真图进入 GitHub。只有 Actions 实际 PASS 才记为 Windows VM 验证通过。
- **域名决策**：暂时继续使用 `https://43-132-217-234.sslip.io`；该地址可用，但属于泛域名，归属不可核验，安全扫描仍可能提示风险。正式商业化后续建议迁自有域名。
- **修正模块元数据**：`shizheng-suanliang` 的 manifest 从 1.1.1 对齐到 1.1.3。

## 0.4.9（2026-12-10）— 修复真实安装断链，补齐发布态文档与可验证样例

本版针对线上 0.4.7 的评测反馈和 WorkBuddy 0.4.8 只读复跑结果：

- **模块定位改为逐模块解析**。新增 `scripts/skill_locator.py`，支持模块专属环境变量、开发包内 `modules/<slug>`、普通技能目录、SkillHub `@namespace/<slug>`、`~/.skillhub/skills` 与多个 `SKILLS_HOME` 根目录。修复 0.4.8 仍假设十二模块共享同一父目录、无法识别 SkillHub 命名空间安装的问题。
- **安装状态机改为发布态语义**。融合包无模块时默认 `PARTIAL` 且退出 0；`--strict` 才要求十二模块齐全。已开始安装但缺核心模块返回 `INCOMPLETE`，融合包自身损坏退出 2。
- **同步目标版本**：`cad-file-reader` 0.62.2、`tujian-suanliang` 0.9.47、`zhuangshi-suanliang` 0.9.39、`anzhuang-suanliang` 0.4.41、`yuanlin-suanliang` 0.4.43、`shizheng-suanliang` 1.1.3、`gangjiegou-suanliang` 0.4.6、`lis-skill-bus` 0.1.14、`cad-clash-check` 0.3.6、`tufang-suanliang` 0.15.2、`cad-block-explode` 0.5.1、`industrial-drawing-reader` 0.1.5。
- **README 与 SKILL.md 重写为可执行口径**：`complete` 示例补上必需的 `--proof`；无模块 `PARTIAL` 写清；十核心 + 二可选；三种安装目录形态都有示例；新增英文 README、FAQ、JSON 样例、付费协议与模块安装说明。
- **付费协议硬化**：`probe` 只发文件名、大小与 SHA-256，不传图纸字节；账单绑定文件指纹，`complete` 复核不一致时返回 409 且不做履约确认；同步移除未实现的 202 轮询承诺。
- **能力矩阵与文档修正**：删除九技能旧口径，统一十二模块；`capability-matrix.md` 的版本列与 manifest 对齐；`boundaries.md` 明确 `probe` 不上传图纸、默认 `sslip.io` 风险、真实大图回归未完成。
- **自动化验证**：新增 `skill_locator`、`check_install`、`pay-driver` 回归测试；`pytest` 覆盖命名空间定位、PARTIAL/INCOMPLETE/READY 状态、`complete` 必须携带凭证与订单头。
- **cad-file-reader 0.62.1 发布候选**：修复 Python 3.9 f-string 语法、补齐下游需要的 13 个 shell 环境入口、修正 SkillHub 打包为“改写后的 out 目录”并核对 manifest 实物。
- 本版发布候选已完成协议硬化；生产部署、三平台上传与审核状态以发布回查记录为准。

## 0.4.8（2026-12-10）— 模块全量同步 + 三个新模块纳入

- **模块版本同步**（此前全部落后，最严重的一项差 20 个版本）：
  - `cad-file-reader` 0.42.0 → **0.62.0**（识图包 20 个；启动器 68 个 `.sh` + 78 个 `.cmd`，采用完整包而非 SkillHub 轻量包——轻量包只留纯 Python，会打断 7 个算量模块对 `cad_scan.sh` 等启动器的调用）
  - `tujian-suanliang` 0.9.45 → 0.9.47、`zhuangshi-suanliang` 0.9.37 → 0.9.39、`anzhuang-suanliang` 0.4.39 → 0.4.41
  - `yuanlin-suanliang` 0.4.41 → 0.4.43、`gangjiegou-suanliang` 0.4.4 → 0.4.6、`shizheng-suanliang` 1.1.1 → 1.1.3
  - `cad-clash-check` 0.3.4 → 0.3.6、`lis-skill-bus` 0.1.12 → 0.1.14
- **新增三个模块**：`tufang-suanliang` 0.15.2（土方算量）、`cad-block-explode` 0.5.1（炸块出可编辑副本）、`industrial-drawing-reader` 0.1.5（工业 P&ID 识图）。
- **定位说明**：土方不进自动派发——原地面只能来自测绘点或地勘孔口标高，图纸给不出，硬派必然 degraded；炸块与工业识图登记为可选扩展，不进建筑十二阶段流水线。
- 版本与 manifest.json 同步 0.4.8；模块内部代码一字未改，改的只有探测、清单与文档。
- **修正「发布包不含模块却按 modules/ 写路径」的死结**：0.4.7 及以前发布的包只有 25–30 个文件（融合层 + 文档），`pack_publish.py` 明确把源模块目录列入 `EXCLUDE_DIRS`，但 SKILL.md 通篇按 `modules/xxx` 写路径，用户下载后必然撞「模块不存在」。0.4.8 新增 `resolve_modules()`：环境变量 → 包内源模块目录 → 已装技能目录（WorkBuddy `~/.workbuddy/skills`、Codex、Claude 三处依次探测），并在 SKILL.md 补「模块安装与定位」章节与 12 个模块的配套版本表。
- 同时修掉三处自检误报：`check_install.py` 的模块数写死 9 → 核心 10 + 可选 2；vendor 目录整体不存在（发布包常态）不再判失败，只有"目录存在但缺 .py"才阻断；`extract/tests` 被发布包排除时跳过单测而非报 FAILED。
- `make_sample_dxf.py` 不再硬依赖 `vendor/ezdxf`：vendor 缺失时回退到环境里已装的 ezdxf，便携包与环境包都能生成样例。
- `pack_publish.py` docstring 与实现对齐（原文写"融合层 + 九模块文本"，实际一直排除 modules）。

## 0.4.7（2026-12-10）— 补齐付费链路可验收文档

- 「计费与调用协议」补齐服务入口（资源 URL）与健康检查地址，并新增四步可原样复现的付费链路自检：health → 402 账单 → Payment-Proof 重放 → 幂等校验。
- `license` 字段回归标准 `CC-BY-NC-SA-4.0`；作者例外与商用授权口径移到正文「获取方式与付费说明」段落，frontmatter 不再内嵌收费例外。
- 明确 `pay-driver.mjs` 默认入口与文档资源 URL 一致，可用 `CAD_SUITE_BASE` 覆盖；说明 health 返回的 `version` 为服务端构建号，不参与版本比对。
- 版本与 manifest.json 同步 0.4.7；无功能变更，仅文档与元数据。

## 0.4.6（2026-11-18）— 付费改造落地（支付宝 AI 按量付费）

- 新增「计费与调用协议（Pay Skill）」：402 账单下发、Payment-Needed/Payment-Proof 凭证重试、验付调用、履约确认（ack）、订单持久化与幂等，单价 0.5 元/次。
- 新增 scripts/pay-driver.mjs（probe/pay/complete/ack 四子命令，Node 标准库实现）。
- 口径统一：云端付费版仅处理用户主动上传的图纸、任务结束即焚；本机免费模块图纸不出机；公司图纸/施工资料禁上传云端。
- description 压缩至 45 字以内，长说明保留正文；版本与 manifest.json 同步 0.4.6。


# CHANGELOG

## 0.4.2（2026-11-18）— 收费发布改造（SkillHub SkillPay 前置）

- **发布范围收口（用户裁定）**：九模块保持 SkillHub 既有免费发布不动，不再重复发布；
  仅 cad-suite 整包改造为付费 Pay Skill（SkillPay 按次计费、云端执行、用户图纸阅后即焚）。
- **serve_pay.py 补鉴权层**：--token / 环境变量 CAD_SUITE_PAY_TOKEN，未配置拒绝启动；
  Authorization: Bearer 校验（hmac 恒时比较）+ X-SkillPay-Signature 平台回调兼容位；
  预留商户中心联调时接入平台签名。冒烟：无 token 401 / 错 token 401 / 对 token 200 / 残留 0。
- **SKILL.md 增补「获取方式与付费说明」**：本地免费能力与付费整包边界、作者例外、
  final_quantity=false 口径不随付费变化。

- **发布模式定稿**：本地版全功能免费（作者本人任何机器使用不受限，NC 许可防他人商用）；
  云端只发付费版（SkillHub SkillPay 按次计费，云端沙箱/自有后端执行）。红线更新：
  制作过程中真实公司图纸必须脱敏后才能进入发布链路。
- **新增 `scripts/serve_pay.py`**：Pay Skill 后端骨架（stdlib-only HTTP）。
  POST /v1/run 收图纸 → 临时工作区跑 suite_run → 返回台账 JSON；**阅后即焚**：
  工作区 finally 删除 + 启动清扫残留 + 日志不落图纸内容；final_quantity=false 原样透传。
  本机冒烟通过：上传合成 DXF → 构件 6 组 → 响应后残留工作区 0。
- **新增 `scripts/regression_check.py` + `scripts/make_sample_dxf.py`**：合成回归集
  （纯合成 KL×3/KZ×3，无真实项目数据）。基线：s1a/s1b/s1c/s3 ok、构件 6 组、
  契约含 coordinate_unit；s4/s5a/s5 允许如实降级。作为收费版质量门槛，发布前必跑。
- **check_install.py 新增 [2c] vendor 完整性校验**：五依赖库 .py 数量下限检查，
  防止 0.4.0 便携包式"空目录壳"复发。
- **许可证收口**：新增 LICENSE.md（使用者 NC；作者保留商用权，商用仅经官方 Pay Skill
  渠道；云端付费版数据政策=阅后即焚；结果口径不随许可变化）。依赖许可审计全过：
  ezdwg 0.12.6 MIT、ezdxf 1.4.5 MIT、numpy 2.5.5 BSD、fontTools 4.68.0 MIT、
  pyparsing 3.3.3 MIT——可合法商用分发。NOTICE.md 版本同步。
- **版本口径同步**：SKILL.md 0.4.0→0.4.2（license 字段补作者例外说明）、
  capability-matrix 模块版本列刷新至 0.4.1 升级后状态。
- 验证：check_install ✅（含 [2c]）；pytest 125 passed / 2 skipped；合成回归 ✅；
  Pay 服务冒烟 ✅（health/run/焚毁三环节）。

## 0.4.1（2026-11-18）— 办公电脑重建 + 底座/算量模块升级到 SkillHub 最新

- **六模块升级**（来源 `@user_43faedd6` SkillHub，契约格式 `cad-contract/v1` 未变，默认行为兼容）：
  cad-file-reader 0.41.3→**0.42.0**（ARC 弧段提取：弧长=半径×圆心角，替代弦长；市政
  rules 增强消防车道等图层；识图契约 `source_sha256` 修复为真实原图哈希）、
  tujian 0.9.44→**0.9.45**、zhuangshi 0.9.36→**0.9.37**、anzhuang 0.4.38→**0.4.39**、
  yuanlin 0.4.40→**0.4.41**、gangjiegou 0.4.3→**0.4.4**（后五个为 contract_guard 全族
  统一到 shizheng v1.1.1：空 coordinate_unit 误入非 mm 分支修复、新增
  `hash_chain_status` 与 `--strict-hash`，默认行为不变）。
- **未动**：shizheng 1.1.1、lis-skill-bus 0.1.12、cad-clash-check 0.3.4（已与最新一致）。
- **vendor 修复（重要）**：0.4.0 便携包出厂即缺 ezdxf/fontTools/numpy/pyparsing 实体
  （仅剩空目录壳，会遮蔽系统内真实库，DXF 链路实际不可用；备份比对证实为源机打包缺陷）。
  本次以 ezdxf 1.4.5 / numpy 2.5.5 / fontTools 4.68.0 / pyparsing 3.3.3 重新实体化进
  vendor（约 114M，numpy 占大头），vendor 注入逻辑（`sys.path.insert(0, vendor)`）不变。
- 升级前整包备份 `cad-suite.bak-0.4.0`。本机为办公电脑重建安装（0.4.0 便携包校验
  SHA256 一致，pytest 基线 125 passed / 2 skipped）。

## 0.4.0（2026-11-17）
- **算量链路改为 contract-only**：tujian 0.9.42 / zhuangshi 0.9.34 / anzhuang 0.4.36 / yuanlin /
  shizheng / gangjiegou 起只吃 `cad-contract/v1`，收到 DWG 按入口闸门 `23` 停止。s5 原来把
  DWG 交给 `cad_quantity_pipeline.py`（0.9.43 起已是返回 23 的停用桩），本次一并重写。
- **新增 s1c 契约封装阶段**：`scripts/qty_dispatch.py` 调用 cad-file-reader 自己的
  `cad_statesync.wrap_v1()` 把 detail 产物包成 `cad-contract/v1`（带 `contract_id`、
  `source.sha256`、`coordinate_unit`、`provenance=reader`），落盘 `contracts/*.contract.json`；
  `--use-bus` 时顺带推送 lis-skill-bus。不自己拼契约结构，契约字段仍归 reader 所有。
- **新增 s5b 专业派发**：市政/钢结构/园林/安装按「识图包 → 契约 → 算量入口」自动派发，
  单专业失败不影响其它专业；装饰如实标 `needs_table`（只收房间/做法表，不代造表格）。
- **模块从 7 个扩到 9 个**：纳入 `shizheng-suanliang 1.1.1`（市政）与 `gangjiegou-suanliang 0.4.3`
  （钢结构），`resync_modules.py` 与 `check_install.py` 同步扩到九模块。
- **底座升到 SkillHub 最新**：cad-file-reader 0.41.3、tujian 0.9.44、zhuangshi 0.9.36、
  anzhuang 0.4.38、yuanlin 0.4.40、lis-skill-bus 0.1.12、cad-clash-check 0.3.4。
- **入口闸门不再被机器旧安装干扰**：派发层统一注入 `CAD_FILE_READER_HOME` /
  `SKILLBUS_HOME` 指向 `modules/`，并把 20/21/22/23/24 翻译成
  unavailable/unavailable/degraded/skipped/degraded。
- **新增 `--drawing-unit`**：图纸读不到 `$INSUNITS` 时显式声明坐标单位，否则契约缺
  `coordinate_unit`，算量闸门按 4 号错误拒绝。
- `check_install.py` 增加版本门槛校验（reader>=0.41.0、bus>=0.1.11）；测试 117 → 127 项
  （新增 `scripts/tests/test_qty_dispatch.py` 10 项：退出码映射、环境注入、契约封装、
  契约复用、坏输入降级、装饰要表格、未知专业跳过、专业键→派发函数映射）。
- 端到端冒烟（合成 DXF，1 张）：s1a 解图 ok → s1b 结构识图 ok → s1c 契约 1/1 →
  s5a 图框 0/1（合成图无梁标注密度，如实降级）。契约含 sha256
  `becf33cf…a47120`、`contract_id cadc1-8b75c3ad7545ad38`、`coordinate_unit=mm`，
  土建 `qty_core.py floor <契约>` 通过 guard（未再报 4 号单位错误），因合成图无图名候选
  按 3 号「图名未找到」退出，属数据不足而非集成失败。
- 端到端冒烟（六专业 targets）：园林链路 **1/1 出结果**（landscape 包 → 契约 →
  `yuanlin_qty.py` exit 0，0.27s，产物落 `qty/yuanlin_sample/`）；市政/钢结构按技能自身
  退出码 3 停止，并原样回显「正式量请用 --from-contract / 手工降级请加 --allow-manual」；
  安装按闸门 22 停止（合成图缺 MEP 契约要素）；装饰如实标 needs_table。全部记进
  `qty-handoff.json.specialty_runs` 与 s5b-* 阶段，没有一条写成通过。

## 0.3.0（2026-11-01）
- SKILL.md 从“六技能串联说明”重写为“七技能融合协议”：明确 cad-suite 只管路由、契约、
  证据归并、溯源、降级台账、口径守门；识图/算量/碰撞实现仍归七个源技能。
- `cad-clash-check` 纳入 `modules/` 原样同步与安装自检，`cross/` 继续作为其唯一实现的转发层。
- `resync_modules.py` 支持开发仓库与 Codex 技能安装目录两种源定位，七模块 `--check` 可用。

## 0.2.6（2026-11-01）
- 融合包同步修复：`cad-file-reader` 缺失的轴网薄层脚本与测试已同步；`vendor` 改为指向本机
  源依赖的符号链接，避免实体依赖被解引用进融合包。
- `cad_pipeline.py` 优先定位包内源模块目录，再回退本机安装副本；同一融合目录可在不依赖
  兄弟技能安装路径的情况下找到识图与算量入口。
- 修正“建筑”类图纸误走市政管长链的问题：建筑暂无批量算量终点，现在判定后如实跳过。

## 0.2.5（2026-11-01）
- ls skill-bus 融合接入：新增 `scripts/bus_bridge.py`（定位 bus 时 scripts/ 缺失也能命中），
  `suite_run.py --use-bus` 在 s1a 解图前按来源 sha256 查缓存（同图只解析一次）并在解图后推送契约，
  溯源字段（source.file/source.sha256/source_skill）随 bus 状态入库。
- 嵌套模块 `modules/lis-skill-bus` 已随 resync_modules 同步到 v0.1.6（skillbus 自测 14 个全绿）。
## 0.2.4（2026-10-31）
- **消除跨专业校对的双份实现**（重要）。cad-suite/cross 与 cad-clash-check 曾各存一份 engine/adapt，
  已发生漂移：cad-clash-check 0.1.3 落地的 entity 通道（圆实体）只进了 clash 侧，cad-suite 侧停在 0.1.2，
  同一对图纸两个入口给出的碰撞候选不一致。
- 新增 `cross/clash_bridge.py`：`cross/engine.py` 与 `cross/adapt.py` 改为**转发层**，
  符号与行为全部转出 cad-clash-check（clash_engine / clash_adapt）。实现只留一份。
- 转发后 cad-suite 侧同步获得 0.1.3 能力：构件三分类 entity/line/label、geometry 线段取两端 bbox、设计说明句剔除。
- 依赖缺失时**报错退出并给出安装指引**，不静默回退到自有副本（静默降级正是漂移根因）。
- 新增 `cross/tests/test_cross_parity.py` 10 项，钉住：实现源码逐字节同源、adapt 输出与 clash 侧完全一致、
  entity 通道已到达 suite 侧、cross 内不得再长出自有实现、缺依赖必须抛错。
- 端到端冒烟：合成产物经 cross/adapt → cross/compare，同项目下正确检出「管径 DN100 vs DN150」属性冲突。
- 测试：extract+cross **54 项**、scripts 53 项，全绿。

## 0.2.3（2026-10-30）
- 新增批量生产总入口 `scripts/cad_pipeline.py`：图纸目录（--glob/--recursive）或现成识图产物进 → 逐张识图（cad_scan 带几何，--budget 可调）→ 专业判定（关键词+产物结构回退）→ 对应几何提取与算量终点（钢结构吨位带 / 市政管长 / 钢筋口径B标注谱）→ 可选 --with-clash 跨专业碰撞 → 汇总一本账（pipeline.json + 一本账.md）。
- 断点续跑 --resume（SHA 键+旧账找回，旧账缺失自动重跑）；单图失败只记台账不中断；--max 试跑。
- 诚实边界：final_quantity=false；钢筋批量仅口径B标注谱（无料单不出吨位带）；跨图合计=各图带相加需人工去重。
- 新增 tests/test_cad_pipeline.py 9 项；scripts 层 53 项全绿。
- 真图冒烟：市政管长 438.0m + 钢结构吨位带 7083~9583t + 碰撞候选 35 处，两轮 resume 完整。
