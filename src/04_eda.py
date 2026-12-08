"""EDA mediante Spark SQL y comparación de almacenamiento sin duplicar datos."""
import argparse
import statistics
import time
from pathlib import Path
from config import RAW, BRONZE, CATEGORIAS, get_spark, tamano_gb
from analisis_comun import rutas, exigir, exportar_df, guardar_csv


def registrar(spark, db, nombre, ruta, particion=False):
    ruta = exigir(ruta).resolve()
    # Tabla EXTERNA: los datos permanecen en su capa Parquet original.
    tabla = f'{db}.{nombre}'
    uri = ruta.as_uri().replace("'", "''")
    spark.sql(f'DROP TABLE IF EXISTS {tabla}')
    clause = 'PARTITIONED BY (anio)' if particion else ''
    if particion:
        schema = spark.read.parquet(str(ruta)).schema
        columnas = ', '.join(f'`{f.name}` {f.dataType.simpleString()}' for f in schema)
        spark.sql(f"CREATE TABLE {tabla} ({columnas}) USING PARQUET {clause} LOCATION '{uri}'")
        spark.sql(f'MSCK REPAIR TABLE {tabla}')
    else:
        spark.sql(f"CREATE TABLE {tabla} USING PARQUET LOCATION '{uri}'")
    spark.catalog.refreshTable(tabla)
    return tabla


def comparar(spark, out, reps):
    filas = []
    estado = []
    for cat in CATEGORIAS:
        for tabla, prefijo, cols in [('reviews', '', ['user_id','parent_asin','rating']),
                                     ('meta','meta_', ['parent_asin','title','store'])]:
            json = RAW / f'{prefijo}{cat}.jsonl'
            pq = BRONZE / tabla / f'categoria={cat}'
            if not json.is_file() or not pq.is_dir():
                estado.append((cat, tabla, 'omitido: falta JSONL o Parquet bronze'))
                continue
            schema = spark.read.parquet(str(pq)).schema
            def medir(formato):
                t = time.perf_counter()
                df = (spark.read.schema(schema).json(str(json)) if formato == 'jsonl'
                      else spark.read.parquet(str(pq)))
                # Fuerza la lectura de los mismos tres campos; count() solo puede usar metadatos.
                from pyspark.sql import functions as F
                r = df.agg(F.count('*').alias('n'), *[F.sum(F.length(F.col(c).cast('string'))).alias(c) for c in cols]).first()
                return time.perf_counter()-t, tuple(r)
            ts = {'jsonl': [], 'parquet': []}
            ref = None
            for i in range(reps):
                for formato in (('jsonl','parquet') if i % 2 == 0 else ('parquet','jsonl')):
                    seg, conteos = medir(formato)
                    if ref is None: ref = conteos
                    if conteos != ref:
                        raise ValueError(f'Lecturas no equivalentes: {cat} {tabla}: {ref} vs {conteos}')
                    ts[formato].append(seg)
                    print(cat, tabla, formato, round(seg,3), conteos[0])
            gj, gp = tamano_gb(json), tamano_gb(pq)
            tj, tp = statistics.median(ts['jsonl']), statistics.median(ts['parquet'])
            filas.append((cat,tabla,ref[0],gj,gp,100*(1-gp/gj),tj,tp,tj/tp,reps,','.join(cols)))
            estado.append((cat,tabla,'medido'))
    guardar_csv(out/'almacenamiento.csv', ['categoria','tabla','registros','gib_jsonl','gib_parquet','reduccion_pct','seg_jsonl','seg_parquet','speedup_lectura','repeticiones','columnas'], filas)
    guardar_csv(out/'almacenamiento_estado.csv',['categoria','tabla','estado'],estado)


