#!/usr/bin/env bash
# 新能源场站（储能/光伏/风电）总图与土建基础识图候选入口。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_new_energy_site "$@"
