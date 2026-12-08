#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python -m unittest discover -s tests -v
python tests/verificar_interfaz.py
printf '\nPara abrir el dashboard: python -m streamlit run dashboard/app.py --server.address 127.0.0.1\n'
