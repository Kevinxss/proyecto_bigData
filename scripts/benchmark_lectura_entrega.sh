#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
RUN="ejecuciones/lectura_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$RUN"
{
  date -Iseconds
  java -version
  python --version
  python -c 'import pyspark; print("PySpark",pyspark.__version__)'
  lscpu | grep -E 'Model name|CPU\(s\)' || true
  free -h
  df -h .
  printf 'SPARK_DRIVER_MEMORY=%s\nSPARK_CORES=%s\nSPARK_SHUFFLE_PARTITIONS=%s\n' "${SPARK_DRIVER_MEMORY:-8g}" "${SPARK_CORES:-*}" "${SPARK_SHUFFLE_PARTITIONS:-96}"
} > "$RUN/entorno.txt" 2>&1
if python src/07_benchmark_lectura.py --repeticiones 3 2>&1 | tee "$RUN/lectura.log"; then
  echo CORRECTO > "$RUN/estado.txt"
else
  echo INCOMPLETO > "$RUN/estado.txt"
fi
python - "$RUN" <<'PY'
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys
r=Path(sys.argv[1]); zname=Path('benchmark_'+r.name+'.zip')
with ZipFile(zname,'w',ZIP_DEFLATED) as z:
    for p in r.iterdir():
        if p.is_file(): z.write(p)
    if (r/'estado.txt').read_text().strip()=='CORRECTO':
        for name in ['outputs/eda/almacenamiento.csv','outputs/eda/almacenamiento_estado.csv','outputs/graficas/almacenamiento.png','outputs/graficas/lectura.png']:
            z.write(name)
print('ARCHIVO PARA COMPARTIR:',zname)
PY
cat "$RUN/estado.txt"
[[ $(cat "$RUN/estado.txt") == CORRECTO ]]
