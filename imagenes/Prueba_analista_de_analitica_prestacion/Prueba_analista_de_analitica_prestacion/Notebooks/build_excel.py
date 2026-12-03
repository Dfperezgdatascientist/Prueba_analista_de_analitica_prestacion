"""Genera Data/Analisis_SQL_Excel.xlsx a partir del resultado SQL (tablas con formulas vivas)."""
import pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.utils import get_column_letter

d = pd.read_csv('Data/resultado_sql_segmentados.csv')
N = len(d); LAST = N + 1
F = 'Arial'
hdr_fill = PatternFill('solid', fgColor='00548A'); hdr_font = Font(name=F, bold=True, color='FFFFFF')
inp_font = Font(name=F, color='0000FF', bold=True); base = Font(name=F)
thin = Side(style='thin', color='BBBBBB'); box = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()
# ---------- Hoja Parametros ----------
wp = wb.active; wp.title = 'Criterios'
wp['A1'] = 'Criterios de clasificación de la tasa de inasistencia'; wp['A1'].font = Font(name=F, bold=True, size=14)
rows = [('Grupo', 'Regla', 'Límite superior (editable)'),
        ('Baja', 'tasa ≤ límite Baja', 0.15),
        ('Media', 'límite Baja < tasa ≤ límite Media', 0.35),
        ('Alta', 'tasa > límite Media', None),
        ('Sin citas', 'asignacion_total = 0 (tasa indefinida; se reporta aparte)', None)]
for i, r in enumerate(rows, start=3):
    for j, v in enumerate(r, start=1):
        c = wp.cell(i, j, v); c.font = hdr_font if i == 3 else base; c.border = box
        if i == 3: c.fill = hdr_fill
wp['C4'].font = inp_font; wp['C5'].font = inp_font
wp['C4'].number_format = wp['C5'].number_format = '0%'
notes = ['Justificación de los cortes (documentación exigida):',
         '• 15% ≈ mediana de la tasa entre afiliados con citas (mediana = 15,2%): por debajo, comportamiento "normal" (≈ 1 de cada 7 citas).',
         '• 35% ≈ percentil 85 de la tasa: por encima, inasistencia claramente atípica (más de 1 de cada 3 citas).',
         '• Los 1.874 afiliados sin citas asignadas (≈ 4,3%) no tienen tasa; se muestran como "Sin citas" y no se imputan a ningún grupo.',
         '• Celdas en azul = supuestos editables: al cambiarlos se recalculan la columna grupo_inasistencia y todas las tablas.',
         'Fuente: Data/resultado_sql_segmentados.csv (consulta SQL/01_tabla_volatil_y_cruce.sql).']
for i, t in enumerate(notes, start=9):
    wp.cell(i, 1, t).font = Font(name=F, bold=(i == 9))
wp.column_dimensions['A'].width = 16; wp.column_dimensions['B'].width = 62; wp.column_dimensions['C'].width = 26

# ---------- Hoja Datos_SQL ----------
ws = wb.create_sheet('Datos_SQL')
cols = list(d.columns) + ['grupo_inasistencia', 'banda_asignacion']
ws.append(cols)
for r in d.itertuples(index=False):
    ws.append([None if (isinstance(v, float) and np.isnan(v)) else v for v in r])
ci = {c: get_column_letter(i + 1) for i, c in enumerate(cols)}
for r in range(2, LAST + 1):
    t = f"{ci['tasa_inasistencia']}{r}"
    ws[f"{ci['grupo_inasistencia']}{r}"] = f'=IF({t}="","Sin citas",IF({t}<=Criterios!$C$4,"Baja",IF({t}<=Criterios!$C$5,"Media","Alta")))'
    a = f"{ci['asignacion_total']}{r}"
    ws[f"{ci['banda_asignacion']}{r}"] = f'=IF({a}=0,"0",IF({a}<=3,"1-3",IF({a}<=8,"4-8","9+")))'
    ws[f"{ci['tasa_inasistencia']}{r}"].number_format = '0.0%'
for i, c in enumerate(cols, start=1):
    ws.cell(1, i).font = hdr_font; ws.cell(1, i).fill = hdr_fill
    ws.column_dimensions[get_column_letter(i)].width = max(12, len(c) + 3)
tab = Table(displayName='tblAfiliados', ref=f'A1:{get_column_letter(len(cols))}{LAST}')
tab.tableStyleInfo = TableStyleInfo(name='TableStyleLight9', showRowStripes=True); ws.add_table(tab)
ws.freeze_panes = 'A2'

