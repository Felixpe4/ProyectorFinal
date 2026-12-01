#Felix Balderrama Felipe de Jesus
#Ruiz Estrella Victor Josue
#Este programa es un juego de loteria en linea multijugador.
"""
loteria.py — Lotería Mexicana multijugador en red
Proyecto final de Programación 1

Un programa hace de "gritón" (servidor): reparte las tablas y canta las cartas.
Los demás se conectan como jugadores desde su computadora (misma red Wi-Fi),
ponen frijolitos en su tabla y gritan ¡Lotería! cuando completan la figura.

Temas del curso que se usan:
  * Arreglos 2D de NumPy ............ tablas 4x4 y matriz de frijolitos
  * Diccionarios, tuplas, conjuntos . baraja, posiciones, cartas cantadas
  * Funciones de orden superior ..... reglas para ganar combinadas
  * Programación orientada a objetos  Tabla, JugadorRemoto, ServidorLoteria, ClienteLoteria
  * Concurrencia (threading) ........ un hilo por jugador conectado
  * Control de flujo (match-case) ... procesamiento de mensajes
  * Manejo de excepciones ........... conexiones caídas, entradas inválidas
  * Manejo de archivos (CSV) ........ historial de ganadores
  * Argumentos de línea de comandos . argparse

Uso:
  Gritón (servidor):  python loteria.py servidor --intervalo 5 --modo llena
  Jugador:            python loter1ia.py jugador --host 192.168.1.50 --nombre Felix
  Pruebas de control: python loteria.py prueba
  Sin argumentos:     python loteria.py      (muestra un menú)

Requisitos: Python 3.10 o más reciente, y numpy  (pip install numpy)
"""

import argparse
import csv
import json
import os
import random
import socket
import sys
import threading
import http.server
import queue
import urllib.parse
import time
import hmac
import uuid
from collections import Counter
from datetime import datetime

try:
    import numpy as np
except ImportError:
    print("Falta numpy. Instálalo con:  pip install numpy")
    sys.exit(1)


PUERTO_DEFAULT = 5050
TAM = 4                    
MAX_FALSAS = 3             
ARCHIVO_HISTORIAL = "ganadores_loteria.csv"
ARCHIVO_RECLAMOS = "reclamos_loteria.csv"   

PUERTO_WEB_DEFAULT = 8000   
RUTA_HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jugador_web.html")
CARPETA_IMAGENES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "imagenes_cartas")

if os.name == "nt":
    os.system("")            
VERDE = "\033[92m"
AMARILLO = "\033[93m"
ROJO = "\033[91m"
CIAN = "\033[96m"
NEGRITA = "\033[1m"
RESET = "\033[0m"


CARTAS = {
    1: ("El Gallo", "El que le cantó a San Pedro no le volverá a cantar"),
    2: ("El Diablito", "Pórtate bien cuatito, si no te lleva el coloradito"),
    3: ("La Dama", "Puliendo el paso, por toda la calle real"),
    4: ("El Catrín", "Don Ferruco en la alameda, su bastón quería tirar"),
    5: ("El Paraguas", "Para el sol y para el agua"),
    6: ("La Sirena", "Con los cantos de sirena, no te vayas a marear"),
    7: ("La Escalera", "Súbeme paso a pasito, no quieras pegar brinquitos"),
    8: ("La Botella", "La herramienta del borracho"),
    9: ("El Barril", "Tanto bebió el albañil, que quedó como barril"),
    10: ("El Árbol", "El que a buen árbol se arrima, buena sombra le cobija"),
    11: ("El Melón", "Me lo das o me lo quitas"),
    12: ("El Valiente", "Por qué le corres cobarde, trayendo tan buen puñal"),
    13: ("El Gorrito", "Ponle su gorrito al nene, no se nos vaya a resfriar"),
    14: ("La Muerte", "La muerte tilica y flaca"),
    15: ("La Pera", "El que espera, desespera"),
    16: ("La Bandera", "Verde, blanco y colorado, la bandera del soldado"),
    17: ("El Bandolón", "Tocando su bandolón, está el mariachi Simón"),
    18: ("El Violoncello", "Creciendo se fue hasta el cielo"),
    19: ("La Garza", "Al otro lado del río tengo mi banco de arena"),
    20: ("El Pájaro", "Tú me traes a puros brincos, como pájaro en la rama"),
    21: ("La Mano", "La mano de un criminal"),
    22: ("La Bota", "Una bota igual que la otra"),
    23: ("La Luna", "El farol de los enamorados"),
    24: ("El Cotorro", "Cotorro, cotorro, saca la pata y empiézame a platicar"),
    25: ("El Borracho", "¡Qué borracho tan necio, ya no lo puedo aguantar!"),
    26: ("El Ajolote", "El que nada en el lago no se ahoga en el pantano"),
    27: ("El Corazón", "No me extrañes corazón, que regreso en el camión"),
    28: ("La Sandía", "La barriga que todo come"),
    29: ("El Tambor", "No te arrugues, cuero viejo, que te quiero pa' tambor"),
    30: ("El Camarón", "Camarón que se duerme, se lo lleva la corriente"),
    31: ("Las Jaras", "Las jaras del indio Adán, donde pegan, dan"),
    32: ("El Músico", "El músico trompas de hule, ya no me quiere tocar"),
    33: ("La Araña", "Atarántamela a palos, no me la dejes llegar"),
    34: ("El Soldado", "Uno, dos y tres, el soldado p'al cuartel"),
    35: ("La Estrella", "La guía de los marineros"),
    36: ("El Cazo", "El caso que te hago es poco"),
    37: ("El Mundo", "Este mundo es una bola, y nosotros un bolón"),
    38: ("El Luchador", "Con máscara y capa, el luchador no se rinde"),
    39: ("El Nopal", "Al nopal lo van a ver, nomás cuando tiene tunas"),
    40: ("El Alacrán", "El que con la cola pica, le dan una paliza"),
    41: ("La Rosa", "Rosita, Rosaura, ven que te quiero ahora"),
    42: ("La Calavera", "Al pasar por el panteón, me encontré un calaverón"),
    43: ("La Campana", "Tú con la campana y yo con tu hermana"),
    44: ("El Cantarito", "Tanto va el cántaro al agua, que se quiebra"),
    45: ("El Venado", "Saltando va buscando, pero no ve nada"),
    46: ("El Sol", "La cobija de los pobres"),
    47: ("La Corona", "El sombrero de los reyes"),
    48: ("La Chalupa", "Rema que rema Lupita, sentada en su chalupita"),
    49: ("El Pino", "Fresco y oloroso, en todo tiempo hermoso"),
    50: ("El Pescado", "El que por la boca muere, aunque mudo fuera"),
    51: ("La Palma", "Palmero, sube a la palma y bájame un coco real"),
    52: ("La Maceta", "El que nace pa' maceta, no sale del corredor"),
    53: ("El Arpa", "Arpa vieja de mi suegra, ya no sirves pa' tocar"),
    54: ("La Rana", "Al ver a la verde rana, qué sobresalto me dio"),
}


