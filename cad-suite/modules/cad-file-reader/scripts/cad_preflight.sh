#!/usr/bin/env bash
# CAD 输入快速失败预检：只读文件头，不做解析/渲染，先挡住空文件、坏图、加密图。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_preflight "$@"
