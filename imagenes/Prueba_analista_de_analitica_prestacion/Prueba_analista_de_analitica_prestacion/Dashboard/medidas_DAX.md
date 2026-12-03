# Medidas DAX — Dashboard de priorización de hospitalización

**Modelo de datos simple (1 tabla de hechos + 2 tablas auxiliares):**

| Tabla | Origen | Relación |
|---|---|---|
| `scoring` | `datos_powerbi/scoring_hospitalizacion.csv` (424.110 filas) | tabla de hechos |
| `metricas_modelos` | `datos_powerbi/metricas_modelos.csv` | independiente (calidad del modelo) |
| `Capacidad` | Tabla calculada (what-if) | independiente (parámetro) |
| `Curva` | Tabla calculada | independiente (eje del gráfico) |

> Tipos: `ranking` entero, `probabilidad_hospitalizacion` decimal, `ind_hospitaliza_real` entero. Ordenar `nivel_riesgo` con una columna auxiliar Alto=1, Medio=2, Bajo=3.

## 1. Tablas calculadas

```DAX
Capacidad = GENERATESERIES(1, 50, 0.5)          -- % de la población intervenida (parámetro what-if)
Curva     = GENERATESERIES(1, 50, 1)            -- eje X del gráfico capacidad vs resultados
```
Para `Capacidad`: Modelado → *Nuevo parámetro* → Rango numérico (1–50, incremento 0,5, valor por defecto **10**), con segmentador. Esto crea la medida `Capacidad Value`.

## 2. Medidas base

```DAX
Poblacion evaluada = COUNTROWS(scoring)

Hospitalizaciones reales = SUM(scoring[ind_hospitaliza_real])

Tasa base = DIVIDE([Hospitalizaciones reales], [Poblacion evaluada])

Capacidad pct = [Capacidad Value]    -- parámetro (por defecto 10)

Personas priorizadas =
VAR n = ROUND([Poblacion evaluada] * [Capacidad pct] / 100, 0)
RETURN COUNTROWS(FILTER(scoring, scoring[ranking] <= n))

Umbral probabilidad =
VAR n = ROUND([Poblacion evaluada] * [Capacidad pct] / 100, 0)
RETURN MINX(FILTER(scoring, scoring[ranking] <= n), scoring[probabilidad_hospitalizacion])
```

## 3. Resultados esperados según capacidad (VP / FP / FN)

```DAX
VP (hospitalizados priorizados) =
VAR n = ROUND([Poblacion evaluada] * [Capacidad pct] / 100, 0)
RETURN CALCULATE(SUM(scoring[ind_hospitaliza_real]), scoring[ranking] <= n)

FP (priorizados que no se hospitalizan) = [Personas priorizadas] - [VP (hospitalizados priorizados)]

FN (hospitalizaciones no priorizadas) = [Hospitalizaciones reales] - [VP (hospitalizados priorizados)]

Precision = DIVIDE([VP (hospitalizados priorizados)], [Personas priorizadas])

Recall = DIVIDE([VP (hospitalizados priorizados)], [Hospitalizaciones reales])

Lift = DIVIDE([Precision], [Tasa base])
```

## 4. Eje de capacidad (curva) — se usan en el gráfico de líneas con `Curva[Curva]` en el eje X

```DAX
Precision @k =
VAR k = SELECTEDVALUE(Curva[Curva])
VAR n = ROUND([Poblacion evaluada] * k / 100, 0)
VAR vp = CALCULATE(SUM(scoring[ind_hospitaliza_real]), scoring[ranking] <= n, ALL(scoring))
RETURN DIVIDE(vp, n)

Recall @k =
VAR k = SELECTEDVALUE(Curva[Curva])
VAR n = ROUND(CALCULATE(COUNTROWS(scoring), ALL(scoring)) * k / 100, 0)
VAR vp = CALCULATE(SUM(scoring[ind_hospitaliza_real]), scoring[ranking] <= n, ALL(scoring))
RETURN DIVIDE(vp, CALCULATE(SUM(scoring[ind_hospitaliza_real]), ALL(scoring)))
```

## 5. Distribución de riesgo y segmento de mayor riesgo

```DAX
Personas nivel = COUNTROWS(scoring)                             -- usar con scoring[nivel_riesgo] en la leyenda
Probabilidad media = AVERAGE(scoring[probabilidad_hospitalizacion])
Tasa real = DIVIDE(SUM(scoring[ind_hospitaliza_real]), COUNTROWS(scoring))
% Alto = DIVIDE(CALCULATE(COUNTROWS(scoring), scoring[nivel_riesgo] = "Alto"), COUNTROWS(scoring))

Segmento mayor riesgo =                                          -- grupo_edad con mayor probabilidad media
VAR t = ADDCOLUMNS(VALUES(scoring[grupo_edad]), "@p", [Probabilidad media])
RETURN MAXX(TOPN(1, t, [@p], DESC), scoring[grupo_edad])
```

## 6. Calidad del modelo (tabla `metricas_modelos`, columnas ya aplanadas)

```DAX
AUC prueba   = CALCULATE(MAX(metricas_modelos[AUC]),   metricas_modelos[modelo] = "LightGBM", metricas_modelos[conjunto] = "Prueba (hold-out)")
PR-AUC prueba = CALCULATE(MAX(metricas_modelos[PR-AUC]), metricas_modelos[modelo] = "LightGBM", metricas_modelos[conjunto] = "Prueba (hold-out)")
```
> Si `metricas_modelos.csv` se carga con encabezado doble (CV / Prueba), usar la versión larga `metricas_modelos_larga.csv`, incluida en esta carpeta.

## 7. Textos para la ayuda contextual / cuadro de texto
Ver `especificacion_pagina.md` (3 hallazgos, 3 acciones, 2 limitaciones).
