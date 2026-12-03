<img src="./imagenes/sura.png" width="250" height="180" />

# Prueba técnica — Analista de Analitica prestación Sura
## Dirección de gestión de información y analítica - Prestación SURA Colombia


**Candidato:** Daniel Felipe Pérez Grajales . dfperezg@unal.edu.co<br>

**Fecha de entrega:** 02 de Diciembre de 2026

Solución para priorizar afiliados con mayor probabilidad de hospitalización (`ind_hospitaliza`) bajo una **capacidad mensual limitada**. Unidad de análisis: afiliado. Fuente: `Poblacion_activa.csv` (424.110 afiliados, 103 variables, `id` seudonimizado).

## 1.Resumen resultados

| | |
|---|---|
| **Modelo final (champion)** | XGBoost — ROC-AUC test **0,795** · PR-AUC **0,344** (azar 0,090) · Brier 0,0705 · CV 5-fold 0,792 ± 0,003 |
| **Challenger** | Random Forest (ROC-AUC 0,791 / PR-AUC 0,337); LightGBM empata con XGBoost (Δ PR-AUC = 0,0002); regresión logística (0,779 / 0,313) y su versión con WOE (0,778 / 0,302) como referencias interpretables |
| **Criterio operativo** | Top-k = **5 % de la población/mes = 21.206 personas** (umbral de probabilidad ≥ 0,285) |
| **Resultado del top-k** | 9.148 aciertos (precisión **43 %**, lift 4,8×) · 12.058 falsos positivos · 29.175 falsos negativos · recall **24 %** |
| **Niveles de riesgo** | Alto (top 5 %) · Medio (siguiente 15 %) · Bajo (80 %) |

**Tres hallazgos**
1. El riesgo es predecible **sin fuga**: ROC-AUC ≈ 0,80 (con las variables de fuga daría 1,00 y no serviría). Escenario estricto (solo variables previas): 0,757.
2. Con 5 % de capacidad se captura ≈ 1 de cada 4 hospitalizaciones con precisión de 43 %; ampliar a 10 % sube el recall a 37 % pero la precisión baja a 34 %.
3. El riesgo lo explican sobre todo **citas asignadas, costo previo y edad**. Las **gestantes** (0,3 % de la población) se hospitalizan en 76 % (parto, no prevenible) y ocupan 5,7 % de los cupos del top-5 %. La ciudad no discrimina y la inasistencia no es monótona (Media 19 % > Alta 15 % > Baja 14 %).

**Tres acciones**
1. Gestionar al top 5 % mensual; **derivar gestantes a la ruta materno-perinatal y reasignar cupos**; nivel Medio → acciones masivas de bajo costo.
2. **Grupo de control aleatorio** dentro del top-k para medir el efecto de la intervención (separar riesgo, intervención y desempeño del modelo).
3. **Cerrar brechas de datos**: fechas de corte/evento (validación *out-of-time*), ventana de `asignacion_total` (variable más influyente), definición de `valor_indice` y `*_mes`; reentrenar trimestralmente.

## 2. Estado de los entregables (sin maquillaje)

| # | Entregable pedido | Estado | Dónde |
|---|---|---|---|
| 1 | Power BI `.pbix` | (consultas M con parámetro de ruta, medidas DAX, tema, especificación de la página y maqueta con datos reales)  | `Dashboard/` |
| 2 | Notebook `.ipynb` | EDA, preparación, 4 modelos, evaluación, umbral, explicabilidad (3 notebooks, ejecutados de principio a fin) | `Notebooks/01…03` |
| 3 | SQL `.sql` + Excel `.xlsx` |Tabla volátil, cruce, tasa de inasistencia, controles de calidad · Excel con **tablas dinámicas nativas** y gráficos | `Notebooks/sql/`, `Data/processed/Analisis_Excel_segmentados.xlsx` |
| 4 | Scoring `.csv`/`.parquet` |Probabilidad, nivel, predicción, periodo y segmentación; sin datos sensibles | `Data/scoring/` |
| 5 | README |Este archivo (incluye respuestas 1-6) | raíz |

