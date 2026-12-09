# Resultados de EDA y FP-Growth — Josué

## Problema y motivación

Identificar tipos de accesorios que aparecen juntos en el historial de reseñas verificadas de usuarios de Amazon. El análisis puede orientar recomendaciones, pero no demuestra que los productos se compren en la misma orden ni predice compras futuras.

## Arquitectura

Consultar `arquitectura.md` para el diagrama del pipeline completo. Spark local, capas Bronze, Silver y Gold en Parquet; EDA en Spark SQL, reglas FP-Growth y CSV para el dashboard.

## Dataset y volumen

Amazon Reviews 2023, categoría Cell Phones and Accessories. Resultados de ingesta suministrados por Kevin:

| tabla | registros | JSONL GiB | Parquet GiB | reducción |
| --- | --- | --- | --- | --- |
| reviews | 20812945 | 8.701 | 3.154 | 63.75% |
| meta | 1288490 | 3.739 | 0.123 | 96.72% |

Según el resumen de Kevin, existen 10,605,612 canastas con 1+ tipos; 2,598,269 (24.50%) tienen 2+ tipos y son elegibles para el modelo.

## EDA y almacenamiento

Las consultas usan Spark SQL sobre tablas externas, con particiones por año en Silver completa. Se comparan tamaños y tiempos con agregaciones equivalentes y mediana de repeticiones. `store` es un indicador de tienda o marca, no marca confirmada.

| resenas | productos_catalogo | canastas_modelo | canastas_disponibles |
| --- | --- | --- | --- |
| 20576384 | 1288490 | 2598269 | 10605612 |

### Resenas anio

| anio | count |
| --- | --- |
| 1998 | 1 |
| 1999 | 2 |
| 2000 | 67 |
| 2001 | 155 |
| 2002 | 229 |
| 2003 | 337 |
| 2004 | 917 |
| 2005 | 2046 |
| 2006 | 3106 |
| 2007 | 5061 |
| 2008 | 7666 |
| 2009 | 14485 |
| 2010 | 34402 |
| 2011 | 83295 |
| 2012 | 203368 |
| 2013 | 560246 |
| 2014 | 918359 |
| 2015 | 1455689 |
| 2016 | 1680866 |
| 2017 | 1746179 |
| 2018 | 1940153 |
| 2019 | 2871751 |
| 2020 | 2868952 |
| 2021 | 2846341 |
| 2022 | 2354556 |
| 2023 | 978155 |

### Estrellas

| rating | count |
| --- | --- |
| 1.0 | 2766235 |
| 2.0 | 1237003 |
| 3.0 | 1526373 |
| 4.0 | 2419465 |
| 5.0 | 12627308 |

### Compras verificadas

| verified_purchase | count |
| --- | --- |
| False | 1074696 |
| True | 19501688 |

### Tipos accesorio

| tipo_producto | count |
| --- | --- |
| funda | 9466741 |
| mica | 3710321 |
| soporte | 1831757 |
| cargador | 1727604 |
| otro | 1579460 |
| smartwatch | 856308 |
| cable | 652423 |
| power_bank | 435862 |
| audifonos | 262868 |
| bocina | 43435 |
| memoria | 9605 |

### Top productos

