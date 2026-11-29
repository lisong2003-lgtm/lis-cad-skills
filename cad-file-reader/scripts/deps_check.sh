#!/usr/bin/env bash
# 依赖/能力自检：一条命令看到哪些功能可用、哪些因缺依赖降级为复核。
# 实现只有一份，在 scripts/deps_check.py（Windows 的 deps_check.cmd 调同一个文件）。
# 用法：scripts/deps_check.sh [--minimal]
set -uo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

PYTHON_BIN=""
for candidate in \
  "$HOME"/.cache/codex-runtimes/*/dependencies/python/bin/python3 \
  "$(command -v python3 || true)"; do
  if [[ -n "${candidate}" && -x "${candidate}" ]]; then PYTHON_BIN="${candidate}"; break; fi
done
if [[ -z "${PYTHON_BIN}" ]]; then
  echo "❌ python3 缺失（需要 Python 3.9+）"; exit 1
fi
exec "$PYTHON_BIN" "$SKILL_DIR/scripts/deps_check.py" "$@"
