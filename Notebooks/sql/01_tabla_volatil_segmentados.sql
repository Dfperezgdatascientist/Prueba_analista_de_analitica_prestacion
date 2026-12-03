-- =====================================================================
-- Prueba técnica - Analista de Analítica | Bloque A.2 (SQL obligatorio)
-- Motor: DuckDB (sintaxis ANSI; la tabla volátil equivale a VOLATILE TABLE de Teradata)
-- Fuente: Data/raw/Poblacion_activa.csv  (se registra como vista "poblacion_activa")
-- =====================================================================

-- 0) Carga de la fuente -------------------------------------------------
CREATE OR REPLACE VIEW poblacion_activa AS
SELECT * FROM read_csv('Data/raw/Poblacion_activa.csv');

-- 1) Tabla volátil (temporal, vive solo en la sesión) ------------------
-- Afiliados de ciudad2, ciudad3 y ciudad4, edad >= 40 y con al menos una
-- de: hipertensión, diabetes, obesidad, enfermedad cardiovascular.
CREATE OR REPLACE TEMPORARY TABLE vt_segmentados AS
SELECT
    id,
    ciudad,
    edad,
    ind_hipertension,
    ind_diabetes,
    ind_obesidad,
    ind_cardiovascular,
    (ind_hipertension + ind_diabetes + ind_obesidad + ind_cardiovascular) AS cantidad_condiciones
FROM poblacion_activa
WHERE ciudad IN ('ciudad2', 'ciudad3', 'ciudad4')
  AND edad >= 40
  AND (ind_hipertension = 1 OR ind_diabetes = 1
       OR ind_obesidad = 1 OR ind_cardiovascular = 1);

-- 2) Cruce con la tabla original + tasa de inasistencia -----------------
-- tasa_inasistencia = inasistencias_total / asignacion_total
-- Si asignacion_total = 0 la tasa no está definida -> NULL (NULLIF evita división por cero).
-- Resultado exportado a Excel (Doc/Analisis_Excel_segmentados.xlsx).
SELECT
    p.id,
    p.ciudad,
    p.genero,
    p.edad,
    v.cantidad_condiciones,
    p.cant_urg_year_anter,
    p.cant_hospi,
    p.inasistencias_total,
    p.asignacion_total,
    p.costo_total_pagado_prev_year,
    p.ind_hospitaliza,
    CAST(p.inasistencias_total AS DOUBLE) / NULLIF(p.asignacion_total, 0) AS tasa_inasistencia
FROM poblacion_activa p
INNER JOIN vt_segmentados v ON v.id = p.id
ORDER BY p.id;

-- 3) Controles básicos de calidad ---------------------------------------
-- 3.1 Conteo de la fuente y unicidad del id
SELECT COUNT(*) AS filas, COUNT(DISTINCT id) AS ids_unicos, COUNT(*) - COUNT(DISTINCT id) AS ids_duplicados
FROM poblacion_activa;

-- 3.2 La tabla volátil no pierde ni duplica filas en el cruce (debe dar 0)
SELECT (SELECT COUNT(*) FROM vt_segmentados) -
       (SELECT COUNT(*) FROM poblacion_activa p JOIN vt_segmentados v ON v.id = p.id) AS diferencia_cruce;

-- 3.3 Reglas de consistencia sobre el segmento
SELECT
    COUNT(*)                                              AS afiliados_segmento,
    SUM(CASE WHEN p.asignacion_total = 0 THEN 1 ELSE 0 END)                    AS sin_asignacion_tasa_nula,
    SUM(CASE WHEN p.inasistencias_total > p.asignacion_total THEN 1 ELSE 0 END) AS inasist_mayor_asignacion,
    SUM(CASE WHEN v.cantidad_condiciones NOT BETWEEN 1 AND 4 THEN 1 ELSE 0 END) AS condiciones_fuera_rango,
    SUM(CASE WHEN p.ind_hospitaliza IS NULL THEN 1 ELSE 0 END)                  AS objetivo_nulo,
    SUM(CASE WHEN p.edad < 40 THEN 1 ELSE 0 END)                                AS edad_menor_40,
    SUM(CASE WHEN p.ciudad NOT IN ('ciudad2','ciudad3','ciudad4') THEN 1 ELSE 0 END) AS ciudad_fuera_filtro
FROM poblacion_activa p JOIN vt_segmentados v ON v.id = p.id;

-- 3.4 Indicadores del segmento por ciudad (insumo de la tabla dinámica)
SELECT
    p.ciudad,
    COUNT(*)                                   AS afiliados,
    SUM(p.ind_hospitaliza)                     AS hospitalizados,
    ROUND(AVG(p.ind_hospitaliza) * 100, 2)     AS tasa_hospitalizacion_pct
FROM poblacion_activa p JOIN vt_segmentados v ON v.id = p.id
GROUP BY p.ciudad
ORDER BY p.ciudad;
