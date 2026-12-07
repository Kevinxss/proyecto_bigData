from pyspark.sql import functions as F
from config import BRONZE, SILVER, OUTPUTS, get_spark, cronometro
from tipos_productos import clasificar, texto_para_clasificar, tipo_producto    

spark = get_spark("02_limpieza")
rev  = spark.read.parquet(str(BRONZE / "reviews"))
meta = spark.read.parquet(str(BRONZE / "meta"))

# ---- productos ----
with cronometro("productos -> silver"):
    (meta
        .filter(F.col("parent_asin").isNotNull())
        .dropDuplicates(["parent_asin"])
        .withColumn("precio", F.regexp_extract("price", r"(\d+(?:\.\d+)?)", 1).cast("double"))
        .withColumn("subcategoria", F.element_at("categories", -1))
        .withColumn("tipo_producto",
                    tipo_producto(F.col("categories"), F.col("title")))
        .select("parent_asin", F.col("title").alias("producto"), "store", "precio",
                "average_rating", "categories", "subcategoria", "tipo_producto")
        .write.mode("overwrite").parquet(str(SILVER / "productos")))
productos = spark.read.parquet(str(SILVER / "productos"))

# ---- reseñas + join ----
with cronometro("reseñas -> silver"):
    (rev
        .filter(F.col("user_id").isNotNull() & F.col("parent_asin").isNotNull())
        .filter(F.col("rating").between(1, 5))
        .dropDuplicates(["user_id", "asin", "timestamp"])
        .withColumn("fecha", F.to_timestamp(F.from_unixtime(F.col("timestamp") / 1000)))
        .withColumn("anio", F.year("fecha"))
        .withColumn("longitud_texto", F.length(F.coalesce("text", F.lit(""))))
        .withColumn("verified_purchase", F.coalesce("verified_purchase", F.lit(False)))
        .drop("categoria")
        .join(productos.select("parent_asin", "tipo_producto", "subcategoria", "store", "precio"),
              on="parent_asin", how="left")
        .withColumn("tipo_producto", F.coalesce("tipo_producto", F.lit("sin_meta")))
        .write.mode("overwrite").partitionBy("anio").parquet(str(SILVER / "resenas")))

resenas = spark.read.parquet(str(SILVER / "resenas"))
n_b, n_s = rev.count(), resenas.count()
print(f"Bronze: {n_b:,} -> Silver: {n_s:,} ({n_b - n_s:,} eliminadas)")

tipos = resenas.groupBy("tipo_producto").count().orderBy(F.desc("count"))
tipos.show()
tipos.toPandas().to_csv(OUTPUTS / "limpieza_tipos.csv", index=False)

print("Muestra para revisar la clasificación:")
productos.select("tipo_producto", "subcategoria", "producto") \
         .sample(0.0005, seed=7).show(25, truncate=50)
spark.stop()