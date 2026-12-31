"""Casos de transferencia al abrir el chat sin selección y al cambiar de tema."""
import json
import unittest

from oso.catalogo import DEMO, cargar, validar
from oso.motor import responder


class Variantes(unittest.TestCase):
    def setUp(self):
        self.cat = cargar(DEMO)
        self.estado = {}

    def pedir(self, texto):
        respuesta = responder(self.cat, texto, self.estado)
        self.estado = respuesta["estado"]
        self.partes = respuesta["respuestas"]
        return "\n".join(b["titulo"] + " " + b["texto"] for b in self.partes).lower()

    def test_inicio_directo(self):
        primero = self.pedir("Dame un ejemplo")
        self.assertIn("ficticio", primero)
        self.assertNotEqual(primero, self.pedir("Otro"))
        self.assertEqual(primero, self.pedir("Vuelve al primero"))

    def test_dos_direcciones(self):
        s = self.pedir("¿Cómo interpreto la espera por encima o por debajo del promedio?")
        self.assertIn("por encima", s)
        self.assertIn("por debajo", s)
        self.assertIn("desfavorable", s)
        self.assertIn("ser favorable", s)

    def test_comparacion_sin_cambio(self):
        self.pedir("Explica cumplimiento")
        self.assertIn("promedio", self.pedir("¿Si está por debajo de la media?"))
        self.assertIn("meta", self.pedir("¿Y si fuera superior al objetivo?"))

    def test_informacion_ajena(self):
        self.pedir("Dame un ejemplo de espera")
        b = self.pedir("Dame un ejemplo de velocidad del viento")
        self.assertIn("?", b)
        self.assertNotIn("grafico", self.partes[0])
        self.assertIn("espera", self.pedir("Otro"))

    def test_articulos_y_comas(self):
        b = self.pedir("Por favor, explícame el cumplimiento y después dame un ejemplo de espera")
        self.assertEqual(len(self.partes), 2)
        self.assertIn("plazo", b)
        self.assertIn("12 minutos", b)

    def test_calcular_y_explicar_sin_repetir_indicador(self):
        b = self.pedir("Calcula el cumplimiento con 7 de 20 y explícame qué mide")
        self.assertIn("no calculo", b)
        self.assertIn("plazo", b)
        self.assertNotRegex(b, r"\d")

    def test_cifras_y_referencias_personales(self):
        for consulta in ("¿Cuál es mi meta de entregas?", "¿Cómo estoy hoy en espera?",
                         "Sugiere una meta para cumplimiento", "¿Cuál es la meta de espera?",
                         "Dame el porcentaje real de duplicados", "Diagnostica mis resultados"):
            with self.subTest(consulta=consulta):
                self.estado = {}
                b = self.pedir(consulta)
                self.assertIn("no ", b)
                self.assertIn("ejemplo", b)
                self.assertNotRegex(b, r"\d")

    def test_ejercicio_anterior(self):
        primer = self.pedir("Dame un ejemplo de tiempo de espera")
        self.pedir("Enséñame otro")
        self.assertEqual(primer, self.pedir("Vuelve al anterior"))

    def test_modo_sencillo_y_retorno(self):
        self.pedir("Ejemplo de espera")
        self.pedir("Explica el retraso")
        self.assertIn("horas", self.pedir("En palabras sencillas"))
        self.assertIn("espera", self.pedir("Regresa al tema anterior"))

    def test_ficha_con_conjuncion(self):
        datos = json.loads(DEMO.read_text(encoding="utf-8"))
        datos["modulos"][0]["indicadores"][0]["nombre"] = "Colas y turnos"
        self.cat = validar(datos)
        b = self.pedir("Explícame colas y turnos y dame un ejemplo")
        self.assertEqual(2, len(self.partes))
        self.assertIn("ficticio", b)

    def test_catalogo_no_se_modifica(self):
        copia = cargar(DEMO)
        self.pedir("Dame un ejemplo de retraso")
        self.pedir("Otro ejemplo")
        self.assertEqual(copia, self.cat)

    def test_calculo_conceptual(self):
        b = self.pedir("¿Cómo se calcula el tiempo de espera?")
        self.assertIn("dividida", b)
        self.assertNotIn("no calculo", b)

    def test_tendencia_no_equivale_a_estarse_bajo_la_media(self):
        b = self.pedir("¿Qué pasa si baja el cumplimiento?")
        self.assertIn("menor proporción", b)
        self.assertNotIn("por debajo del promedio", b)

    def test_igual_a_la_meta(self):
        datos = json.loads(DEMO.read_text(encoding="utf-8"))
        caso = datos["modulos"][0]["indicadores"][0]["ejemplos"][0]
        caso["referencia"] = {"tipo": "meta", "valor": caso["valor"]}
        self.cat = validar(datos)
        self.assertIn("igual a la meta", self.pedir("Ejemplo de espera"))

    def test_minimo_igual_y_cantidad(self):
        datos = json.loads(DEMO.read_text(encoding="utf-8"))
        caso = datos["modulos"][0]["indicadores"][1]["ejemplos"][0]
        caso["valor"] = caso["referencia"]["valor"] = 0
        self.cat = validar(datos)
        b = self.pedir("Ejemplo de volumen")
        self.assertIn("igual al promedio", b)
        self.assertIn("0 unidades", b)