| parent_asin | producto | count |
| --- | --- | --- |
| B01415QHYW | amFilm Screen Protector 4.7“ for Apple iPhone 8, iPhone 7, iPhone 6S and iPhone 6, Tempered Glass 4.7“, 2 Pack | 42771 |
| B07P9S6R9Y | Yootech Wireless Charger,10W Max Fast Wireless Charging Pad Compatible with iPhone 14/14 Plus/14 Pro/14 Pro Max/13/13 Mini/SE 2022/12/11/X/8,Samsung Galaxy S22/S21/S20,AirPods Pro 2(No AC Adapter) | 29029 |
| B073R68TSH | Beam Electronics Car Phone Holder Mount, Phone Car Air Vent Mount Holder Cradle Compatible for iPhone 12 11 Pro Max XS XS XR X 8+ 7+ SE 6s 6+ 5s 4 Samsung Galaxy S4-S10 LG Nexus Nokia | 25390 |
| B01ITNRGFG | JOTO Universal Waterproof Phone Pouch Cellphone Dry Bag Case Compatible with iPhone 14 13 12 11 Pro Max Mini Xs XR X 8 7 6S Plus SE, Galaxy S21 S20 S10 Plus Note 10+ 9, Pixel 4 XL up to 7" -Green | 25218 |
| B07H2V5YLH | Ailun Glass Screen Protector Compatible for iPhone 11/XR,6.1 Inch 3 Pack Tempered Glass | 24529 |
| B09YLZXLWN | [2 Pack] Julk 49mm Case Compatible for 2022 New Apple Watch Ultra Screen Protector, [Full Coverage] HD TPU Ultra-Thin Protective Cover for iWatch, Transparent | 22507 |
| B01LXZDPDR | Ailun Screen Protector Compatible for iPhone 8 plus,7 Plus,6s Plus,6 Plus, 5.5 Inch 3Pack Case Friendly Tempered Glass | 22356 |
| B07HRN9J19 | Mkeke Compatible with iPhone 11 Screen Protector for iPhone XR Screen Protector, Tempered Glass Film for Apple iPhone 11 and iPhone XR, 3-Pack Clear | 22025 |
| B00PGJWYJ0 | WixGear Universal Air Vent Magnetic Phone Car Mount Holder with Fast Swift-Snap Technology for Smartphones and Mini Tablets, Black 1 Pack | 20437 |
| B0BYS7ZYJ1 | Lamicall Cell Phone Stand, Desk Phone Holder Cradle, Compatible with Phone 13 12 Mini 11 Pro Xs Max XR X 8 7 6 Plus SE, Smartphones Dock, Office Desktop Accessories - Green | 18246 |

### Top marcas

| marca_tienda | count |
| --- | --- |
| Spigen | 604701 |
| OtterBox | 487437 |
| Anker | 284900 |
| JETech | 256970 |
| SAMSUNG | 256164 |
| Ailun | 188572 |
| Supershieldz | 178417 |
| SUPCASE | 162414 |
| amFilm | 154631 |
| LK | 152884 |

### Tamano canastas

| n_tipos | count |
| --- | --- |
| 1 | 8007343 |
| 2 | 1938531 |
| 3 | 489029 |
| 4 | 128269 |
| 5 | 33295 |
| 6 | 7594 |
| 7 | 1379 |
| 8 | 163 |
| 9 | 9 |

Benchmark de lectura sobre JSONL y Bronze completos (tres repeticiones por formato): reseñas 12.680 s frente a 3.041 s (4.17×); metadatos 3.124 s frente a 0.837 s (3.73×). Fuente: `outputs/eda/almacenamiento.csv` en main.

## Modelo FP-Growth y métricas

Se ajusta FP-Growth con usuarios de entrenamiento (~80%) y se valida sobre usuarios distintos (~20%), mediante hash determinista. Configuración principal fijada antes de usar prueba: minSupport=0.005 y minConfidence=0.2. Se prueban nueve combinaciones sin seleccionar con test. Soporte=N(A∩B)/N; confianza=N(A∩B)/N(A); línea base=N(B)/N; lift=confianza/línea base.

En prueba (usuarios con 2+ tipos), P(funda | cargador) = 70.48%, frente a P(funda) = 82.31%; lift = 0.856. Se observaron 99786 usuarios con ambos tipos de 141572 con cargador. Regla aceptada por FP-Growth: True.

| split | poblacion | n | n_antecedente | n_ambos | soporte | confianza | prob_base | lift |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| train | 2+ tipos | 2077978 | 564967 | 397266 | 19.12% | 70.32% | 82.24% | 0.855 |
| test | 2+ tipos | 520291 | 141572 | 99786 | 19.18% | 70.48% | 82.31% | 0.856 |
| test | 1+ tipos | 2122937 | 286710 | 99786 | 4.70% | 34.80% | 60.06% | 0.579 |

