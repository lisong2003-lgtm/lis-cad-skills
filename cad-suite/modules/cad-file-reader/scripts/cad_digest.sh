#!/usr/bin/env bash
# cad_digest.sh — 交图清单：一次跑完几个识图域，合成一页「能交什么」。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_digest "$@"
