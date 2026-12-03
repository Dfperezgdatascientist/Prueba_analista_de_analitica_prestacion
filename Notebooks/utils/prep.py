"""Preparación de datos compartida por los notebooks (misma lógica en EDA y modelado)."""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
TARGET = "ind_hospitaliza"

# --- Fuga / exclusiones (justificación completa en Notebooks/01 sección A.5 y README) -------------
LEAK_DEFINITE = ["hospitaliza_year", "costo_total_pagado_year"]          # = objetivo / consecuencia del objetivo
ID_COLS = ["id"]
CONSTANTS = ["meses_faltantes", "cant_meses_expuestos", "ind_foxigeno", "ind_hiperten_pulmo",
             "ind_pvh", "cant_pvh"]                                      # varianza cero (se verifica en el notebook)
LEAK_PROBABLE_MES = ["asignacion_mg_mes", "asignacion_total_mes", "inasistencias_mg_mes", "inasistencias_total_mes"]
# Utilización del periodo del evento (ventana no documentada) -> solo se excluye en el escenario estricto S3
CONCURRENT_PREFIX = ("asignacion_", "inasistencias_", "cant_examenes", "ind_paraclinicos")
EXAM_PREFIX = ("cant_col_", "ind_col_", "cant_trigliceridos", "ind_trigliceridos", "cant_creatinina", "ind_creatinina",
               "cant_glucosa", "ind_glucosa", "cant_hemograma", "ind_hemograma", "cant_microalbuminuria",
               "ind_microalbuminuria", "cant_uroanalisis", "ind_uroanalisis", "cant_citologia", "ind_citologia",
               "cant_psa_prostata", "ind_psa_prostata", "cant_tamizaje_colon", "ind_tamizaje_colon", "cant_mamografia",
               "ind_mamografia", "cant_transaminasa_", "ind_transaminasa_", "cant_acido_urico", "ind_acido_urico",
               "cant_tiroide_tsh", "ind_tiroide_tsh", "cant_proteinac", "ind_proteinac", "cant_vel_sedimentacion",
               "ind_vel_sedimentacion")

CONDITIONS = ["ind_cancer", "ind_dislipidemia", "ind_epoc", "ind_cronico", "ind_asma", "ind_vih", "ind_gestantes",
              "ind_permanente", "ind_paliativo", "ind_insuficienciacardiaca", "ind_cardiovascular",
              "ind_cerebrovascular", "ind_obesidad", "ind_proteccionrenal", "ind_ehc", "ind_hipertension",
              "ind_autoinmunes", "ind_huerfanas", "ind_tuberculosis", "ind_vrenal", "ind_disforia", "ind_artritis",
              "ind_diabetes"]


def find_root(start: Path | None = None) -> Path:
    p = (start or Path.cwd()).resolve()
    for q in [p, *p.parents]:
        if (q / "Data" / "raw").exists():
            return q
    raise FileNotFoundError("No se encontró la raíz del repositorio (carpeta con Data/raw).")


def load_raw(root: Path) -> pd.DataFrame:
    return pd.read_csv(root / "Data" / "raw" / "Poblacion_activa.CSV")


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Tipos y variables derivadas. No usa el objetivo ni información posterior al evento."""
    d = df.copy()
    for c in ("imc", "valor_indice"):                     # vienen como texto con coma decimal ("25,0")
        d[c] = pd.to_numeric(d[c].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    d["valor_indice_nulo"] = d["valor_indice"].isna().astype(int)
    d["valor_indice"] = d["valor_indice"].fillna(d["valor_indice"].median())
    d["imc_valor_25"] = (d["imc"] == 25.0).astype(int)    # pico sospechoso de imputación por defecto (~19 %)
    d["imc_piso_18_5"] = (d["imc"] == 18.5).astype(int)   # piso artificial (~6 %)
    d["edad_atipica"] = ((d["edad"] <= 0) | (d["edad"] > 100)).astype(int)
    d["edad"] = d["edad"].clip(0, 100)
    d["sin_asignacion"] = (d["asignacion_total"] == 0).astype(int)
    d["tasa_inasistencia"] = np.where(d["asignacion_total"] > 0, d["inasistencias_total"] / d["asignacion_total"].where(d["asignacion_total"] > 0), 0.0)
    d["n_condiciones"] = d[CONDITIONS].sum(axis=1)
    d["hosp_previa"] = (d["cant_hospi"] > 0).astype(int)
    d["grupo_edad"] = pd.cut(d["edad"], [-1, 17, 39, 59, 74, 200], labels=["0-17", "18-39", "40-59", "60-74", "75+"]).astype(str)
    return d


def feature_sets(d: pd.DataFrame) -> dict:
    """Define los escenarios de variables. El escenario principal es S2."""
    drop_all = set(LEAK_DEFINITE + ID_COLS + CONSTANTS + [TARGET, "clasificacion_valor_indice_txt", "grupo_edad", "ciudad"])
    derived_cols = ["valor_indice_nulo", "imc_valor_25", "imc_piso_18_5", "edad_atipica", "sin_asignacion",
                    "tasa_inasistencia", "n_condiciones", "hosp_previa"]
    base = [c for c in d.columns if c not in drop_all]
    s1 = base                                                           # S1: solo quita fuga definida
    s2 = [c for c in base if c not in LEAK_PROBABLE_MES]               # S2 (PRINCIPAL): + quita *_mes
    pre = {"cant_urg_year_anter", "cant_hospi", "cant_hosp_qx", "cant_hosp_no_qx", "cant_marcas_salud",
           "costo_total_pagado_prev_year", "hosp_previa"}
    s3 = [c for c in s2 if not (c.startswith(CONCURRENT_PREFIX) or c.startswith(EXAM_PREFIX)
                                or c in ("tasa_inasistencia", "sin_asignacion"))]   # S3: estricto
    return {"S1_sin_fuga_definida": s1, "S2_principal": s2, "S3_estricto": s3}


def design_matrix(d: pd.DataFrame, cols: list) -> pd.DataFrame:
    """Matriz numérica: variables seleccionadas + one-hot de ciudad y clasificación del índice."""
    X = d[cols].copy()
    dums = pd.get_dummies(d[["ciudad", "clasificacion_valor_indice_txt"]], prefix=["ciudad", "idx"], dtype=int)
    return pd.concat([X, dums], axis=1)
