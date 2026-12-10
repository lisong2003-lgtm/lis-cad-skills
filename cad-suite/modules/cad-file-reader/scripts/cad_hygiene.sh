#!/usr/bin/env bash
# 图纸卫生体检入口（脏数据识别 / 残留簇审计 / 编号唯一化 / 可选出干净副本）。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_hygiene "$@"
