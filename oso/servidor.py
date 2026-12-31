"""Servidor efímero de escritorio. No sirve directorios ni conserva sesiones."""
import json
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .motor import responder

WEB = Path(__file__).with_name("web")
ARCHIVOS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
            "/estilo.css": ("estilo.css", "text/css")}
LIMITE = 16384


class Local(ThreadingHTTPServer):
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        # No resolver el nombre de la máquina ni consultar DNS.
        self.socket.bind(self.server_address)
        self.server_address = self.socket.getsockname()
        self.autoridad = f"127.0.0.1:{self.server_address[1]}"

    def handle_error(self, request, client_address):
        # Una desconexión no debe volcar datos de la petición en la consola.
        pass


class Peticion(BaseHTTPRequestHandler):
    server_version = "Oso"
    sys_version = ""
    timeout = 6

    def log_message(self, format, *args):
        pass

    def enviar(self, contenido, codigo=200, tipo="application/json"):
        if tipo == "application/json":
            contenido = json.dumps(contenido, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo + "; charset=utf-8")
        self.send_header("Content-Length", str(len(contenido)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
                         "object-src 'none'; form-action 'none'; img-src 'self' data:")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(contenido)

    def send_error(self, code, message=None, explain=None):
        self.enviar({"error": "Solicitud no admitida."}, code)

    def autorizado(self):
        return self.headers.get_all("Host") == [self.server.autoridad]

    def do_GET(self):
        if not self.autorizado():
            return self.send_error(403)
        if self.path == "/api/catalogo":
            return self.enviar(self.server.catalogo.indice())
        if self.path not in ARCHIVOS:
            return self.send_error(404)
        archivo, tipo = ARCHIVOS[self.path]
        try:
            contenido = (WEB / archivo).read_bytes()
        except OSError:
            return self.send_error(500)
        self.enviar(contenido, tipo=tipo)

    def rechazar(self, codigo):
        # En Windows, cerrar con el cuerpo sin leer puede perder la respuesta HTTP.
        # Envía primero el error y descarta como máximo 64 KiB sin procesarlos.
        self.send_error(codigo)
        self.close_connection = True
        try:
            self.connection.shutdown(socket.SHUT_WR)
            self.connection.settimeout(0.25)
            self.rfile.read(65536)
        except OSError:
            pass

    def do_POST(self):
        if not self.autorizado() or self.headers.get_all("Origin") != ["http://" + self.server.autoridad]:
            return self.rechazar(403)
        if self.path != "/api/chat":
            return self.rechazar(404)
        if self.headers.get_content_type() != "application/json":
            return self.rechazar(415)
        if "Transfer-Encoding" in self.headers or len(self.headers.get_all("Content-Length", [])) != 1:
            return self.rechazar(400)
        try:
            longitud = int(self.headers["Content-Length"])
            if longitud > LIMITE:
                return self.rechazar(413)
            if longitud < 1:
                return self.send_error(400)
            datos = json.loads(self.rfile.read(longitud).decode("utf-8"))
            if not isinstance(datos, dict) or set(datos) != {"mensaje", "estado"}:
                return self.send_error(400)
            if not isinstance(datos["estado"], dict):
                return self.send_error(400)
            salida = responder(self.server.catalogo, datos["mensaje"], datos["estado"])
        except (ValueError, RecursionError):
            return self.enviar({"error": "Revisa tu mensaje o inicia otra conversación."}, 400)
        self.enviar(salida)


def iniciar(catalogo, puerto=0):
    servidor = Local(("127.0.0.1", puerto), Peticion)
    servidor.catalogo = catalogo
    return servidor