Notas de transparencia:
- Las tablas dinámicas del Excel se crearon con **LibreOffice** (openpyxl no las soporta); en Excel se abren como tablas dinámicas normales (algunas etiquetas aparecen en inglés: "Sum - …", "Total Result"). Los gráficos están ligados al rango de cada tabla dinámica; si se prefiere un *PivotChart* de Excel puro, se inserta desde la tabla dinámica con un clic. Los valores se **verificaron contra pandas/SQL** (el notebook 01 lo comprueba con `assert`).
- No se pudo abrir el Excel ni el notebook en Microsoft Excel/Jupyter de escritorio; se validaron con openpyxl y `nbconvert --execute`.

## 3. Estructura del repositorio

```
Prueba_analista_de_analitica_prestacion/
├── README.md · requirements.txt · run_all.sh · .gitignore
├── Dashboard/        Kit Power BI: README_PowerBI.md, medidas_DAX.dax, consultas_PowerQuery.m, tema_tablero.json,
│                     valores_control_DAX.json, Preview_pagina_ejecutiva.png   (aquí debe guardarse el .pbix)
├── Data/
│   ├── raw/          Poblacion_activa.parquet (fuente, sin modificar)
│   ├── processed/    Analisis_Excel_segmentados.xlsx, Respuestas_seccion_C.md (resultado de la consulta SQL, tablas dinamicas)
│   └── scoring/      scoring_hospitalizacion.(csv|parquet) + curva_capacidad, metricas, segmentos, sensibilidad…
├── Doc/              Enunciado_Prueba_tecnica.pdf
├── imagenes/         Gráficos de EDA, modelos, curva de capacidad, SHAP, hallazgos Excel
└── Notebooks/
    ├── 01_SQL_EDA_Excel.ipynb          Bloque A (carga, SQL, Excel, EDA, fuga)
    ├── 02_Modelado_Evaluacion.ipynb    Bloque B (modelos, métricas, umbral, explicabilidad, scoring)
    ├── 03_Kit_PowerBI.ipynb            Bloque D (tablas del modelo BI, valores de control, maqueta)
    ├── sql/01_tabla_volatil_segmentados.sql
    └── utils/ prep.py (preparación compartida) · woe.py (WOE + binning) 
```

## 4. Cómo reproducir

El repositorio fija Python **3.11** en `.python-version`. Desde la raíz, instala esa versión si hace falta, crea el entorno virtual y carga las dependencias de `requirements.txt` con `uv`:

```powershell
uv python install 3.11
uv venv --python 3.11
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe --version
```

En Linux/macOS (o WSL), el comando de instalación equivalente es `uv pip install --python .venv/bin/python -r requirements.txt`. Activa el entorno antes de ejecutar los notebooks para que `python`, `pip` y `jupyter` apunten a `.venv`:

```powershell
.\.venv\Scripts\Activate.ps1
```

```bash
source .venv/bin/activate
./run_all.sh                             # ejecuta 01 → 02 → 03 (≈ 15-20 min con 2 CPU)
```

La creación de las tablas dinámicas del Excel requiere además LibreOffice (`soffice`) y su puente UNO oficial; consulta las notas de `requirements.txt` para configurar `SOFFICE_PATH` y `LIBREOFFICE_PYTHON` en Windows.
- Orden obligatorio: **01 → 02 → 03** (03 lee lo que escribe 02). Todo usa `SEED = 42` y rutas relativas a la raíz (los notebooks la detectan solos).
- No se usó muestra: se entrena y puntúa con las 424.110 filas.
- Para el tablero: ver `Dashboard/README_PowerBI.md`.

**Pesos de la evidencia (coinciden con el repositorio):** fuente `Poblacion_activa.parquet` 13,1 MB · `scoring_hospitalizacion.csv` 39,2 MB (424.110 filas × 21 columnas) · `.parquet` 8,4 MB · Excel 3,8 MB · segmento SQL 43.119 filas.

## 5. Decisiones técnicas clave

