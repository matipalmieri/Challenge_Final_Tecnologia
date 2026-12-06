"""
acerca.py
---------
Opción 5 del Menú Principal: "Acerca de...". Explica qué hace la app, cómo
se usa cada opción, cómo funciona por dentro y quiénes la desarrollaron.
"""

import ui
from config import INTEGRANTES, NOMBRE_GRUPO

SECCIONES = [
    ("¿QUÉ ES GUARDIANCLIMA ITBA?", """
GuardianClima ITBA es una aplicación de consola en Python que permite
consultar el clima actual de cualquier ciudad, guardar cada consulta en un
historial global compartido, ver estadísticas de uso y recibir un consejo
de vestimenta generado con inteligencia artificial.

Integra conceptos de Programación (funciones y módulos), Ciberseguridad
(contraseñas robustas, manejo seguro de API keys), Análisis de Datos
(estadísticas y CSV para gráficos), Inteligencia Artificial (IA generativa
y diseño de prompts) y Cloud/Conectividad (consumo de APIs por HTTP)."""),

    ("CÓMO SE USA: MENÚ DE ACCESO", """
1. Iniciar sesión: ingresás usuario y contraseña. Se verifican contra
   usuarios_simulados.csv. Si fallan, podés reintentar o volver. Tras 3
   intentos fallidos se vuelve al menú (freno a ataques de fuerza bruta).
2. Registrar nuevo usuario: elegís un nombre que no exista y una contraseña
   que cumpla todas las reglas de seguridad. Si no las cumple, la app te
   dice exactamente qué regla falló, cómo mejorarla y te muestra un ejemplo
   de contraseña robusta. Al registrarte entrás directo (auto-login).
3. Salir: cierra la aplicación."""),

    ("CÓMO SE USA: MENÚ PRINCIPAL", """
1. Consultar clima: ingresás una ciudad y ves temperatura, sensación
   térmica, mínima y máxima, humedad, viento, presión y condición. Se guarda en
   historial_global.csv.
2. Mi historial por ciudad: elegís una ciudad y ves tus consultas
   ordenadas por fecha y hora, con mínima, máxima y promedio.
3. Estadísticas globales: ciudad más consultada, total de consultas y
   temperatura promedio de TODOS los usuarios, más datos extra. Permite
   exportar una copia del historial lista para Excel en español.
4. Consejo IA: elegís tu última consulta, una de tu historial o una nueva,
   y la IA te sugiere cómo vestirte.
5. Acerca de: esta pantalla.
6. Cerrar sesión: volvés al Menú de Acceso."""),

    ("CÓMO FUNCIONA: USUARIOS Y CONTRASEÑAS (SIMULACIÓN)", """
Los usuarios se guardan en usuarios_simulados.csv (username,password_simulada).
Al registrarse, una función propia valida la contraseña con 8 reglas:
largo mínimo de 8, mayúscula, minúscula, número, símbolo, que no contenga el
usuario, que no sea común ni tenga secuencias obvias (1234, qwerty) y que no
tenga espacios en los extremos. La contraseña se escribe oculta (getpass) y
el ejemplo sugerido se genera con el módulo 'secrets' (azar criptográfico).

*** ADVERTENCIA DE SEGURIDAD ***
Guardar contraseñas en texto plano, como hace esta simulación, es INSEGURO:
cualquiera que lea el CSV ve todas las claves. Se hace solo con fines
educativos. La técnica segura real es el HASHING con sal: se guarda el
resultado de una función de hash lenta y unidireccional (bcrypt, scrypt o
Argon2) aplicada a la contraseña + un valor aleatorio (sal). Al iniciar
sesión se vuelve a calcular el hash y se comparan los resultados; la
contraseña original nunca se guarda ni se puede recuperar. A esto se suman
HTTPS, límites de intentos y autenticación de dos factores (2FA)."""),

    ("CÓMO FUNCIONA: CLIMA E HISTORIAL", """
La app envía una petición HTTP GET a la API de OpenWeatherMap con la ciudad,
la API key, unidades métricas e idioma español. El servidor responde en JSON;
la app extrae los datos, convierte el viento de m/s a km/h y los muestra.
Cada consulta se agrega como fila en historial_global.csv con las columnas:
NombreDeUsuario, Ciudad, FechaHora, Temperatura_C, Condicion_Clima,
Humedad_Porcentaje, Viento_kmh. Si la ciudad no existe, la key es inválida
o no hay conexión, se muestra un mensaje claro y la app sigue funcionando."""),

    ("CÓMO FUNCIONA: ESTADÍSTICAS Y GRÁFICOS", """
La opción 3 lee historial_global.csv completo, descarta filas dañadas y
calcula la ciudad más consultada (contemplando empates), el total de
consultas y la temperatura promedio. El CSV se escribe en cada consulta,
por lo que siempre está actualizado y es la fuente de los 3 gráficos
(barras: consultas por ciudad; líneas: temperatura de una ciudad en el
tiempo; torta: distribución de condiciones climáticas), que se arman en
Excel o Google Sheets. Como extra, el script generar_graficos.py arma el
Excel con los 3 gráficos automáticamente a partir del CSV."""),

    ("CÓMO FUNCIONA: INTELIGENCIA ARTIFICIAL", """
Para el consejo se usa la API de Google Gemini (SDK google-genai, capa
gratuita). La app arma un prompt con un rol ("asistente de moda práctico"),
los datos del clima (temperatura, condición, humedad, viento) y reglas de
formato (máximo 4 viñetas, en español, sin introducciones). Si la IA falla
(cuota agotada 429, modelo no disponible 404, key inválida o sin conexión)
se informa "No se pudo generar el consejo con IA en este momento", se
muestra un consejo básico por reglas fijas y la app sigue funcionando.
Si un modelo no existe (404) o está saturado (503), la app prueba con
modelos de respaldo. Las API keys se leen del archivo .env y nunca están
escritas en el código."""),
]


def mostrar_acerca():
    """Opción 5 del Menú Principal."""
    ui.titulo("ACERCA DE GUARDIANCLIMA ITBA")
    for i, (encabezado, texto) in enumerate(SECCIONES, start=1):
        ui.subtitulo(f"{i}. {encabezado}")
        print(texto.strip("\n"))
        if i < len(SECCIONES):
            ui.pausa()

    ui.subtitulo("DESARROLLADORES")
    print(f"Grupo: {NOMBRE_GRUPO}")
    for integrante in INTEGRANTES:
        print(f"  - {integrante}")
    print("\nExtra: generar_graficos.py arma el Excel con los 3 gráficos.")
    print("Challenge Tecnológico Integrador - ITBA")
