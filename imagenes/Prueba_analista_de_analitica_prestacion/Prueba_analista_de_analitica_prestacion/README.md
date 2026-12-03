# Prueba técnica · Analista de Analítica — Probabilidad de hospitalización

Solución para priorizar afiliados con mayor probabilidad de hospitalizarse, dada una capacidad de intervención mensual limitada.

## Resultado en una mirada
| | |
|---|---|
| Población evaluada | 424.110 afiliados activos (prevalencia de hospitalización 9,04 %) |
| Modelo final | **LightGBM** (challenger: **Regresión logística**, interpretable) |
| Calidad (hold-out 20 %) | AUC **0,756** · PR-AUC **0,298** · Lift@10 % **3,37x** (CV: AUC 0,758 → sin sobreajuste) |
| Operación (top-10 % = 42.411 personas, ≈ 3.500/mes) | umbral prob. ≥ 0,194 · precisión 30 % · recall 33 % · FP 29.588 · FN 25.500 |
| Calibración | probabilidad media del segmento Alto 30,3 % vs. tasa real 30,2 % |

## Estructura del paquete
```
Dashboard/   maqueta (png), medidas DAX, tema, especificación de la página y datos_powerbi/  (el .pbix se arma con estos insumos)
Data/        fuente (parquet/csv), resultado SQL, Excel con tablas dinámicas, scoring (.parquet), métricas, decisiones de fuga
Doc/         enunciado de la prueba (PDF)
imagenes/    figuras de EDA, modelos, fuga, importancia, SHAP y maqueta del dashboard
Notebooks/   Notebook_modelo_hospitalizacion.ipynb · 01_SQL_tabla_volatil_y_cruce.sql · ejecutar_sql.py · build_excel.py
```
Mapa contra el paquete pedido: (1) Power BI → `Dashboard/` · (2) Notebook → `Notebooks/Notebook_modelo_hospitalizacion.ipynb` · (3) SQL + Excel → `Notebooks/01_SQL…sql` y `Data/Analisis_SQL_Excel.xlsx` · (4) Scoring → `Data/scoring_hospitalizacion.parquet` · (5) README.

## Cómo reproducir (orden)
```bash
pip install -r requirements.txt
python Notebooks/ejecutar_sql.py          # tabla volátil + cruce + controles -> Data/resultado_sql_segmentados.csv
python Notebooks/build_excel.py           # Excel con tablas dinámicas (fórmulas vivas) y gráfico
jupyter nbconvert --to notebook --execute --inplace Notebooks/Notebook_modelo_hospitalizacion.ipynb   # ~7 min en 1 CPU
```
Todo se ejecuta desde la raíz del repo; semilla global **42** (partición, modelos, muestras de SHAP/permutación). El notebook usa `Data/Poblacion_activa.parquet` (idéntico al CSV).

## Fuentes y datos
`Data/Poblacion_activa.parquet|csv` (424.110 filas × 103 columnas, 1 fila por `id`). **Privacidad:** la fuente está en `.gitignore`; el scoring contiene solo `id` seudónimo, probabilidad, nivel, predicción, periodo y segmentación no sensible (ciudad, género, rango de edad, ingreso, n.º de condiciones). Las visuales de Power BI no deben mostrar `id`.

## Decisiones clave
- **SQL (A.2):** tabla volátil (`CREATE TEMPORARY TABLE` en DuckDB; equivalente `CREATE VOLATILE TABLE … ON COMMIT PRESERVE ROWS` en Teradata) con ciudades 2-4, edad ≥ 40 y ≥ 1 condición → **43.119** afiliados; cruce con la tabla original; `tasa_inasistencia` con `NULLIF` (1.874 sin citas); 6 controles de calidad (id único, cruce sin pérdida de filas, etc.).
- **Excel (A.3):** pivotes por ciudad y por grupo de inasistencia (Baja ≤ 15 %, Media 15–35 %, Alta > 35 %, cortes editables y documentados en la hoja `Criterios`). **Respuesta:** la tasa de hospitalización es casi igual en Alta (15,1 %) y Baja (14,9 %); Media (19,0 %) es la más alta porque concentra más citas. Mayor inasistencia **no** implica mayor hospitalización.
- **Fuga (A.5):** excluidas `hospitaliza_year` (copia del objetivo), `costo_total_pagado_year` (incluye el costo del evento; AUC sube a 0,93) y, por precaución, `asignacion_*`/`inasistencias_*` y exámenes (periodo ambiguo). Detalle y experimento de sensibilidad en el notebook (secciones 3-4) y `Data/riesgo_de_fuga_decisiones.csv`, `Data/sensibilidad_fuga.csv`.
- **Partición (B.1):** hold-out estratificado 80/20 + CV de 3 pliegues. **No hay fecha** → no hay validación temporal.
- **Scoring (B.4):** probabilidades **fuera de muestra** para toda la población (validación cruzada de 5 pliegues con el modelo final): nadie es puntuado por un modelo que lo vio. Niveles: **Alto** = top 10 % (priorizados), **Medio** = 10–30 %, **Bajo** = resto. `periodo` es un valor único porque la fuente no trae fecha.

