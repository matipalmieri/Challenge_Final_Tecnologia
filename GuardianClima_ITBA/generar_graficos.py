"""
generar_graficos.py  (FUNCIÓN EXTRA, se ejecuta aparte de la app)
-------------------
Arma el archivo Excel con los 3 gráficos pedidos a partir de
historial_global.csv:

  1. Barras: número de consultas por ciudad.
  2. Líneas: evolución de la temperatura de una ciudad en el tiempo.
  3. Torta: distribución porcentual de las condiciones climáticas.

La app de consola NO dibuja gráficos (como pide el enunciado); este script
es una herramienta aparte para preparar la entrega. También se pueden
armar los gráficos a mano en Excel o Google Sheets con el mismo CSV.

Uso:
    python generar_graficos.py                     # ciudad más consultada
    python generar_graficos.py "Buenos Aires"      # elegir la ciudad del gráfico de líneas
"""

import sys
from collections import Counter
from datetime import datetime

try:
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, LineChart, PieChart, Reference
    from openpyxl.chart.label import DataLabelList
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
except ImportError:
    print("Falta la librería openpyxl. Instalala con: pip install openpyxl")
    sys.exit(1)

import historial
from config import BASE_DIR

ARCHIVO_SALIDA = BASE_DIR / "graficos_guardianclima.xlsx"
ENCABEZADO = Font(bold=True, color="FFFFFF")
RELLENO = PatternFill("solid", fgColor="1F4E79")


def _formatear_encabezado(hoja, columnas):
    for col in range(1, columnas + 1):
        celda = hoja.cell(row=1, column=col)
        celda.font = ENCABEZADO
        celda.fill = RELLENO
        celda.alignment = Alignment(horizontal="center")


def _etiquetas(valor=False, porcentaje=False):
    """Etiquetas de datos limpias: solo el valor o solo el porcentaje."""
    etiquetas = DataLabelList()
    etiquetas.showVal = valor
    etiquetas.showPercent = porcentaje
    etiquetas.showSerName = False
    etiquetas.showCatName = False
    etiquetas.showLegendKey = False
    return etiquetas


def _mostrar_ejes(grafico):
    """Algunas versiones de Excel ocultan los ejes de openpyxl si no se aclara."""
    grafico.x_axis.delete = False
    grafico.y_axis.delete = False


def _ajustar_anchos(hoja, anchos):
    for i, ancho in enumerate(anchos, start=1):
        hoja.column_dimensions[get_column_letter(i)].width = ancho


