"""
ia.py
-----
Opción 4 del Menú Principal: consejo de vestimenta con IA generativa
(Google Gemini, SDK google-genai, ver Anexo B).

Requisito clave: la app NO se rompe si la IA falla. Todos los errores
(cuota agotada 429, modelo inexistente 404, key inválida, sin conexión,
SDK no instalado) se capturan y se informa con un mensaje claro.
"""

import clima
import historial
import ui
from config import GEMINI_API_KEY, GEMINI_MODEL, GEMINI_MODELOS_RESPALDO

MENSAJE_FALLA = "No se pudo generar el consejo con IA en este momento."


def construir_prompt(info):
    """Arma el prompt (ingeniería de prompts):
    - rol claro para el modelo,
    - contexto con TODOS los parámetros climáticos relevantes,
    - formato y largo de salida acotados para que sea breve y práctico."""
    sensacion = f", sensación térmica {info['sensacion']} °C" if info.get("sensacion") is not None else ""
    return (
        "Sos un asistente de moda práctico para estudiantes universitarios.\n"
        "Con el clima de abajo, dame un consejo de vestimenta para salir hoy.\n\n"
        f"Ciudad: {info['ciudad']}\n"
        f"Temperatura: {info['temperatura']} °C{sensacion}\n"
        f"Condición: {info['descripcion']}\n"
        f"Humedad: {info['humedad']} %\n"
        f"Viento: {info['viento_kmh']} km/h\n\n"
        "Reglas de la respuesta:\n"
        "- En español, tono amable y directo.\n"
        "- Máximo 4 viñetas cortas (prendas de arriba, abajo, calzado y un accesorio o tip).\n"
        "- Si hay lluvia, viento fuerte, frío o calor extremos, mencioná cómo protegerse.\n"
        "- Sin introducciones ni despedidas, y sin formato markdown con asteriscos."
    )


def _tipo_de_error(error):
    """Clasifica la excepción de la API para dar un mensaje útil."""
    texto = str(error).upper()
    if "503" in texto or "UNAVAILABLE" in texto or "OVERLOADED" in texto or "HIGH DEMAND" in texto:
        return "saturado"
    if "429" in texto or "RESOURCE_EXHAUSTED" in texto or "QUOTA" in texto:
        return "cuota"
    if "404" in texto or "NOT_FOUND" in texto:
        return "modelo"
    if "API_KEY" in texto or "401" in texto or "403" in texto or "PERMISSION_DENIED" in texto:
        return "key"
    if "CONNECT" in texto or "TIMEOUT" in texto or "NAME RESOLUTION" in texto or "NETWORK" in texto:
        return "conexion"
    return "otro"


def obtener_consejo_ia(api_key, info):
    """Pide el consejo a Gemini. Devuelve el texto o None si falló.
    Si el modelo configurado no existe (404), prueba con los de respaldo."""
    if not api_key:
        ui.error(f"{MENSAJE_FALLA} Falta GEMINI_API_KEY en el archivo .env (ver README.md).")
        return None
    try:
        from google import genai  # import acá: si falta el SDK, la app sigue andando
    except ImportError:
        ui.error(f"{MENSAJE_FALLA} Falta instalar el SDK: pip install google-genai")
        return None

    prompt = construir_prompt(info)
    modelos = [GEMINI_MODEL] + [m for m in GEMINI_MODELOS_RESPALDO if m != GEMINI_MODEL]

    try:
        cliente = genai.Client(api_key=api_key)
    except Exception as e:  # noqa: BLE001 - cualquier fallo de la IA se maneja igual
        ui.error(f"{MENSAJE_FALLA} Detalle: {e}")
        return None

    motivo_final = None
    for modelo in modelos:
        try:
            respuesta = cliente.models.generate_content(model=modelo, contents=prompt)
            texto = (respuesta.text or "").strip()
            if texto:
                return texto
            ui.error(f"{MENSAJE_FALLA} La IA devolvió una respuesta vacía.")
            return None
        except Exception as e:  # noqa: BLE001
            tipo = _tipo_de_error(e)
            if tipo in ("modelo", "saturado"):
                # 404 (no existe) o 503 (saturado): se prueba con el siguiente.
                ui.aviso(f"El modelo '{modelo}' no está disponible en este momento; probando con otro...")
                motivo_final = tipo
                continue
            if tipo == "cuota":
                ui.error(f"{MENSAJE_FALLA} Se agotó la cuota gratuita (error 429). "
                         "Esperá a que se renueve o usá la key de otro integrante "
                         "(crear otra key en la misma cuenta NO reinicia la cuota).")
            elif tipo == "key":
                ui.error(f"{MENSAJE_FALLA} La API key de Gemini es inválida o no tiene permisos.")
            elif tipo == "conexion":
                ui.error(f"{MENSAJE_FALLA} No hay conexión con el servicio de IA.")
            else:
                ui.error(f"{MENSAJE_FALLA} Detalle: {str(e)[:200]}")
            return None

    if motivo_final == "saturado":
        ui.error(f"{MENSAJE_FALLA} El servicio de IA está saturado (error 503, suele ser temporal). "
                 "Reintentá en unos minutos.")
        return None
    ui.error(f"{MENSAJE_FALLA} Ninguno de los modelos configurados está disponible. "
             "Revisá el modelo gratuito vigente en https://ai.google.dev/gemini-api/docs/models "
             "y cambiá GEMINI_MODEL en el .env.")
    return None


