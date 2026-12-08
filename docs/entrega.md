# Checklist de entrega final

- [x] Resultados completos de ingesta, EDA y modelo, con CSV reales.
- [x] Diagrama de arquitectura en el informe.
- [x] Notebook EDA ejecutado con los agregados.
- [x] Código de dashboard y prueba de consistencia de CSV.
- [x] Inspección visual de las tres pestañas; cinco capturas reales en el anexo A.
- [ ] Confirmar `bash scripts/verificar_dashboard.sh` y comprobar las barras lado a lado tras el ajuste de visualización.
- [ ] Kevin: ejecutar `bash scripts/benchmark_lectura_entrega.sh` con Raw y Bronze y compartir ZIP.
- [ ] Kevin: confirmar equipo y alcance del benchmark de núcleos original (muestra o completo).
- [ ] Incorporar mediciones de lectura al PDF y notebook si procede; completar portada (nombres y logos).
- [ ] Integrar al repositorio real por rama y pull request; comprobar que README, código y script de datos estén publicados.
- [ ] Grabar video de 10 minutos y entregar PDF.

## Evidencias útiles para el video/informe

Capturar el dashboard abierto con la vista de EDA, la regla principal y la vista de rendimiento. Conservar los registros de EDA/modelo ya incluidos. No recrear capturas de ejecuciones que no se realizaron. El dashboard no requiere Spark.

## Guion sugerido (10 min)

| Tiempo | Tema |
|---|---|
| 0:00–1:00 | Problema y qué significan las reseñas |
| 1:00–3:00 | Dataset, capas Raw/Bronze/Silver/Gold y procesamiento |
| 3:00–5:00 | EDA, SQL, particiones y almacenamiento |
| 5:00–7:30 | FP-Growth, validación por usuario y regla principal |
| 7:30–9:00 | Dashboard y rendimiento |
| 9:00–10:00 | Conclusiones, límites y trabajo futuro |

## Nota de integración

En el repositorio local de Kevin, crear una rama a partir de main actualizado (`git switch -c integracion/proyecto-final`), copiar los archivos de esta entrega sin sustituir `.git` ni borrar datos, revisar diferencias (`git status`, `git diff`), añadir únicamente archivos previstos, crear commit y abrir pull request. No se realizó ninguna publicación remota desde este entorno. La rama debe reflejar contribuciones reales, sin atribuir a Max ejecuciones que realizó Josué.
