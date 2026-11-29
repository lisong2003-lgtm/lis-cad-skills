#!/usr/bin/env bash
# 快速演示：用内置样例 DXF 跑一次完整识图，展示首屏 JSON（证据坐标/置信度/复核原因）。
# 实现只有一份，在 scripts/demo.py —— Windows 的 demo.cmd 调的是同一个文件，
# 所以两平台演示结果一致，不会出现“改了 bash 忘了改 cmd”。
# 用法：scripts/demo.sh [OUTPUT_DIR]
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# SkillHub 下载包可能丢失可执行位：先补回，保证零配置可跑
if [ -d "$SKILL_DIR/scripts" ]; then
  find "$SKILL_DIR/scripts" -maxdepth 1 -type f -name '*.sh' -exec chmod +x {} + 2>/dev/null || true
fi
exec python3 "$SKILL_DIR/scripts/demo.py" "$@"
