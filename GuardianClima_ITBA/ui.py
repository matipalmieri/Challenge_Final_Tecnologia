"""
ui.py
-----
Funciones de interfaz de consola reutilizables: títulos, mensajes y
lectura de datos validada. Centralizar esto mantiene una consola clara y
consistente en toda la app (requisito de USABILIDAD).
"""

ANCHO = 64


def titulo(texto):
    """Imprime un título destacado."""
    print("\n" + "=" * ANCHO)
    print(texto.center(ANCHO))
    print("=" * ANCHO)


def subtitulo(texto):
    """Imprime un subtítulo."""
    print("\n" + texto)
    print("-" * len(texto))


def info(texto):
    print(f"[i] {texto}")


def ok(texto):
    print(f"[OK] {texto}")


def error(texto):
    print(f"[ERROR] {texto}")


def aviso(texto):
    print(f"[!] {texto}")


def pedir_texto(mensaje, permitir_vacio=False):
    """Pide un texto y le saca los espacios de los extremos.
    Si permitir_vacio es False, insiste hasta recibir algo."""
    while True:
        valor = input(mensaje).strip()
        if valor or permitir_vacio:
            return valor
        error("El valor no puede estar vacío. Intentá de nuevo.")


def pedir_opcion(mensaje, opciones_validas):
    """Pide una opción hasta que el usuario ingrese una de opciones_validas."""
    opciones_validas = [str(o) for o in opciones_validas]
    while True:
        valor = input(mensaje).strip()
        if valor in opciones_validas:
            return valor
        error(f"Opción inválida. Ingresá una de estas: {', '.join(opciones_validas)}.")


def confirmar(mensaje):
    """Pregunta sí/no. Devuelve True para 's'."""
    respuesta = pedir_opcion(f"{mensaje} (s/n): ", ["s", "n", "S", "N"])
    return respuesta.lower() == "s"


def pausa():
    input("\nPresioná Enter para continuar...")
