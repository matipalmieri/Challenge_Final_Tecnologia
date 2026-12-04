"""
usuarios.py
-----------
Gestión SIMULADA de usuarios: registro, validación de contraseñas y login.

ADVERTENCIA (ver "Acerca de..."): guardar contraseñas en texto plano en
usuarios_simulados.csv es INSEGURO. Se hace solo porque el enunciado lo pide
para simplificar la simulación. En una aplicación real se guarda un HASH
con sal (bcrypt, scrypt o Argon2), nunca la contraseña.
"""

import csv
import getpass
import re
import secrets
import string

import ui
from config import ARCHIVO_USUARIOS

CAMPOS_USUARIOS = ["username", "password_simulada"]

# ---------------------------------------------------------------------------
# Reglas de seguridad de contraseñas (el enunciado pide al menos 3)
# ---------------------------------------------------------------------------
LONGITUD_MINIMA = 8
SIMBOLOS = "!@#$%^&*()-_=+[]{};:,.<>?/\\|~`'\"¡¿°"
MAX_INTENTOS_LOGIN = 3

# Contraseñas y secuencias muy usadas: son las primeras que prueba un
# atacante en un ataque de diccionario.
CONTRASENAS_COMUNES = {
    "123456", "12345678", "123456789", "1234567890", "password", "password1",
    "qwerty", "qwerty123", "abc123", "111111", "000000", "iloveyou", "admin",
    "admin123", "contraseña", "contrasena", "bienvenido", "dragon", "monkey",
    "football", "futbol", "boca", "river", "argentina", "letmein", "123123",
}
SECUENCIAS_OBVIAS = ["1234", "abcd", "qwerty", "asdf", "password", "contrase", "admin", "0000", "1111"]


def _reglas_contrasena(password, username=""):
    """Devuelve la lista de reglas con su resultado.
    Cada regla es un dict: nombre, cumple (bool) y recomendación."""
    minuscula = password.lower()
    es_comun = minuscula in CONTRASENAS_COMUNES or any(s in minuscula for s in SECUENCIAS_OBVIAS)
    contiene_usuario = bool(username) and len(username) >= 3 and username.lower() in minuscula

    return [
        {
            "nombre": f"Tener al menos {LONGITUD_MINIMA} caracteres",
            "cumple": len(password) >= LONGITUD_MINIMA,
            "recomendacion": "alargarla: cada carácter extra multiplica las combinaciones posibles",
        },
        {
            "nombre": "Incluir al menos una letra MAYÚSCULA",
            "cumple": bool(re.search(r"[A-ZÁÉÍÓÚÑ]", password)),
            "recomendacion": "agregar alguna mayúscula (no solo la primera letra)",
        },
        {
            "nombre": "Incluir al menos una letra minúscula",
            "cumple": bool(re.search(r"[a-záéíóúñ]", password)),
            "recomendacion": "combinar minúsculas con mayúsculas",
        },
        {
            "nombre": "Incluir al menos un número",
            "cumple": bool(re.search(r"\d", password)),
            "recomendacion": "sumar números en el medio, no solo al final",
        },
        {
            "nombre": "Incluir al menos un símbolo (ej. ! @ # $ % & *)",
            "cumple": any(c in SIMBOLOS for c in password),
            "recomendacion": "agregar símbolos como ! # $ % &",
        },
        {
            "nombre": "No contener tu nombre de usuario",
            "cumple": not contiene_usuario,
            "recomendacion": "no usar datos personales (usuario, nombre, fecha de nacimiento)",
        },
        {
            "nombre": "No ser una contraseña común ni tener secuencias obvias (1234, qwerty...)",
            "cumple": not es_comun,
            "recomendacion": "evitar palabras y secuencias de diccionario; probá una frase con varias palabras",
        },
        {
            "nombre": "No tener espacios al principio ni al final",
            "cumple": password == password.strip(),
            "recomendacion": "sacar los espacios de los extremos",
        },
    ]


def validar_contrasena(password, username=""):
    """Valida la contraseña. Devuelve (es_valida, reglas_evaluadas)."""
    reglas = _reglas_contrasena(password, username)
    return all(r["cumple"] for r in reglas), reglas


def generar_contrasena_sugerida(longitud=14):
    """Genera una contraseña robusta de ejemplo con el módulo secrets
    (aleatoriedad criptográfica, a diferencia de random)."""
    simbolos = "!@#$%&*?-_+="
    alfabeto = string.ascii_letters + string.digits + simbolos
    while True:
        candidata = "".join(secrets.choice(alfabeto) for _ in range(longitud))
        if validar_contrasena(candidata)[0]:
            return candidata


def mostrar_resultado_validacion(reglas):
    """Muestra el checklist de reglas y, si falla, qué hacer para mejorarla."""
    print("\nControl de seguridad de la contraseña:")
    for regla in reglas:
        marca = "[OK]" if regla["cumple"] else "[X] "
        print(f"  {marca} {regla['nombre']}")

    incumplidas = [r for r in reglas if not r["cumple"]]
    if incumplidas:
        nombres = "; ".join(r["nombre"].lower() for r in incumplidas)
        consejos = "; ".join(r["recomendacion"] for r in incumplidas)
        print(f"\nTu contraseña no cumple con: {nombres}.")
        print(f"Para una más segura, considerá: {consejos}.")
        print(f"Ejemplo de contraseña robusta generada al azar: {generar_contrasena_sugerida()}")
        print("(Tip: una frase de 4 palabras con números y símbolos, como 'Mate#Lluvia7-Otoño', es fácil de recordar y difícil de adivinar.)")


