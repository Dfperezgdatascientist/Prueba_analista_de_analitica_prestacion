-- =====================================================================
-- PRUEBA TECNICA - ANALISTA DE ANALITICA | Bloque A.2 (SQL obligatorio)
-- Motor: DuckDB (ejecutable localmente). Ver nota Teradata al final.
-- Fuente: Data/Poblacion_activa.csv (424.110 afiliados, 1 fila por id). Ejecutar desde la RAIZ del repo.
-- =====================================================================

-- 0. Carga del CSV como tabla original --------------------------------
CREATE OR REPLACE TABLE poblacion_activa AS
SELECT * FROM read_csv_auto('Data/Poblacion_activa.csv', header = true);

-- 1. TABLA VOLATIL ----------------------------------------------------
-- Afiliados de ciudades 2, 3 y 4, edad >= 40 y al menos una condicion:
-- hipertension, diabetes, obesidad o enfermedad cardiovascular.
CREATE OR REPLACE TEMPORARY TABLE vt_afiliados_riesgo AS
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

-- 2. CRUCE tabla original vs tabla volatil + tasa de inasistencia -----
-- Se usa NULLIF para evitar division por cero (afiliados sin citas).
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
    ROUND(p.inasistencias_total * 1.0 / NULLIF(p.asignacion_total, 0), 4) AS tasa_inasistencia
FROM poblacion_activa p
INNER JOIN vt_afiliados_riesgo v ON p.id = v.id
ORDER BY p.id;

-- 3. CONTROLES BASICOS DE CALIDAD -------------------------------------
-- 3.1 Unicidad del id en origen y en la volatil (debe ser 0)
SELECT 'id duplicados en origen' AS control, COUNT(*) - COUNT(DISTINCT id) AS resultado FROM poblacion_activa
UNION ALL
SELECT 'id duplicados en volatil', COUNT(*) - COUNT(DISTINCT id) FROM vt_afiliados_riesgo;

-- 3.2 El cruce no pierde ni duplica filas (diferencia debe ser 0)
SELECT
    (SELECT COUNT(*) FROM vt_afiliados_riesgo) AS filas_volatil,
    (SELECT COUNT(*) FROM poblacion_activa p JOIN vt_afiliados_riesgo v ON p.id = v.id) AS filas_cruce;

-- 3.3 Afiliados sin asignacion de citas (tasa_inasistencia = NULL)
SELECT COUNT(*) AS afiliados_sin_citas
FROM poblacion_activa p JOIN vt_afiliados_riesgo v ON p.id = v.id
WHERE p.asignacion_total = 0;

-- 3.4 Inconsistencias logicas: inasistencias > asignaciones (debe ser 0)
SELECT COUNT(*) AS inasistencias_mayor_asignacion
FROM poblacion_activa WHERE inasistencias_total > asignacion_total;

-- 3.5 Indicadores fuera de {0,1} en las 4 condiciones (debe ser 0)
SELECT COUNT(*) AS indicadores_invalidos
FROM poblacion_activa
WHERE ind_hipertension NOT IN (0,1) OR ind_diabetes NOT IN (0,1)
   OR ind_obesidad NOT IN (0,1) OR ind_cardiovascular NOT IN (0,1);

-- 3.6 Afiliados y hospitalizados por ciudad en la volatil
SELECT p.ciudad, COUNT(*) AS afiliados, SUM(p.ind_hospitaliza) AS hospitalizados
FROM poblacion_activa p JOIN vt_afiliados_riesgo v ON p.id = v.id
GROUP BY p.ciudad ORDER BY p.ciudad;

-- ---------------------------------------------------------------------
-- NOTA TERADATA (motor tipico de produccion): equivalente del paso 1:
--   CREATE VOLATILE TABLE vt_afiliados_riesgo AS (SELECT ... WHERE ...)
--   WITH DATA ON COMMIT PRESERVE ROWS;
-- y la division: inasistencias_total * 1.0 / NULLIFZERO(asignacion_total)
-- ---------------------------------------------------------------------
