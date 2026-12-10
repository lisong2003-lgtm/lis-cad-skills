#!/usr/bin/env bash
# 统一候选契约整理：置信度分层、复核原因、稳定 ID；不新增任何工程量。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_contract "$@"
