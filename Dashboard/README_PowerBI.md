# Dashboard (Power BI) — kit de construcción

> **Estado honesto:** este paquete se generó en un entorno Linux. Power BI Desktop es solo para Windows y el `.pbix` es un binario propietario, así que **el `.pbix` no está incluido**. Aquí está todo para armarlo en ~15 min sin ambigüedad, y una **maqueta con los datos reales** (`Preview_pagina_ejecutiva.png`).
> Al guardarlo, el `.pbix` debe quedar en esta carpeta (`Dashboard/Prueba_hospitalizacion.pbix`).

## Contenido
| Archivo | Para qué |
|---|---|
| `Preview_pagina_ejecutiva.png` | Maqueta de la página final (datos reales) |
| `consultas_PowerQuery.m` | Carga de las 4 tablas con un parámetro `RutaRepo` (sin rutas rotas) |
| `medidas_DAX.dax` | Todas las medidas (población, priorizados, TP/FP/FN, precisión, recall, lift, calidad, segmento de mayor riesgo) |
| `tema_tablero.json` | Tema de colores/tipografía (Ver > Temas > Examinar) |
| `valores_control_DAX.json` | Cifras que **deben** mostrar las medidas con capacidad = 5 % (para verificar el .pbix) |

## Modelo de datos (simple)
`Scoring` (424.110 filas, 1 por afiliado) · `Curva_Capacidad` (30 filas) · `Metricas_Modelo` · `Segmentos_Riesgo` · parámetro `Capacidad` (1–30 %).
No requieren relaciones: las medidas usan `SELECTEDVALUE` / `LOOKUPVALUE`. Los datos no contienen datos personales (`id` seudonimizado).

## Pasos
1. Abrir Power BI Desktop → *Administrar parámetros* → `RutaRepo` (texto) = ruta local del repo.
2. Crear las 4 consultas pegando `consultas_PowerQuery.m` → *Cerrar y aplicar*.
3. *Modelado → Nuevo parámetro → Rango numérico*: nombre `Capacidad`, mín 1, máx 30, incremento 1, valor por defecto 5 (marcar "Agregar segmentación").
4. Pegar las medidas de `medidas_DAX.dax` (en una tabla de medidas vacía `_Medidas`).
5. En `Scoring`: ordenar `nivel_riesgo` por la columna/medida de orden (Alto > Medio > Bajo).
6. Aplicar el tema y construir la página (abajo). Tamaño de página 16:9.
7. Verificar contra `valores_control_DAX.json` (capacidad = 5 %: 21.206 priorizados, 9.148 aciertos, precisión ≈ 43,1 %, recall ≈ 23,9 %).

## Página única — máximo 5 visualizaciones
| # | Visual | Campos | Requisito que cubre |
|---|---|---|---|
| ① | **Tarjeta de varias filas** | `Poblacion evaluada`, `Personas priorizadas`, `Calidad del modelo (texto)`, `Precision top-k`, `Recall top-k` | Población evaluada · personas priorizadas · **indicador de calidad del modelo** |
| ② | **Columnas agrupadas** | Eje `nivel_riesgo` (ordenado); valores `Personas`; tooltip `Tasa real hospitalizacion`, `Probabilidad media`, `% de la poblacion` | **Distribución de riesgo** |
| ③ | **Barras** (Top N = 6 por `prob_media`, filtro `personas ≥ 1000` en el panel de filtros) | `Segmentos_Riesgo[variable]` & `[valor]`; `prob_media` | **Segmento de mayor riesgo** |
| ④ | **Gráfico de líneas** | Eje `Curva_Capacidad[capacidad_pct]`; valores `precision`, `recall`; línea de referencia en la capacidad seleccionada; título dinámico = `Titulo capacidad`; tooltip `Umbral de probabilidad`, `Falsos positivos FP`, `Falsos negativos FN`, `Lift vs azar` | **Relación capacidad ↔ umbral ↔ resultados esperados** |
| ⑤ | **Segmentación del parámetro** `Capacidad` | — | Simulación de la capacidad (único filtro: solo está porque aporta a la decisión) |

Más **dos cuadros de texto** (no son visualizaciones de datos):
- **Hallazgos y acciones** (3 + 3) — texto en `Preview_pagina_ejecutiva.png` y en el README principal.
- **Limitaciones (2)** en el pie, o como *tooltip* de página.

Buenas prácticas aplicadas: sin segmentaciones decorativas, un único parámetro; colores consistentes (rojo = riesgo alto); títulos que dicen la conclusión; rango de eje fijo en la curva.

## Alertas a mostrar al usuario del tablero
- Las probabilidades de `Scoring` son **fuera de muestra** (OOF/test), no «entrenadas sobre sí mismas».
- `ind_hospitaliza_real` solo existe para medir calidad en este histórico; en producción se alimentaría al cierre de cada mes.
- Las **gestantes** (`ind_gestante = 1`) se hospitalizan por parto (≈ 76 %) y se marcan para derivar a la ruta materno-perinatal.