def nombre_carta(id_carta):
    """Regresa el texto 'número. nombre' de una carta."""
    return f"{id_carta}. {CARTAS[id_carta][0]}"


def llena(m):
    """Toda la tabla marcada."""
    return bool(m.all())


def linea_horizontal(m):
    """Alguna fila completa."""
    return bool(m.all(axis=1).any())


def linea_vertical(m):
    """Alguna columna completa."""
    return bool(m.all(axis=0).any())


def diagonal(m):
    """Alguna de las dos diagonales completa."""
    return bool(np.diag(m).all() or np.diag(np.fliplr(m)).all())


def esquinas(m):
    """Las cuatro esquinas."""
    return bool(m[[0, 0, -1, -1], [0, -1, 0, -1]].all())


def centro(m):
    """Los cuatro cuadros del centro."""
    return bool(m[1:-1, 1:-1].all())


def marco(m):
    """Todo el borde de la tabla."""
    borde = np.ones_like(m, dtype=bool)
    borde[1:-1, 1:-1] = False
    return bool(m[borde].all())


def alguna(*reglas):
    """
    Función de orden superior: recibe varias reglas y regresa una NUEVA regla
    que se cumple si se cumple cualquiera de ellas.
    """
    def regla_combinada(m):
        return any(regla(m) for regla in reglas)
    return regla_combinada


MODOS = {
    "llena": ("Tabla llena", llena),
    "linea": ("Línea (horizontal, vertical o diagonal)",
              alguna(linea_horizontal, linea_vertical, diagonal)),
    "esquinas": ("Cuatro esquinas", esquinas),
    "centro": ("Centrito (los 4 del centro)", centro),
    "marco": ("Marco (todo el borde)", marco),
    # Todas juntas: se pueden ganar línea, esquinas y centro (cada una una sola vez);
    # la llena termina la ronda. El marco no entra. Las reglas están en reclamar_mixto.
    "mixto": ("Todas juntas (llena, línea, cuatro esquinas y centro)", None),
}


FIGURAS_MIXTO = {
    "llena": "llena",
    "linea": "linea", "chorro": "linea",
    "cuatro esquinas": "esquinas", "esquinas": "esquinas",
    "centro": "centro", "centrito": "centro",
}
NOMBRE_FIGURA = {"llena": "LLENA", "linea": "LÍNEA",
                 "esquinas": "CUATRO ESQUINAS", "centro": "CENTRITO"}


def texto_grito(modo):
    """Palabra(s) que hay que escribir para gritar en la ronda actual."""
    if modo == "mixto":
        return "LLENA, LINEA, CHORRO, CUATRO ESQUINAS o CENTRO"
    return modo.upper() or "l"


def enviar_mensaje(sock, mensaje):
    """Envía un diccionario como una línea de JSON por el socket."""
    datos = json.dumps(mensaje, ensure_ascii=False) + "\n"
    sock.sendall(datos.encode("utf-8"))


