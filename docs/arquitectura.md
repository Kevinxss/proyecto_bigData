# Arquitectura del sistema

```mermaid
flowchart TD
    A[Amazon Reviews 2023: JSONL] --> B[Bronze: Parquet / 01]
    B --> C[Silver: reseñas y productos / 02]
    C --> D[Gold: canastas por usuario / 03]
    C --> E[EDA y tablas Spark SQL / 04]
    A --> J[Comparación de lectura / 07]
    B --> J
    J --> H
    D --> E
    D --> F[FP-Growth y validación 80/20 / 05]
    C --> G[Benchmark por núcleos / 06]
    E --> H[CSV pequeños]
    F --> H
    G --> H
    H --> I[Dashboard Streamlit]
```

Spark se ejecuta en una computadora (modo local). El procesamiento se paraleliza en sus núcleos; no se afirma que haya un clúster distribuido. Las capas son persistentes en Parquet. Los CSV agregados se consumen sin cargar el dataset crudo al dashboard.

## Explorador de pares de accesorios

El módulo src/08_explorador.py utiliza las capas Silver
y Gold para generar patrones de canastas y resúmenes
de reseñas.

Los resultados se guardan en outputs/explorador/
y alimentan la página adicional de Streamlit.

La clasificación positiva o negativa se basa en
las calificaciones, no en un modelo de sentimiento.
