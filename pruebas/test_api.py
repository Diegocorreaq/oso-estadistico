import http.client
import json
import threading
import unittest

from oso.catalogo import DEMO, cargar
from oso.servidor import iniciar


class ApiLocal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = iniciar(cargar(DEMO), 0)
        cls.host, cls.puerto = cls.servidor.server_address
        cls.hilo = threading.Thread(target=cls.servidor.serve_forever)
        cls.hilo.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()
        cls.hilo.join()

    def peticion(self, datos=None, ruta="/api/chat", **extra):
        conexion = http.client.HTTPConnection(self.host, self.puerto, timeout=5)
        cabeceras = {"Content-Type": "application/json",
                     "Origin": f"http://{self.host}:{self.puerto}", **extra}
        cuerpo = datos if isinstance(datos, bytes) else json.dumps(datos).encode()
        conexion.request("POST" if datos is not None else "GET", ruta, cuerpo, cabeceras)
        respuesta = conexion.getresponse()
        resultado = respuesta.status, respuesta.headers, respuesta.read()
        conexion.close()
        return resultado

    def chat(self, mensaje, estado):
        codigo, cabeceras, cuerpo = self.peticion(dict(mensaje=mensaje, estado=estado))
        self.assertEqual(codigo, 200)
        self.assertNotIn("Set-Cookie", cabeceras)
        self.assertEqual("no-store", cabeceras["Cache-Control"])
        return json.loads(cuerpo)

    def test_intercaladas_y_reinicio(self):
        a = self.chat("Ejemplo de espera", {})
        b = self.chat("Ejemplo de registros incompletos", {})
        self.assertIn("espera", str(self.chat("Otro", a["estado"])))
        self.assertNotIn("espera", str(b))
        nuevo = self.chat("Otro", {})
        self.assertIn("?", nuevo["respuestas"][0]["texto"])
        self.assertIn("Registros incompletos", str(self.chat("Otro", b["estado"])))
        self.assertEqual(a, self.chat("Vuelve al primero", a["estado"]))

    def test_acceso_local(self):
        self.assertEqual(self.host, "127.0.0.1")
        for ruta in ("/", "/app.js", "/estilo.css", "/api/catalogo"):
            codigo, campos, _ = self.peticion(ruta=ruta)
            self.assertEqual(200, codigo)
            self.assertIn("default-src 'self'", campos["Content-Security-Policy"])
        for ruta in ("/../README.md", "/.git/config", "/api/chat", "/catalogos/demo.json"):
            self.assertEqual(self.peticion(ruta=ruta)[0], 404)
        for campos in ({"Origin": "null"}, {"Host": "ajeno.invalid"}, {"Origin": ""}):
            self.assertEqual(self.peticion({}, **campos)[0], 403)

    def test_entradas_erroneas(self):
        for datos in (b"[", b"\xff", {}, [], {"mensaje": " "}, {"mensaje": 3},
                      {"mensaje": "Hola", "estado": {"actual": "inexistente"}},
                      {"mensaje": "Hola", "estado": {"ejercicios": []}},
                      {"mensaje": "Hola", "estado": {"ajeno": "dato-privado"}},
                      {"mensaje": "x" * 701}):
            codigo, _, cuerpo = self.peticion(datos)
            self.assertEqual(codigo, 400)
            self.assertNotIn(b"dato-privado", cuerpo)
        self.assertEqual(413, self.peticion(b"x" * 20000)[0])
        self.assertEqual(415, self.peticion({}, **{"Content-Type": "text/plain"})[0])

    def test_no_refleja(self):
        salida = self.chat("Calcula 178487 de 483939, privado_xyz", {})
        for cadena in ("178487", "483939", "privado_xyz"):
            self.assertNotIn(cadena, str(salida))