- **SQL (DuckDB):** `CREATE TEMPORARY TABLE vt_segmentados` (equivalente a tabla volátil), cruce `INNER JOIN` con la fuente y `tasa_inasistencia = inasistencias_total / NULLIF(asignacion_total, 0)`. 43.119 afiliados (10,2 %), tasa de hospitalización 15,8 %. Controles: unicidad de `id`, diferencia del cruce = 0, consistencias y verificación independiente en pandas.
- **Grupos de inasistencia (documentados en el Excel):** Baja < 10 % · Media 10 – < 30 % · Alta ≥ 30 % · *Sin asignación* aparte (tasa indefinida). Resultado: 13,9 % / 19,1 % / 15,5 % → **mayor inasistencia no implica mayor hospitalización de forma lineal** (relación en U invertida, confundida por el volumen de citas).
- **Fuga (ver Notebook 01 §A.5 y 02 §B.5):** se **excluyen** `hospitaliza_year` (idéntica al objetivo) y `costo_total_pagado_year` (consecuencia del evento: AUC 0,90). `*_mes` se excluyen por precaución (ventana sin fecha de corte; 2.385 filas con mes > año). Se **conservan con alerta** `cant_hospi*` (interpretadas como antecedentes), `valor_indice` y citas/exámenes anuales. **Sensibilidad medida:** con fuga AUC 1,00 · S2 principal 0,795 · sin `valor_indice` 0,794 · estricto 0,757.
- **Partición:** el archivo **no tiene fecha** → no es posible validación temporal. Partición estratificada (80 % desarrollo / 20 % test; desarrollo → 75 % train / 25 % validación), `random_state=42`. Selección con validación; test se mira una vez. Scoring con predicciones **fuera de muestra** (OOF 5-fold + test).
- **Modelos:** regresión logística, Random Forest, LightGBM, XGBoost + línea base por costo previo (ROC-AUC 0,734). Sin búsqueda exhaustiva de hiperparámetros (permitido); *early stopping* solo sobre validación. Sin *undersampling*/SMOTE: se preservan las probabilidades.
- **Métricas:** PR-AUC (selección, por el 9 % de positivos), ROC-AUC, Precision/Recall/Lift@5 %, Brier y calibración. No se usa *accuracy*.
- **Periodo:** la base no trae fecha; `periodo = 2026-12` es el periodo de puntuación (para seguimiento mensual), no de ocurrencia.

## 5b. Benchmark de modelos (train vs test)

Tabla completa con las 26 métricas pedidas (`train_/test_` accuracy, precision, recall, F1, F2, AUC, Gini, KS, métricas de matriz de confusión, `auc_gap`, `ks_gap`) para los 5 modelos (incluye LR + WOE) y la línea base: `Data/scoring/benchmark_modelos.csv` y `.xlsx` (también en el Notebook 02, sección B.5).
Train = desarrollo (80 %), Test = 20 % intocable. Las métricas de clasificación usan el umbral operativo del reto (top-5 % de las probabilidades de train de cada modelo, el mismo en train y test).

| Modelo | test_auc | test_gini | test_ks | test_f1 | test_f2 | auc_gap | ks_gap |
|---|---|---|---|---|---|---|---|
| Regresión logística | 0,779 | 0,558 | 0,411 | 0,294 | 0,250 | -0,003 | -0,009 |
| Regresión logística + WOE | 0,778 | 0,556 | 0,416 | 0,275 | 0,235 | -0,002 | -0,009 |
| Random Forest | 0,791 | 0,581 | 0,429 | 0,308 | 0,262 | 0,031 | 0,052 |
| LightGBM | 0,795 | 0,589 | 0,436 | 0,312 | 0,266 | 0,015 | 0,024 |
| **XGBoost (champion)** | **0,795** | **0,590** | **0,436** | **0,313** | **0,266** | 0,014 | 0,020 |
| Línea base (costo previo) | 0,734 | 0,469 | 0,350 | 0,218 | 0,186 | 0,000 | 0,005 |

Lectura: los gaps son pequeños (≤ 0,03 de AUC), así que no hay sobreajuste relevante; Random Forest es el que más se ajusta a train. El accuracy (≈ 0,90) es engañoso por el 9 % de positivos.

## 5c. Transformación WOE (Weight of Evidence) con binning