def ip_local():
    """Averigua la IP de esta computadora en la red local."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))   
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()



class Tabla:
    """Tabla de lotería de TAM x TAM con sus frijolitos."""

    def __init__(self, cartas=None):
        if cartas is None:
            cartas = random.sample(list(CARTAS), TAM * TAM)
        self.cartas = np.array(cartas, dtype=int).reshape(TAM, TAM)
        self.marcadas = np.zeros((TAM, TAM), dtype=bool)

    def posicion(self, id_carta):
        """Regresa la tupla (fila, columna) de la carta, o None si no está."""
        encontradas = np.argwhere(self.cartas == id_carta)
        if len(encontradas) == 0:
            return None
        fila, columna = encontradas[0]
        return int(fila), int(columna)

    def marcar(self, id_carta):
        """Pone un frijolito sobre la carta. Regresa True si estaba en la tabla."""
        pos = self.posicion(id_carta)
        if pos is None:
            return False
        self.marcadas[pos] = True
        return True

    def marcadas_ids(self):
        """Ids de las cartas que el jugador ya marcó con frijolito."""
        return sorted(int(c) for c in self.cartas[self.marcadas])

    def firma(self):
        """Conjunto de cartas de la tabla; sirve para no repetir tablas."""
        return frozenset(self.cartas.flatten().tolist())

    def a_lista(self):
        """Convierte la tabla a lista de listas para enviarla como JSON."""
        return self.cartas.tolist()

    def dibujar(self):
        """Regresa la tabla como texto listo para imprimir."""
        ancho = 20
        separador = "+" + ("-" * ancho + "+") * TAM
        lineas = [separador]
        for f in range(TAM):
            celdas = []
            for c in range(TAM):
                id_carta = int(self.cartas[f, c])
                marcada = self.marcadas[f, c]
                frijol = "●" if marcada else " "
                texto = f" {frijol} {id_carta:>2} {CARTAS[id_carta][0]}"
                texto = texto[:ancho].ljust(ancho)
                if marcada:
                    texto = VERDE + texto + RESET
                celdas.append(texto)
            lineas.append("|" + "|".join(celdas) + "|")
            lineas.append(separador)
        return "\n".join(lineas)



class JugadorRemoto:
    """Un jugador conectado al servidor."""

    def __init__(self, conexion, direccion, nombre):
        self.conexion = conexion
        self.direccion = direccion
        self.nombre = nombre
        self.tabla = None
        self.falsas = 0
        self._candado_envio = threading.Lock()

    def enviar(self, mensaje):
        with self._candado_envio:
            enviar_mensaje(self.conexion, mensaje)


class _ConexionWeb:
    """Sustituto del socket para jugadores de navegador (no hay nada que cerrar)."""

    def shutdown(self, *_):
        pass

    def close(self):
        pass


class JugadorWeb(JugadorRemoto):
    """Jugador que entra desde el navegador. Sus mensajes van a una cola que la
    conexión de eventos (/api/eventos) lee y manda a la página."""

    def __init__(self, direccion, nombre):
        super().__init__(_ConexionWeb(), direccion, nombre)
        self.cola = queue.Queue()
        self.visto = time.time()          # última vez que el navegador pidió mensajes

    def enviar(self, mensaje):
        self.cola.put(mensaje)


class ServidorLoteria:
    """Reparte tablas, canta cartas y valida a los ganadores."""

    def __init__(self, puerto, intervalo, modo):
        self.puerto = puerto
        self.intervalo = intervalo
        self.modo = modo
        self.jugadores = {}                 
        self.candado = threading.RLock()     
        self.cantadas = []                  
        self.cantadas_set = set()            
        self.en_juego = False
        self.ganador = None
        self.ronda = 0
        self.premios = {}                   
        self.fin_ronda = threading.Event()
        self.corriendo = True
        self.sock = None

    # ---------- panel de control del gritón (en la nube) ----------
    def estado_admin(self):
        with self.candado:
            return {"modo": self.modo, "intervalo": self.intervalo, "ronda": self.ronda,
                    "en_juego": self.en_juego, "jugadores": list(self.jugadores),
                    "cantadas": list(self.cantadas), "premios": dict(self.premios)}

    def tabla_admin(self, nombre):
        with self.candado:
            jugador = self.jugadores.get(nombre)
            if jugador is None or jugador.tabla is None:
                return {"tabla": None}
            return {"tabla": jugador.tabla.a_lista(),
                    "marcadas": jugador.tabla.marcadas_ids(),
                    "falsas": jugador.falsas}

    def configurar_admin(self, datos):
        if self.en_juego:
            return {"ok": False, "motivo": "Hay una ronda en curso."}
        if datos.get("modo") in MODOS:
            self.modo = datos["modo"]
        try:
            self.intervalo = min(60.0, max(1.0, float(datos.get("intervalo", self.intervalo))))
        except (TypeError, ValueError):
            pass
        return {"ok": True}

    def estado_jugador(self, jugador):
        with self.candado:
            tiene_tabla = jugador.tabla is not None
            return {"tabla": jugador.tabla.a_lista() if tiene_tabla else None,
                    "marcadas": jugador.tabla.marcadas_ids() if tiene_tabla else [],
                    "cantadas": list(self.cantadas), "modo": self.modo,
                    "nombre_modo": MODOS[self.modo][0], "ronda": self.ronda,
                    "en_juego": self.en_juego, "premios": dict(self.premios)}

    def empezar_admin(self):
        if self.en_juego or not self.jugadores:
            return False
        if self.hilo_ronda and self.hilo_ronda.is_alive():
            return False
        self.hilo_ronda = threading.Thread(target=self.jugar_ronda, daemon=True)
        self.hilo_ronda.start()
        return True

    def crear_jugador(self, conexion, direccion, nombre):
        """Jugador de consola (con socket) o de navegador (sin socket)."""
        if conexion is None:
            return JugadorWeb(direccion, nombre)
        return JugadorRemoto(conexion, direccion, nombre)

    def iniciar_web(self, puerto=PUERTO_WEB_DEFAULT):
        """Sirve la página para jugar desde el navegador. Regresa True si arrancó."""
        srv = self
        self.sesiones_web = {}                 
        os.makedirs(CARPETA_IMAGENES, exist_ok=True)
        with open(RUTA_HTML, encoding="utf-8") as archivo:
            pagina = archivo.read().replace("/*CARTAS_JSON*/{}",
                                            json.dumps(CARTAS, ensure_ascii=False))

        ruta_admin = os.path.join(os.path.dirname(RUTA_HTML), "panel_admin.html")
        with open(ruta_admin, encoding="utf-8") as archivo:
            pagina_admin = archivo.read().replace("/*CARTAS_JSON*/{}",
                                                  json.dumps(CARTAS, ensure_ascii=False))

        def soltar(token, jugador):
            """La conexión de eventos se cerró: el jugador sale de la partida."""
            srv.sesiones_web.pop(token, None)
            with srv.candado:
                presente = srv.jugadores.get(jugador.nombre) is jugador
            if presente:
                srv.quitar(jugador)

        class Manejador(http.server.BaseHTTPRequestHandler):
            def log_message(self, formato, *args):
                pass

            def _responder(self, codigo, tipo, cuerpo):
                self.send_response(codigo)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(cuerpo)

            def _json(self, codigo, datos):
                self._responder(codigo, "application/json; charset=utf-8",
                                json.dumps(datos, ensure_ascii=False).encode("utf-8"))

            def _jugador(self, ruta):
                token = urllib.parse.parse_qs(ruta.query).get("token", [""])[0]
                return token, srv.sesiones_web.get(token)

            def do_GET(self):
                ruta = urllib.parse.urlparse(self.path)
                if ruta.path in ("/", "/jugar"):
                    self._responder(200, "text/html; charset=utf-8", pagina.encode("utf-8"))
                elif ruta.path == "/admin":
                    self._responder(200, "text/html; charset=utf-8", pagina_admin.encode("utf-8"))
                elif ruta.path.startswith("/api/admin/"):
                    self._admin_get(ruta)
                elif ruta.path.startswith("/img/"):
                    self._imagen(ruta.path[5:])
                elif ruta.path == "/api/estado":
                    self._estado_jugador(ruta)
                elif ruta.path == "/api/mensajes":
                    self._mensajes(ruta)
                else:
                    self._json(404, {"error": "no encontrado"})

            def do_POST(self):
                ruta = urllib.parse.urlparse(self.path)
                try:
                    largo = int(self.headers.get("Content-Length", 0))
                    datos = json.loads(self.rfile.read(largo) or b"{}")
                except ValueError:
                    return self._json(400, {"error": "datos inválidos"})
                if not isinstance(datos, dict):
                    return self._json(400, {"error": "datos inválidos"})
                if ruta.path.startswith("/api/admin/"):
                    return self._admin_post(ruta, datos)
                if ruta.path == "/api/unirse":
                    nombre = str(datos.get("nombre", "")).strip()[:15] or "Jugador"
                    jugador = srv.registrar(None, self.client_address, nombre)
                    token = uuid.uuid4().hex
                    srv.sesiones_web[token] = jugador
                    return self._json(200, {"token": token, "nombre": jugador.nombre})
                token, jugador = self._jugador(ruta)
                if jugador is None:
                    return self._json(404, {"error": "sesión"})
                if ruta.path == "/api/accion":
                    srv.procesar(jugador, datos)
                    return self._json(200, {"ok": True})
                self._json(404, {"error": "no encontrado"})

            def _autorizado(self):
                clave = self.headers.get("X-Clave", "")
                return bool(srv.clave_admin) and hmac.compare_digest(
                    clave.encode("utf-8"), srv.clave_admin.encode("utf-8"))

            def _admin_get(self, ruta):
                if not self._autorizado():
                    return self._json(401, {"error": "clave incorrecta"})
                if ruta.path == "/api/admin/estado":
                    return self._json(200, srv.estado_admin())
                if ruta.path == "/api/admin/tabla":
                    nombre = urllib.parse.parse_qs(ruta.query).get("nombre", [""])[0]
                    return self._json(200, srv.tabla_admin(nombre))
                self._json(404, {"error": "no encontrado"})

            def _admin_post(self, ruta, datos):
                if not self._autorizado():
                    return self._json(401, {"error": "clave incorrecta"})
                if ruta.path == "/api/admin/configurar":
                    return self._json(200, srv.configurar_admin(datos))
                if ruta.path == "/api/admin/empezar":
                    return self._json(200, {"ok": srv.empezar_admin()})
                if ruta.path == "/api/admin/terminar":
                    srv.fin_ronda.set()
                    return self._json(200, {"ok": True})
                self._json(404, {"error": "no encontrado"})

            def _imagen(self, nombre):
                """Sirve imagenes_cartas/NN.png para NN de 01 a 54."""
                valido = (len(nombre) == 6 and nombre.endswith(".png") and nombre[:2].isdigit()
                          and 1 <= int(nombre[:2]) <= 54)
                ruta_img = os.path.join(CARPETA_IMAGENES, nombre) if valido else ""
                if not ruta_img or not os.path.isfile(ruta_img):
                    return self._json(404, {"error": "sin imagen"})
                with open(ruta_img, "rb") as archivo:
                    self._responder(200, "image/png", archivo.read())

            def _estado_jugador(self, ruta):
                """Foto completa de la partida para este jugador (sirve para repararse)."""
                token, jugador = self._jugador(ruta)
                if jugador is None:
                    return self._json(404, {"error": "sesión"})
                jugador.visto = time.time()
                self._json(200, srv.estado_jugador(jugador))

            def _mensajes(self, ruta):
                """Entrega los mensajes pendientes; si no hay ninguno, espera hasta 'espera' s."""
                token, jugador = self._jugador(ruta)
                if jugador is None:
                    return self._json(404, {"error": "sesión"})
                jugador.visto = time.time()
                try:
                    espera = min(25.0, max(0.0, float(
                        urllib.parse.parse_qs(ruta.query).get("espera", ["20"])[0])))
                except ValueError:
                    espera = 20.0
                try:
                    lista = [jugador.cola.get(timeout=espera)]
                except queue.Empty:
                    jugador.visto = time.time()
                    return self._json(200, [])
                while True:
                    try:
                        lista.append(jugador.cola.get_nowait())
                    except queue.Empty:
                        break
                jugador.visto = time.time()
                self._json(200, lista)

        try:
            class Servidor(http.server.ThreadingHTTPServer):
                allow_reuse_address = False

            httpd = Servidor(("0.0.0.0", puerto), Manejador)
        except OSError as error:
            print(f"{ROJO}No pude abrir el puerto web {puerto}: {error}{RESET}")
            return False
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

        def vigilar():
            """Saca de la partida a los navegadores que dejaron de pedir mensajes."""
            while True:
                time.sleep(10)
                limite = time.time() - 45
                for token, jugador in list(srv.sesiones_web.items()):
                    if jugador.visto < limite:
                        soltar(token, jugador)

        threading.Thread(target=vigilar, daemon=True).start()
        print(f"{VERDE}Jugadores desde el navegador: http://{ip_local()}:{puerto}{RESET}")
        return True

    def ejecutar(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if os.name != "nt":  
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self.sock.bind(("0.0.0.0", self.puerto))
        except OSError as error:
            print(f"{ROJO}No pude abrir el puerto {self.puerto}: {error}{RESET}")
            return
        self.sock.listen()
        threading.Thread(target=self.aceptar_conexiones, daemon=True).start()
        self.iniciar_web()

        ip = ip_local()
        print(f"\n{NEGRITA}🎴  LOTERÍA MEXICANA — Servidor (gritón){RESET}")
        print(f"Los jugadores se conectan con:")
        print(f"   {AMARILLO}python loteria.py jugador --host {ip} --puerto {self.puerto}{RESET}")
        print(f"Intervalo entre cartas: {self.intervalo} s · Modo: {MODOS[self.modo][0]}")

        try:
            while True:
                opcion = input("\n[Enter] empezar ronda · [j] ver jugadores · [s] salir: ")
                opcion = opcion.strip().lower()
                if opcion == "s":
                    break
                if opcion == "j":
                    self.listar_jugadores()
                    continue
                if not self.jugadores:
                    print("Aún no hay jugadores conectados.")
                    continue
                self.elegir_modo()
                self.jugar_ronda()
        except (KeyboardInterrupt, EOFError):
            print()
        finally:
            self.cerrar()
            mostrar_historial()

    def aceptar_conexiones(self):
        """Hilo que espera nuevas conexiones y lanza un hilo por jugador."""
        while self.corriendo:
            try:
                conexion, direccion = self.sock.accept()
            except OSError:
                break
            threading.Thread(target=self.atender, args=(conexion, direccion),
                             daemon=True).start()

    def atender(self, conexion, direccion):
        """Hilo de un jugador: lee sus mensajes hasta que se desconecte."""
        jugador = None
        try:
            archivo = conexion.makefile("r", encoding="utf-8")
            primera = archivo.readline()
            if not primera:
                return
            mensaje = json.loads(primera)
            if mensaje.get("tipo") != "unirse":
                return
            jugador = self.registrar(conexion, direccion, mensaje.get("nombre", ""))
            for linea in archivo:
                try:
                    mensaje = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                self.procesar(jugador, mensaje)
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            pass
        finally:
            if jugador:
                self.quitar(jugador)
            try:
                conexion.close()
            except OSError:
                pass

    def registrar(self, conexion, direccion, nombre):
        """Da de alta al jugador con un nombre único."""
        nombre = str(nombre).strip()[:15] or "Jugador"
        with self.candado:
            base, n = nombre, 2
            while nombre in self.jugadores:
                nombre = f"{base}{n}"
                n += 1
            jugador = self.crear_jugador(conexion, direccion, nombre)
            self.jugadores[nombre] = jugador
            en_juego = self.en_juego
        texto = ("Hay una ronda en curso; entras en la siguiente."
                 if en_juego else "Espera a que el gritón empiece la ronda.")
        jugador.enviar({"tipo": "bienvenida", "nombre": nombre, "texto": texto})
        print(f"{VERDE}+ {nombre} se conectó desde {direccion[0]}{RESET}")
        self.difundir({"tipo": "aviso", "texto": f"{nombre} se unió al juego."})
        return jugador

    def quitar(self, jugador):
        with self.candado:
            self.jugadores.pop(jugador.nombre, None)
        print(f"{ROJO}- {jugador.nombre} se desconectó{RESET}")
        self.difundir({"tipo": "aviso", "texto": f"{jugador.nombre} salió del juego."})

    def listar_jugadores(self):
        with self.candado:
            nombres = list(self.jugadores)
        if nombres:
            print(f"Jugadores conectados ({len(nombres)}): " + ", ".join(nombres))
        else:
            print("No hay jugadores conectados.")

    def elegir_modo(self):
        print("Modos de juego:")
        claves = list(MODOS)
        for i, clave in enumerate(claves, start=1):
            print(f"  {i}. {MODOS[clave][0]}")
        opcion = input(f"Elige modo [Enter = {MODOS[self.modo][0]}]: ").strip().lower()
        if opcion.isdigit() and 1 <= int(opcion) <= len(claves):
            self.modo = claves[int(opcion) - 1]
        elif opcion in MODOS:
            self.modo = opcion

    def difundir(self, mensaje):
        """Envía un mensaje a todos los jugadores conectados."""
        with self.candado:
            jugadores = list(self.jugadores.values())
        for jugador in jugadores:
            try:
                jugador.enviar(mensaje)
            except OSError:
                pass  

    def jugar_ronda(self):
        with self.candado:
            jugadores = list(self.jugadores.values())
            firmas = set()
            for jugador in jugadores:
                tabla = Tabla()
                while tabla.firma() in firmas:      
                    tabla = Tabla()
                firmas.add(tabla.firma())
                jugador.tabla = tabla
                jugador.falsas = 0
            self.cantadas = []
            self.cantadas_set = set()
            self.ganador = None
            self.premios = {}
            self.fin_ronda.clear()
            self.en_juego = True
            self.ronda += 1

        descripcion = MODOS[self.modo][0]
        for jugador in jugadores:
            try:
                jugador.enviar({"tipo": "inicio", "tabla": jugador.tabla.a_lista(),
                                "modo": self.modo, "nombre_modo": descripcion,
                                "ronda": self.ronda})
            except OSError:
                pass

        print(f"\n{NEGRITA}Ronda {self.ronda} · {descripcion} · "
              f"{len(jugadores)} jugador(es){RESET}")
        self.difundir({"tipo": "aviso", "texto": "¡Corre y se va corriendo...!"})
        self.fin_ronda.wait(3)

        baraja = random.sample(list(CARTAS), len(CARTAS))
        for id_carta in baraja:
            if self.fin_ronda.is_set():
                break
            with self.candado:
                self.cantadas.append(id_carta)
                self.cantadas_set.add(id_carta)
                numero = len(self.cantadas)
            nombre, dicho = CARTAS[id_carta]
            print(f"  [{numero:>2}/54] {CIAN}{nombre_carta(id_carta)}{RESET} — {dicho}")
            self.difundir({"tipo": "carta", "id": id_carta, "numero": numero})
            if self.fin_ronda.wait(self.intervalo):
                break
        else:
            espera = max(10, self.intervalo * 2)
            self.difundir({"tipo": "aviso",
                           "texto": f"Se acabaron las cartas. Tienen {espera:.0f} s "
                                    f"para gritar ¡Lotería!"})
            self.fin_ronda.wait(espera)

        with self.candado:
            self.en_juego = False
            ganador = self.ganador
            total = len(self.cantadas)
            nombres = list(self.jugadores)

        self.difundir({"tipo": "fin", "ganador": ganador, "cartas": total,
                       "premios": self.premios})
        if self.modo == "mixto" and self.premios:
            print("Figuras ganadas: " + ", ".join(
                f"{NOMBRE_FIGURA[f]} ({n})" for f, n in self.premios.items()))
        if ganador:
            print(f"\n{VERDE}{NEGRITA}🏆 ¡{ganador} ganó la ronda {self.ronda} "
                  f"con {total} cartas cantadas!{RESET}")
            self.guardar_historial(ganador, total, nombres)
        else:
            print(f"\n{AMARILLO}Nadie ganó la ronda {self.ronda}.{RESET}")

    def procesar(self, jugador, mensaje):
        match mensaje.get("tipo"):
            case "marcar":
                self.marcar(jugador, mensaje.get("id"))
            case "loteria":
                if self.modo == "mixto":
                    self.reclamar_mixto(jugador, mensaje.get("figura", ""),
                                        mensaje.get("cartas", []))
                else:
                    self.reclamar(jugador, mensaje.get("cartas", []))
            case "chat":
                texto = str(mensaje.get("texto", ""))[:200]
                if texto:
                    print(f"💬 {jugador.nombre}: {texto}")
                    self.difundir({"tipo": "chat", "de": jugador.nombre, "texto": texto})
            case _:
                pass

    def marcar(self, jugador, id_carta):
        ok, motivo = False, ""
        try:
            id_carta = int(id_carta)
        except (TypeError, ValueError):
            id_carta = -1
        with self.candado:
            if not self.en_juego or jugador.tabla is None:
                motivo = "No hay una ronda en curso para ti."
            elif id_carta not in CARTAS:
                motivo = "Esa carta no existe (son del 1 al 54)."
            elif jugador.tabla.posicion(id_carta) is None:
                motivo = f"{nombre_carta(id_carta)} no está en tu tabla."
            elif id_carta not in self.cantadas_set:
                motivo = f"{nombre_carta(id_carta)} todavía no sale. ¡No hagas trampa! 👀"
            else:
                jugador.tabla.marcar(id_carta)
                ok = True
        jugador.enviar({"tipo": "marcado", "id": id_carta, "ok": ok, "motivo": motivo})

    def reclamar(self, jugador, declaradas=()):
        """El jugador gritó ¡Lotería!: se revisa su tabla con la regla del modo."""
        with self.candado:
            if not self.en_juego or self.ganador:
                jugador.enviar({"tipo": "aviso", "texto": "No hay ronda en curso."})
                return
            if jugador.tabla is None:
                jugador.enviar({"tipo": "aviso",
                                "texto": "Entraste a media ronda; juegas en la siguiente."})
                return
            if jugador.falsas >= MAX_FALSAS:
                jugador.enviar({"tipo": "aviso",
                                "texto": "Ya no puedes gritar ¡Lotería! en esta ronda."})
                return
            descripcion, regla = MODOS[self.modo]
            try:
                dicho = sorted({int(c) for c in declaradas})
            except (TypeError, ValueError):
                dicho = []
            real = jugador.tabla.marcadas_ids()
            ganó = dicho == real and regla(jugador.tabla.marcadas)
            self.registrar_reclamo(jugador, dicho, real, ganó)
            if ganó:
                self.ganador = jugador.nombre
                self.fin_ronda.set()
                return
            jugador.falsas += 1
            restantes = MAX_FALSAS - jugador.falsas

        print(f"{AMARILLO}{jugador.nombre} gritó lotería falsa ({jugador.falsas}/{MAX_FALSAS}){RESET}")
        self.difundir({"tipo": "aviso",
                       "texto": f"{jugador.nombre} gritó ¡Lotería!... pero le faltan cartas 🤭"})
        jugador.enviar({"tipo": "aviso",
                        "texto": f"Tu tabla aún no cumple '{descripcion}'. "
                                 f"Te quedan {restantes} intento(s)."})

    def reclamar_mixto(self, jugador, figura, declaradas=()):
        """Modo mixto: revisa una figura (llena, linea, esquinas o centro) con la
        misma lógica de pausa y verificación. Cada figura se gana una sola vez;
        la llena termina la ronda."""
        reglas = {"llena": llena, "linea": MODOS["linea"][1],
                  "esquinas": esquinas, "centro": centro}
        with self.candado:
            if not self.en_juego or figura not in reglas:
                jugador.enviar({"tipo": "aviso",
                                "texto": "No hay ronda en curso o esa figura no existe."})
                return
            if figura in self.premios:
                jugador.enviar({"tipo": "aviso",
                                "texto": f"{NOMBRE_FIGURA[figura]} ya la ganó "
                                         f"{self.premios[figura]}. Ya no vale."})
                return
            if jugador.tabla is None:
                jugador.enviar({"tipo": "aviso",
                                "texto": "Entraste a media ronda; juegas en la siguiente."})
                return
            if jugador.falsas >= MAX_FALSAS:
                jugador.enviar({"tipo": "aviso",
                                "texto": "Ya no puedes gritar ¡Lotería! en esta ronda."})
                return
            try:
                dicho = sorted({int(c) for c in declaradas})
            except (TypeError, ValueError):
                dicho = []
            real = jugador.tabla.marcadas_ids()
            ganó = dicho == real and reglas[figura](jugador.tabla.marcadas)
            self.registrar_reclamo(jugador, dicho, real, ganó, figura)
            if ganó:
                self.premios[figura] = jugador.nombre
                if figura == "llena":
                    # La llena se lleva también las figuras que nadie ha ganado todavía
                    for otra in ("linea", "esquinas", "centro"):
                        self.premios.setdefault(otra, jugador.nombre)
                    self.ganador = jugador.nombre
                    self.fin_ronda.set()
            else:
                jugador.falsas += 1
                restantes = MAX_FALSAS - jugador.falsas

        nombre_figura = NOMBRE_FIGURA[figura]
        if ganó:
            print(f"{VERDE}🏆 {jugador.nombre} ganó {nombre_figura}{RESET}")
            self.difundir({"tipo": "premios", "premios": dict(self.premios)})
            self.difundir({"tipo": "aviso", "texto": f"¡{jugador.nombre} ganó {nombre_figura}!"})
        else:
            print(f"{AMARILLO}{jugador.nombre} gritó {nombre_figura} falsa "
                  f"({jugador.falsas}/{MAX_FALSAS}){RESET}")
            self.difundir({"tipo": "aviso",
                           "texto": f"{jugador.nombre} gritó ¡{nombre_figura}!... pero le faltan cartas 🤭"})
            jugador.enviar({"tipo": "aviso",
                            "texto": f"Tu tabla no cumple {nombre_figura}. "
                                     f"Te quedan {restantes} intento(s). El juego sigue."})

    def registrar_reclamo(self, jugador, declaradas, reales, ganó, figura=""):
        """Guarda cada ¡Lotería! con lo que declaró el jugador y lo que el gritón ya cantó."""
        nuevo = not os.path.exists(ARCHIVO_RECLAMOS)
        try:
            with open(ARCHIVO_RECLAMOS, "a", newline="", encoding="utf-8") as archivo:
                escritor = csv.writer(archivo)
                if nuevo:
                    escritor.writerow(["fecha", "ronda", "jugador", "resultado",
                                       "cartas_declaradas", "cartas_marcadas_reales",
                                       "cartas_cantadas"])
                escritor.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                   self.ronda, jugador.nombre,
                                   (f"GANO {figura}" if ganó else f"FALSA {figura}").strip(),
                                   " ".join(map(str, declaradas)),
                                   " ".join(map(str, reales)),
                                   " ".join(map(str, self.cantadas))])
        except OSError as error:
            print(f"{ROJO}No se pudo guardar el reclamo: {error}{RESET}")

    def guardar_historial(self, ganador, cartas, jugadores):
        nuevo = not os.path.exists(ARCHIVO_HISTORIAL)
        try:
            with open(ARCHIVO_HISTORIAL, "a", newline="", encoding="utf-8") as archivo:
                escritor = csv.writer(archivo)
                if nuevo:
                    escritor.writerow(["fecha", "ronda", "ganador", "modo",
                                       "cartas_cantadas", "jugadores"])
                escritor.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"),
                                   self.ronda, ganador, self.modo, cartas,
                                   " | ".join(jugadores)])
        except OSError as error:
            print(f"{ROJO}No se pudo guardar el historial: {error}{RESET}")

    def cerrar(self):
        self.corriendo = False
        self.fin_ronda.set()
        self.difundir({"tipo": "adios"})
        with self.candado:
            jugadores = list(self.jugadores.values())
        for jugador in jugadores:
            try:
                jugador.conexion.shutdown(socket.SHUT_RDWR)
                jugador.conexion.close()
            except OSError:
                pass
        try:
            self.sock.close()
        except OSError:
            pass
        print("Servidor cerrado.")


def mostrar_historial():
    """Lee el CSV de ganadores y muestra el top 5 histórico."""
    if not os.path.exists(ARCHIVO_HISTORIAL):
        return
    try:
        with open(ARCHIVO_HISTORIAL, newline="", encoding="utf-8") as archivo:
            filas = list(csv.DictReader(archivo))
    except OSError:
        return
    if not filas:
        return
    conteo = Counter(fila["ganador"] for fila in filas)
    print(f"\n{NEGRITA}🏆 Salón de la fama ({len(filas)} rondas jugadas){RESET}")
    for lugar, (nombre, victorias) in enumerate(conteo.most_common(5), start=1):
        print(f"  {lugar}. {nombre:<15} {victorias} victoria(s)")


AYUDA = f"""
{NEGRITA}Comandos:{RESET}
  <número>    Pone frijolito en esa carta (ej. 12 para El Valiente)
  LLENA       ¡Lotería! (escribe el nombre de la figura de la ronda: llena,
              linea, esquinas, centro o marco; también sirve 'l')
  t           Ver mi tabla
  c           Ver cartas que ya salieron
  m <texto>   Mandar mensaje a todos
  a           Ayuda
  s           Salir
