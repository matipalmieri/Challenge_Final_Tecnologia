# GuardianClima ITBA

Aplicación de consola en Python para consultar el clima, guardar un historial global de consultas, ver estadísticas de uso y recibir consejos de vestimenta generados con inteligencia artificial.

**Grupo:** Grupo 5

**Integrantes:** Alan Joaquín Luna Serrano, Juan Ignacio Monteferrario, Matías Palmieri y Máximo Rebolini

---

## 1. Requisitos

- Python 3.9 o superior (probado con Python 3.13).
- Conexión a Internet.
- Una API key gratuita de **OpenWeatherMap** y una de **Google Gemini** (ver sección 3).

## 2. Instalación del entorno

```bash
# 1) Entrar a la carpeta del proyecto
cd GuardianClima_ITBA

# 2) (Recomendado) crear y activar un entorno virtual
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

# 3) Instalar las librerías
pip install -r requirements.txt
```

Librerías usadas:

| Librería | Para qué se usa |
|---|---|
| `requests` | Peticiones HTTP a la API de OpenWeatherMap |
| `python-dotenv` | Leer las API keys desde el archivo `.env` |
| `google-genai` | SDK actual de Google Gemini (consejo IA). **No** usar el viejo `google-generativeai` |
| `openpyxl` | Solo para el script extra `generar_graficos.py` |

`csv`, `getpass`, `secrets`, `collections` y `datetime` son módulos estándar de Python (no se instalan).

## 3. Configuración de las API keys

Las keys **no están en el código** ni se entregan. Cada persona usa las suyas (no se comparten).

**Paso 1.** Copiá el archivo de ejemplo:

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

**Paso 2.** Abrí `.env` y reemplazá los valores (sin comillas ni espacios):

```
OPENWEATHER_API_KEY=tu_clave_de_openweathermap
GEMINI_API_KEY=tu_clave_de_gemini
```

**Paso 3.** Dónde conseguir las keys:

- **OpenWeatherMap:** registrate en https://openweathermap.org/ y copiá la key de la sección "API keys" de tu perfil. Una key nueva puede tardar **hasta ~2 horas** en activarse (antes da error 401).
- **Google Gemini:** entrá a https://aistudio.google.com/ con una cuenta de Google y tocá "Get API key". Es gratuita, con límites de uso.

**Paso 4 (opcional).** `GEMINI_MODEL` permite cambiar el modelo sin tocar el código. Por defecto se usa `gemini-3.8-flash`; si no está disponible, la app prueba sola con `gemini-3.5-flash-lite`, `gemini-3.6-flash` y `gemini-2.5-flash`. Los nombres cambian seguido: verificá el modelo gratuito vigente en https://ai.google.dev/gemini-api/docs/models.

`.env` está incluido en `.gitignore` para no subirlo por accidente.

**API de IA usada:** Google Gemini (capa gratuita de Google AI Studio), con el SDK `google-genai`.

## 4. Cómo ejecutar

```bash
python main.py
```

**Interfaz gráfica opcional (extra):**

```bash
python gui.py
```

Abre una ventana de escritorio hecha con Tkinter (viene con Python, no hay que instalar nada más). Tiene pantalla de acceso con pestañas de login y registro, un checklist de seguridad que se actualiza mientras escribís la contraseña, y pestañas para clima, historial, estadísticas, consejo IA y "Acerca de". Usa los mismos módulos y los mismos CSV que la consola. **No reemplaza a `main.py`**: la app de consola sigue siendo la versión principal que se evalúa.

Los archivos `usuarios_simulados.csv` e `historial_global.csv` se crean solos (con su encabezado) la primera vez, en la misma carpeta del código.

## 5. Flujo de menús

```
MENÚ DE ACCESO
├── 1. Iniciar sesión ──────────┐
├── 2. Registrar nuevo usuario ─┤ (auto-login)
└── 3. Salir                    ▼
                         MENÚ PRINCIPAL
                         ├── 1. Consultar clima actual y guardar en historial global
                         ├── 2. Ver mi historial personal de consultas por ciudad
                         ├── 3. Estadísticas globales de uso y exportar historial
                         ├── 4. Consejo IA: ¿Cómo me visto hoy?
                         ├── 5. Acerca de...
                         └── 6. Cerrar sesión ──> vuelve al Menú de Acceso
```

### Menú de Acceso

- **1. Iniciar sesión:** pide usuario y contraseña (la contraseña no se ve al escribirla) y los verifica contra `usuarios_simulados.csv`. Si fallan, permite reintentar o volver. Después de 3 intentos fallidos vuelve al menú.
- **2. Registrar nuevo usuario:** pide un nombre de usuario que no exista (3 a 20 caracteres, sin espacios) y una contraseña. La contraseña debe cumplir **8 reglas**:
  1. al menos 8 caracteres;
  2. al menos una mayúscula;
  3. al menos una minúscula;
  4. al menos un número;
  5. al menos un símbolo;
  6. no contener el nombre de usuario;
  7. no ser común ni tener secuencias obvias (`1234`, `qwerty`, `password`...);
  8. no tener espacios al principio ni al final.

  Si no cumple, la app muestra qué reglas fallaron, cómo mejorarla y un ejemplo de contraseña robusta generada al azar. Al aceptarla, pide repetirla, la guarda y entra directo al Menú Principal.
- **3. Salir:** cierra la aplicación.

