# ¿Quién compra cargador también compra funda?

Pipeline de Big Data con **Apache Spark (PySpark, modo local)** sobre
[Amazon Reviews 2023](https://amazon-reviews-2023.github.io/) (McAuley Lab, UCSD),
categoría *Cell Phones & Accessories*: **20.8 M de reseñas, 1.3 M de productos**.

Con reglas de asociación (**FP-Growth**) estimamos probabilidades como
**P(funda | cargador)** y qué accesorios se compran juntos.

| Etapa | Script | Responsable |
| --- | --- | --- |
| 1. Ingesta y procesamiento | `01_ingesta.py`, `02_limpieza.py`, `03_canastas.py` | Kevin |
| 2. EDA y almacenamiento | `04_eda.py`, `notebooks/` | Josué |
| 3. Modelo | `05_modelo.py` | Max |
| 4. Dashboard + benchmark | `dashboard/app.py`, `06_benchmark.py` | Kevin |

## Arquitectura de datos

```
data/raw/      JSONL descargado (~GB)
  └─ 01 ─▶ data/bronze/   Parquet, mismos datos
        └─ 02 ─▶ data/silver/   limpio + tipo de accesorio + join productos
              └─ 03 ─▶ data/gold/canastas   1 fila por usuario: [cargador, funda, mica...]
                    ├─ 04 ─▶ outputs/eda/*.csv
                    └─ 05 ─▶ outputs/modelo/*.csv  ─▶  dashboard
```

## Requisitos

- Linux (o WSL), **Java 11 o 17**, Python 3.10+
- ~40 GB libres en disco (crudo + Parquet + temporales de Spark)
- 16 GB de RAM recomendados (Spark usa 8 GB por defecto, ver `src/config.py`)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Cómo correrlo

```bash
bash scripts/download_data.sh            # descarga y descomprime en data/raw
python src/01_ingesta.py                 # JSONL -> Parquet
python src/02_limpieza.py                # limpieza + tipo de accesorio
python src/03_canastas.py                # canastas + muestra del 1 %
python src/04_eda.py                     # EDA (Josué)
python src/05_modelo.py                  # FP-Growth (Max)
python src/06_benchmark.py               # speedup por núcleos
streamlit run dashboard/app.py
```

Para desarrollar rápido con la muestra del 1 %: agrega `--sample` a `04`, `05` y `06`
(la carpeta `data/sample/` la comparte Kevin por Drive).

Si la máquina tiene poca RAM: `export SPARK_DRIVER_MEMORY=4g`.
Para agregar otra categoría: `bash scripts/download_data.sh Electronics` y
`export CATEGORIAS=Cell_Phones_and_Accessories,Electronics`.

## Flujo de trabajo en Git

- Una rama por persona: `kevin/ingesta`, `josue/eda`, `max/modelo`
- Pull Request a `main`, lo revisa otro integrante
- `git pull origin main` antes de empezar
- `data/` nunca se sube (está en `.gitignore`)

## Limitaciones

Una reseña no es una compra: el modelo mide qué accesorios *reseñan* los mismos clientes.
Se filtran compras verificadas para acercarse a compras reales. Ver `docs/`.

## Equipo

Kevin · Josué · Max — UPIIT, IPN