Implementada en `Notebooks/utils/woe.py` (transformador compatible con scikit-learn) y aplicada en el Notebook 02, sección **B.2b**.
- **Definición:** `WOE = ln(%hospitalizados del bin / %no hospitalizados del bin)` (positivo = más riesgo); `IV = Σ (%ev − %no_ev) · WOE`.
- **Binning:** binarias/categóricas (≤ 8 valores) un bin por valor; numéricas con 10 cuantiles iniciales, fusión de bins < 5 % y **WOE monótono**. Suavizado 0,5; faltantes en bin propio.
- **Sin fuga:** bins y WOE se ajustan **solo con train** (y con desarrollo en el modelo final), nunca con validación/test.
- **Selección:** IV ≥ 0,02 y poda de colinealidad (|corr| > 0,8): de 105 variables quedan 39 (44 con IV < 0,02; 22 colineales).
- **Resultado:** modelo «LR + WOE» (scorecard) con test AUC 0,778, equivalente a la regresión logística sin WOE (0,779) y por debajo de XGBoost (0,795): el binning no aporta más poder, pero entrega un modelo **auditable por bin**. Los modelos de árboles usan las variables originales (invariantes a transformaciones monótonas).
- **Hallazgo:** `asignacion_total` (IV 0,78) y `costo_total_pagado_prev_year` (IV 0,73) superan el umbral de 0,5 → **marcadas como sospechosas**; confirma la alerta de dependencia/ventana temporal descrita en las limitaciones.
- **Salidas:** `Data/scoring/woe_iv_variables.csv` (IV y estado por variable), `Data/scoring/woe_bins.csv` (bins, tasa y WOE) e `imagenes/woe_top_variables.png`.

## 6. Supuestos, fuentes y limitaciones

**Supuestos:** capacidad = 5 % mensual (parametrizable en el tablero y en `curva_capacidad.csv`); `cant_hospi*` son antecedentes; el archivo `.parquet` equivale al `.csv` mencionado en el enunciado; las variables anuales de citas/exámenes son previas al desenlace (se cuantifica el peor caso con el escenario S3).

**Fuentes:** únicamente `Poblacion_activa.parquet` y el diccionario del PDF. No se usó información externa.

**Limitaciones (y cómo resolverlas):**
1. Sin fecha ⇒ partición aleatoria, posible sobreestimación → obtener fecha del evento y repetir *out-of-time*.
2. Periodo de observación de citas/exámenes no documentado (`asignacion_total` es la variable más influyente) → confirmar con el dueño del dato; el escenario estricto da el piso (AUC 0,757, recall@5 % 21 %).
3. El objetivo no distingue hospitalizaciones prevenibles (p. ej. parto) → separar rutas (marca `ind_gestante`).
4. Sin datos de costo de intervención ni efectividad → el valor económico queda como supuesto; medir con grupo de control.
5. 17.576 filas son idénticas salvo `id` (perfiles sin actividad, 0 % hospitalizados): negativos fáciles que no se eliminaron.
6. `.pbix` no generado (ver §2).

**Privacidad y seguridad:** no se exponen datos personales; `id` es un consecutivo seudonimizado; el scoring solo lleva variables agregadas de segmentación. `genero`/`nivel_ingreso` se usan para segmentación y **auditoría de equidad** (el desempeño por segmento está en el Notebook 02 §B.7). Sin credenciales ni rutas absolutas en los entregables.

## 7. Respuestas Sección C (IA generativa y automatización)

| # | Resp. | Justificación breve |
|---|---|---|
| 1 | **D** | Métricas + hallazgos, limitar a lo suministrado y contrastar con la fuente evita alucinaciones y sesgo. |
| 2 | **B** | Usa información posterior a la consulta (fuga); AUC 0,96 es síntoma. Eliminarla y revalidar. |
| 3 | **C** | La intervención altera el resultado observado: separar riesgo, efecto de la intervención y desempeño. |
| 4 | **C** | Evento (archivo nuevo) ⇒ flujo automatizado; validar condiciones antes de ejecutar acciones. |
| 5 | **C** | Ausencia no aleatoria: analizar el mecanismo y usar indicador de faltante + imputación validada. |
| 6 | **B** | Contaminación entre grupos (viola independencia entre unidades). |

Justificaciones completas (≤ 100 palabras) en `Data/processed/Respuestas_seccion_C.md`. *(El PDF trae 6 preguntas aunque menciona "respuestas 1-5" y "diez conocimientos"; se respondieron las 6.)*