def consejo_de_respaldo(info):
    """Consejo básico por reglas fijas (SIN IA), para que el usuario igual
    reciba una orientación cuando la IA no responde."""
    t, desc, viento = info["temperatura"], info["descripcion"], info["viento_kmh"]
    if t < 8:
        base = "Abrigo grueso, buzo o polar abajo, pantalón largo y bufanda."
    elif t < 15:
        base = "Campera liviana o buzo, pantalón largo y zapatillas cerradas."
    elif t < 22:
        base = "Remera de manga larga o una capa liviana para la tarde/noche."
    elif t < 28:
        base = "Ropa liviana: remera, pantalón fino o bermuda."
    else:
        base = "Ropa muy liviana y clara, gorra, protector solar y agua."
    extras = []
    if any(p in desc for p in ("lluvia", "llovizna", "tormenta", "chubasco")):
        extras.append("Llevá paraguas o campera impermeable y calzado que no se moje.")
    if viento >= 30:
        extras.append("Hay viento fuerte: sumá una campera rompevientos.")
    if "nieve" in desc:
        extras.append("Nieve: guantes, gorro y calzado antideslizante.")
    return " ".join([base] + extras)


def elegir_datos_climaticos(usuario, ultima_sesion):
    """Permite elegir sobre qué datos pedir el consejo: la última consulta,
    una del historial o una consulta nueva. Devuelve el dict o None."""
    print("¿Con qué datos de clima querés el consejo?")
    print("  1. Mi última consulta")
    print("  2. Elegir una consulta de mi historial")
    print("  3. Hacer una consulta nueva")
    print("  0. Volver")
    opcion = ui.pedir_opcion("Opción: ", ["1", "2", "3", "0"])

    if opcion == "1":
        info = ultima_sesion or historial.ultima_consulta_de_usuario(usuario)
        if not info:
            ui.aviso("Todavía no tenés consultas. Elegí 'Hacer una consulta nueva'.")
        return info
    if opcion == "2":
        propias = historial.consultas_de_usuario(usuario)[-10:]
        if not propias:
            ui.aviso("Tu historial está vacío.")
            return None
        print("\nTus últimas consultas:")
        for i, r in enumerate(propias, start=1):
            print(f"  {i:>2}. {r['FechaHora']}  {r['Ciudad']:<20} {r['Temperatura_C']:>5.1f} °C  {r['Condicion_Clima']}")
        elegida = ui.pedir_opcion("Número de consulta: ", [str(i) for i in range(1, len(propias) + 1)])
        return historial.registro_a_info(propias[int(elegida) - 1])
    if opcion == "3":
        return clima.consultar_clima_y_guardar(usuario)
    return None


def flujo_consejo_ia(usuario, ultima_sesion):
    """Opción 4 del Menú Principal. Devuelve la info usada (puede ser una
    consulta nueva, que pasa a ser la 'última' de la sesión)."""
    ui.titulo("CONSEJO IA: ¿CÓMO ME VISTO HOY?")
    info = elegir_datos_climaticos(usuario, ultima_sesion)
    if not info:
        return None

    print(f"\nPidiendo consejo a la IA para {info['ciudad']} "
          f"({info['temperatura']} °C, {info['descripcion']})...")
    consejo = obtener_consejo_ia(GEMINI_API_KEY, info)
    if consejo:
        ui.subtitulo("Consejo de vestimenta (generado con IA)")
        print(consejo)
    else:
        ui.subtitulo("Consejo básico de respaldo (sin IA, por reglas fijas)")
        print(consejo_de_respaldo(info))
    return info
