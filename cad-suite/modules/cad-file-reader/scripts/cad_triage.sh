#!/usr/bin/env bash
# 图纸目录体检：逐张分流「可直读 / 天正空壳·要 T3 / 有显示缓存·可重放 / 读不动」。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_triage "$@"
