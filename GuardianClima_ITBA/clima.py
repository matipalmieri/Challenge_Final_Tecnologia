"""
clima.py
--------
Conexión con la API de OpenWeatherMap (Anexo A) y Opción 1 del Menú
Principal: consultar el clima actual y guardarlo en el historial global.

Concepto de Cloud/Conectividad: la app hace una petición HTTP (GET) a un
servidor remoto, que responde en formato JSON. La API key viaja como
parámetro y se lee del .env, nunca del código.
"""

from datetime import datetime

import requests

import historial
import ui
from config import OPENWEATHER_API_KEY, TIMEOUT_HTTP

URL_CLIMA_ACTUAL = "https://api.openweathermap.org/data/2.5/weather"


def obtener_clima_ciudad_owm(ciudad, api_key):
    """Pide el clima actual de una ciudad. Devuelve el JSON (dict) o None
    si hubo cualquier error (mostrando un mensaje claro)."""
    parametros = {"q": ciudad, "appid": api_key, "units": "metric", "lang": "es"}
    respuesta = None
    try:
        respuesta = requests.get(URL_CLIMA_ACTUAL, params=parametros, timeout=TIMEOUT_HTTP)
        respuesta.raise_for_status()
        return respuesta.json()
    except requests.exceptions.HTTPError as errh:
        codigo = respuesta.status_code if respuesta is not None else None
        if codigo == 401:
            ui.error("API Key de OpenWeatherMap inválida o todavía no activada "
                     "(una key nueva puede tardar hasta ~2 horas en activarse).")
        elif codigo == 404:
            ui.error(f"Ciudad '{ciudad}' no encontrada. Revisá cómo está escrita "
                     "(podés agregar el país, ej: 'Córdoba,AR').")
        elif codigo == 429:
            ui.error("Se superó el límite de consultas de OpenWeatherMap. Esperá un rato y reintentá.")
        else:
            ui.error(f"Error HTTP de OpenWeatherMap: {errh}")
    except requests.exceptions.Timeout:
        ui.error("La API de clima tardó demasiado en responder. Probá de nuevo en unos minutos.")
    except requests.exceptions.ConnectionError:
        ui.error("No hay conexión con la API de clima. Revisá tu conexión a Internet.")
    except requests.exceptions.RequestException as err:
        ui.error(f"Error en la petición a OpenWeatherMap: {err}")
    except ValueError:
        ui.error("La API de clima devolvió una respuesta que no es JSON válido.")
    return None


def extraer_datos_clima(datos):
    """Convierte el JSON de OpenWeatherMap en un dict simple con lo que usa la
    app. Devuelve None si faltan campos esenciales."""
    try:
        viento_ms = float(datos.get("wind", {}).get("speed", 0))
        return {
            "ciudad": datos["name"],
            "pais": datos.get("sys", {}).get("country", ""),
            "temperatura": round(float(datos["main"]["temp"]), 1),
            "sensacion": round(float(datos["main"].get("feels_like", datos["main"]["temp"])), 1),
            "temp_min": round(float(datos["main"].get("temp_min", datos["main"]["temp"])), 1),
            "temp_max": round(float(datos["main"].get("temp_max", datos["main"]["temp"])), 1),
            "humedad": int(datos["main"]["humidity"]),
            "presion": datos["main"].get("pressure"),
            # Guardamos la descripción tal cual la devuelve la API, en minúscula,
            # para que sea consistente entre consultas (estadísticas y torta).
            "descripcion": str(datos["weather"][0]["description"]).strip().lower(),
            "viento_kmh": round(viento_ms * 3.6, 1),  # m/s -> km/h
            "fecha_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    except (KeyError, IndexError, TypeError, ValueError) as e:
        ui.error(f"La respuesta de la API no tiene el formato esperado ({e}).")
        return None


def mostrar_clima(info):
    """Muestra el clima de forma clara."""
    lugar = f"{info['ciudad']}, {info['pais']}" if info.get("pais") else info["ciudad"]
    ui.subtitulo(f"Clima actual en {lugar}")
    print(f"  Condición:          {info['descripcion'].capitalize()}")
    print(f"  Temperatura:        {info['temperatura']} °C")
    if info.get("sensacion") is not None:
        print(f"  Sensación térmica:  {info['sensacion']} °C")
    if info.get("temp_min") is not None:
        print(f"  Mínima / Máxima:    {info['temp_min']} °C / {info['temp_max']} °C")
    print(f"  Humedad:            {info['humedad']} %")
    print(f"  Viento:             {info['viento_kmh']} km/h")
    if info.get("presion"):
        print(f"  Presión:            {info['presion']} hPa")
    print(f"  Consultado:         {info['fecha_hora']}")


def consultar_clima_y_guardar(usuario):
    """Opción 1 del Menú Principal. Devuelve los datos de la consulta (para
    reutilizarlos en el consejo de IA) o None si no se pudo completar."""
    ui.titulo("CONSULTAR CLIMA ACTUAL")
    if not OPENWEATHER_API_KEY:
        ui.error("Falta la API key de OpenWeatherMap. Configurá OPENWEATHER_API_KEY "
                 "en el archivo .env (ver README.md).")
        return None

    ciudad = ui.pedir_texto("Ciudad (ej: Buenos Aires, Rosario,AR, Madrid): ", permitir_vacio=True)
    if not ciudad:
        ui.info("Consulta cancelada.")
        return None

    datos = obtener_clima_ciudad_owm(ciudad, OPENWEATHER_API_KEY)
    if not datos:
        return None
    info = extraer_datos_clima(datos)
    if not info:
        return None

    mostrar_clima(info)
    if historial.guardar_consulta(usuario, info):
        ui.ok("Consulta guardada en historial_global.csv")
    return info
