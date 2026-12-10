#!/usr/bin/env bash
# PDF 出图版页清单（幅面/文字层/图号），可与 DWG 图幅集合比对找缺图。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_pdf_pages "$@"
