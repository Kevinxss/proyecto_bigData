"""Fixture artificial para comprobar el flujo, NO resultados de Amazon."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from config import DATA,get_spark
from pyspark.sql import functions as F

def main():
    base=DATA/'synthetic'
    spark=get_spark('fixture_sintetica')
    try:
        tipos=['cargador','funda','mica','cable','soporte']
        patrones=[['cargador','funda'],['cargador','funda','mica'],['cargador','cable'],['funda','mica'],['mica','soporte'],['cargador'],['funda'],['soporte']]
        usuarios=[(f'artificial_{i:04d}',sorted(patrones[i%len(patrones)])) for i in range(640)]
        can=spark.createDataFrame(usuarios,'user_id string, items_tipo array<string>').withColumn('n_tipos',F.size('items_tipo'))
        can.write.mode('overwrite').parquet(str(base/'gold'/'canastas_todas'))
        can.filter('n_tipos >= 2').write.mode('overwrite').parquet(str(base/'gold'/'canastas'))
        prod=[(f'ASIN_{t}',f'Producto artificial {t}',f'Tienda {i%2}',t) for i,t in enumerate(tipos)]
        spark.createDataFrame(prod,'parent_asin string, producto string, store string, tipo_producto string').write.mode('overwrite').parquet(str(base/'silver'/'productos'))
        rows=[(u,f'ASIN_{t}',t,f'Tienda {tipos.index(t)%2}',float(i%5+1),True,2020+i%3) for i,(u,items) in enumerate(usuarios) for t in items]
        spark.createDataFrame(rows,'user_id string, parent_asin string, tipo_producto string, store string, rating double, verified_purchase boolean, anio int').write.mode('overwrite').partitionBy('anio').parquet(str(base/'silver'/'resenas'))
        print('FIXTURE ARTIFICIAL GENERADA; NO USAR EN REPORTE FINAL')
    finally: spark.stop()
if __name__=='__main__': main()
