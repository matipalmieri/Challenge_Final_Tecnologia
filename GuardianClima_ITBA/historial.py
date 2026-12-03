"""
historial.py
------------
Persistencia del historial global de consultas (historial_global.csv) y
Opción 2 del Menú Principal: historial personal por ciudad.

Formato de cada fila (columnas pedidas por el enunciado):
NombreDeUsuario, Ciudad, FechaHora, Temperatura_C, Condicion_Clima,
Humedad_Porcentaje, Viento_kmh
"""

import csv
import unicodedata

import ui
from config import ARCHIVO_HISTORIAL

CAMPOS_HISTORIAL = [
    "NombreDeUsuario",
    "Ciudad",
    "FechaHora",
    "Temperatura_C",
    "Condicion_Clima",
    "Humedad_Porcentaje",
    "Viento_kmh",
]


def normalizar(texto):
    """Pasa a minúsculas y quita acentos y espacios extra, para comparar
    'Córdoba' == 'cordoba' == '  CORDOBA '."""
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.lower().split())


def asegurar_archivo_historial():
    """Crea historial_global.csv con encabezado si no existe."""
    if not ARCHIVO_HISTORIAL.exists():
        with open(ARCHIVO_HISTORIAL, "w", newline="", encoding="utf-8-sig") as archivo:
            csv.writer(archivo).writerow(CAMPOS_HISTORIAL)


def guardar_consulta(usuario, info):
    """Agrega una consulta como nueva fila. Devuelve True si se guardó."""
    fila = {
        "NombreDeUsuario": usuario,
        "Ciudad": info["ciudad"],
        "FechaHora": info["fecha_hora"],
        "Temperatura_C": info["temperatura"],
        "Condicion_Clima": info["descripcion"],
        "Humedad_Porcentaje": info["humedad"],
        "Viento_kmh": info["viento_kmh"],
    }
    try:
        asegurar_archivo_historial()
        with open(ARCHIVO_HISTORIAL, "a", newline="", encoding="utf-8-sig") as archivo:
            csv.DictWriter(archivo, fieldnames=CAMPOS_HISTORIAL).writerow(fila)
        return True
    except OSError as e:
        ui.error(f"No se pudo guardar la consulta en el historial: {e}")
        return False


def leer_historial():
    """Devuelve todas las filas válidas del historial como lista de dicts,
    con los números ya convertidos. Las filas dañadas se ignoran."""
    registros = []
    try:
        with open(ARCHIVO_HISTORIAL, newline="", encoding="utf-8-sig") as archivo:
            for fila in csv.DictReader(archivo):
                try:
                    registros.append({
                        "NombreDeUsuario": fila["NombreDeUsuario"].strip(),
                        "Ciudad": fila["Ciudad"].strip(),
                        "FechaHora": fila["FechaHora"].strip(),
                        "Temperatura_C": float(fila["Temperatura_C"]),
                        "Condicion_Clima": fila["Condicion_Clima"].strip().lower(),
                        "Humedad_Porcentaje": float(fila["Humedad_Porcentaje"]),
                        "Viento_kmh": float(fila["Viento_kmh"]),
                    })
                except (KeyError, ValueError, TypeError, AttributeError):
                    continue  # fila incompleta o mal formada
    except FileNotFoundError:
        asegurar_archivo_historial()
    except (csv.Error, UnicodeDecodeError) as e:
        ui.error(f"No se pudo leer el historial correctamente: {e}")
    return registros


def consultas_de_usuario(usuario):
    """Todas las consultas de un usuario, de la más vieja a la más nueva."""
    propias = [r for r in leer_historial() if r["NombreDeUsuario"].lower() == usuario.lower()]
    return sorted(propias, key=lambda r: r["FechaHora"])


def ultima_consulta_de_usuario(usuario):
    """Última consulta del usuario como dict compatible con clima.py, o None."""
    propias = consultas_de_usuario(usuario)
    return registro_a_info(propias[-1]) if propias else None


def registro_a_info(registro):
    """Convierte una fila del historial al formato 'info' que usa la app."""
    return {
        "ciudad": registro["Ciudad"],
        "temperatura": registro["Temperatura_C"],
        "descripcion": registro["Condicion_Clima"],
        "humedad": int(registro["Humedad_Porcentaje"]),
        "viento_kmh": registro["Viento_kmh"],
        "fecha_hora": registro["FechaHora"],
    }


def mostrar_historial_personal(usuario):
    """Opción 2 del Menú Principal."""
    ui.titulo("MI HISTORIAL POR CIUDAD")
    propias = consultas_de_usuario(usuario)
    if not propias:
        ui.aviso("Todavía no hiciste consultas. Usá la opción 1 para consultar el clima.")
        return

    ciudades = sorted({r["Ciudad"] for r in propias})
    print("Ciudades que consultaste: " + ", ".join(ciudades))
    ciudad = ui.pedir_texto("Ciudad a ver: ")

    buscada = normalizar(ciudad)
    filtradas = [r for r in propias if normalizar(r["Ciudad"]) == buscada]
    if not filtradas:
        ui.aviso(f"No tenés consultas para '{ciudad}'.")
        return

    ui.subtitulo(f"Historial de {usuario} en {filtradas[0]['Ciudad']} ({len(filtradas)} consulta(s))")
    print(f"{'Fecha':<11} {'Hora':<9} {'Temp °C':>8} {'Hum %':>6} {'Viento km/h':>12}  Condición")
    print("-" * 72)
    for r in filtradas:  # ya vienen ordenadas por fecha y hora
        fecha, _, hora = r["FechaHora"].partition(" ")
        print(f"{fecha:<11} {hora:<9} {r['Temperatura_C']:>8.1f} {r['Humedad_Porcentaje']:>6.0f} "
              f"{r['Viento_kmh']:>12.1f}  {r['Condicion_Clima'].capitalize()}")

    temps = [r["Temperatura_C"] for r in filtradas]
    print("-" * 72)
    print(f"Mínima: {min(temps):.1f} °C | Máxima: {max(temps):.1f} °C | "
          f"Promedio: {sum(temps) / len(temps):.1f} °C")