def rng(c): return f"Datos_SQL!${ci[c]}$2:${ci[c]}${LAST}"
CIU, HOS, GRP, BAN = rng('ciudad'), rng('ind_hospitaliza'), rng('grupo_inasistencia'), rng('banda_asignacion')
def head(ws_, row, labels):
    for j, l in enumerate(labels, start=1):
        c = ws_.cell(row, j, l); c.font = hdr_font; c.fill = hdr_fill; c.border = box
        c.alignment = Alignment(horizontal='center', wrap_text=True)

# ---------- Pivot 1: por ciudad ----------
p1 = wb.create_sheet('Pivot_Ciudad')
p1['A1'] = 'Tabla dinámica 1 — Afiliados y hospitalización por ciudad'; p1['A1'].font = Font(name=F, bold=True, size=13)
head(p1, 3, ['Ciudad', 'N° afiliados', 'N° hospitalizados', 'Tasa de hospitalización'])
ciudades = ['ciudad2', 'ciudad3', 'ciudad4']
for i, cz in enumerate(ciudades, start=4):
    p1.cell(i, 1, cz)
    p1.cell(i, 2, f'=COUNTIFS({CIU},A{i})')
    p1.cell(i, 3, f'=COUNTIFS({CIU},A{i},{HOS},1)')
    p1.cell(i, 4, f'=IF(B{i}=0,0,C{i}/B{i})')
p1['A7'] = 'Total'; p1['B7'] = '=SUM(B4:B6)'; p1['C7'] = '=SUM(C4:C6)'; p1['D7'] = '=IF(B7=0,0,C7/B7)'
for r in range(4, 8):
    p1.cell(r, 4).number_format = '0.0%'
    for c in range(1, 5):
        p1.cell(r, c).font = Font(name=F, bold=(r == 7)); p1.cell(r, c).border = box
    p1.cell(r, 2).number_format = p1.cell(r, 3).number_format = '#,##0'
p1['A9'] = 'Lectura: las tres ciudades tienen tasas casi idénticas (≈16%); la ciudad no discrimina el riesgo.'; p1['A9'].font = Font(name=F, italic=True)
for c, w in zip('ABCD', [14, 16, 20, 24]): p1.column_dimensions[c].width = w

# ---------- Pivot 2: por grupo de inasistencia ----------
p2 = wb.create_sheet('Pivot_Inasistencia')
p2['A1'] = 'Tabla dinámica 2 — ¿Mayor inasistencia implica mayor hospitalización?'; p2['A1'].font = Font(name=F, bold=True, size=13)
head(p2, 3, ['Grupo de inasistencia', 'N° afiliados', 'N° hospitalizados', 'Tasa de hospitalización', 'Prom. citas asignadas'])
grupos = ['Baja', 'Media', 'Alta', 'Sin citas']
for i, g in enumerate(grupos, start=4):
    p2.cell(i, 1, g)
    p2.cell(i, 2, f'=COUNTIFS({GRP},A{i})')
    p2.cell(i, 3, f'=COUNTIFS({GRP},A{i},{HOS},1)')
    p2.cell(i, 4, f'=IF(B{i}=0,0,C{i}/B{i})')
    p2.cell(i, 5, f'=IF(B{i}=0,0,SUMIFS({rng("asignacion_total")},{GRP},A{i})/B{i})')
p2['A8'] = 'Total'; p2['B8'] = '=SUM(B4:B7)'; p2['C8'] = '=SUM(C4:C7)'; p2['D8'] = '=IF(B8=0,0,C8/B8)'
for r in range(4, 9):
    p2.cell(r, 4).number_format = '0.0%'; p2.cell(r, 5).number_format = '0.0'
    p2.cell(r, 2).number_format = p2.cell(r, 3).number_format = '#,##0'
    for c in range(1, 6):
        p2.cell(r, c).font = Font(name=F, bold=(r == 8)); p2.cell(r, c).border = box
for c, w in zip('ABCDE', [24, 16, 20, 24, 22]): p2.column_dimensions[c].width = w

