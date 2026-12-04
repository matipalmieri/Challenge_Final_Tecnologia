"""
config.py
---------
Configuración central de GuardianClima ITBA.

- Rutas de los archivos CSV (persistencia obligatoria del enunciado).
- Lectura de las API keys desde el archivo .env (patrón del Anexo C):
  las keys NUNCA se escriben en el código.
- Datos del grupo para la sección "Acerca de...".
"""

import os
from pathlib import Path

# Carpeta donde está este archivo: así los CSV se crean siempre junto al
# código, sin importar desde qué carpeta se ejecute la app.
BASE_DIR = Path(__file__).resolve().parent

ARCHIVO_USUARIOS = BASE_DIR / "usuarios_simulados.csv"
ARCHIVO_HISTORIAL = BASE_DIR / "historial_global.csv"
ARCHIVO_EXPORT_EXCEL = BASE_DIR / "historial_para_excel.csv"
ARCHIVO_ENV = BASE_DIR / ".env"


def _cargar_env_manual(ruta):
    """Lee un archivo .env simple (CLAVE=valor) si python-dotenv no está
    instalado. No pisa variables que ya existan en el entorno."""
    try:
        with open(ruta, encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                clave, valor = linea.split("=", 1)
                os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))
    except FileNotFoundError:
        pass  # Sin .env: las keys pueden venir de variables de entorno del sistema.


# Cargamos el .env (con python-dotenv si está disponible).
try:
    from dotenv import load_dotenv

    load_dotenv(ARCHIVO_ENV)
except ImportError:
    _cargar_env_manual(ARCHIVO_ENV)


def obtener_api_key(nombre):
    """Devuelve la API key pedida o None si falta o quedó el valor de ejemplo."""
    valor = os.environ.get(nombre, "").strip()
    if not valor or valor.lower() in {"tu_api_key_aqui", "tu_clave_real_aca"}:
        return None
    return valor


OPENWEATHER_API_KEY = obtener_api_key("OPENWEATHER_API_KEY")
GEMINI_API_KEY = obtener_api_key("GEMINI_API_KEY")

# Modelo de IA. Se puede cambiar desde el .env sin tocar el código
# (los nombres de modelos gratuitos cambian seguido, ver Anexo B).
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "").strip() or "gemini-3.8-flash"

# Modelos de respaldo: si el principal da 404 (no existe / no disponible en
# la capa gratuita) se prueba con el siguiente de la lista.
GEMINI_MODELOS_RESPALDO = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-2.5-flash"]

# Tiempo máximo de espera para la API de clima (segundos).
TIMEOUT_HTTP = 10

# ---------------------------------------------------------------------------
# Datos del grupo (completar antes de entregar)
# ---------------------------------------------------------------------------
NOMBRE_GRUPO = "Grupo 5"
INTEGRANTES = [
    "Alan Joaquín Luna Serrano",
    "Juan Ignacio Monteferrario",
    "Matías Palmieri",
    "Máximo Rebolini",
]