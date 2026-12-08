"""Mide exclusivamente lectura JSONL/Parquet; no repite EDA ni FP-Growth."""
import argparse
from importlib import import_module
from config import get_spark, OUTPUTS
from graficas import graficas

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repeticiones',type=int,default=3)
    a=p.parse_args()
    if a.repeticiones<1: p.error('repeticiones debe ser >= 1')
    out=OUTPUTS/'eda'; out.mkdir(parents=True,exist_ok=True)
    spark=get_spark('07_benchmark_lectura')
    try:
        import_module('04_eda').comparar(spark,out,a.repeticiones)
    finally:
        spark.stop()
    import csv
    with (out/'almacenamiento_estado.csv').open() as f:
        estado=list(csv.DictReader(f))
    if not estado or any(r['estado']!='medido' for r in estado):
        raise RuntimeError('Benchmark incompleto: revisar almacenamiento_estado.csv y rutas raw/bronze')
    graficas(OUTPUTS)
    print('BENCHMARK DE LECTURA COMPLETADO')
if __name__=='__main__': main()
