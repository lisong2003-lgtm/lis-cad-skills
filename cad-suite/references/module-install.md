# 模块安装与定位

cad-suite 发布包含综合识图层和文档，不携带十二个模块源码。模块必须独立安装。

## 状态机

```bash
python3 scripts/check_install.py          # 0 = READY 或 PARTIAL；1 = INCOMPLETE；2 = 发布包损坏
python3 scripts/check_install.py --strict # 十二模块必须齐全才返回 0
```

- 一个模块都没装：默认 `PARTIAL`，退出 0；这是合法起始状态。
- 已开始装但十个核心模块不全：`INCOMPLETE`，退出 1。
- 十个核心齐全、缺两个可选扩展：默认 `PARTIAL` 退出 0；`--strict` 时 `INCOMPLETE` 退出 1。
- 十二个齐全且版本达标：`READY`，退出 0。

## 三种目录形态

```text
# 普通目录
$HOME/.codex/skills/cad-file-reader
$HOME/.codex/skills/tujian-suanliang

# SkillHub 命名空间
$HOME/.skillhub/skills/@user_43faedd6/cad-file-reader
$HOME/.skillhub/skills/@user_43faedd6/tujian-suanliang

# 多根目录
SKILLS_HOME=/path/to/skills:$HOME/.codex/skills
```

十二个模块不需要放在同一个父目录。定位器对每个模块独立执行以下顺序：

1. 模块专属环境变量，例如 `CAD_FILE_READER_HOME`、`SKILLBUS_HOME`、`CAD_CLASH_CHECK_HOME`；
2. 发布包内的 `modules/<slug>` 开发副本；
3. `SKILLS_HOME` 中逐个列出的根目录；
4. 当前目录的 `skills/` 与当前目录；
5. `$SKILLHUB_HOME/skills`、`$WORKBUDDY_HOME/skills`、`$CODEX_HOME/skills`、`$AGENTS_HOME/skills`、`$CLAUDE_HOME/skills`（缺省时按各工具标准用户目录探测）。

显式 `SKILLS_HOME` 优先于本机旧安装，避免被旧版本抢前。

## 安装建议

- 先装综合识图层，再装 `cad-file-reader` 和所需算量模块，最后装 `lis-skill-bus` 与 `cad-clash-check`。
- 只做识图：至少装 `cad-file-reader`。
- 做土建派发：`cad-file-reader` + `tujian-suanliang` + `lis-skill-bus`。
- 做碰撞校对：再加 `cad-clash-check`。
- 土方、炸块、工业 P&ID 是独立扩展，不装不应阻断其它专业。
- 每次升级后执行 `check_install.py --strict`，版本以 `manifest.source_versions` 为准。

## 定位失败时

```bash
# 查看每个模块实际解析到哪个目录
python3 scripts/check_install.py

# 临时指定一个根目录
SKILLS_HOME=/path/to/skills python3 scripts/suite_run.py --inputs sample.dxf --out-dir out

# 单独指定 reader
CAD_FILE_READER_HOME=/path/to/cad-file-reader python3 scripts/check_install.py --strict
```

若输出了模块路径但运行仍失败，先验证该模块的 `SKILL.md` 与 manifest 要求的入口文件都存在；不要用复制空壳目录绕过检查。
