"""
estadisticas.py
---------------
Opción 3 del Menú Principal: estadísticas globales de uso (Análisis de
Datos) calculadas sobre historial_global.csv, y exportación del historial
para armar los gráficos en Excel / Google Sheets.
"""

import csv
from collections import Counter

import historial
import ui
from config import ARCHIVO_EXPORT_EXCEL, ARCHIVO_HISTORIAL


def calcular_estadisticas(registros):
    """Calcula las métricas sobre la lista de registros. Devuelve un dict
    (o None si no hay datos). Separar el cálculo de la impresión permite
    probarlo y reutilizarlo."""
    if not registros:
        return None

    por_ciudad = Counter(r["Ciudad"] for r in registros)
    maximo = max(por_ciudad.values())
    temperaturas = [r["Temperatura_C"] for r in registros]

    return {
        "total": len(registros),
        # Puede haber empate: se informan todas las ciudades con el máximo.
        "ciudades_top": sorted(c for c, n in por_ciudad.items() if n == maximo),
        "consultas_top": maximo,
        "temp_promedio": sum(temperaturas) / len(temperaturas),
        "registro_max": max(registros, key=lambda r: r["Temperatura_C"]),
        "registro_min": min(registros, key=lambda r: r["Temperatura_C"]),
        "por_ciudad": por_ciudad,
        "por_condicion": Counter(r["Condicion_Clima"] for r in registros),
        "usuarios": len({r["NombreDeUsuario"].lower() for r in registros}),
    }


def exportar_para_excel(registros):
    """Exporta una copia del historial pensada para Excel en español
    (separador ';' y coma decimal), así los números no se importan como
    texto. El historial_global.csv original queda intacto."""
    with open(ARCHIVO_EXPORT_EXCEL, "w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow(historial.CAMPOS_HISTORIAL)
        for r in registros:
            escritor.writerow([
                r["NombreDeUsuario"], r["Ciudad"], r["FechaHora"],
                str(r["Temperatura_C"]).replace(".", ","), r["Condicion_Clima"],
                str(int(r["Humedad_Porcentaje"])), str(r["Viento_kmh"]).replace(".", ","),
            ])


def mostrar_estadisticas():
    """Opción 3 del Menú Principal."""
    ui.titulo("ESTADÍSTICAS GLOBALES DE USO")
    historial.asegurar_archivo_historial()
    registros = historial.leer_historial()
    est = calcular_estadisticas(registros)
    if not est:
        ui.aviso("El historial está vacío. Hacé algunas consultas de clima primero.")
        return

    print(f"  Número total de consultas:      {est['total']}")
    print(f"  Ciudad más consultada:          {', '.join(est['ciudades_top'])} "
          f"({est['consultas_top']} consulta(s))")
    print(f"  Temperatura promedio registrada: {est['temp_promedio']:.1f} °C")

    # Datos extra que ayudan a interpretar el historial
    rmax, rmin = est["registro_max"], est["registro_min"]
    print(f"  Temperatura más alta:           {rmax['Temperatura_C']:.1f} °C ({rmax['Ciudad']}, {rmax['FechaHora']})")
    print(f"  Temperatura más baja:           {rmin['Temperatura_C']:.1f} °C ({rmin['Ciudad']}, {rmin['FechaHora']})")
    print(f"  Usuarios distintos:             {est['usuarios']}")

    ui.subtitulo("Consultas por ciudad")
    for ciudad, cantidad in est["por_ciudad"].most_common():
        print(f"  {ciudad:<25} {cantidad:>4}  {'#' * min(cantidad, 30)}")

    ui.subtitulo("Condiciones climáticas registradas")
    for condicion, cantidad in est["por_condicion"].most_common():
        print(f"  {condicion.capitalize():<25} {cantidad:>4}  ({cantidad / est['total'] * 100:.1f} %)")

    # El historial se escribe en cada consulta, así que ya está actualizado.
    ui.subtitulo("Datos para gráficos")
    ui.ok(f"historial_global.csv actualizado con {est['total']} registros:")
    print(f"     {ARCHIVO_HISTORIAL}")
    print("     Es la fuente de datos de los gráficos (barras, líneas y torta) en Excel/Sheets.")

    if ui.confirmar("\n¿Exportar también una copia lista para Excel en español (separador ';' y coma decimal)?"):
        try:
            exportar_para_excel(registros)
            ui.ok(f"Copia exportada en: {ARCHIVO_EXPORT_EXCEL}")
        except OSError as e:
            ui.error(f"No se pudo exportar la copia (¿está abierta en Excel?): {e}")
