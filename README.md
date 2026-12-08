# ¿Quién compra cargador también compra funda?

Proyecto final de Big Data, UPIIT–IPN. Análisis de coocurrencia de tipos de accesorios reseñados por usuarios de Amazon Reviews 2023 (`Cell_Phones_and_Accessories`), mediante Apache Spark en modo local y FP-Growth de Spark MLlib.

**Resultado:** 20,812,945 reseñas de entrada, 20,576,384 reseñas limpias y 2,598,269 canastas de dos o más tipos. En prueba, P(funda | cargador) = 70.48 %, P(funda) = 82.31 %, lift = 0.8563. La población ampliada (uno o más tipos) arroja lift = 0.5795. Son asociaciones históricas de reseñas verificadas, no compras de una misma orden ni predicciones temporales.

## Estado de esta versión

- Ingesta, limpieza, canastas y benchmark de núcleos: resultados originales de Kevin.
- EDA y modelo: resultados completos, ejecutados en la laptop de Josué; registros en `ejecuciones/`.
- Notebook: ejecutado sobre los CSV agregados; no vuelve a iniciar Spark.
- Dashboard: ejecución visual de las tres pestañas documentada en el anexo A del informe. Se corrigió la comparación de formatos para mostrar barras no apiladas; falta comprobar visualmente ese ajuste y confirmar la prueba automática.
- Benchmark de lectura JSONL/Parquet: código preparado; medición pendiente donde estén Raw y Bronze.
- Informe técnico: `docs/informe_tecnico/informe_tecnico.pdf`; versión LaTeX en la misma carpeta. Los nombres completos de Kevin y Max y los logos institucionales deben incorporarse antes de entregar. El video y la publicación en GitHub corresponden al equipo.

## Visualizar resultados sin Spark

Desde la raíz de esta carpeta, con Python 3.11 o 3.12:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dashboard.txt
bash scripts/verificar_dashboard.sh
python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

Si ya se cuenta con el entorno de análisis, instalar `requirements-dashboard.txt` en ese entorno. Las versiones fijadas conservan NumPy 1.26.4 y una versión compatible de PyArrow. Ejecutar desde la raíz para cargar `.streamlit/config.toml`. Abrir http://localhost:8501. El dashboard lee los CSV incluidos y no requiere descargar los datos grandes. La prueba de interfaz comprueba las dos poblaciones y el filtro de reglas; no reemplaza una inspección visual en el navegador. La vista de tiempos de lectura se mantiene como pendiente hasta incorporar resultados medidos.

## Arquitectura y reproducción completa

Fuente: https://amazon-reviews-2023.github.io/ y https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023. Los JSONL originales se descargan mediante `scripts/download_data.sh`. El repositorio no contiene los archivos pesados. Usar Linux/WSL, Java 11 o 17, Python 3.11, PySpark 3.5.3; se recomiendan 40 GiB de disco libre y 16 GiB de RAM para reconstruir todo desde Raw. No descargar Raw si ya se tienen Silver y Gold y solo se desea el EDA/modelo.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64 # ajustar a instalación local
export PATH="$JAVA_HOME/bin:$PATH"
export PYSPARK_PYTHON="$VIRTUAL_ENV/bin/python"
export PYSPARK_DRIVER_PYTHON="$VIRTUAL_ENV/bin/python"
export SPARK_LOCAL_IP=127.0.0.1
export SPARK_DRIVER_MEMORY=8g # ajustar a RAM disponible
export SPARK_CORES=4
export SPARK_SHUFFLE_PARTITIONS=96
bash scripts/download_data.sh
python src/01_ingesta.py
python src/02_limpieza.py
python src/03_canastas.py
python src/04_eda.py --sin-benchmark
python src/05_modelo.py --particiones 8
python src/06_benchmark.py
python src/07_benchmark_lectura.py --repeticiones 3
python src/graficas.py
python -m unittest discover -s tests -v
```

Rutas: `data/raw` (JSONL), `data/bronze/{reviews,meta}` (Parquet), `data/silver/{resenas,productos}` (reseñas particionadas por año), `data/gold/{canastas,canastas_todas}`, `data/sample/{resenas,productos,canastas}`. Las etapas 01–03 y 06 se conservan del repositorio original; 04 y 05 corresponden al análisis y al modelo. `06_benchmark.py` modifica `outputs/benchmark.csv`: conservar los resultados originales antes de una nueva medición, e indicar equipo y alcance. `04_eda.py` y `05_modelo.py` sobrescriben sus CSV completos: conservar una copia si se repiten. Las pruebas de consistencia del dashboard fijan los conteos del dataset entregado, no son válidas sin adaptación para otra categoría.

En la laptop de Josué se usaron `SPARK_DRIVER_MEMORY=1g`, `SPARK_CORES=2`, `SPARK_SHUFFLE_PARTITIONS=64` para EDA y modelo completos con Silver y Gold ya preparados. Esto no implica que sea seguro reconstruir todo el pipeline desde Raw con ese hardware.

### Pruebas separadas (no resultados finales)

```bash
python -m unittest discover -s tests -v
python tests/generar_datos_prueba.py
python src/04_eda.py --synthetic
python src/05_modelo.py --synthetic
python src/graficas.py --synthetic
# Con la muestra real preparada por Kevin:
python src/04_eda.py --sample
python src/05_modelo.py --sample
python src/graficas.py --sample
```

Los resultados artificiales y de muestra se guardan en directorios distintos. La muestra contiene usuarios seleccionados de canastas con 2+ tipos y el catálogo completo; no representa aleatoriamente todas las reseñas. Los CSV completos del ZIP corresponden a Amazon.

### Última medición (Kevin)

En su repositorio con `data/raw` y `data/bronze`, incorporar esta versión conservando los datos y el entorno virtual. Ejecutar:

```bash
bash scripts/benchmark_lectura_entrega.sh
```

El script ejecuta tres repeticiones de lectura por formato y tabla, verifica agregados equivalentes y empaqueta los CSV y las gráficas con la consola. Compartir `benchmark_lectura_*.zip`, aun si la ejecución falla. También confirmar si `outputs/benchmark.csv` de núcleos se obtuvo con la muestra o Silver completa, así como CPU, RAM, sistema operativo y versiones usadas. No se necesita repetir 01–06.

## Informe y GitHub

El informe editable está en `docs/informe_tecnico/main.tex`. Para Overleaf, cargar esa carpeta y seleccionar `main.tex`. Añadir `logo-ipn.png` y `upiitsinfondo.png`, y completar los nombres de los integrantes. Al incorporar los resultados de lectura, actualizar el apartado 8 y el estado final; los tiempos no se infieren del tamaño de almacenamiento.

Integrar mediante rama y pull request, sin sobrescribir el historial de Kevin. Copiar los archivos del ZIP a una rama del repositorio clonado, revisar `git status` y confirmar que `data/`, `.venv/`, metastore y temporales estén excluidos. No publicar datos crudos o identificadores de usuarios. Consultar `docs/entrega.md`.
