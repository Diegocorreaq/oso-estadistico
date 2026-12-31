import json
import tempfile
import unittest
from pathlib import Path

from oso.catalogo import DEMO, cargar, validar
from oso.motor import responder


class Catalogos(unittest.TestCase):
    def setUp(self):
        self.datos = json.loads(DEMO.read_text(encoding="utf-8"))
        self.modulo = self.datos["modulos"][0]
        self.ficha = self.modulo["indicadores"][0]

    def test_cobertura_demo(self):
        self.assertGreaterEqual(len(self.datos["modulos"]), 3)
        catalogo = validar(self.datos)
        for modulo in self.datos["modulos"]:
            self.assertGreaterEqual(len(modulo["indicadores"]), 2)
            for ficha in modulo["indicadores"]:
                with self.subTest(nombre=ficha["nombre"]):
                    estado = {}
                    for i, caso in enumerate(ficha["ejemplos"]):
                        orden = "Otro" if i else "Ejemplo de " + ficha["nombre"]
                        salida = responder(catalogo, orden, estado)
                        estado = salida["estado"]
                        parte, = salida["respuestas"]
                        self.assertEqual(caso["valor"], parte["grafico"]["valor"])
                        self.assertIn("ficticio", parte["titulo"].lower())

    def test_otro_sector(self):
        biblioteca = cargar(DEMO.with_name("biblioteca.json"))
        salida = responder(biblioteca, "Ejemplo de devoluciones puntuales")
        self.assertIn("%", salida["respuestas"][0]["texto"])
        self.assertNotIn("entregas", str(salida))
        self.assertIn("?", responder(biblioteca, "¿Qué mide la espera?")["respuestas"][0]["texto"])

    def test_campos(self):
        for campo, valor in (("unidad", "litros?"), ("id", "MAL ID"), ("base", ""),
                             ("ejemplos", []), ("sentido", "quizá"), ("sinonimos", "hola"),
                             ("sinonimos", ["fácil", "facil"]), ("unidad", None)):
            with self.subTest(campo=campo, valor=valor):
                with self.assertRaisesRegex(ValueError, campo):
                    validar(self.con_cambio(campo, valor))

    def con_cambio(self, campo, valor):
        copia = json.loads(json.dumps(self.datos))
        copia["modulos"][0]["indicadores"][0][campo] = valor
        return copia

    def test_colisiones(self):
        for campo, valor in (("id", self.modulo["id"]), ("sinonimos", [self.modulo["nombre"]])):
            with self.assertRaisesRegex(ValueError, campo):
                validar(self.con_cambio(campo, valor))

    def test_obligatorio(self):
        del self.ficha["mide"]
        with self.assertRaisesRegex(ValueError, "mide"):
            validar(self.datos)

    def test_referencias_y_rangos(self):
        referencia = self.ficha["ejemplos"][0]["referencia"]
        for valor in (-1, True, "5", 110, float("inf")):
            self.ficha["unidad"] = "porcentaje"
            referencia["valor"] = valor
            with self.assertRaisesRegex(ValueError, "valor"):
                validar(self.datos)
        referencia.update(tipo="total", valor=2)
        with self.assertRaisesRegex(ValueError, "tipo"):
            validar(self.datos)

    def test_repetido(self):
        a = self.ficha["ejemplos"][0]
        self.ficha["ejemplos"] = [a, a]
        with self.assertRaisesRegex(ValueError, "ejemplos"):
            validar(self.datos)

    def test_claves_duplicadas_y_sintaxis(self):
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "prueba.json"
            for dato, mensaje in [('{"id": 0, "id": 1}', "duplicada"), ('{"id": }', "línea")]:
                archivo.write_text(dato, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, mensaje):
                    cargar(archivo)