# ---------------------------------------------------------------------------
# Persistencia en usuarios_simulados.csv
# ---------------------------------------------------------------------------
def asegurar_archivo_usuarios():
    """Crea el CSV con su encabezado si todavía no existe."""
    if not ARCHIVO_USUARIOS.exists():
        with open(ARCHIVO_USUARIOS, "w", newline="", encoding="utf-8-sig") as archivo:
            csv.writer(archivo).writerow(CAMPOS_USUARIOS)


def leer_usuarios():
    """Devuelve un dict {username_en_minúsculas: (username, password)}.
    Si el archivo no existe o está dañado, devuelve lo que se pueda leer."""
    usuarios = {}
    try:
        with open(ARCHIVO_USUARIOS, newline="", encoding="utf-8-sig") as archivo:
            for fila in csv.DictReader(archivo):
                nombre = (fila.get("username") or "").strip()
                if nombre:
                    usuarios[nombre.lower()] = (nombre, fila.get("password_simulada") or "")
    except FileNotFoundError:
        asegurar_archivo_usuarios()
    except (csv.Error, UnicodeDecodeError) as e:
        ui.error(f"No se pudo leer el archivo de usuarios correctamente: {e}")
    return usuarios


def usuario_existe(username):
    return username.lower() in leer_usuarios()


def guardar_usuario(username, password):
    """Agrega un usuario nuevo al CSV. Devuelve True si se guardó."""
    try:
        asegurar_archivo_usuarios()
        with open(ARCHIVO_USUARIOS, "a", newline="", encoding="utf-8-sig") as archivo:
            csv.writer(archivo).writerow([username, password])
        return True
    except OSError as e:
        ui.error(f"No se pudo guardar el usuario: {e}")
        return False


def autenticar(username, password):
    """Devuelve el nombre de usuario (como fue registrado) si las
    credenciales son correctas, o None si no."""
    registro = leer_usuarios().get(username.lower())
    if registro and secrets.compare_digest(registro[1].encode("utf-8"), password.encode("utf-8")):
        return registro[0]
    return None


def validar_username(username):
    """Reglas para el nombre de usuario. Devuelve (es_valido, mensaje)."""
    if not 3 <= len(username) <= 20:
        return False, "El nombre de usuario debe tener entre 3 y 20 caracteres."
    if not re.fullmatch(r"[A-Za-z0-9_.]+", username):
        return False, "Usá solo letras sin acentos, números, punto o guion bajo (sin espacios)."
    return True, ""


# ---------------------------------------------------------------------------
# Flujos interactivos del Menú de Acceso
# ---------------------------------------------------------------------------
def pedir_contrasena(mensaje):
    """Pide la contraseña sin mostrarla en pantalla (getpass).
    Si la consola no lo soporta, usa input() como alternativa."""
    try:
        return getpass.getpass(mensaje)
    except (getpass.GetPassWarning, OSError):
        return input(mensaje)


def flujo_login():
    """Opción 1 del Menú de Acceso. Devuelve el usuario logueado o None."""
    ui.titulo("INICIAR SESIÓN")
    if not leer_usuarios():
        ui.aviso("Todavía no hay usuarios registrados. Elegí 'Registrar nuevo usuario'.")
        return None

    intentos = 0
    while intentos < MAX_INTENTOS_LOGIN:
        username = ui.pedir_texto("Usuario: ")
        password = pedir_contrasena("Contraseña: ")
        usuario = autenticar(username, password)
        if usuario:
            ui.ok(f"¡Bienvenido/a, {usuario}!")
            return usuario

        intentos += 1
        # Mensaje genérico a propósito: no revelamos si falló el usuario o
        # la contraseña (así no se facilita adivinar usuarios existentes).
        ui.error(f"Usuario o contraseña incorrectos ({intentos}/{MAX_INTENTOS_LOGIN}).")
        if intentos < MAX_INTENTOS_LOGIN and not ui.confirmar("¿Querés reintentar?"):
            return None

    ui.aviso("Demasiados intentos fallidos. Volvés al Menú de Acceso (protección contra fuerza bruta).")
    return None


def flujo_registro():
    """Opción 2 del Menú de Acceso. Devuelve el usuario creado (auto-login)
    o None si se cancela."""
    ui.titulo("REGISTRAR NUEVO USUARIO")
    print("(Dejá el campo vacío y presioná Enter para cancelar)\n")

    # 1) Nombre de usuario único
    while True:
        username = ui.pedir_texto("Nuevo nombre de usuario: ", permitir_vacio=True)
        if not username:
            ui.info("Registro cancelado.")
            return None
        valido, mensaje = validar_username(username)
        if not valido:
            ui.error(mensaje)
        elif usuario_existe(username):
            ui.error(f"El usuario '{username}' ya existe. Elegí otro nombre.")
        else:
            break

    # 2) Contraseña que cumpla todas las reglas de seguridad
    print("\nTu contraseña debe cumplir con:")
    for regla in _reglas_contrasena(""):
        print(f"  - {regla['nombre']}")
    while True:
        password = pedir_contrasena("\nContraseña: ")
        if not password:
            ui.info("Registro cancelado.")
            return None
        es_valida, reglas = validar_contrasena(password, username)
        mostrar_resultado_validacion(reglas)
        if not es_valida:
            ui.error("Contraseña rechazada. Probá con una más robusta.")
            continue
        if pedir_contrasena("Repetí la contraseña: ") != password:
            ui.error("Las contraseñas no coinciden. Volvé a intentarlo.")
            continue
        break

    # 3) Guardado y auto-login
    if guardar_usuario(username, password):
        ui.ok(f"Usuario '{username}' registrado con éxito. Iniciando sesión...")
        return username
    return None