"""


class ClienteLoteria:
    """Se conecta al gritón y permite jugar desde la terminal."""

    def __init__(self, host, puerto, nombre, pistas=True):
        self.host = host
        self.puerto = puerto
        self.nombre = nombre
        self.pistas = pistas
        self.tabla = None
        self.cantadas = []
        self.nombre_modo = ""
        self.modo = ""
        self.activo = True
        self.sock = None

    def mostrar(self, texto):
        """Imprime desde el hilo de red sin perder el prompt."""
        print(f"\r{texto}\n> ", end="", flush=True)

    def enviar(self, mensaje):
        try:
            enviar_mensaje(self.sock, mensaje)
        except OSError:
            self.mostrar(f"{ROJO}Se perdió la conexión con el servidor.{RESET}")
            self.activo = False

    def ejecutar(self):
        try:
            self.sock = socket.create_connection((self.host, self.puerto), timeout=8)
            self.sock.settimeout(None)
        except (ConnectionRefusedError, socket.timeout, OSError) as error:
            print(f"{ROJO}No me pude conectar a {self.host}:{self.puerto} ({error}).{RESET}")
            print("Revisa que el gritón ya esté corriendo, que la IP sea correcta "
                  "y que estén en la misma red.")
            return
        self.archivo = self.sock.makefile("r", encoding="utf-8")
        self.enviar({"tipo": "unirse", "nombre": self.nombre})
        threading.Thread(target=self.escuchar, daemon=True).start()

        print(f"\n{NEGRITA}🎴  LOTERÍA MEXICANA — Jugador{RESET}")
        print(AYUDA)
        while self.activo:
            try:
                linea = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not self.activo:
                break
            if linea:
                self.comando(linea)
        try:
            self.sock.close()
        except OSError:
            pass
        print("¡Hasta la próxima!")

    def comando(self, linea):
        cmd = linea.lower()
        if cmd.isdigit():
            if self.tabla is None:
                print("Todavía no tienes tabla; espera a que empiece la ronda.")
            else:
                self.enviar({"tipo": "marcar", "id": int(cmd)})
        elif self.modo == "mixto" and cmd in FIGURAS_MIXTO:
            self.enviar({"tipo": "loteria", "figura": FIGURAS_MIXTO[cmd],
                         "cartas": self.tabla.marcadas_ids() if self.tabla else []})
        elif self.modo == "mixto" and cmd in ("l", "loteria", "lotería"):
            print("En modo mixto escribe " + texto_grito("mixto") + " para gritar.")
        elif cmd in ("l", "loteria", "lotería", self.modo):
            self.enviar({"tipo": "loteria",
                         "cartas": self.tabla.marcadas_ids() if self.tabla else []})
        elif cmd in MODOS:
            print("Esa no es la figura de esta ronda. Para gritar escribe "
                  f"{texto_grito(self.modo)}.")
        elif cmd == "t":
            print(self.tabla.dibujar() if self.tabla else "Aún no tienes tabla.")
        elif cmd == "c":
            if self.cantadas:
                print(", ".join(nombre_carta(i) for i in self.cantadas))
            else:
                print("No ha salido ninguna carta.")
        elif cmd.startswith("m "):
            self.enviar({"tipo": "chat", "texto": linea[2:].strip()})
        elif cmd in ("a", "?", "ayuda"):
            print(AYUDA)
        elif cmd in ("s", "salir"):
            self.activo = False
        else:
            print("Comando no reconocido. Escribe 'a' para ver la ayuda.")

    def escuchar(self):
        """Hilo que recibe los mensajes del servidor."""
        try:
            for linea in self.archivo:
                try:
                    mensaje = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                self.procesar(mensaje)
                if not self.activo:
                    return
        except OSError:
            pass
        if self.activo:
            self.activo = False
            self.mostrar(f"{ROJO}Se perdió la conexión con el servidor. "
                         f"Presiona Enter para salir.{RESET}")

    def procesar(self, mensaje):
        match mensaje.get("tipo"):
            case "bienvenida":
                self.nombre = mensaje["nombre"]
                self.mostrar(f"{VERDE}Conectado como {NEGRITA}{self.nombre}{RESET}"
                             f"{VERDE}. {mensaje['texto']}{RESET}")

            case "inicio":
                self.tabla = Tabla(mensaje["tabla"])
                self.cantadas = []
                self.nombre_modo = mensaje["nombre_modo"]
                self.modo = mensaje["modo"]
                self.mostrar(f"\n{NEGRITA}===== RONDA {mensaje['ronda']} · "
                             f"Gana: {self.nombre_modo} ====={RESET}\n"
                             f"{self.tabla.dibujar()}\n"
                             f"Escribe el número de la carta para ponerle frijolito "
                             f"y escribe {texto_grito(mensaje['modo'])} para gritar ¡Lotería!")

            case "carta":
                id_carta = mensaje["id"]
                self.cantadas.append(id_carta)
                nombre, dicho = CARTAS[id_carta]
                texto = (f"{CIAN}🎴 [{mensaje['numero']:>2}/54] {NEGRITA}"
                         f"{nombre_carta(id_carta)}{RESET}{CIAN} — «{dicho}»{RESET}")
                if self.pistas and self.tabla and self.tabla.posicion(id_carta):
                    texto += f"\n   {AMARILLO}¡La tienes! Escribe {id_carta} para marcarla.{RESET}"
                self.mostrar(texto)

            case "marcado":
                if mensaje["ok"]:
                    self.tabla.marcar(mensaje["id"])
                    self.mostrar(f"{self.tabla.dibujar()}\n{VERDE}Frijolito en "
                                 f"{nombre_carta(mensaje['id'])}{RESET}")
                else:
                    self.mostrar(f"{ROJO}{mensaje['motivo']}{RESET}")

            case "aviso":
                self.mostrar(f"{AMARILLO}📢 {mensaje['texto']}{RESET}")

            case "chat":
                self.mostrar(f"💬 {mensaje['de']}: {mensaje['texto']}")

            case "fin":
                ganador = mensaje["ganador"]
                if ganador == self.nombre:
                    texto = f"{VERDE}{NEGRITA}🎉 ¡¡LOTERÍA!! ¡Ganaste la ronda!{RESET}"
                elif ganador:
                    texto = (f"{NEGRITA}🏆 {ganador} ganó la ronda con "
                             f"{mensaje['cartas']} cartas cantadas.{RESET}")
                else:
                    premios = mensaje.get("premios") or {}
                    resumen = ", ".join(f"{NOMBRE_FIGURA[f]} ({n})" for f, n in premios.items())
                    texto = (f"{AMARILLO}Nadie ganó esta ronda.{RESET}" if not resumen
                             else f"{AMARILLO}Nadie ganó la llena. Figuras: {resumen}{RESET}")
                self.mostrar(texto + "\nEspera a que el gritón empiece otra ronda.")

            case "adios":
                self.activo = False
                self.mostrar(f"{AMARILLO}El gritón terminó el juego. ¡Gracias por jugar! "
                             f"Presiona Enter para salir.{RESET}")

            case _:
                pass


def pruebas():
    """Pruebas rápidas de las reglas y de la clase Tabla."""
    m = np.zeros((TAM, TAM), dtype=bool)
    assert not llena(m) and not MODOS["linea"][1](m)

    m[2, :] = True
    assert MODOS["linea"][1](m), "fila completa debe contar como línea"

    m = np.zeros((TAM, TAM), dtype=bool)
    m[:, 1] = True
    assert MODOS["linea"][1](m), "columna completa debe contar como línea"

    m = np.eye(TAM, dtype=bool)
    assert MODOS["linea"][1](m), "diagonal debe contar como línea"
    assert MODOS["linea"][1](np.fliplr(m)), "diagonal invertida debe contar"

    m = np.zeros((TAM, TAM), dtype=bool)
    m[[0, 0, -1, -1], [0, -1, 0, -1]] = True
    assert esquinas(m) and not centro(m) and not marco(m)

    m = np.zeros((TAM, TAM), dtype=bool)
    m[1:3, 1:3] = True
    assert centro(m) and not esquinas(m) and not marco(m)

    m = np.ones((TAM, TAM), dtype=bool)
    m[1:3, 1:3] = False
    assert marco(m) and esquinas(m) and not llena(m)

    assert llena(np.ones((TAM, TAM), dtype=bool))

    t = Tabla(list(range(1, 17)))
    assert t.posicion(6) == (1, 1)
    assert t.posicion(54) is None
    assert t.marcar(6) and t.marcadas[1, 1]
    assert not t.marcar(54)

    tablas = {Tabla().firma() for _ in range(200)}
    assert all(len(f) == TAM * TAM for f in tablas), "una tabla no debe repetir cartas"

    print(f"{VERDE}✔ Todas las pruebas pasaron{RESET}")
    print(t.dibujar())



def menu_interactivo():
    """Si se corre sin argumentos (por ejemplo desde el IDE), pregunta qué hacer."""
    print(f"{NEGRITA}🎴  LOTERÍA MEXICANA{RESET}")
    print("  1. Ser el gritón (servidor)")
    print("  2. Jugar (conectarme a un gritón)")
    print("  3. Correr pruebas")
    opcion = input("Elige una opción: ").strip()
    if opcion == "1":
        return ["servidor"]
    if opcion == "2":
        host = input("IP del gritón [127.0.0.1]: ").strip() or "127.0.0.1"
        nombre = input("¿Cómo te llamas? ").strip() or "Jugador"
        return ["jugador", "--host", host, "--nombre", nombre]
    return ["prueba"]


def servidor_nube():
    """Gritón sin ventana para la nube (Railway): juego, página de jugadores y panel /admin."""
    clave = os.environ.get("CLAVE_GRITON", "")
    if not clave:
        print("Falta la variable de entorno CLAVE_GRITON.")
        sys.exit(1)
    puerto = int(os.environ.get("PORT", PUERTO_WEB_DEFAULT))
    srv = ServidorLoteria(PUERTO_DEFAULT, 5.0, "llena")
    srv.clave_admin = clave
    srv.hilo_ronda = None
    if not srv.iniciar_web(puerto):
        sys.exit(1)
    print("Gritón en la nube listo. Panel en /admin")
    threading.Event().wait()     # el proceso sigue vivo atendiendo peticiones


def main():
    parser = argparse.ArgumentParser(description="Lotería Mexicana multijugador en red")
    sub = parser.add_subparsers(dest="rol", required=True)

    p_serv = sub.add_parser("servidor", help="Ser el gritón: reparte tablas y canta cartas")
    p_serv.add_argument("--puerto", type=int, default=PUERTO_DEFAULT)
    p_serv.add_argument("--intervalo", type=float, default=5.0,
                        help="Segundos entre carta y carta (default 5)")
    p_serv.add_argument("--modo", choices=list(MODOS), default="llena",
                        help="Figura para ganar (default llena)")

    p_jug = sub.add_parser("jugador", help="Conectarse a un gritón")
    p_jug.add_argument("--host", default="127.0.0.1", help="IP del gritón")
    p_jug.add_argument("--puerto", type=int, default=PUERTO_DEFAULT)
    p_jug.add_argument("--nombre", default=None)
    p_jug.add_argument("--sin-pistas", action="store_true",
                       help="No avisar cuando sale una carta de tu tabla")

    sub.add_parser("servidor-web", help="Gritón sin ventana para la nube (Railway)")
    sub.add_parser("prueba", help="Correr las pruebas de control")

    argumentos = sys.argv[1:] or menu_interactivo()
    args = parser.parse_args(argumentos)

    if args.rol == "servidor":
        intervalo = max(1.0, args.intervalo)
        ServidorLoteria(args.puerto, intervalo, args.modo).ejecutar()
    elif args.rol == "jugador":
        nombre = args.nombre or input("¿Cómo te llamas? ").strip() or "Jugador"
        ClienteLoteria(args.host, args.puerto, nombre, pistas=not args.sin_pistas).ejecutar()
    else:
        servidor_nube() if args.rol == "servidor-web" else pruebas()


if __name__ == "__main__":
    main()