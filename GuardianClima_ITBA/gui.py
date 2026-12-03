"""
gui.py  (FUNCIÓN EXTRA OPCIONAL)
------
Interfaz gráfica de escritorio para GuardianClima ITBA, hecha con Tkinter
(viene incluido con Python, no hay que instalar nada extra).

IMPORTANTE: NO reemplaza a la app de consola (main.py), que es la que se
evalúa. Es un agregado que reutiliza los mismos módulos (usuarios, clima,
historial, estadísticas, ia, acerca) y los mismos archivos CSV.

Ejecutar con:  python gui.py
"""

import contextlib
import io
import queue
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

import acerca
import clima
import estadisticas
import historial
import ia
import usuarios
from config import (ARCHIVO_EXPORT_EXCEL, GEMINI_API_KEY, INTEGRANTES,
                    NOMBRE_GRUPO, OPENWEATHER_API_KEY)

# Paleta de colores
FONDO = "#F4F7FB"
BLANCO = "#FFFFFF"
PRIMARIO = "#1F4E79"
PRIMARIO_CLARO = "#2E6DA4"
TEXTO = "#1C2833"
SUAVE = "#5D6D7E"
VERDE = "#2E7D32"
ROJO = "#C62828"
FUENTE = "Segoe UI"

SEGUNDOS_BLOQUEO = 30  # tras 3 intentos fallidos de login


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def ejecutar_capturando(funcion, *args):
    """Ejecuta una función de los módulos de consola y captura lo que imprime
    (sus mensajes de error) para mostrarlo dentro de la ventana."""
    salida = io.StringIO()
    try:
        with contextlib.redirect_stdout(salida):
            resultado = funcion(*args)
    except Exception as e:  # noqa: BLE001 - la interfaz nunca debe cerrarse
        resultado = None
        salida.write(f"[ERROR] Error inesperado: {e}")
    return resultado, limpiar_mensaje(salida.getvalue())


def limpiar_mensaje(texto):
    """Saca los prefijos de consola ([ERROR], [!], etc.) para la ventana."""
    lineas = []
    for linea in texto.strip().splitlines():
        for prefijo in ("[ERROR] ", "[OK] ", "[!] ", "[i] "):
            if linea.startswith(prefijo):
                linea = linea[len(prefijo):]
        if linea.strip():
            lineas.append(linea.strip())
    return "\n".join(lineas)


