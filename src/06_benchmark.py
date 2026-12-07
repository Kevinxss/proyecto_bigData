import os, time
import pandas as pd
from pyspark.sql import functions as F
from config import SILVER, SAMPLE, OUTPUTS, get_spark, usar_muestra

ruta = str((SAMPLE if usar_muestra() else SILVER) / "resenas")
nucleos = [n for n in [1, 2, 4, 8, os.cpu_count()] if n <= os.cpu_count()]

def carga(spark):
    # misma operación en todas las corridas: filtro + groupBy (shuffle) + conteo
    return (spark.read.parquet(ruta)
            .filter("verified_purchase")
            .groupBy("user_id")
            .agg(F.collect_set("tipo_producto").alias("items"))
            .filter(F.size("items") >= 2)
            .count())

filas = []
for n in sorted(set(nucleos)):
    spark = get_spark(f"bench_{n}", cores=str(n))
    carga(spark)                         # calentamiento (no se mide)
    t0 = time.perf_counter()
    carga(spark)
    seg = time.perf_counter() - t0
    print(f"local[{n:>2}]: {seg:7.1f} s")
    filas.append({"nucleos": n, "segundos": round(seg, 2)})
    spark.stop()

df = pd.DataFrame(filas)
df["speedup"] = (df.segundos.iloc[0] / df.segundos).round(2)
df["eficiencia"] = (df.speedup / df.nucleos).round(2)
print(df.to_string(index=False))
df.to_csv(OUTPUTS / "benchmark.csv", index=False)