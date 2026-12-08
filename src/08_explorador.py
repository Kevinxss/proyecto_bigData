
import argparse
import pandas as pd
from pyspark.ml.feature import StopWordsRemover
from pyspark.sql import Window
from pyspark.sql import functions as F
from config import GOLD, OUTPUTS, SAMPLE, SILVER, cronometro, get_spark

SALIDA = OUTPUTS / "explorador"
EXCLUIR_TIPOS = ["otro", "sin_meta"]
TOP_PALABRAS = 15
TOP_RESENAS = 5
PALABRAS_EXTRA = {
    "phone", "product", "one", "would", "get", "got", "use", "used", "also", "really",
    "just", "like", "will", "can", "even", "it's", "i'm", "don't", "didn't", "doesn't",
    "much", "well", "still", "since", "back", "great", "good", "item", "amazon", "buy",
    "bought", "iphone", "samsung", "galaxy", "time", "two", "first", "make", "made",
}

def guardar(pdf, nombre):
    SALIDA.mkdir(parents=True, exist_ok=True)
    pdf.to_csv(SALIDA / nombre, index=False)
    print(f"  guardado outputs/explorador/{nombre}  ({len(pdf):,} filas)")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sample", action="store_true")
    p.add_argument("--fraccion", type=float, default=1.0)
    args = p.parse_args()
    spark = get_spark("08_explorador")
    gold = SAMPLE if args.sample else GOLD
    silver = SAMPLE if args.sample else SILVER

    # 1. Cuántos usuarios tienen cada combinación de tipos -> el dashboard calcula cualquier par
    with cronometro("patrones de canastas"):
        partes = []
        for poblacion, carpeta in [("2+ tipos", "canastas"), ("1+ tipos", "canastas_todas")]:
            ruta = gold / carpeta
            if not ruta.exists():
                continue
            pdf = (spark.read.parquet(str(ruta))
                   .select(F.concat_ws("|", F.array_sort("items_tipo")).alias("items"))
                   .groupBy("items").count().toPandas())
            pdf.insert(0, "poblacion", poblacion)
            partes.append(pdf)
        guardar(pd.concat(partes, ignore_index=True), "patrones.csv")

    resenas = (spark.read.parquet(str(silver / "resenas"))
               .filter("verified_purchase")
               .filter(~F.col("tipo_producto").isin(EXCLUIR_TIPOS))
               .withColumn("sentimiento",
                           F.when(F.col("rating") >= 4, "positiva")
                            .when(F.col("rating") <= 2, "negativa")
                            .otherwise("neutral")))

    # 2. Resumen por tipo
    with cronometro("resumen por tipo"):
        resumen = resenas.groupBy("tipo_producto").agg(
            F.count("*").alias("resenas"),
            F.round(F.avg("rating"), 3).alias("rating_promedio"),
            F.round(F.avg((F.col("sentimiento") == "positiva").cast("int")), 4).alias("pct_positivas"),
            F.round(F.avg((F.col("sentimiento") == "negativa").cast("int")), 4).alias("pct_negativas"),
        ).toPandas()
        guardar(resumen.sort_values("resenas", ascending=False), "resumen_tipos.csv")

    con_texto = resenas.filter("sentimiento != 'neutral'").filter(F.length("text") >= 40)

    # 3. Reseñas con más votos de "útil" por tipo y sentimiento
    with cronometro("reseñas más útiles"):
        w = Window.partitionBy("tipo_producto", "sentimiento").orderBy(F.desc("helpful_vote"))
        utiles = (con_texto.withColumn("rn", F.row_number().over(w))
                  .filter(F.col("rn") <= TOP_RESENAS)
                  .select("tipo_producto", "sentimiento", "rn", "rating", "helpful_vote",
                          F.col("title").alias("titulo"), F.substring("text", 1, 500).alias("texto"))
                  .toPandas())
        guardar(utiles.sort_values(["tipo_producto", "sentimiento", "rn"]), "resenas_utiles.csv")

    # 4. Palabras más frecuentes (la parte pesada: todo el texto)
    with cronometro(f"palabras (fracción {args.fraccion})"):
        stop = set(StopWordsRemover.loadDefaultStopWords("english")) | PALABRAS_EXTRA
        texto = con_texto if args.fraccion >= 1 else con_texto.sample(args.fraccion, seed=42)
        palabras = (texto
                    .select("tipo_producto", "sentimiento",
                            F.explode(F.split(F.lower("text"), "[^a-z']+")).alias("palabra"))
                    .filter(F.length("palabra") >= 3)
                    .filter(~F.col("palabra").isin(list(stop)))
                    .groupBy("tipo_producto", "sentimiento", "palabra").count())
        w2 = Window.partitionBy("tipo_producto", "sentimiento").orderBy(F.desc("count"))
        top = (palabras.withColumn("rn", F.row_number().over(w2))
               .filter(F.col("rn") <= TOP_PALABRAS).drop("rn").toPandas())
        guardar(top.sort_values(["tipo_producto", "sentimiento", "count"],
                                ascending=[True, True, False]), "palabras.csv")
    spark.stop()
    print("EXPLORADOR LISTO -> outputs/explorador/")

if __name__ == "__main__":
    main()