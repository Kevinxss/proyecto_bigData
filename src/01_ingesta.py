from pyspark.sql.types import *
import pandas as pd
from config import RAW, BRONZE, OUTPUTS, CATEGORIAS, get_spark, cronometro, tamano_gb

RESENAS = StructType([
    StructField("rating", DoubleType()),
    StructField("title", StringType()),
    StructField("text", StringType()),
    StructField("asin", StringType()),
    StructField("parent_asin", StringType()),
    StructField("user_id", StringType()),
    StructField("timestamp", LongType()),
    StructField("helpful_vote", LongType()),
    StructField("verified_purchase", BooleanType()),
])
META = StructType([
    StructField("main_category", StringType()),
    StructField("title", StringType()),
    StructField("average_rating", DoubleType()),
    StructField("rating_number", LongType()),
    StructField("price", StringType()),
    StructField("store", StringType()),
    StructField("categories", ArrayType(StringType())),
    StructField("parent_asin", StringType()),
])

spark = get_spark("01_ingesta")
filas = []
for cat in CATEGORIAS:
    for tabla, esquema, archivo in [("reviews", RESENAS, cat), ("meta", META, f"meta_{cat}")]:
        origen = RAW / f"{archivo}.jsonl"
        destino = BRONZE / tabla / f"categoria={cat}"
        with cronometro(f"{tabla} -> parquet"):
            spark.read.schema(esquema).json(str(origen)) \
                 .write.mode("overwrite").parquet(str(destino))
        n = spark.read.parquet(str(destino)).count()
        gj, gp = tamano_gb(origen), tamano_gb(destino)
        filas.append((cat, tabla, n, gj, gp))
        print(f"{tabla}: {n:,} registros | JSON {gj:.2f} GB -> Parquet {gp:.2f} GB")

pd.DataFrame(filas, columns=["categoria", "tabla", "registros", "gb_json", "gb_parquet"]) \
  .to_csv(OUTPUTS / "ingesta_resumen.csv", index=False)
spark.stop()