def main():
    p = argparse.ArgumentParser()
    modo = p.add_mutually_exclusive_group()
    modo.add_argument('--sample',action='store_true')
    modo.add_argument('--synthetic',action='store_true')
    p.add_argument('--repeticiones',type=int,default=2)
    p.add_argument('--sin-benchmark',action='store_true',help='Solo EDA; no medir JSONL contra Parquet')
    a = p.parse_args()
    if a.repeticiones < 1: p.error('repeticiones debe ser >= 1')
    silver,gold,base = rutas(a.sample,a.synthetic)
    out = base/'eda'
    exigir(silver/'resenas'); exigir(silver/'productos'); exigir(gold/'canastas')
    todas = gold/'canastas_todas'
    hay_todas = todas.is_dir() and any(todas.rglob('*.parquet'))
    db = 'amazon_eda_sample' if a.sample else ('amazon_eda_synthetic' if a.synthetic else 'amazon_eda')
    spark = get_spark('04_eda', hive=True)
    try:
        spark.sql(f'CREATE DATABASE IF NOT EXISTS {db}')
        particion = any((silver/'resenas').glob('anio=*'))
        r = registrar(spark,db,'resenas',silver/'resenas',particion)
        m = registrar(spark,db,'productos',silver/'productos')
        g = registrar(spark,db,'canastas',gold/'canastas')
        gt = registrar(spark,db,'canastas_todas',todas) if hay_todas else g
        if not a.sample and not a.synthetic and not particion:
            raise ValueError('Silver completa no está particionada por anio; revisar etapa 02.')
        consultas = {
            'resenas_anio': f'SELECT anio, COUNT(*) AS count FROM {r} GROUP BY anio ORDER BY anio',
            'estrellas': f'SELECT rating, COUNT(*) AS count FROM {r} GROUP BY rating ORDER BY rating',
            'compras_verificadas': f'SELECT verified_purchase, COUNT(*) AS count FROM {r} GROUP BY verified_purchase ORDER BY verified_purchase',
            'top_productos': f'''SELECT r.parent_asin, COALESCE(MAX(m.producto),r.parent_asin) AS producto, COUNT(*) AS count FROM {r} r LEFT JOIN {m} m ON r.parent_asin=m.parent_asin GROUP BY r.parent_asin ORDER BY count DESC,r.parent_asin LIMIT 20''',
            'top_marcas': f'''SELECT TRIM(store) AS marca_tienda, COUNT(*) AS count FROM {r} WHERE store IS NOT NULL AND TRIM(store) <> '' GROUP BY TRIM(store) ORDER BY count DESC,marca_tienda LIMIT 20''',
            'tipos_accesorio': f'SELECT tipo_producto, COUNT(*) AS count FROM {r} GROUP BY tipo_producto ORDER BY count DESC,tipo_producto',
            'tamano_canastas': f'SELECT n_tipos, COUNT(*) AS count FROM {gt} GROUP BY n_tipos ORDER BY n_tipos',
            'tipos_verificados': f'SELECT tipo_producto, COUNT(*) AS count FROM {r} WHERE verified_purchase=true GROUP BY tipo_producto ORDER BY count DESC,tipo_producto',
            'resumen': f'''SELECT (SELECT COUNT(*) FROM {r}) AS resenas,(SELECT COUNT(*) FROM {m}) AS productos_catalogo,(SELECT COUNT(*) FROM {g}) AS canastas_modelo,(SELECT COUNT(*) FROM {gt}) AS canastas_disponibles''',
        }
        for nombre,sql in consultas.items():
            exportar_df(spark.sql(sql),out/f'{nombre}.csv')
        if particion:
            exportar_df(spark.sql(f'SHOW PARTITIONS {r}'),out/'particiones.csv')
        else:
            guardar_csv(out/'particiones.csv',['partition'],[])
        tablas = [(r,str(silver/'resenas')), (m,str(silver/'productos')), (g,str(gold/'canastas'))]
        if hay_todas: tablas.append((gt,str(todas)))
        guardar_csv(out/'tablas_sql.csv',['tabla','ruta','tipo'],[(n,Path(v).name,'EXTERNAL') for n,v in tablas])
        guardar_csv(out/'alcance.csv',['modo','canastas_todas_disponibles','silver_particion_anio','nota'],[(('muestra' if a.sample else 'sintetico' if a.synthetic else 'completo'),hay_todas,particion,'Muestra seleccionada de usuarios con 2+ tipos; catalogo de productos completo' if a.sample else 'store es proxy de marca/tienda, no marca verificada')])
        if not (a.sample or a.synthetic or a.sin_benchmark):
            comparar(spark,out,a.repeticiones)
        else:
            print('Comparación JSONL/Parquet omitida; no se estima con muestra.')
        print('EDA FINALIZADO', out)
    finally:
        spark.stop()

if __name__ == '__main__': main()
