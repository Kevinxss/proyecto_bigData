from pyspark.sql import functions as F
from config import SILVER, GOLD, SAMPLE, OUTPUTS, get_spark, cronometro

spark = get_spark("03_canastas")
resenas = spark.read.parquet(str(SILVER / "resenas"))

with cronometro("canastas -> gold"):
    todas = (resenas
        .filter("verified_purchase")
        .filter(~F.col("tipo_producto").isin("sin_meta", "otro"))
        .groupBy("user_id")
        .agg(F.array_sort(F.collect_set("tipo_producto")).alias("items_tipo"),
             F.array_sort(F.collect_set("subcategoria")).alias("items_subcat"),
             F.count("*").alias("n_resenas"))
        .withColumn("n_tipos", F.size("items_tipo")))
    todas.write.mode("overwrite").parquet(str(GOLD / "canastas_todas"))

todas = spark.read.parquet(str(GOLD / "canastas_todas"))
todas.filter("n_tipos >= 2").write.mode("overwrite").parquet(str(GOLD / "canastas"))
canastas = spark.read.parquet(str(GOLD / "canastas"))

n_total, n_utiles = todas.count(), canastas.count()
print(f"Usuarios con al menos 1 accesorio: {n_total:,}")
print(f"Canastas con 2+ tipos (entran al modelo): {n_utiles:,} ({n_utiles / n_total:.1%})")

dist = todas.groupBy("n_tipos").count().orderBy("n_tipos")
dist.show()
dist.toPandas().to_csv(OUTPUTS / "canastas_tamano.csv", index=False)

# ---- muestra del 1 % para el equipo ----
with cronometro("muestra 1 %"):
    usuarios = canastas.select("user_id").sample(0.01, seed=42)
    canastas.join(usuarios, "user_id").write.mode("overwrite").parquet(str(SAMPLE / "canastas"))
    resenas.join(F.broadcast(usuarios), "user_id") \
           .write.mode("overwrite").parquet(str(SAMPLE / "resenas"))
    spark.read.parquet(str(SILVER / "productos")) \
         .write.mode("overwrite").parquet(str(SAMPLE / "productos"))
spark.stop()