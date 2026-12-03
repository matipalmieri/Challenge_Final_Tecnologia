"""
main.py
-------
Punto de entrada de GuardianClima ITBA.

Ejecutar con:  python main.py

Flujo: Menú de Acceso (login / registro / salir) -> Menú Principal
(clima, historial, estadísticas, consejo IA, acerca de, cerrar sesión).

Cada opción se ejecuta dentro de un try/except general para que la app
NUNCA se cierre por un error inesperado: se muestra un mensaje y se sigue.
"""

import acerca
import clima
import estadisticas
import historial
import ia
import ui
import usuarios
from config import GEMINI_API_KEY, OPENWEATHER_API_KEY


def ejecutar_seguro(funcion, *args):
    """Ejecuta una opción del menú atrapando cualquier error inesperado."""
    try:
        return funcion(*args)
    except (KeyboardInterrupt, EOFError):
        print()
        ui.info("Operación cancelada.")
    except Exception as e:  # noqa: BLE001 - red de seguridad final
        ui.error(f"Ocurrió un error inesperado: {e}. La aplicación sigue funcionando.")
    return None


def verificar_configuracion():
    """Avisa al iniciar si falta alguna API key (sin mostrarlas nunca)."""
    if not OPENWEATHER_API_KEY:
        ui.aviso("No se encontró OPENWEATHER_API_KEY en el .env: la consulta de clima no va a funcionar.")
    if not GEMINI_API_KEY:
        ui.aviso("No se encontró GEMINI_API_KEY en el .env: el consejo IA usará el consejo de respaldo.")


def menu_principal(usuario):
    """Menú Principal (post-login). Vuelve cuando el usuario cierra sesión."""
    ultima_consulta = None  # última consulta de clima de esta sesión
    while True:
        ui.titulo(f"MENÚ PRINCIPAL  |  Usuario: {usuario}")
        print("  1. Consultar clima actual y guardar en historial global")
        print("  2. Ver mi historial personal de consultas por ciudad")
        print("  3. Estadísticas globales de uso y exportar historial completo")
        print("  4. Consejo IA: ¿Cómo me visto hoy?")
        print("  5. Acerca de...")
        print("  6. Cerrar sesión")
        opcion = ui.pedir_opcion("\nElegí una opción (1-6): ", ["1", "2", "3", "4", "5", "6"])

        if opcion == "1":
            resultado = ejecutar_seguro(clima.consultar_clima_y_guardar, usuario)
            if resultado:
                ultima_consulta = resultado
        elif opcion == "2":
            ejecutar_seguro(historial.mostrar_historial_personal, usuario)
        elif opcion == "3":
            ejecutar_seguro(estadisticas.mostrar_estadisticas)
        elif opcion == "4":
            resultado = ejecutar_seguro(ia.flujo_consejo_ia, usuario, ultima_consulta)
            if resultado:
                ultima_consulta = resultado
        elif opcion == "5":
            ejecutar_seguro(acerca.mostrar_acerca)
        elif opcion == "6":
            ui.ok(f"Sesión de {usuario} cerrada. ¡Hasta pronto!")
            return
        ui.pausa()


def menu_acceso():
    """Menú de Acceso (pre-login)."""
    while True:
        ui.titulo("GUARDIANCLIMA ITBA  -  MENÚ DE ACCESO")
        print("  1. Iniciar sesión")
        print("  2. Registrar nuevo usuario")
        print("  3. Salir de la aplicación")
        opcion = ui.pedir_opcion("\nElegí una opción (1-3): ", ["1", "2", "3"])

        if opcion == "3":
            ui.ok("Gracias por usar GuardianClima ITBA. ¡Chau!")
            return

        accion = usuarios.flujo_login if opcion == "1" else usuarios.flujo_registro
        usuario = ejecutar_seguro(accion)
        if usuario:
            menu_principal(usuario)  # tras login o registro exitoso (auto-login)
        else:
            ui.pausa()


def main():
    # Nos aseguramos de que existan los dos CSV obligatorios desde el inicio.
    usuarios.asegurar_archivo_usuarios()
    historial.asegurar_archivo_historial()
    verificar_configuracion()
    try:
        menu_acceso()
    except (KeyboardInterrupt, EOFError):
        print("\n")
        ui.ok("Aplicación cerrada. ¡Hasta pronto!")


if __name__ == "__main__":
    main()
