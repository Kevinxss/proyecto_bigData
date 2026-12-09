# Checklist de entrega final

- [x] Resultados completos de ingesta, EDA y modelo, con CSV reales.
- [x] Diagrama de arquitectura en `docs/arquitectura.md`.
- [x] Notebook EDA ejecutado con los agregados.
- [x] Código de dashboard y prueba de consistencia de CSV.
- [x] Inspección visual de las tres pestañas; cinco capturas reales en `docs/informe_tecnico/`.
- [ ] Confirmar `bash scripts/verificar_dashboard.sh` y comprobar las barras lado a lado tras el ajuste de visualización.
- [x] Benchmark de lectura completado: CSV y estado `medido` publicados en main.
- [ ] Kevin: confirmar equipo y alcance del benchmark de núcleos original (muestra o completo).
- [x] Mediciones de lectura incorporadas a la documentación técnica.
- El informe formal se gestiona por separado; esta actualización no sustituye sus archivos.
- [x] Código y resultados publicados en main.
- [ ] Incorporar la actualización final de documentación mediante pull request.
- [ ] Grabar video de 10 minutos y entregar los productos solicitados por el profesor.

## Evidencias útiles para el video/informe

Capturar el dashboard abierto con la vista de EDA, la regla principal y la vista de rendimiento. Conservar los registros de EDA/modelo fuera del repositorio público. No recrear capturas de ejecuciones que no se realizaron. El dashboard no requiere Spark.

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

Para futuras actualizaciones, crear una rama a partir de main actualizado, revisar las diferencias (`git status`, `git diff`), añadir únicamente archivos previstos, crear un commit y abrir un pull request. Conservar los datos locales y el historial. Documentar las contribuciones reales de los dos integrantes.