# control por volumen
p2['A11'] = 'Control por volumen de citas (tasa de hospitalización por banda de asignación × grupo)'; p2['A11'].font = Font(name=F, bold=True, size=12)
head(p2, 12, ['Banda de asignaciones', 'Baja', 'Media', 'Alta', 'N afiliados banda'])
for i, b in enumerate(['1-3', '4-8', '9+'], start=13):
    p2.cell(i, 1, b)
    for j, g in enumerate(['Baja', 'Media', 'Alta'], start=2):
        col = get_column_letter(j)
        p2.cell(i, j, f'=IF(COUNTIFS({BAN},$A{i},{GRP},{col}$12)=0,0,COUNTIFS({BAN},$A{i},{GRP},{col}$12,{HOS},1)/COUNTIFS({BAN},$A{i},{GRP},{col}$12))').number_format = '0.0%'
    p2.cell(i, 5, f'=COUNTIFS({BAN},$A{i})').number_format = '#,##0'
    for c in range(1, 6): p2.cell(i, c).font = base; p2.cell(i, c).border = box
p2['A17'] = 'Respuesta: NO. Alta y Baja inasistencia tienen casi la misma tasa; el grupo Media es el más alto porque concentra más citas asignadas.'
p2['A18'] = 'A igual volumen de citas (tabla de control) las diferencias entre Baja, Media y Alta son pequeñas (≤ 3 pp) y sin patrón creciente: la inasistencia por sí sola no explica la hospitalización.'
p2['A17'].font = p2['A18'].font = Font(name=F, italic=True)

ch = BarChart(); ch.type = 'col'; ch.title = 'Tasa de hospitalización por grupo de inasistencia'
ch.y_axis.title = 'Tasa de hospitalización'; ch.x_axis.title = 'Grupo de inasistencia'
ch.add_data(Reference(p2, min_col=4, min_row=3, max_row=6), titles_from_data=True)
ch.set_categories(Reference(p2, min_col=1, min_row=4, max_row=6))
ch.y_axis.numFmt = '0%'; ch.legend = None; ch.roundedCorners = False
ch.x_axis.delete = False; ch.y_axis.delete = False
ch.dataLabels = DataLabelList(); ch.dataLabels.showVal = True
ch.height, ch.width = 8, 15
p2.add_chart(ch, 'G3')

# ---------- Resumen ----------
rs = wb.create_sheet('Resumen_Ejecutivo', 0)
rs['A1'] = 'Resumen ejecutivo — Afiliados ciudades 2-4, edad ≥ 40, con HTA/diabetes/obesidad/ECV'; rs['A1'].font = Font(name=F, bold=True, size=14)
rs['A3'] = 'Población analizada'; rs['B3'] = '=Pivot_Ciudad!B7'; rs['B3'].number_format = '#,##0'
rs['A4'] = 'Hospitalizados'; rs['B4'] = '=Pivot_Ciudad!C7'; rs['B4'].number_format = '#,##0'
rs['A5'] = 'Tasa de hospitalización'; rs['B5'] = '=Pivot_Ciudad!D7'; rs['B5'].number_format = '0.0%'
for r in (3, 4, 5): rs.cell(r, 1).font = Font(name=F, bold=True); rs.cell(r, 2).font = base
rs['A7'] = 'Conclusión ejecutiva (≤ 3 líneas)'; rs['A7'].font = Font(name=F, bold=True, size=12)
rs['A8'] = '1) La hospitalización es ≈ 16% en esta población (vs 9% del total) y es homogénea entre ciudades: el riesgo lo define la carga clínica, no la ciudad.'
rs['A9'] = '2) Mayor inasistencia NO implica mayor hospitalización: Alta (≈15%) ≈ Baja (≈15%); la diferencia observada se explica en gran parte por el volumen de citas asignadas.'
rs['A10'] = '3) Acción: priorizar por carga clínica/utilización previa y usar la inasistencia como señal de gestión de agenda, no como predictor único.'
for r in (8, 9, 10): rs.cell(r, 1).font = base
rs['A12'] = 'Hojas: Criterios (grupos y cortes editables) · Datos_SQL (resultado SQL, tabla tblAfiliados) · Pivot_Ciudad · Pivot_Inasistencia (+ gráfico).'
rs['A13'] = 'Nota: las tablas usan COUNTIFS/SUMIFS sobre tblAfiliados (recalculan solas). Para una PivotTable nativa: seleccionar tblAfiliados > Insertar > Tabla dinámica.'
rs['A12'].font = rs['A13'].font = Font(name=F, italic=True)
rs.column_dimensions['A'].width = 40; rs.column_dimensions['B'].width = 18
wb.save('Data/Analisis_SQL_Excel.xlsx'); print('ok', N)
