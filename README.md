# lis-cad-skills

建筑工程 CAD 识图、几何证据提取、跨专业复核与算量候选技能集。融合层 `cad-suite` 负责调度，十二个模块分别承担识图、契约缓存、碰撞检查与专业算量。

本仓库默认本地运行、不联网、不上传公司图纸；所有结果都带证据坐标、置信度和复核标记，`final_quantity=false`，不是正式结算量或报价结论。

## 当前版本

| 技能 | 版本 | 许可 | 用途 |
|---|---:|---|---|
| `cad-suite` | 0.4.9 | CC-BY-NC-SA-4.0 | 十二模块融合编排、契约、聚合、碰撞与统一台账 |
| `cad-file-reader` | 0.62.1 | CC-BY-NC-SA-4.0 | CAD/DWG/DXF/PDF 识图与证据提取 |
| `cad-clash-check` | 0.3.6 | CC-BY-NC-SA-4.0 | 跨专业 2D 碰撞与属性冲突候选 |
| `cad-block-explode` | 0.5.1 | CC-BY-NC-SA-4.0 | 按识图契约炸开指定块并输出可编辑副本 |
| `zhuangshi-suanliang` | 0.9.39 | CC-BY-NC-SA-4.0 | 装饰算量与做法表概算候选 |
| `anzhuang-suanliang` | 0.4.41 | CC-BY-NC-SA-4.0 | 安装算量与物资计划候选 |
| `tujian-suanliang` | 0.9.47 | CC-BY-NC-SA-4.0 | 土建混凝土、钢筋与构件算量候选 |
| `yuanlin-suanliang` | 0.4.43 | CC-BY-NC-SA-4.0 | 园林苗木与铺装面积候选 |
| `gangjiegou-suanliang` | 0.4.6 | CC-BY-NC-SA-4.0 | 钢结构吨位估算带 |
| `lis-skill-bus` | 0.1.14 | MIT | 识图契约缓存、锁定与溯源 |
| `tufang-suanliang` | 0.15.2 | CC-BY-NC-SA-4.0 | 土方挖填、平衡与可对账计算书 |
| `shizheng-suanliang` | 1.1.3 | CC-BY-NC-SA-4.0 | 市政管道延米、井类与道路面积候选 |
| `industrial-drawing-reader` | 0.1.5 | CC-BY-NC-SA-4.0 | 工业 P&ID、管线拓扑、位号与介质提取 |

> `shizheng-suanliang` 的 `_meta.json` 为 1.1.3，上游 `manifest.json` 仍为 1.1.1；本表按融合层实际采用的 `_meta.json` 版本列出。

## 两种使用方式

- **本地免费链路**：图纸只在本机、挂载盘或 NAS 处理。先安装 `cad-file-reader`、`lis-skill-bus` 和需要的算量模块，再由 `cad-suite` 调度。
- **云端付费链路**：用户主动选择后可调用 `cad-suite` 的公网入口。`probe` 只发送文件名、大小和 SHA-256；`complete` 才上传图纸字节。默认入口为 `https://43-132-217-234.sslip.io`，单价 0.5 元/次，以 HTTP 402 账单为准。

公司图纸、施工资料、客户信息不得上传云端链路，也不得进入发布包。

## 安装

```bash
git clone https://github.com/lisong2003-lgtm/lis-cad-skills.git
```

按实际使用的技能复制到 Codex/WorkBuddy skills 目录，例如：

```bash
cp -R cad-file-reader $CODEX_HOME/skills/
cp -R cad-suite $CODEX_HOME/skills/
```

`cad-file-reader` 的 GitHub 源码包不携带 vendor 二进制。首次使用先运行：

```bash
cd $CODEX_HOME/skills/cad-file-reader
bash scripts/setup.sh
```

`cad-suite` 的 SkillHub 轻量包不内嵌十二模块源码，安装后用定位器兼容普通目录、`@namespace/<slug>` 与多 `SKILLS_HOME`：

```bash
python3 cad-suite/scripts/check_install.py
python3 cad-suite/scripts/check_install.py --strict
```

状态含义：

- `READY`：十二模块均可定位，可进入融合流程。
- `PARTIAL`：融合层完整但模块未装齐，是合法起始状态。
- `INCOMPLETE`：融合包损坏，或已开始安装但缺核心模块。

## 快速验证

```bash
python3 cad-suite/scripts/make_sample_dxf.py --out /tmp/cad-suite-sample.dxf
python3 cad-suite/scripts/suite_run.py --inputs /tmp/cad-suite-sample.dxf --out-dir /tmp/cad-suite-out --drawing-unit mm
python3 cad-suite/scripts/check_install.py --strict
```

## 发布形态

- **GitHub**：完整源码包，用于审计、离线安装和二次开发。
- **SkillHub**：审核合规轻量包，不带十二模块源码和 vendor 二进制。
- **ClawHub**：同一份轻量包，沿用 `cad-suite` slug。

完整包和轻量包都不得包含真实图纸、施工资料、客户信息、私有路径或密钥。

## 许可

除 `lis-skill-bus` 使用 MIT 外，其余技能采用 **CC-BY-NC-SA-4.0**：

- 可自由用于个人学习、研究与非营利场景，并可改造。
- 企业或机构用于经营性项目（包括承接造价、算量、识图业务）需另行取得作者书面授权。
- 公开发布的改造版本须沿用相同许可，并注明来源。

作者（lis）保留商业使用权、再发布权与对外授权权。

## 目录

```text
cad-suite/                 融合层
cad-file-reader/           识图与证据提取
cad-clash-check/           碰撞校对
cad-block-explode/         块编辑
zhuangshi-suanliang/       装饰算量
anzhuang-suanliang/        安装算量
tujian-suanliang/          土建算量
yuanlin-suanliang/         园林算量
gangjiegou-suanliang/      钢结构算量
lis-skill-bus/             契约总线
tufang-suanliang/          土方算量
shizheng-suanliang/        市政算量
industrial-drawing-reader/ 工业图纸识图
```
