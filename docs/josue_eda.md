# Josué — EDA y almacenamiento

## Método

Se utilizan tablas externas de Spark SQL sobre los archivos Parquet existentes, sin duplicarlos. El catálogo persistente se guarda en `metastore_db/` y el almacén de Spark en `spark-warehouse/`. Se comprueba que `silver/resenas` esté particionado por `anio` (ya escrito por 02) y se registran las particiones mediante `MSCK REPAIR TABLE`. Se guardan las consultas agregadas en `outputs/eda/` y se grafican en `outputs/graficas/`. En la muestra los datos de reseñas no conservan el particionamiento de Silver y el catálogo de productos es completo.

Se comparan tamaños (GiB) y tiempos de lectura de JSONL y Parquet bronze ejecutando la misma agregación de tres columnas y verificando el conteo y las sumas de longitudes entre formatos. En el benchmark definitivo 07 se realizan tres repeticiones por formato, con orden alternado y mediana. No es una prueba de caché fría; los tiempos dependen de hardware, caché y columnas consultadas.

## Comandos

```bash
python src/04_eda.py --sample
python src/graficas.py --sample
# Al recibir raw, bronze, silver y gold completos:
python src/04_eda.py
python src/graficas.py
```

Si solo hay silver y gold completos, ejecutar `python src/04_eda.py --sin-benchmark` para avanzar. La comparación de tiempos se ejecuta de forma independiente mediante `07_benchmark_lectura.py`. Para el notebook, instalar `jupyterlab` en el entorno y abrir `notebooks/eda.ipynb`.

## Resultados registrados por Kevin (no son una nueva ejecución de EDA)

| Tabla | Registros | JSONL (GiB) | Parquet (GiB) | Reducción |
|---|---:|---:|---:|---:|
| Reseñas | 20,812,945 | 8.701 | 3.154 | 63.75% |
| Metadatos | 1,288,490 | 3.739 | 0.123 | 96.72% |

Los tamaños corresponden a `outputs/ingesta_resumen.csv`. `outputs/limpieza_tipos.csv` registra 20,576,384 reseñas en Silver. `outputs/canastas_tamano.csv` registra 10,605,612 usuarios con al menos un tipo reconocido y verificado, de los cuales 2,598,269 tienen 2+ tipos. No se afirma que estos usuarios sean todos los usuarios de Amazon. Las medianas definitivas de lectura se publicaron en `outputs/eda/almacenamiento.csv`: reseñas 12.680 s (JSONL) y 3.041 s (Parquet); metadatos 3.124 s y 0.837 s. El benchmark se ejecutó con 07.

## CSV

`resenas_anio.csv`, `estrellas.csv`, `compras_verificadas.csv`, `top_productos.csv`, `top_marcas.csv`, `tipos_accesorio.csv`, `tipos_verificados.csv`, `tamano_canastas.csv`, `resumen.csv`, `tablas_sql.csv`, `particiones.csv`, `alcance.csv`, `almacenamiento.csv`, `almacenamiento_estado.csv`. Los rankings son por número de reseñas; `store` se interpreta como tienda o aproximación a marca. La muestra del 1% está condicionada a usuarios con varios tipos, no a una selección aleatoria de todas las reseñas. Las salidas de muestra no sustituyen los resultados completos.
