# Josué — Reglas de asociación FP-Growth

## Objetivo

Estimar la coocurrencia de tipos de accesorios en el historial de reseñas verificadas por usuario. Gold contiene una canasta por usuario y `items_tipo` es un arreglo de tipos distintos. El entrenamiento se realiza en `gold/canastas` (2+ tipos). Se mide además la regla objetivo en el conjunto de prueba de `gold/canastas_todas` cuando está disponible, para ver el efecto de excluir canastas de un único tipo.

## Metodología

Se divide por usuario mediante `pmod(xxhash64(user_id, 42), 100) < 80`. Así los usuarios pertenecen exclusivamente a entrenamiento o prueba; las proporciones son aproximadamente 80/20. FP-Growth de Spark ML se ajusta únicamente sobre entrenamiento. Se prueban soportes 0.001, 0.005, 0.01 y confianzas 0.1, 0.2, 0.4. Se ajusta una vez por soporte y se filtran las reglas por confianza. La configuración principal se fija antes de ver prueba (0.005, 0.2); no se usa prueba para seleccionar hiperparámetros.

Para A=cargador y B=funda, con N usuarios del grupo de evaluación:

- Soporte = N(A y B) / N.
- Confianza = P(B | A) = N(A y B) / N(A).
- Probabilidad base = P(B) = N(B) / N.
- Lift = confianza / probabilidad base; >1 indica asociación positiva frente a la base, <1 negativa, =1 ausencia de asociación en esas proporciones. No implica causalidad.

Se calculan con conteos de canastas distintas, tanto en entrenamiento como en prueba. Los denominadores cero producen campos vacíos (no se reporta 0 ficticio). Si la regla no supera los umbrales, se informa que no fue aprendida, aunque se puede calcular la coocurrencia empírica. Los CSV distinguen ambos casos. Todas las reglas principales llevan métricas de prueba; la regla objetivo se valida incluso si no fue incluida. Las canastas reúnen todo el historial y no tienen orden temporal, por lo que no se predice una compra futura.

## Ejecución

```bash
python src/05_modelo.py --sample
python src/graficas.py --sample
# Con Gold completo:
python src/05_modelo.py
python src/graficas.py
```

## CSV para integración

- `outputs/modelo/reglas.csv`: antecedente y consecuente (texto), soporte, confianza, lift de entrenamiento y métricas de prueba.
- `outputs/modelo/metricas.csv`: conteos y métricas objetivo en train y test, canastas 2+.
- `outputs/modelo/p_condicional.csv`: resultado directo, línea base y lift; incluye sensibilidad sobre canastas 1+ si existen.
- `outputs/modelo/experimentos.csv`: umbrales, número de itemsets/reglas y presencia de la regla objetivo. Los tiempos son por ajuste de soporte y extracción a confianza mínima, no tiempos independientes por umbral de confianza.
- `outputs/modelo/alcance.csv`: parámetros principales y alcance.

Los CSV finales requieren ejecución real. No se deben sustituir por resultados artificiales ni extrapolar desde el 1% condicionado.