## Supuestos
1. Capacidad de intervención ≈ 3.500 personas/mes ≈ 10 % de la población activa al año (parametrizable; la curva 1–50 % está en `Data/curva_capacidad.csv` y en el what-if de Power BI).
2. `costo_total_pagado_prev_year`, `cant_urg_year_anter`, `cant_hospi*` y las marcas/condiciones son anteriores al evento (a confirmar con el dueño del dato).
3. `ind_hospitaliza` es el evento del periodo a predecir.

## Limitaciones y cómo resolverlas
1. **Sin fecha** → partición aleatoria potencialmente optimista. *Resolver:* construir variables con fecha de corte y validar *walk-forward*.
2. **Periodo de varias variables ambiguo** (asignación/inasistencia, exámenes) → excluidas; con ellas el AUC sería 0,79 pero con riesgo de causalidad inversa. *Resolver:* confirmar el diccionario con el dueño del dato.
3. **Dependencia del costo del año previo** (AUC 0,735 sin ella): confirmar que su ventana termina antes de la ventana de predicción.
4. **Capacidad y costos FP/FN supuestos / inexistentes.** *Resolver:* optimizar el top-k por costo-beneficio con datos reales.
5. **El modelo predice riesgo, no efecto de la intervención.** *Resolver:* grupo de control aleatorio.
6. **`.pbix` no incluido:** se entrega todo para generarlo en Power BI Desktop (ver `Dashboard/especificacion_pagina.md`). Las tablas "dinámicas" del Excel son tablas con `COUNTIFS/SUMIFS` sobre la tabla `tblAfiliados` (se recalculan al cambiar los cortes); para una PivotTable nativa: seleccionar la tabla → Insertar → Tabla dinámica.

## Sección C — Conocimientos complementarios (respuestas 1-6)
| # | Resp. | Justificación (≤ 100 palabras) |
|---|---|---|
| 1 | **D** | La IA generativa puede inventar o completar con supuestos propios. Se deben dar métricas y hallazgos completos (también los desfavorables), pedir que se limite a la información suministrada y contrastar el resultado con la fuente original antes de difundirlo. Así se reducen alucinaciones y sesgos de selección (C) y se evita que la herramienta "complete" datos (B). |
| 2 | **B** | Los procedimientos de los 7 días posteriores no existen al momento de autorizar la consulta: es fuga de información. Un AUC de 0,96 y la máxima importancia son síntomas de ello. Conservarla, regularizarla o depender de una partición aleatoria no resuelve el problema; debe eliminarse y reevaluar el modelo con variables disponibles en el momento de predicción. |
| 3 | **C** | Al contactar a los de mayor score se interviene sobre el resultado: el menor abandono puede ser efecto de la intervención y no un fallo del modelo. Hay que separar riesgo estimado, efecto de la intervención y desempeño (p. ej., grupo de control aleatorio o evaluación previa al contacto). No hay evidencia de pérdida de capacidad predictiva ni de fuga. |
| 4 | **C** | El requisito es reaccionar a un evento: se usa un flujo **automatizado** (desencadenador "cuando se crea un archivo en SharePoint"), no uno programado que sondee la carpeta. Primero se validan condiciones (tipo, nombre, estructura) y solo entonces se ejecutan las acciones; ejecutar antes de validar (B) puede procesar archivos inválidos. |
| 5 | **C** | La ausencia no es aleatoria (depende del tipo de trabajador y se asocia con el incumplimiento), así que eliminar registros (A), imputar la media (B) o borrar la variable (D) sesgaría o perdería información. Primero se analiza el mecanismo de ausencia; luego se añade un indicador de faltante y una imputación validada (p. ej., por segmento) comparando desempeño. |
| 6 | **B** | Si los asesores aplican lo aprendido del tratamiento a clientes de control, hay **contaminación (spillover)**: se viola el supuesto de independencia/SUTVA y el efecto medido se subestima. Se mitiga aleatorizando por asesor o por conglomerado y limitando el acceso a las recomendaciones. Overfitting, desbalance y normalización no son el riesgo principal. |

> Nota: el enunciado habla de "diez conocimientos" y "respuestas 1-5", pero la sección C trae **seis** preguntas; se respondieron las seis.
