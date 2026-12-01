#Felix Balderrama Felipe de Jesus
#Ruiz Estrella Victor Josue
#Este programa es un juego de loteria en linea multijugador.
"""
loteria_gui.py — Interfaz gráfica para el gritón (servidor) de la Lotería.

Toda la lógica del juego está en loteria.py; aquí solo se muestra y se controla.
Uso:  python loteria_gui.py
Los jugadores se conectan igual que antes:
      python loteria.py jugador --host IP --puerto 5050
"""
import os
import queue
import socket
import sys
import threading
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

import loteria as P

FONDO = "#1e2a38"
PANEL = "#263445"
TEXTO = "#f2f2f2"
APAGADO = "#8a9bb0"
CARTA_BASE = "#3a4a5e"
CARTA_CANTADA = "#f0b429"
CASILLA_MARCADA = "#2e8b57"
CASILLA_CANTADA = "#7a5f1d"


def limpiar(texto):
    """Tk no admite emojis (caracteres fuera del plano básico); se quitan para mostrar."""
    return "".join(ch for ch in str(texto) if ord(ch) <= 0xFFFF)


class ServidorGUI(P.ServidorLoteria):
    """El mismo servidor, pero avisa a la ventana de cada evento por una cola."""

    def __init__(self, cola, *args):
        super().__init__(*args)
        self.cola = cola

    def difundir(self, mensaje):
        super().difundir(mensaje)
        self.cola.put(("msg", mensaje))

    def registrar_reclamo(self, jugador, declaradas, reales, ganó, figura=""):
        super().registrar_reclamo(jugador, declaradas, reales, ganó, figura)
        self.cola.put(("reclamo", jugador.nombre, figura, ganó, len(declaradas)))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Lotería Mexicana · Gritón")
        self.configure(bg=FONDO)
        self.minsize(1000, 660)
        self.cola = queue.Queue()
        self.srv = ServidorGUI(self.cola, P.PUERTO_DEFAULT, 5.0, "llena")
        self.ocupado = False
        self.seleccion = None
        self.labels_cartas = {}
        self.labels_tabla = []
        self.fotos = {}                      # (id, ancho) -> imagen de Tk ya reducida
        self._construir()
        self._abrir_red()
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.after(150, self._procesar_cola)
        self.after(1000, self._refrescar)

    # ---------- construcción de la ventana ----------
    def _lbl(self, padre, texto, tam=10, negrita=False, color=TEXTO, **extra):
        fuente = ("Segoe UI", tam, "bold" if negrita else "normal")
        etiqueta = tk.Label(padre, text=texto, bg=padre["bg"], fg=color, font=fuente,
                            anchor="w", justify="left", **extra)
        etiqueta.pack(fill="x", pady=(6, 0))
        return etiqueta

    def _construir(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        izq = tk.Frame(self, bg=PANEL, padx=12, pady=12)
        izq.grid(row=0, column=0, sticky="nsew", padx=(12, 6), pady=12)
        self._lbl(izq, "Gritón (servidor)", 16, True)
        self.lbl_ip = self._lbl(izq, "", 9, color=APAGADO, wraplength=240)
        self._lbl(izq, "Modo de juego", 10, True)
        self.combo = ttk.Combobox(izq, state="readonly", width=34,
                                  values=[desc for desc, _ in P.MODOS.values()])
        self.combo.current(list(P.MODOS).index(self.srv.modo))
        self.combo.pack(fill="x", pady=(2, 0))
        self._lbl(izq, "Segundos entre cartas", 10, True)
        self.spin = tk.Spinbox(izq, from_=1, to=60, increment=1, width=6)
        self.spin.delete(0, "end")
        self.spin.insert(0, str(int(self.srv.intervalo)))
        self.spin.pack(anchor="w", pady=(2, 0))
        self.btn_empezar = tk.Button(izq, text="▶  Empezar ronda", bg="#2e8b57", fg="white",
                                     font=("Segoe UI", 11, "bold"), relief="flat",
                                     command=self._empezar)
        self.btn_empezar.pack(fill="x", pady=(14, 4), ipady=6)
        tk.Button(izq, text="Cerrar servidor", bg="#7a2e2e", fg="white", relief="flat",
                  font=("Segoe UI", 10), command=self._cerrar).pack(fill="x", ipady=3)
        self._lbl(izq, "Jugadores conectados", 10, True)
        self.lista = tk.Listbox(izq, height=10, bg=FONDO, fg=TEXTO, relief="flat",
                                selectbackground="#2e8b57", font=("Segoe UI", 10))
        self.lista.pack(fill="both", expand=True, pady=(2, 0))
        self.lista.bind("<<ListboxSelect>>", self._al_elegir)
        self._lbl(izq, "Figuras ganadas", 10, True)
        self.lbl_premios = self._lbl(izq, "—", 10, color=CARTA_CANTADA, wraplength=240)

        centro = tk.Frame(self, bg=FONDO, padx=6, pady=12)
        centro.grid(row=0, column=1, sticky="nsew", pady=12)
        centro.columnconfigure(0, weight=1)
        self.lbl_contador = tk.Label(centro, text="Cartas cantadas: 0/54", bg=FONDO,
                                     fg=APAGADO, font=("Segoe UI", 10))
        self.lbl_contador.pack(anchor="w")
        self.img_actual = tk.Label(centro, bg=FONDO)
        self.img_actual.pack(pady=(2, 0))
        self.lbl_actual = tk.Label(centro, text="—", bg=FONDO, fg=CARTA_CANTADA,
                                   font=("Segoe UI", 26, "bold"))
        self.lbl_actual.pack(pady=(4, 0))
        self.lbl_dicho = tk.Label(centro, text="", bg=FONDO, fg=TEXTO, wraplength=620,
                                  font=("Segoe UI", 12, "italic"))
        self.lbl_dicho.pack(pady=(0, 10))
        rejilla = tk.Frame(centro, bg=FONDO)
        rejilla.pack()
        for id_carta in P.CARTAS:
            nombre = P.CARTAS[id_carta][0]
            etiqueta = tk.Label(rejilla, text=str(id_carta), compound="top",
                                bg=CARTA_BASE, fg=TEXTO, font=("Segoe UI", 8))
            fila, col = divmod(id_carta - 1, 9)
            etiqueta.grid(row=fila, column=col, padx=2, pady=2)
            self.labels_cartas[id_carta] = etiqueta

        der = tk.Frame(self, bg=PANEL, padx=12, pady=12)
        der.grid(row=0, column=2, sticky="nsew", padx=(6, 12), pady=12)
        self.lbl_tabla_titulo = self._lbl(der, "Elige un jugador", 12, True)
        self._lbl(der, "Verde = marcada · Ámbar = ya cantada y sin marcar",
                  9, color=APAGADO, wraplength=300)
        cuadricula = tk.Frame(der, bg=PANEL)
        cuadricula.pack(pady=(10, 0))
        for f in range(P.TAM):
            fila_labels = []
            for c in range(P.TAM):
                etiqueta = tk.Label(cuadricula, text="", compound="top", bg=CARTA_BASE,
                                    fg=TEXTO, font=("Segoe UI", 9))
                etiqueta.grid(row=f, column=c, padx=2, pady=2)
                fila_labels.append(etiqueta)
            self.labels_tabla.append(fila_labels)

        self.log_txt = tk.Text(self, height=8, bg=PANEL, fg=TEXTO, relief="flat",
                               wrap="word", state="disabled", font=("Consolas", 10))
        self.log_txt.grid(row=1, column=0, columnspan=3, sticky="nsew", padx=12, pady=(0, 12))
        self.rowconfigure(1, weight=0)

        self._limpiar_cartas()

    def _abrir_red(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            if os.name != "nt":   # en Windows dejaría abrir dos servidores en el mismo puerto
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("0.0.0.0", self.srv.puerto))
            s.listen()
        except OSError as error:
            messagebox.showerror("No se pudo iniciar",
                                 f"No pude abrir el puerto {self.srv.puerto}:\n{error}")
            self.destroy()
            sys.exit(1)
        self.srv.sock = s
        threading.Thread(target=self.srv.aceptar_conexiones, daemon=True).start()
        ip = P.ip_local()
        if self.srv.iniciar_web():
            self.lbl_ip.config(text=f"Los jugadores entran a:\nhttp://{ip}:{P.PUERTO_WEB_DEFAULT}")
        else:
            self.lbl_ip.config(text="No se pudo abrir la página web (puerto 8000 ocupado)")
        self._log(f"Servidor listo. Jugadores: python loteria.py jugador --host {ip} "
                  f"--puerto {self.srv.puerto}")

    def _empezar(self):
        if self.ocupado:
            return
        if not self.srv.jugadores:
            self._log("Aún no hay jugadores conectados.")
            return
        try:
            intervalo = max(1.0, float(self.spin.get()))
        except ValueError:
            intervalo = 5.0
        self.srv.modo = list(P.MODOS)[self.combo.current()]
        self.srv.intervalo = intervalo
        self._limpiar_cartas()
        self.ocupado = True
        self.btn_empezar.config(state="disabled", bg="#555")
        threading.Thread(target=self._hilo_ronda, daemon=True).start()

    def _hilo_ronda(self):
        try:
            self.srv.jugar_ronda()
        finally:
            self.cola.put(("fin_hilo",))

    def _cerrar(self):
        if self.ocupado and not messagebox.askyesno(
                "Cerrar", "Hay una ronda en curso. ¿Cerrar de todos modos?"):
            return
        try:
            self.srv.cerrar()
        except Exception:
            pass
        self.destroy()

    def _al_elegir(self, _evento):
        sel = self.lista.curselection()
        self.seleccion = self.lista.get(sel[0]) if sel else None
        self._actualizar_tabla()

    def _procesar_cola(self):
        try:
            while True:
                item = self.cola.get_nowait()
                tipo = item[0]
                if tipo == "msg":
                    self._evento(item[1])
                elif tipo == "reclamo":
                    self._reclamo(*item[1:])
                elif tipo == "fin_hilo":
                    self.ocupado = False
                    self.btn_empezar.config(state="normal", bg="#2e8b57")
                    self._log("— Ronda terminada —")
        except queue.Empty:
            pass
        self.after(150, self._procesar_cola)

    def _evento(self, m):
        tipo = m.get("tipo")
        if tipo == "carta":
            self._marcar_carta(m["id"], m["numero"])
        elif tipo == "aviso":
            self._log(m["texto"])
        elif tipo == "chat":
            self._log(f"{m['de']}: {m['texto']}")
        elif tipo == "fin":
            if m.get("ganador"):
                self._log(f"Ganó la llena: {m['ganador']} con {m['cartas']} cartas.")
            else:
                self._log(f"Nadie ganó la llena ({m['cartas']} cartas cantadas).")

    def _reclamo(self, nombre, figura, ganó, cuantas):
        figura = figura or self.srv.modo
        fig = P.NOMBRE_FIGURA.get(figura, figura.upper())
        estado = "GANÓ" if ganó else "FALSA"
        self._log(f"{nombre} gritó {fig}: {estado} ({cuantas} cartas declaradas)")

    def _marcar_carta(self, id_carta, numero):
        nombre, dicho = P.CARTAS[id_carta]
        self.lbl_actual.config(text=limpiar(f"{id_carta}. {nombre}"))
        self.lbl_dicho.config(text=limpiar(f"«{dicho}»"))
        self.lbl_contador.config(text=f"Cartas cantadas: {numero}/54")
        self.labels_cartas[id_carta].config(bg=CARTA_CANTADA, fg="black")
        self.img_actual.config(image=self._foto(id_carta, 230) or "")
        self._log(f"Sale {id_carta}. {nombre}")

    def _limpiar_cartas(self):
        for id_carta, etiqueta in self.labels_cartas.items():
            etiqueta.config(bg=CARTA_BASE, fg=TEXTO, text=str(id_carta),
                            image=self._foto(id_carta, 46) or "")
        self.img_actual.config(image="")
        self.lbl_actual.config(text="—")
        self.lbl_dicho.config(text="")
        self.lbl_contador.config(text="Cartas cantadas: 0/54")

    def _foto(self, id_carta, ancho):
        """Imagen de la carta reducida a ~ancho píxeles, o None si no existe el archivo."""
        clave = (id_carta, ancho)
        if clave not in self.fotos:
            ruta = os.path.join(P.CARPETA_IMAGENES, f"{id_carta:02d}.png")
            foto = None
            if os.path.isfile(ruta):
                try:
                    original = tk.PhotoImage(file=ruta)
                    factor = max(1, original.width() // ancho)
                    foto = original.subsample(factor) if factor > 1 else original
                except tk.TclError:
                    foto = None
            self.fotos[clave] = foto
        return self.fotos[clave]

    def _refrescar(self):
        self._actualizar_jugadores()
        self._actualizar_tabla()
        with self.srv.candado:
            premios = list(self.srv.premios.items())
        texto = ", ".join(f"{P.NOMBRE_FIGURA.get(f, f)}: {n}" for f, n in premios)
        self.lbl_premios.config(text=limpiar(texto) or "—")
        self.after(1000, self._refrescar)

    def _actualizar_jugadores(self):
        with self.srv.candado:
            nombres = list(self.srv.jugadores)
        if nombres != list(self.lista.get(0, "end")):
            self.lista.delete(0, "end")
            for nombre in nombres:
                self.lista.insert("end", nombre)
            if self.seleccion in nombres:
                self.lista.selection_set(nombres.index(self.seleccion))
            else:
                self.seleccion = None

    def _actualizar_tabla(self):
        with self.srv.candado:
            jugador = self.srv.jugadores.get(self.seleccion) if self.seleccion else None
            tabla = jugador.tabla if jugador else None
            if tabla is not None:
                cantadas = set(self.srv.cantadas_set)
                celdas = [[(int(tabla.cartas[f, c]), bool(tabla.marcadas[f, c]))
                           for c in range(P.TAM)] for f in range(P.TAM)]
        if tabla is None:
            self.lbl_tabla_titulo.config(text="Elige un jugador" if not self.seleccion
                                         else f"{self.seleccion}: sin tabla todavía")
            for fila in self.labels_tabla:
                for etiqueta in fila:
                    etiqueta.config(text="", bg=CARTA_BASE, image="")
            return
        self.lbl_tabla_titulo.config(text=limpiar(f"Tabla de {self.seleccion}"))
        for f in range(P.TAM):
            for c in range(P.TAM):
                id_carta, marcada = celdas[f][c]
                if marcada:
                    fondo = CASILLA_MARCADA
                elif id_carta in cantadas:
                    fondo = CASILLA_CANTADA
                else:
                    fondo = CARTA_BASE
                texto = f"{'● ' if marcada else ''}{id_carta}\n{P.CARTAS[id_carta][0]}"
                self.labels_tabla[f][c].config(text=limpiar(texto), bg=fondo,
                                               image=self._foto(id_carta, 92) or "")

    def _log(self, texto):
        hora = datetime.now().strftime("%H:%M:%S")
        self.log_txt.config(state="normal")
        self.log_txt.insert("end", limpiar(f"[{hora}] {texto}\n"))
        self.log_txt.see("end")
        self.log_txt.config(state="disabled")


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