| minSupport | minConfidence | itemsets | reglas | regla_objetivo |
| --- | --- | --- | --- | --- |
| 0.001 | 0.1 | 152 | 376 | True |
| 0.001 | 0.2 | 152 | 289 | True |
| 0.001 | 0.4 | 152 | 147 | True |
| 0.005 | 0.1 | 74 | 146 | True |
| 0.005 | 0.2 | 74 | 108 | True |
| 0.005 | 0.4 | 74 | 48 | True |
| 0.01 | 0.1 | 51 | 91 | True |
| 0.01 | 0.2 | 51 | 67 | True |
| 0.01 | 0.4 | 51 | 29 | True |

| antecedente | consecuente | soporte | confianza | lift | confianza_test | lift_test |
| --- | --- | --- | --- | --- | --- | --- |
| cable + funda + soporte | cargador | 0.007245505005346544 | 0.37417366668323476 | 1.3762302002543418 | 0.36598599191082176 | 1.345034453968817 |
| funda + mica + power_bank | cargador | 0.005654535322318138 | 0.3390661972643851 | 1.247103102409614 | 0.3376999768142824 | 1.2410805712759572 |
| cable + cargador + funda | soporte | 0.007245505005346544 | 0.3369589543887919 | 1.175979184402949 | 0.3373033912173834 | 1.1775562537399762 |
| cable + funda + mica | cargador | 0.011079520572402595 | 0.3195375497911202 | 1.1752757216613579 | 0.3196006363486752 | 1.1745637180126618 |
| cable + soporte | cargador | 0.009117517124820378 | 0.3134212311204486 | 1.1527795835884354 | 0.30786369593709045 | 1.1314293096290562 |
| power_bank + soporte | cargador | 0.005379748967505912 | 0.3063495108382889 | 1.1267694287148202 | 0.29877524709926945 | 1.0980283678165599 |
| cargador + funda + smartwatch | soporte | 0.00582585571165816 | 0.31300255966078033 | 1.0923719047430758 | 0.31346716854872436 | 1.094341872266626 |
| funda + smartwatch + soporte | cargador | 0.00582585571165816 | 0.295621596542209 | 1.087311602163642 | 0.29447009134662605 | 1.0822064977313834 |
| power_bank | cargador | 0.020874619461803735 | 0.2863905559847089 | 1.0533593550490443 | 0.28731794521268206 | 1.0559216584681403 |
| funda + mica + power_bank | soporte | 0.005007752728854685 | 0.30028279563686733 | 1.0479802139219436 | 0.30663111523301645 | 1.0704765998074357 |

## Conclusión del modelo

No se observa asociación positiva frente a la línea base. El resultado está condicionado a la población analizada y no prueba causalidad.

## Visualizaciones

![compras_verificadas](../outputs/graficas/compras_verificadas.png)

![estrellas](../outputs/graficas/estrellas.png)

![experimentos](../outputs/graficas/experimentos.png)

![lift](../outputs/graficas/lift.png)

![probabilidad](../outputs/graficas/probabilidad.png)

![resenas_anio](../outputs/graficas/resenas_anio.png)

![tamano_canastas](../outputs/graficas/tamano_canastas.png)

![tipos_accesorio](../outputs/graficas/tipos_accesorio.png)

![top_marcas](../outputs/graficas/top_marcas.png)

![top_productos](../outputs/graficas/top_productos.png)

## Conclusiones y trabajo futuro

El formato Parquet reduce el volumen almacenado respecto de JSONL en los resultados de ingesta disponibles. La comparación medida respalda una aceleración de 4.17× y 3.73× para los agregados evaluados, no para cualquier consulta. Las reseñas no equivalen a pedidos; el tipo se asigna mediante palabras clave y se excluyen tipos no reconocidos. La selección de canastas con 2+ tipos puede sesgar las probabilidades. Como mejora, analizar ventanas temporales, comprobar la clasificación con revisión manual y validar en un periodo posterior.

## Repositorio y reproducción

Código: `src/04_eda.py`, `src/05_modelo.py`, `src/graficas.py`, `notebooks/eda.ipynb`. Ver `README.md` y los documentos por etapa. El dashboard y la integración de resultados fueron realizados por Josué; Kevin realizó las pruebas de rendimiento.
