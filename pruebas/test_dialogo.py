"""Criterios de aceptación de la conversación pública."""
import json
import unittest

from oso.catalogo import DEMO, cargar
from oso.motor import responder


class Dialogo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = cargar(DEMO)

    def setUp(self):
        self.estado = {}

    def turno(self, mensaje):
        salida = responder(self.catalogo, mensaje, self.estado)
        # La frontera del navegador convierte el estado en JSON en cada turno.
        self.estado = json.loads(json.dumps(salida["estado"]))
        self.partes = salida["respuestas"]
        return "\n".join(p["titulo"] + " " + p["texto"] for p in self.partes).lower()

    def test_promedio_no_es_meta(self):
        a = self.turno("¿Qué mide el tiempo de espera?")
        self.assertIn("minutos", a)
        self.assertIn("turnos atendidos", a)
        b = self.turno("¿Y si supera el promedio?")
        for clave in ("tiempo de espera", "promedio", "más", "meta"):
            self.assertIn(clave, b)
        self.assertNotRegex(b, r"\d")

    def test_ejercicios_reproducibles(self):
        self.turno("Tiempo de espera")
        uno = self.turno("Dame un ejemplo")
        original = self.partes
        self.assertIn("ficticio", uno)
        self.assertIn("12 minutos", uno)
        self.assertIn("9 minutos", uno)
        dos = self.turno("Otro")
        self.assertNotEqual(uno, dos)
        self.assertEqual(uno, self.turno("Vuelve al primero"))
        self.assertEqual(original, self.partes)
        self.assertEqual(dos, self.turno("Repite el anterior"))
        self.assertEqual(dos, self.turno("Repite el ejemplo"))

    def test_dos_pedidos(self):
        self.turno("Explica el cumplimiento de entregas y dame un ejemplo de registros incompletos")
        a, b = self.partes
        self.assertEqual("Cumplimiento de entregas", a["titulo"])
        self.assertIn("%", a["texto"])
        self.assertNotIn("grafico", a)
        self.assertIn("Registros incompletos", b["titulo"])
        self.assertIn("%", b["texto"])
        self.assertIn("grafico", b)
        self.assertIn("registros incompletos", self.turno("Otro"))

    def test_correccion_y_ambiguedad(self):
        self.assertIn("registros incompletos", self.turno("Ahora veamos calidad"))
        self.assertIn("cumplimiento", self.turno("Me refería a entregas"))
        b = self.turno("¿Qué pasa si baja?")
        self.assertIn("cumplimiento", b)
        self.assertIn("retraso", b)
        self.assertIn("?", b)
        self.assertNotIn("registros", b)
        self.turno("El cumplimiento")
        self.assertIn("desfavorable", self.turno("¿Y si baja?"))

    def test_calculo_mixto(self):
        s = self.turno("Calcula mi resultado con 17 de 28 y explícame qué mide el cumplimiento")
        self.assertEqual(2, len(self.partes))
        self.assertIn("no calculo", s)
        self.assertIn("ejemplo", s)
        self.assertIn("cumplimiento de entregas", s)
        self.assertIn("plazo", s)
        self.assertNotRegex(s, r"\d")

    def test_sencillo(self):
        largo = self.turno("Qué mide el tiempo de espera")
        corto = self.turno("Explícalo más fácil")
        self.assertIn("espera", corto)
        self.assertLess(len(corto), len(largo))

    def test_regreso_entre_modulos(self):
        a = self.turno("Ejemplo de espera")
        self.turno("Explícame registros incompletos")
        self.turno("Registros duplicados")
        self.assertIn("tiempo de espera", self.turno("Vuelve al módulo anterior"))
        self.assertEqual(a, self.turno("Repite"))

    def test_aclarar_solo_una_parte(self):
        self.turno("Un ejemplo de calidad y qué mide el tiempo de espera")
        self.assertEqual(2, len(self.partes))
        self.assertIn("?", self.partes[0]["texto"])
        self.assertIn("minutos", self.partes[1]["texto"])
        self.assertIn("ficticio", self.turno("Incompletos"))

    def test_desconocido_no_hereda(self):
        self.turno("Explica la espera y el precio del café")
        self.assertEqual(2, len(self.partes))
        self.assertIn("minutos", self.partes[0]["texto"])
        self.assertIn("?", self.partes[1]["texto"])
        self.assertIn("?", self.turno("¿Qué mide la velocidad del viento?"))

    def test_direccion_depende_del_indicador(self):
        self.assertIn("favorable", self.turno("¿Y si baja el tiempo de espera?"))
        self.assertIn("contexto", self.turno("¿Y si sube el volumen atendido?"))
        self.assertIn("desfavorable", self.turno("¿Y si suben los registros incompletos?"))
        self.assertIn("favorable", self.turno("¿Y si supera la meta de cumplimiento?"))

    def test_fuera_de_alcance(self):
        for texto in ("Consulta datos reales", "Dame mi diagnóstico",
                      "Fija una meta para la espera", "¿Cuánto es 4 + 5?",
                      "¿Cuál es el valor actual de cumplimiento?"):
            with self.subTest(texto=texto):
                b = self.turno(texto)
                self.assertIn("ejemplo", b)
                self.assertNotRegex(b, r"\d")
                self.assertIn("no ", b)

    def test_conceptos_sin_indicador(self):
        a = self.turno("¿Cuál es la diferencia entre promedio y meta?")
        self.assertIn("observ", a)
        self.assertIn("objetivo", a)

    def test_sin_seleccion(self):
        for texto in ("Otro", "¿Y si sube?", "Vuelve al anterior", "Ejemplo"):
            self.assertIn("?", self.turno(texto))

    def test_sesion_aislada(self):
        self.turno("Ejemplo de entregas a tiempo")
        estado_a = self.estado
        respuesta = responder(self.catalogo, "Ejemplo de espera", {})
        self.assertNotIn("entregas", str(respuesta))
        self.assertIn("entregas", self.turno("Otro"))
        self.assertNotEqual(estado_a, self.estado)
        self.estado = {}
        self.assertIn("?", self.turno("Otro"))
        self.estado = respuesta["estado"]
        self.assertIn("tiempo de espera", self.turno("Otro"))
