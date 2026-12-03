"""Ejecuta Notebooks/01_SQL_tabla_volatil_y_cruce.sql en DuckDB desde la raiz del repo
y exporta el resultado del cruce (con tasa_inasistencia) a Data/resultado_sql_segmentados.csv.
Uso:  python Notebooks/ejecutar_sql.py
"""
import re, duckdb
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import os; os.chdir(ROOT)
sql = re.sub(r'--[^\n]*', '', Path('Notebooks/01_SQL_tabla_volatil_y_cruce.sql').read_text(encoding='utf-8'))
con = duckdb.connect()
for stmt in [s.strip() for s in sql.split(';') if s.strip()]:
    res = con.execute(stmt)
    try:
        out = res.df()
    except Exception:
        continue
    if 'tasa_inasistencia' in out.columns:
        out.to_csv('Data/resultado_sql_segmentados.csv', index=False)
        print('Cruce exportado:', out.shape)
    else:
        print(out.to_string(index=False), '\n')
