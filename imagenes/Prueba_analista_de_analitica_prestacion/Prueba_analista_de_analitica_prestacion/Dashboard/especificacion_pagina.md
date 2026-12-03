# Especificación de la página de Power BI (una sola página, 5 visualizaciones)

> El `.pbix` es un binario propietario que solo se genera con Power BI Desktop. Esta carpeta trae todo lo necesario
> para construirlo en ~20 minutos: datos (`datos_powerbi/`), medidas (`medidas_DAX.md`), tema (`tema_sura.json`) y maqueta (`dashboard_maqueta.png`).

## Pasos
1. **Obtener datos → Texto/CSV:** `datos_powerbi/scoring_hospitalizacion.csv` (tabla `scoring`) y `metricas_modelos_larga.csv` (tabla `metricas_modelos`). Usar **rutas relativas** o parámetro de carpeta para que el `.pbix` no tenga rutas rotas.
2. **Ver → Temas → Examinar temas:** cargar `tema_sura.json`.
3. **Modelado → Nuevo parámetro → Rango numérico:** nombre `Capacidad`, 1 a 50, incremento 0,5, valor por defecto 10. Crear tabla `Curva = GENERATESERIES(1,50,1)`.
4. Pegar las medidas de `medidas_DAX.md` (tabla `scoring`).
5. Armar el lienzo 16:9 como la maqueta:

| # | Visual | Campos | Requisito que cubre |
|---|---|---|---|
| 1 | **Tarjeta de varias filas / KPI** | `Poblacion evaluada`, `Personas priorizadas`, `Recall`, `AUC prueba`, `PR-AUC prueba`, `Lift` | Población evaluada · personas priorizadas · indicador de calidad del modelo |
| 2 | **Columnas** | Eje `nivel_riesgo`, valores `Personas nivel`, tooltip `Tasa real` y `Probabilidad media` | Distribución de riesgo |
| 3 | **Barras horizontales** | Eje `grupo_edad`, valor `% Alto` (resaltar el máximo) | Segmento de mayor riesgo |
| 4 | **Líneas** | Eje `Curva[Curva]`, valores `Precision @k` y `Recall @k`; tooltip con `Umbral probabilidad`, `VP`, `FP`, `FN` para la capacidad elegida | Relación capacidad ↔ umbral ↔ resultados esperados |
| 5 | **Segmentador** | Parámetro `Capacidad` | Único filtro (aporta a la decisión) |

6. **Cuadro de texto** (no es visualización de datos) a la derecha con 3 hallazgos, 3 acciones y 2 limitaciones (texto abajo), o como *tooltip de página*.
7. Verificar: *Transformar datos → Configuración de origen* sin rutas absolutas; no incluir `id` en ninguna visual (evitar exponer datos individuales).

## Texto para el cuadro de texto
**Hallazgos**
1. Priorizar al 10 % con mayor probabilidad capta ~33 % de las hospitalizaciones con ~30 % de precisión (3,3x el promedio de 9 %).
2. El riesgo se asocia a costo del año previo, edad e historia clínica/uso de servicios; la ciudad no discrimina.
3. Mayor inasistencia no implica mayor hospitalización (efecto explicado en gran parte por el volumen de citas).

**Acciones**
1. Gestión anticipada del segmento Alto (~3.500 personas/mes) ordenado por ranking de probabilidad.
2. Ruta de seguimiento post-egreso para quienes tienen hospitalizaciones/urgencias previas.
3. Grupo de control aleatorio dentro del segmento Alto para medir el efecto real de la intervención y recalibrar trimestralmente.

**Limitaciones**
1. La fuente no tiene fecha: partición aleatoria (posible optimismo) y periodo único. Solución: corte mensual + validación walk-forward.
2. La capacidad (10 %) es un supuesto y no hay costos de FP/FN. Solución: parametrizar con la capacidad real y optimizar costo-beneficio.