def hoja_datos(libro, registros):
    """Copia del historial con tipos correctos (números como números y la
    fecha como fecha), para evitar el problema de 'números como texto'."""
    hoja = libro.active
    hoja.title = "Datos"
    hoja.append(historial.CAMPOS_HISTORIAL)
    for r in registros:
        try:
            fecha = datetime.strptime(r["FechaHora"], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            fecha = r["FechaHora"]
        hoja.append([r["NombreDeUsuario"], r["Ciudad"], fecha, r["Temperatura_C"],
                     r["Condicion_Clima"], r["Humedad_Porcentaje"], r["Viento_kmh"]])
    for fila in hoja.iter_rows(min_row=2, min_col=3, max_col=3):
        fila[0].number_format = "dd/mm/yyyy hh:mm"
    _formatear_encabezado(hoja, len(historial.CAMPOS_HISTORIAL))
    _ajustar_anchos(hoja, [18, 20, 18, 15, 24, 20, 12])
    hoja.freeze_panes = "A2"


def hoja_barras(libro, registros):
    hoja = libro.create_sheet("Consultas por ciudad")
    hoja.append(["Ciudad", "Consultas"])
    for ciudad, cantidad in Counter(r["Ciudad"] for r in registros).most_common():
        hoja.append([ciudad, cantidad])
    _formatear_encabezado(hoja, 2)
    _ajustar_anchos(hoja, [24, 12])

    n = hoja.max_row
    grafico = BarChart()
    grafico.type = "col"
    grafico.title = "Número de consultas por ciudad"
    grafico.x_axis.title = "Ciudad"
    grafico.y_axis.title = "Consultas"
    grafico.legend = None
    grafico.add_data(Reference(hoja, min_col=2, min_row=1, max_row=n), titles_from_data=True)
    grafico.set_categories(Reference(hoja, min_col=1, min_row=2, max_row=n))
    grafico.dataLabels = _etiquetas(valor=True)
    _mostrar_ejes(grafico)
    grafico.width, grafico.height = 20, 10
    hoja.add_chart(grafico, "D2")


def hoja_lineas(libro, registros, ciudad_pedida=None):
    por_ciudad = Counter(r["Ciudad"] for r in registros)
    if ciudad_pedida:
        buscada = historial.normalizar(ciudad_pedida)
        coincidencias = [c for c in por_ciudad if historial.normalizar(c) == buscada]
        if not coincidencias:
            print(f"[!] '{ciudad_pedida}' no está en el historial; se usa la ciudad más consultada.")
        ciudad = coincidencias[0] if coincidencias else por_ciudad.most_common(1)[0][0]
    else:
        ciudad = por_ciudad.most_common(1)[0][0]

    filas = sorted((r for r in registros if r["Ciudad"] == ciudad), key=lambda r: r["FechaHora"])
    hoja = libro.create_sheet("Temperatura en el tiempo")
    hoja.append(["Fecha y hora", f"Temperatura en {ciudad} (°C)"])
    for r in filas:
        try:  # etiqueta corta para el eje X: "25/11 15:00"
            etiqueta = datetime.strptime(r["FechaHora"], "%Y-%m-%d %H:%M:%S").strftime("%d/%m %H:%M")
        except ValueError:
            etiqueta = r["FechaHora"]
        hoja.append([etiqueta, r["Temperatura_C"]])
    _formatear_encabezado(hoja, 2)
    _ajustar_anchos(hoja, [18, 28])

    n = hoja.max_row
    grafico = LineChart()
    grafico.title = f"Evolución de la temperatura en {ciudad}"
    grafico.x_axis.title = "Fecha y hora de la consulta"
    grafico.y_axis.title = "Temperatura (°C)"
    grafico.legend = None
    grafico.add_data(Reference(hoja, min_col=2, min_row=1, max_row=n), titles_from_data=True)
    grafico.set_categories(Reference(hoja, min_col=1, min_row=2, max_row=n))
    grafico.series[0].marker.symbol = "circle"
    grafico.series[0].smooth = False
    _mostrar_ejes(grafico)
    grafico.width, grafico.height = 22, 10
    hoja.add_chart(grafico, "D2")
    if len(filas) < 3:
        print(f"[!] {ciudad} tiene solo {len(filas)} consulta(s): conviene más registros "
              "en distintos días/horarios para que el gráfico de líneas muestre una evolución.")
    return ciudad


def hoja_torta(libro, registros):
    hoja = libro.create_sheet("Condiciones climáticas")
    hoja.append(["Condición", "Consultas", "Porcentaje"])
    total = len(registros)
    for condicion, cantidad in Counter(r["Condicion_Clima"] for r in registros).most_common():
        hoja.append([condicion.capitalize(), cantidad, cantidad / total])
    for fila in hoja.iter_rows(min_row=2, min_col=3, max_col=3):
        fila[0].number_format = "0.0%"
    _formatear_encabezado(hoja, 3)
    _ajustar_anchos(hoja, [24, 12, 12])

    n = hoja.max_row
    grafico = PieChart()
    grafico.title = "Distribución de condiciones climáticas"
    grafico.add_data(Reference(hoja, min_col=2, min_row=1, max_row=n), titles_from_data=True)
    grafico.set_categories(Reference(hoja, min_col=1, min_row=2, max_row=n))
    grafico.dataLabels = _etiquetas(porcentaje=True)
    grafico.width, grafico.height = 16, 11
    hoja.add_chart(grafico, "E2")


def main():
    registros = historial.leer_historial()
    if not registros:
        print("historial_global.csv está vacío o no existe. Hacé consultas con la app primero.")
        return

    libro = Workbook()
    hoja_datos(libro, registros)
    hoja_barras(libro, registros)
    ciudad = hoja_lineas(libro, registros, sys.argv[1] if len(sys.argv) > 1 else None)
    hoja_torta(libro, registros)

    try:
        libro.save(ARCHIVO_SALIDA)
    except PermissionError:
        print(f"No se pudo guardar {ARCHIVO_SALIDA.name}: cerralo en Excel y volvé a ejecutar.")
        return
    print(f"[OK] Excel generado con {len(registros)} registros: {ARCHIVO_SALIDA}")
    print(f"     Gráfico de líneas armado para: {ciudad}")


if __name__ == "__main__":
    main()