### Menú Principal

- **1. Consultar clima:** ingresás una ciudad (podés agregar el país: `Córdoba,AR`). Muestra condición, temperatura, sensación térmica, mínima/máxima, humedad, viento y presión, y guarda la consulta en `historial_global.csv` con las columnas `NombreDeUsuario, Ciudad, FechaHora, Temperatura_C, Condicion_Clima, Humedad_Porcentaje, Viento_kmh`.
- **2. Mi historial por ciudad:** muestra las ciudades que consultaste, elegís una y ves tus consultas ordenadas por fecha y hora, con mínima, máxima y promedio. La búsqueda ignora mayúsculas y acentos.
- **3. Estadísticas globales:** sobre las consultas de **todos** los usuarios: ciudad más consultada (con empates), total de consultas y temperatura promedio. Además: temperatura más alta y más baja, usuarios distintos, consultas por ciudad y porcentaje de cada condición climática. Confirma que el CSV está actualizado y ofrece exportar `historial_para_excel.csv`.
- **4. Consejo IA:** elegís tu última consulta, una de tus últimas 10 o una consulta nueva, y Gemini devuelve un consejo breve de vestimenta. Si la IA falla, muestra *"No se pudo generar el consejo con IA en este momento"* con el motivo y un consejo básico de respaldo (por reglas, sin IA). La app sigue funcionando.
- **5. Acerca de...:** descripción de la app, uso de cada opción, funcionamiento interno, advertencia de seguridad sobre las contraseñas y desarrolladores.
- **6. Cerrar sesión:** vuelve al Menú de Acceso.

## 6. Gráficos (Excel)

Los gráficos se arman **aparte** a partir de `historial_global.csv`; la app no los dibuja. Hay dos formas:

**A) Automática (función extra):**
```bash
python generar_graficos.py                   # línea de la ciudad más consultada
python generar_graficos.py "Buenos Aires"    # elegir la ciudad del gráfico de líneas
```
Genera `graficos_guardianclima.xlsx` con una hoja de datos y los 3 gráficos: barras (consultas por ciudad), líneas (temperatura de una ciudad en el tiempo) y torta (distribución de condiciones climáticas).

**B) Manual:** en Excel, *Datos > Obtener datos > Desde texto/CSV*, elegir `historial_global.csv`, origen **UTF-8**, delimitador **coma**. Si Excel toma los números como texto (pasa con la configuración regional en español), usá la copia `historial_para_excel.csv` que exporta la opción 3 (separador `;` y coma decimal).

Para la entrega, el grupo consolida los CSV de cada integrante en un único `historial_global.csv` con suficientes registros (varias ciudades, varios días y horarios).

## 7. Estructura del proyecto

| Archivo | Contenido |
|---|---|
| `main.py` | Punto de entrada, Menú de Acceso y Menú Principal |
| `config.py` | Rutas de los CSV, lectura del `.env`, modelo de IA, datos del grupo |
| `ui.py` | Funciones de consola: títulos, mensajes y lectura validada |
| `usuarios.py` | Registro, validación de contraseñas, login (simulado) |
| `clima.py` | Conexión con OpenWeatherMap y opción 1 |
| `historial.py` | Lectura y escritura de `historial_global.csv` y opción 2 |
| `estadisticas.py` | Estadísticas globales, exportación y opción 3 |
| `ia.py` | Prompt, conexión con Gemini, manejo de errores y opción 4 |
| `acerca.py` | Opción 5 |
| `generar_graficos.py` | Extra: Excel con los 3 gráficos |
| `gui.py` | Extra: interfaz gráfica de escritorio (Tkinter) |
| `.env.example` | Ejemplo de configuración (sin keys reales) |

## 8. Manejo de errores

La app no se cierra ante errores: ciudad inexistente (404), key inválida o sin activar (401), límite de consultas (429), sin conexión o timeout, respuesta con formato inesperado, CSV inexistente (se crea) o con filas dañadas (se ignoran), opciones de menú inválidas, falla de la IA (cuota 429, modelo 404, servicio saturado 503, key inválida, SDK sin instalar) y Ctrl+C. Además, cada opción del menú corre dentro de un `try/except` general como red de seguridad.

## 9. Funciones extra

- 8 reglas de contraseña (se piden al menos 3), con checklist visual y contraseña de ejemplo generada con `secrets`.
- Contraseña oculta al escribirla (`getpass`) y confirmación al registrarse.
- Límite de 3 intentos de login y mensaje de error genérico (no revela si existe el usuario).
- Comparación de ciudades sin importar mayúsculas ni acentos.
- Estadísticas adicionales y exportación del historial en formato Excel en español.
- Modelos de IA de respaldo si el principal no existe (404) o está saturado (503).
- Consejo básico de respaldo cuando la IA no responde.
- Script `generar_graficos.py` que arma el Excel con los 3 gráficos.
- Interfaz gráfica opcional `gui.py` (Tkinter), con checklist de contraseña en vivo y consultas en segundo plano para que la ventana no se congele. No reemplaza la app de consola.

## 10. Aviso de seguridad

La gestión de usuarios es una **simulación educativa**: `usuarios_simulados.csv` guarda las contraseñas en texto plano, lo cual es **inseguro**. En una aplicación real se guarda solo un *hash* con sal, calculado con un algoritmo lento como bcrypt, scrypt o Argon2.