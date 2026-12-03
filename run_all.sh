#!/usr/bin/env bash
# Reproduce todo el paquete (≈ 15-20 min en 2 CPU). Ejecutar desde la raíz del repositorio.
set -euo pipefail
pip install -r requirements.txt
cd Notebooks
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3600 01_SQL_EDA_Excel.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3600 02_Modelado_Evaluacion.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3600 03_Kit_PowerBI.ipynb
echo "OK: notebooks ejecutados. Salidas en Data/, Doc/, imagenes/ y Dashboard/."