# ---------------------------------------------------------------------------
# Aplicación
# ---------------------------------------------------------------------------
class GuardianClimaApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("GuardianClima ITBA")
        self.geometry("960x680")
        self.minsize(820, 600)
        self.configure(bg=FONDO)

        self.usuario = None
        self.ultima_consulta = None
        self.intentos_fallidos = 0

        self._configurar_estilos()
        usuarios.asegurar_archivo_usuarios()
        historial.asegurar_archivo_historial()

        self.contenedor = ttk.Frame(self, style="Fondo.TFrame")
        self.contenedor.pack(fill="both", expand=True)
        self.mostrar_acceso()

    # ----------------------------------------------------------- estilos
    def _configurar_estilos(self):
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure(".", background=FONDO, foreground=TEXTO, font=(FUENTE, 11))
        estilo.configure("Fondo.TFrame", background=FONDO)
        estilo.configure("Tarjeta.TFrame", background=BLANCO)
        estilo.configure("Encabezado.TFrame", background=PRIMARIO)
        estilo.configure("TLabel", background=FONDO, foreground=TEXTO)
        estilo.configure("Tarjeta.TLabel", background=BLANCO)
        estilo.configure("Titulo.TLabel", font=(FUENTE, 22, "bold"), foreground=PRIMARIO)
        estilo.configure("Subtitulo.TLabel", font=(FUENTE, 14, "bold"), foreground=PRIMARIO, background=BLANCO)
        estilo.configure("Suave.TLabel", foreground=SUAVE)
        estilo.configure("SuaveTarjeta.TLabel", foreground=SUAVE, background=BLANCO)
        estilo.configure("Encabezado.TLabel", background=PRIMARIO, foreground=BLANCO, font=(FUENTE, 14, "bold"))
        estilo.configure("EncabezadoUsuario.TLabel", background=PRIMARIO, foreground="#D6E4F0")
        estilo.configure("Grande.TLabel", font=(FUENTE, 40, "bold"), foreground=PRIMARIO, background=BLANCO)
        estilo.configure("Primario.TButton", font=(FUENTE, 11, "bold"), foreground=BLANCO,
                         background=PRIMARIO, padding=(16, 7), borderwidth=0)
        estilo.map("Primario.TButton", background=[("disabled", "#9DB3C8"), ("active", PRIMARIO_CLARO)])
        estilo.configure("TButton", font=(FUENTE, 10), padding=(10, 5))
        estilo.configure("TNotebook", background=FONDO, borderwidth=0)
        estilo.configure("TNotebook.Tab", font=(FUENTE, 11), padding=(16, 7))
        estilo.map("TNotebook.Tab", background=[("selected", BLANCO)], foreground=[("selected", PRIMARIO)])
        estilo.configure("Treeview", font=(FUENTE, 10), rowheight=26, background=BLANCO, fieldbackground=BLANCO)
        estilo.configure("Treeview.Heading", font=(FUENTE, 10, "bold"))
        estilo.configure("TRadiobutton", background=BLANCO)
        estilo.configure("TCheckbutton", background=BLANCO)
        estilo.configure("TEntry", padding=5)

    def limpiar_pantalla(self):
        for widget in self.contenedor.winfo_children():
            widget.destroy()

    def en_segundo_plano(self, tarea, al_terminar):
        """Corre una tarea lenta (APIs) en otro hilo para que la ventana no
        se congele, y llama a al_terminar(resultado) en el hilo de Tkinter."""
        cola = queue.Queue()

        def trabajador():
            try:
                cola.put(tarea())
            except Exception as e:  # noqa: BLE001
                cola.put(e)

        def revisar():
            try:
                resultado = cola.get_nowait()
            except queue.Empty:
                self.after(100, revisar)
                return
            if isinstance(resultado, Exception):
                resultado = (None, f"Error inesperado: {resultado}")
            try:
                al_terminar(resultado)
            except tk.TclError:
                pass  # la pantalla cambió mientras se esperaba (ej. cerró sesión)

        threading.Thread(target=trabajador, daemon=True).start()
        self.after(100, revisar)

    @staticmethod
    def tarjeta(padre, **pack):
        marco = ttk.Frame(padre, style="Tarjeta.TFrame", padding=18)
        marco.pack(**pack)
        return marco

    # =================================================== MENÚ DE ACCESO
    def mostrar_acceso(self):
        self.limpiar_pantalla()
        self.usuario = None
        self.ultima_consulta = None

        cuerpo = ttk.Frame(self.contenedor, style="Fondo.TFrame", padding=24)
        cuerpo.pack(fill="both", expand=True)
        ttk.Label(cuerpo, text="GuardianClima ITBA", style="Titulo.TLabel").pack(pady=(6, 0))
        ttk.Label(cuerpo, text="Clima, historial, estadísticas y consejos con IA",
                  style="Suave.TLabel").pack(pady=(0, 14))

        pestanias = ttk.Notebook(cuerpo)
        pestanias.pack(fill="y", expand=True)
        pestanias.add(self._armar_login(pestanias), text="  Iniciar sesión  ")
        pestanias.add(self._armar_registro(pestanias), text="  Registrar nuevo usuario  ")

        ttk.Button(cuerpo, text="Salir de la aplicación", command=self.destroy).pack(pady=(12, 0))

    # ------------------------------------------------------------- login
    def _armar_login(self, padre):
        marco = ttk.Frame(padre, style="Tarjeta.TFrame", padding=28)
        ttk.Label(marco, text="Usuario", style="Tarjeta.TLabel").pack(anchor="w")
        self.login_usuario = ttk.Entry(marco, width=38)
        self.login_usuario.pack(fill="x", pady=(2, 12))
        ttk.Label(marco, text="Contraseña", style="Tarjeta.TLabel").pack(anchor="w")
        self.login_password = ttk.Entry(marco, width=38, show="•")
        self.login_password.pack(fill="x", pady=(2, 18))
        self.boton_login = ttk.Button(marco, text="Ingresar", style="Primario.TButton", command=self.iniciar_sesion)
        self.boton_login.pack()
        self.login_mensaje = tk.Label(marco, text="", bg=BLANCO, fg=ROJO, font=(FUENTE, 10), wraplength=420)
        self.login_mensaje.pack(pady=(14, 0))

        for campo in (self.login_usuario, self.login_password):
            campo.bind("<Return>", lambda _e: self.iniciar_sesion())
        self.login_usuario.focus_set()
        return marco

    def iniciar_sesion(self):
        if str(self.boton_login["state"]) == "disabled":
            return
        username = self.login_usuario.get().strip()
        password = self.login_password.get()
        if not username or not password:
            self.login_mensaje.config(text="Completá usuario y contraseña.", fg=ROJO)
            return

        usuario = usuarios.autenticar(username, password)
        if usuario:
            self.intentos_fallidos = 0
            self.mostrar_principal(usuario)
            return

        self.intentos_fallidos += 1
        self.login_password.delete(0, "end")
        if self.intentos_fallidos >= usuarios.MAX_INTENTOS_LOGIN:
            # Freno a ataques de fuerza bruta: se bloquea el botón un rato.
            self.intentos_fallidos = 0
            self.boton_login.state(["disabled"])
            self.login_mensaje.config(
                text=f"Demasiados intentos fallidos. Esperá {SEGUNDOS_BLOQUEO} segundos.", fg=ROJO)
            self.after(SEGUNDOS_BLOQUEO * 1000, self._desbloquear_login)
        else:
            # Mensaje genérico: no revela si existe el usuario.
            self.login_mensaje.config(
                text=f"Usuario o contraseña incorrectos "
                     f"({self.intentos_fallidos}/{usuarios.MAX_INTENTOS_LOGIN}).", fg=ROJO)

    def _desbloquear_login(self):
        try:
            self.boton_login.state(["!disabled"])
            self.login_mensaje.config(text="Ya podés volver a intentar.", fg=SUAVE)
        except tk.TclError:
            pass

    # ---------------------------------------------------------- registro
    def _armar_registro(self, padre):
        marco = ttk.Frame(padre, style="Tarjeta.TFrame", padding=22)
        columnas = ttk.Frame(marco, style="Tarjeta.TFrame")
        columnas.pack(fill="x")

        # Columna izquierda: datos del usuario y botones
        formulario = ttk.Frame(columnas, style="Tarjeta.TFrame")
        formulario.pack(side="left", fill="y", anchor="n", padx=(0, 28))
        ttk.Label(formulario, text="Nuevo usuario (3 a 20 caracteres, sin espacios)",
                  style="Tarjeta.TLabel").pack(anchor="w")
        self.reg_usuario = ttk.Entry(formulario, width=36)
        self.reg_usuario.pack(fill="x", pady=(2, 8))
        ttk.Label(formulario, text="Contraseña", style="Tarjeta.TLabel").pack(anchor="w")
        self.reg_password = ttk.Entry(formulario, width=36, show="•")
        self.reg_password.pack(fill="x", pady=(2, 8))
        ttk.Label(formulario, text="Repetí la contraseña", style="Tarjeta.TLabel").pack(anchor="w")
        self.reg_password2 = ttk.Entry(formulario, width=36, show="•")
        self.reg_password2.pack(fill="x", pady=(2, 4))
        self.ver_password = tk.BooleanVar(value=False)
        ttk.Checkbutton(formulario, text="Mostrar contraseña", variable=self.ver_password,
                        command=self._alternar_visibilidad).pack(anchor="w", pady=(0, 12))
        ttk.Button(formulario, text="Registrarme", style="Primario.TButton",
                   command=self.registrar).pack(fill="x")
        ttk.Button(formulario, text="Sugerir contraseña segura",
                   command=self._sugerir_password).pack(fill="x", pady=(8, 0))

        # Columna derecha: checklist que se actualiza mientras se escribe
        requisitos = ttk.Frame(columnas, style="Tarjeta.TFrame")
        requisitos.pack(side="left", fill="both", expand=True, anchor="n")
        ttk.Label(requisitos, text="Requisitos de seguridad", style="Subtitulo.TLabel").pack(anchor="w", pady=(0, 4))
        self.etiquetas_reglas = []
        for regla in usuarios._reglas_contrasena(""):
            etiqueta = tk.Label(requisitos, text=f"✘  {regla['nombre']}", bg=BLANCO, fg=SUAVE,
                                font=(FUENTE, 10), anchor="w", justify="left", wraplength=330)
            etiqueta.pack(fill="x", pady=1)
            self.etiquetas_reglas.append(etiqueta)

        self.reg_mensaje = tk.Label(marco, text="", bg=BLANCO, fg=ROJO, font=(FUENTE, 10),
                                    wraplength=720, justify="left", anchor="w")
        self.reg_mensaje.pack(pady=(14, 0), fill="x")

        for campo in (self.reg_usuario, self.reg_password):
            campo.bind("<KeyRelease>", lambda _e: self._actualizar_checklist())
        self.reg_password2.bind("<Return>", lambda _e: self.registrar())
        return marco

    def _alternar_visibilidad(self):
        caracter = "" if self.ver_password.get() else "•"
        self.reg_password.config(show=caracter)
        self.reg_password2.config(show=caracter)

    def _actualizar_checklist(self):
        reglas = usuarios._reglas_contrasena(self.reg_password.get(), self.reg_usuario.get().strip())
        escribio_algo = bool(self.reg_password.get())
        for etiqueta, regla in zip(self.etiquetas_reglas, reglas):
            if regla["cumple"] and escribio_algo:
                etiqueta.config(text=f"✔  {regla['nombre']}", fg=VERDE)
            else:
                etiqueta.config(text=f"✘  {regla['nombre']}", fg=ROJO if escribio_algo else SUAVE)

    def _sugerir_password(self):
        sugerida = usuarios.generar_contrasena_sugerida()
        for campo in (self.reg_password, self.reg_password2):
            campo.delete(0, "end")
            campo.insert(0, sugerida)
        self.ver_password.set(True)
        self._alternar_visibilidad()
        self._actualizar_checklist()
        self.reg_mensaje.config(text=f"Contraseña sugerida: {sugerida}\nAnotala en un lugar seguro antes de registrarte.",
                                fg=PRIMARIO)

    def registrar(self):
        username = self.reg_usuario.get().strip()
        password = self.reg_password.get()

        valido, mensaje = usuarios.validar_username(username)
        if not valido:
            self.reg_mensaje.config(text=mensaje, fg=ROJO)
            return
        if usuarios.usuario_existe(username):
            self.reg_mensaje.config(text=f"El usuario '{username}' ya existe. Elegí otro nombre.", fg=ROJO)
            return

        es_valida, reglas = usuarios.validar_contrasena(password, username)
        if not es_valida:
            incumplidas = [r for r in reglas if not r["cumple"]]
            self.reg_mensaje.config(
                text="Tu contraseña no cumple con: " + "; ".join(r["nombre"].lower() for r in incumplidas)
                     + ".\nPara una más segura, considerá: " + "; ".join(r["recomendacion"] for r in incumplidas) + ".",
                fg=ROJO)
            self._actualizar_checklist()
            return
        if password != self.reg_password2.get():
            self.reg_mensaje.config(text="Las contraseñas no coinciden.", fg=ROJO)
            return

        _, error = ejecutar_capturando(usuarios.guardar_usuario, username, password)
        if error:
            self.reg_mensaje.config(text=error, fg=ROJO)
            return
        messagebox.showinfo("Registro exitoso", f"Usuario '{username}' registrado. ¡Bienvenido/a!")
        self.mostrar_principal(username)  # auto-login

    # =================================================== MENÚ PRINCIPAL
    def mostrar_principal(self, usuario):
        self.limpiar_pantalla()
        self.usuario = usuario

        encabezado = ttk.Frame(self.contenedor, style="Encabezado.TFrame", padding=(20, 12))
        encabezado.pack(fill="x")
        ttk.Label(encabezado, text="GuardianClima ITBA", style="Encabezado.TLabel").pack(side="left")
        ttk.Button(encabezado, text="Cerrar sesión", command=self.cerrar_sesion).pack(side="right")
        ttk.Label(encabezado, text=f"Usuario: {usuario}   ", style="EncabezadoUsuario.TLabel").pack(side="right")

        if not OPENWEATHER_API_KEY or not GEMINI_API_KEY:
            faltan = [n for n, k in (("OPENWEATHER_API_KEY", OPENWEATHER_API_KEY),
                                     ("GEMINI_API_KEY", GEMINI_API_KEY)) if not k]
            tk.Label(self.contenedor, text=f"Atención: falta {', '.join(faltan)} en el archivo .env",
                     bg="#FFF4E5", fg="#8A5300", font=(FUENTE, 10), pady=6).pack(fill="x")

        self.pestanias = ttk.Notebook(self.contenedor)
        self.pestanias.pack(fill="both", expand=True, padx=16, pady=14)
        self.pestanias.add(self._armar_clima(), text="  Consultar clima  ")
        self.pestanias.add(self._armar_historial(), text="  Mi historial  ")
        self.pestanias.add(self._armar_estadisticas(), text="  Estadísticas  ")
        self.pestanias.add(self._armar_ia(), text="  Consejo IA  ")
        self.pestanias.add(self._armar_acerca(), text="  Acerca de...  ")
        self.pestanias.bind("<<NotebookTabChanged>>", self._al_cambiar_pestania)

    def cerrar_sesion(self):
        if messagebox.askyesno("Cerrar sesión", f"¿Cerrar la sesión de {self.usuario}?"):
            self.mostrar_acceso()

    def _al_cambiar_pestania(self, _evento):
        indice = self.pestanias.index("current")
        if indice == 1:
            self.refrescar_ciudades_historial()
        elif indice == 2:
            self.refrescar_estadisticas()
        elif indice == 3:
            self.refrescar_opciones_ia()

    # --------------------------------------------- Opción 1: clima
    def _armar_clima(self):
        marco = ttk.Frame(self.pestanias, style="Tarjeta.TFrame", padding=24)
        fila = ttk.Frame(marco, style="Tarjeta.TFrame")
        fila.pack(fill="x")
        ttk.Label(fila, text="Ciudad:", style="Tarjeta.TLabel").pack(side="left")
        self.clima_ciudad = ttk.Entry(fila, width=34)
        self.clima_ciudad.pack(side="left", padx=8)
        self.clima_ciudad.bind("<Return>", lambda _e: self.consultar_clima())
        self.boton_clima = ttk.Button(fila, text="Consultar y guardar", style="Primario.TButton",
                                      command=self.consultar_clima)
        self.boton_clima.pack(side="left")
        ttk.Label(marco, text="Ej.: Buenos Aires · Rosario,AR · Madrid", style="SuaveTarjeta.TLabel").pack(anchor="w", pady=(4, 0))

        self.clima_estado = tk.Label(marco, text="", bg=BLANCO, fg=SUAVE, font=(FUENTE, 10),
                                     wraplength=760, justify="left")
        self.clima_estado.pack(anchor="w", pady=(12, 6))

        resultado = ttk.Frame(marco, style="Tarjeta.TFrame")
        resultado.pack(fill="both", expand=True)
        izquierda = ttk.Frame(resultado, style="Tarjeta.TFrame")
        izquierda.pack(side="left", fill="y", padx=(0, 40))
        self.clima_lugar = ttk.Label(izquierda, text="", style="Subtitulo.TLabel")
        self.clima_lugar.pack(anchor="w")
        self.clima_temp = ttk.Label(izquierda, text="", style="Grande.TLabel")
        self.clima_temp.pack(anchor="w")
        self.clima_desc = ttk.Label(izquierda, text="", style="SuaveTarjeta.TLabel", font=(FUENTE, 13))
        self.clima_desc.pack(anchor="w")

        derecha = ttk.Frame(resultado, style="Tarjeta.TFrame")
        derecha.pack(side="left", fill="both", expand=True, pady=(6, 0))
        self.clima_detalles = {}
        for i, clave in enumerate(["Sensación térmica", "Mínima / Máxima", "Humedad", "Viento", "Presión", "Consultado"]):
            ttk.Label(derecha, text=clave, style="SuaveTarjeta.TLabel").grid(row=i, column=0, sticky="w", pady=3)
            valor = ttk.Label(derecha, text="—", style="Tarjeta.TLabel", font=(FUENTE, 11, "bold"))
            valor.grid(row=i, column=1, sticky="w", padx=16, pady=3)
            self.clima_detalles[clave] = valor
        return marco

    def _obtener_y_guardar_clima(self, ciudad):
        """Tarea en segundo plano: pide el clima y lo guarda en el historial.
        Devuelve (info o None, mensaje de error)."""
        datos, error = ejecutar_capturando(clima.obtener_clima_ciudad_owm, ciudad, OPENWEATHER_API_KEY)
        if not datos:
            return None, error or "No se pudo obtener el clima."
        info, error = ejecutar_capturando(clima.extraer_datos_clima, datos)
        if not info:
            return None, error
        guardado, error = ejecutar_capturando(historial.guardar_consulta, self.usuario, info)
        return info, ("" if guardado else error)

    def consultar_clima(self):
        ciudad = self.clima_ciudad.get().strip()
        if not ciudad:
            self.clima_estado.config(text="Escribí el nombre de una ciudad.", fg=ROJO)
            return
        if not OPENWEATHER_API_KEY:
            self.clima_estado.config(text="Falta OPENWEATHER_API_KEY en el archivo .env (ver README.md).", fg=ROJO)
            return
        self.boton_clima.state(["disabled"])
        self.clima_estado.config(text=f"Consultando el clima en {ciudad}...", fg=SUAVE)
        self.en_segundo_plano(lambda: self._obtener_y_guardar_clima(ciudad), self._mostrar_clima)

    def _mostrar_clima(self, resultado):
        info, error = resultado
        self.boton_clima.state(["!disabled"])
        if not info:
            self.clima_estado.config(text=error, fg=ROJO)
            for etiqueta in (self.clima_lugar, self.clima_temp, self.clima_desc):
                etiqueta.config(text="")
            for etiqueta in self.clima_detalles.values():
                etiqueta.config(text="—")
            return
        self.ultima_consulta = info
        lugar = f"{info['ciudad']}, {info['pais']}" if info.get("pais") else info["ciudad"]
        self.clima_lugar.config(text=lugar)
        self.clima_temp.config(text=f"{info['temperatura']} °C")
        self.clima_desc.config(text=info["descripcion"].capitalize())
        self.clima_detalles["Sensación térmica"].config(text=f"{info['sensacion']} °C")
        self.clima_detalles["Mínima / Máxima"].config(text=f"{info['temp_min']} °C / {info['temp_max']} °C")
        self.clima_detalles["Humedad"].config(text=f"{info['humedad']} %")
        self.clima_detalles["Viento"].config(text=f"{info['viento_kmh']} km/h")
        self.clima_detalles["Presión"].config(text=f"{info['presion']} hPa" if info.get("presion") else "—")
        self.clima_detalles["Consultado"].config(text=info["fecha_hora"])
        if error:
            self.clima_estado.config(text=error, fg=ROJO)
        else:
            self.clima_estado.config(text="✔ Consulta guardada en historial_global.csv", fg=VERDE)

    # --------------------------------------------- Opción 2: historial
    def _armar_historial(self):
        marco = ttk.Frame(self.pestanias, style="Tarjeta.TFrame", padding=24)
        fila = ttk.Frame(marco, style="Tarjeta.TFrame")
        fila.pack(fill="x")
        ttk.Label(fila, text="Ciudad:", style="Tarjeta.TLabel").pack(side="left")
        self.hist_ciudad = ttk.Combobox(fila, width=30, state="readonly")
        self.hist_ciudad.pack(side="left", padx=8)
        self.hist_ciudad.bind("<<ComboboxSelected>>", lambda _e: self.mostrar_historial())

        columnas = ("fecha", "hora", "temp", "hum", "viento", "condicion")
        titulos = ("Fecha", "Hora", "Temp. (°C)", "Humedad (%)", "Viento (km/h)", "Condición")
        anchos = (110, 90, 100, 110, 120, 220)
        self.hist_tabla = ttk.Treeview(marco, columns=columnas, show="headings", height=12)
        for col, titulo, ancho in zip(columnas, titulos, anchos):
            self.hist_tabla.heading(col, text=titulo)
            self.hist_tabla.column(col, width=ancho, anchor="w" if col == "condicion" else "center")
        self.hist_tabla.pack(fill="both", expand=True, pady=(14, 8))
        self.hist_resumen = ttk.Label(marco, text="", style="SuaveTarjeta.TLabel")
        self.hist_resumen.pack(anchor="w")
        return marco

    def refrescar_ciudades_historial(self):
        propias = historial.consultas_de_usuario(self.usuario)
        ciudades = sorted({r["Ciudad"] for r in propias})
        self.hist_ciudad["values"] = ciudades
        if not ciudades:
            self.hist_tabla.delete(*self.hist_tabla.get_children())
            self.hist_resumen.config(text="Todavía no hiciste consultas. Usá la pestaña 'Consultar clima'.")
        elif self.hist_ciudad.get() not in ciudades:
            self.hist_ciudad.set(ciudades[0])
            self.mostrar_historial()
        else:
            self.mostrar_historial()

    def mostrar_historial(self):
        buscada = historial.normalizar(self.hist_ciudad.get())
        filas = [r for r in historial.consultas_de_usuario(self.usuario)
                 if historial.normalizar(r["Ciudad"]) == buscada]
        self.hist_tabla.delete(*self.hist_tabla.get_children())
        for r in filas:  # ya vienen ordenadas por fecha y hora
            fecha, _, hora = r["FechaHora"].partition(" ")
            self.hist_tabla.insert("", "end", values=(
                fecha, hora, f"{r['Temperatura_C']:.1f}", f"{r['Humedad_Porcentaje']:.0f}",
                f"{r['Viento_kmh']:.1f}", r["Condicion_Clima"].capitalize()))
        if filas:
            temps = [r["Temperatura_C"] for r in filas]
            self.hist_resumen.config(text=f"{len(filas)} consulta(s)  ·  Mínima {min(temps):.1f} °C  ·  "
                                          f"Máxima {max(temps):.1f} °C  ·  Promedio {sum(temps) / len(temps):.1f} °C")

    # --------------------------------------------- Opción 3: estadísticas
    def _armar_estadisticas(self):
        marco = ttk.Frame(self.pestanias, style="Tarjeta.TFrame", padding=24)
        self.est_resumen = ttk.Frame(marco, style="Tarjeta.TFrame")
        self.est_resumen.pack(fill="x")
        self.est_valores = {}
        claves = ["Número total de consultas", "Ciudad más consultada", "Temperatura promedio",
                  "Temperatura más alta", "Temperatura más baja", "Usuarios distintos"]
        for i, clave in enumerate(claves):
            ttk.Label(self.est_resumen, text=clave, style="SuaveTarjeta.TLabel").grid(row=i, column=0, sticky="w", pady=2)
            valor = ttk.Label(self.est_resumen, text="—", style="Tarjeta.TLabel", font=(FUENTE, 11, "bold"))
            valor.grid(row=i, column=1, sticky="w", padx=16, pady=2)
            self.est_valores[clave] = valor

        tablas = ttk.Frame(marco, style="Tarjeta.TFrame")
        tablas.pack(fill="both", expand=True, pady=(16, 8))
        self.est_ciudades = self._tabla_simple(tablas, ("Ciudad", "Consultas"), (200, 100))
        self.est_condiciones = self._tabla_simple(tablas, ("Condición", "Consultas", "%"), (200, 90, 70))

        pie = ttk.Frame(marco, style="Tarjeta.TFrame")
        pie.pack(fill="x")
        ttk.Button(pie, text="Actualizar", command=self.refrescar_estadisticas).pack(side="left")
        ttk.Button(pie, text="Exportar copia para Excel (; y coma decimal)",
                   command=self.exportar_excel).pack(side="left", padx=8)
        self.est_mensaje = tk.Label(marco, text="", bg=BLANCO, fg=SUAVE, font=(FUENTE, 10),
                                    wraplength=760, justify="left")
        self.est_mensaje.pack(anchor="w", pady=(8, 0))
        return marco

    @staticmethod
    def _tabla_simple(padre, titulos, anchos):
        tabla = ttk.Treeview(padre, columns=titulos, show="headings", height=8)
        for titulo, ancho in zip(titulos, anchos):
            tabla.heading(titulo, text=titulo)
            tabla.column(titulo, width=ancho, anchor="w" if titulo in ("Ciudad", "Condición") else "center")
        tabla.pack(side="left", fill="both", expand=True, padx=(0, 16))
        return tabla

    def refrescar_estadisticas(self):
        registros = historial.leer_historial()
        est = estadisticas.calcular_estadisticas(registros)
        self.est_ciudades.delete(*self.est_ciudades.get_children())
        self.est_condiciones.delete(*self.est_condiciones.get_children())
        if not est:
            for valor in self.est_valores.values():
                valor.config(text="—")
            self.est_mensaje.config(text="El historial está vacío. Hacé algunas consultas de clima primero.", fg=SUAVE)
            return

        rmax, rmin = est["registro_max"], est["registro_min"]
        self.est_valores["Número total de consultas"].config(text=str(est["total"]))
        self.est_valores["Ciudad más consultada"].config(
            text=f"{', '.join(est['ciudades_top'])} ({est['consultas_top']} consulta(s))")
        self.est_valores["Temperatura promedio"].config(text=f"{est['temp_promedio']:.1f} °C")
        self.est_valores["Temperatura más alta"].config(text=f"{rmax['Temperatura_C']:.1f} °C ({rmax['Ciudad']})")
        self.est_valores["Temperatura más baja"].config(text=f"{rmin['Temperatura_C']:.1f} °C ({rmin['Ciudad']})")
        self.est_valores["Usuarios distintos"].config(text=str(est["usuarios"]))
        for ciudad, cantidad in est["por_ciudad"].most_common():
            self.est_ciudades.insert("", "end", values=(ciudad, cantidad))
        for condicion, cantidad in est["por_condicion"].most_common():
            self.est_condiciones.insert("", "end", values=(
                condicion.capitalize(), cantidad, f"{cantidad / est['total'] * 100:.1f}"))
        self.est_mensaje.config(text=f"historial_global.csv actualizado con {est['total']} registros. "
                                     "Es la fuente de datos de los gráficos.", fg=SUAVE)

    def exportar_excel(self):
        registros = historial.leer_historial()
        if not registros:
            self.est_mensaje.config(text="No hay datos para exportar.", fg=ROJO)
            return
        try:
            estadisticas.exportar_para_excel(registros)
            self.est_mensaje.config(text=f"✔ Copia exportada en: {ARCHIVO_EXPORT_EXCEL}", fg=VERDE)
        except OSError as e:
            self.est_mensaje.config(text=f"No se pudo exportar (¿está abierta en Excel?): {e}", fg=ROJO)

    # --------------------------------------------- Opción 4: consejo IA
    def _armar_ia(self):
        marco = ttk.Frame(self.pestanias, style="Tarjeta.TFrame", padding=24)
        ttk.Label(marco, text="¿Con qué datos de clima querés el consejo?", style="Subtitulo.TLabel").pack(anchor="w")

        self.ia_origen = tk.StringVar(value="ultima")
        opciones = ttk.Frame(marco, style="Tarjeta.TFrame")
        opciones.pack(fill="x", pady=(8, 0))
        ttk.Radiobutton(opciones, text="Mi última consulta", value="ultima",
                        variable=self.ia_origen).grid(row=0, column=0, sticky="w", pady=3)
        self.ia_ultima = ttk.Label(opciones, text="", style="SuaveTarjeta.TLabel")
        self.ia_ultima.grid(row=0, column=1, sticky="w", padx=10)
        ttk.Radiobutton(opciones, text="Una de mi historial", value="historial",
                        variable=self.ia_origen).grid(row=1, column=0, sticky="w", pady=3)
        self.ia_historial = ttk.Combobox(opciones, width=60, state="readonly")
        self.ia_historial.grid(row=1, column=1, sticky="w", padx=10)
        self.ia_historial.bind("<<ComboboxSelected>>", lambda _e: self.ia_origen.set("historial"))
        ttk.Radiobutton(opciones, text="Una consulta nueva", value="nueva",
                        variable=self.ia_origen).grid(row=2, column=0, sticky="w", pady=3)
        self.ia_ciudad = ttk.Entry(opciones, width=30)
        self.ia_ciudad.grid(row=2, column=1, sticky="w", padx=10)
        self.ia_ciudad.bind("<FocusIn>", lambda _e: self.ia_origen.set("nueva"))

        self.boton_ia = ttk.Button(marco, text="Pedir consejo", style="Primario.TButton", command=self.pedir_consejo)
        self.boton_ia.pack(anchor="w", pady=14)
        self.ia_estado = tk.Label(marco, text="", bg=BLANCO, fg=SUAVE, font=(FUENTE, 10),
                                  wraplength=760, justify="left")
        self.ia_estado.pack(anchor="w")
        self.ia_texto = scrolledtext.ScrolledText(marco, height=10, wrap="word", font=(FUENTE, 11),
                                                  relief="flat", bg=FONDO, padx=12, pady=10)
        self.ia_texto.pack(fill="both", expand=True, pady=(6, 0))
        self.ia_texto.config(state="disabled")
        self._registros_ia = []
        return marco

    def refrescar_opciones_ia(self):
        ultima = self.ultima_consulta or historial.ultima_consulta_de_usuario(self.usuario)
        self.ia_ultima.config(text=(f"{ultima['ciudad']}, {ultima['temperatura']} °C, {ultima['descripcion']}"
                                    if ultima else "(todavía no tenés consultas)"))
        self._registros_ia = historial.consultas_de_usuario(self.usuario)[-10:][::-1]
        self.ia_historial["values"] = [
            f"{r['FechaHora']}  ·  {r['Ciudad']}  ·  {r['Temperatura_C']:.1f} °C  ·  {r['Condicion_Clima']}"
            for r in self._registros_ia]

    def _escribir_consejo(self, texto):
        self.ia_texto.config(state="normal")
        self.ia_texto.delete("1.0", "end")
        self.ia_texto.insert("1.0", texto)
        self.ia_texto.config(state="disabled")

    def pedir_consejo(self):
        origen = self.ia_origen.get()
        info = None
        if origen == "ultima":
            info = self.ultima_consulta or historial.ultima_consulta_de_usuario(self.usuario)
            if not info:
                self.ia_estado.config(text="No tenés consultas todavía. Elegí 'Una consulta nueva'.", fg=ROJO)
                return
        elif origen == "historial":
            indice = self.ia_historial.current()
            if indice < 0:
                self.ia_estado.config(text="Elegí una consulta de la lista.", fg=ROJO)
                return
            info = historial.registro_a_info(self._registros_ia[indice])
        else:
            ciudad = self.ia_ciudad.get().strip()
            if not ciudad:
                self.ia_estado.config(text="Escribí una ciudad para la consulta nueva.", fg=ROJO)
                return
            if not OPENWEATHER_API_KEY:
                self.ia_estado.config(text="Falta OPENWEATHER_API_KEY en el archivo .env.", fg=ROJO)
                return

        self.boton_ia.state(["disabled"])
        self.ia_estado.config(text="Pidiendo el consejo a la IA...", fg=SUAVE)
        self._escribir_consejo("")

        def tarea():
            datos = info
            if datos is None:  # consulta nueva: primero el clima
                datos, error = self._obtener_y_guardar_clima(self.ia_ciudad.get().strip())
                if not datos:
                    return None, None, error
            consejo, error = ejecutar_capturando(ia.obtener_consejo_ia, GEMINI_API_KEY, datos)
            return datos, consejo, error

        self.en_segundo_plano(tarea, self._mostrar_consejo)

    def _mostrar_consejo(self, resultado):
        self.boton_ia.state(["!disabled"])
        if len(resultado) == 2:  # error inesperado devuelto por en_segundo_plano
            resultado = (None, None, resultado[1])
        datos, consejo, error = resultado
        if datos is None:
            self.ia_estado.config(text=error or "No se pudo obtener el clima.", fg=ROJO)
            return
        if datos is not self.ultima_consulta and "pais" in datos:
            self.ultima_consulta = datos  # fue una consulta nueva
        encabezado = f"{datos['ciudad']}: {datos['temperatura']} °C, {datos['descripcion']}\n\n"
        if consejo:
            self.ia_estado.config(text="✔ Consejo generado con IA (Google Gemini)", fg=VERDE)
            self._escribir_consejo(encabezado + consejo)
        else:
            self.ia_estado.config(text=error or ia.MENSAJE_FALLA, fg=ROJO)
            self._escribir_consejo(encabezado + "Consejo básico de respaldo (sin IA, por reglas fijas):\n"
                                   + ia.consejo_de_respaldo(datos))
        self.refrescar_opciones_ia()

    # --------------------------------------------- Opción 5: acerca de
    def _armar_acerca(self):
        marco = ttk.Frame(self.pestanias, style="Tarjeta.TFrame", padding=16)
        texto = scrolledtext.ScrolledText(marco, wrap="word", font=(FUENTE, 11), relief="flat",
                                          bg=BLANCO, padx=12, pady=8)
        texto.pack(fill="both", expand=True)
        texto.tag_configure("titulo", font=(FUENTE, 13, "bold"), foreground=PRIMARIO, spacing1=10, spacing3=4)
        for i, (encabezado, contenido) in enumerate(acerca.SECCIONES, start=1):
            texto.insert("end", f"{i}. {encabezado}\n", "titulo")
            texto.insert("end", contenido.strip("\n") + "\n")
        texto.insert("end", "INTERFAZ GRÁFICA (EXTRA)\n", "titulo")
        texto.insert("end", "Esta ventana es un agregado opcional hecho con Tkinter. Usa los mismos módulos y "
                            "archivos CSV que la app de consola (main.py), que sigue siendo la versión principal.\n")
        texto.insert("end", "DESARROLLADORES\n", "titulo")
        texto.insert("end", f"Grupo: {NOMBRE_GRUPO}\n" + "\n".join(f"  - {n}" for n in INTEGRANTES)
                     + "\n\nChallenge Tecnológico Integrador - ITBA\n")
        texto.config(state="disabled")
        return marco


if __name__ == "__main__":
    GuardianClimaApp().mainloop()
