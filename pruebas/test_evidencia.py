"""Las explicaciones distinguen el valor, la referencia y la regla acordada."""
from copy import deepcopy
import unittest

from oso.catalogo import DEMO, cargar
from oso.evidencia import aportar, es_consulta, escala


class Evidencia(unittest.TestCase):
    def setUp(self):
        self.fichas = cargar(DEMO).fichas
        self.ficha = self.fichas["espera"]
        self.memoria = {"espera": [1, 0], "cumplimiento": [0, 0]}

    def leer(self, pregunta):
        self.assertTrue(es_consulta(self.ficha, pregunta, self.memoria))
        parte = aportar(self.ficha, "ficha", pregunta, self.memoria)
        return (parte["titulo"] + " " + parte["texto"]).lower()

    def test_igualdad_no_presupone_la_regla(self):
        for pregunta in ("si iguala la meta", "si empata con el objetivo", "si iguala el maximo",
                         "si queda justo en la meta", "si queda igual"):
            with self.subTest(pregunta=pregunta):
                texto = aportar(self.ficha, "referencia", pregunta, self.memoria)["texto"].lower()
                for palabra in ("mínimo", "máximo", "al menos", "estrict"):
                    self.assertIn(palabra, texto)
                self.assertNotRegex(texto, r"\d")
        promedio = aportar(self.ficha, "referencia", "si coincide con la media", {})["texto"]
        self.assertIn("promedio", promedio)
        self.assertIn("meta", promedio)

    def test_dos_sentidos_y_contexto(self):
        for clave, lado, lectura in (("espera", "mayor", "desfavorable"),
                                     ("cumplimiento", "mayor", "ser favorable"),
                                     ("volumen", "menor", "contexto")):
            ficha = self.fichas[clave]
            texto = aportar(ficha, lado + "_meta", "respecto a la meta", {})["texto"]
            for fragmento in (lectura, "mínimo", "máximo", ficha["cautela"]):
                self.assertIn(fragmento, texto)
            self.assertNotRegex(texto, r"\d")

    def test_recuerda_sin_mover_el_ejercicio(self):
        antes = deepcopy((self.ficha, self.memoria))
        for pregunta in ("que indican esas cifras", "en que unidad esta el ejemplo",
                         "cual era la referencia", "que significa el 8", "se cumple la meta"):
            with self.subTest(pregunta=pregunta):
                texto = self.leer(pregunta)
                for fragmento in ("viernes", "ficticio", "6 minutos", "8 minutos", "meta"):
                    self.assertIn(fragmento, texto)
        for pregunta in ("en el caso del lunes", "que significa el 12", "12 frente a 9"):
            with self.subTest(pregunta=pregunta):
                texto = self.leer(pregunta)
                for fragmento in ("lunes", "12 minutos", "promedio", "9 minutos"):
                    self.assertIn(fragmento, texto)
        self.assertEqual(antes, (self.ficha, self.memoria))

    def test_busca_casos_editados_y_decimales(self):
        self.ficha = cargar(DEMO.with_name("biblioteca.json")).fichas["reserva"]
        self.ficha["ejemplos"][1]["valor"] = 1.5
        for consulta in ("en semana de otono", "que significa 1,5", "1.5 frente a 4"):
            texto = self.leer(consulta)
            self.assertIn("semana de otoño", texto)
            self.assertIn("1,5 días", texto)
        self.assertNotIn("reserva", self.memoria)

    def test_cifras_ambiguas_o_ajenas(self):
        self.ficha = self.fichas["retraso"]
        for consulta in ("que significa el 3", "que representan 3 y 98",
                         "el lunes y el viernes", "que significa el 5 del lunes"):
            self.assertFalse(es_consulta(self.ficha, consulta, self.memoria))
        self.assertIn("viernes", self.leer("que significan 3 y 5"))
        self.memoria["retraso"] = [0, 0]
        self.assertIn("lunes", self.leer("que significa el 3"))

    def test_no_elude_limites_ni_interrumpe_otras_acciones(self):
        for accion, texto in (("otro", "otro ejemplo"), ("ultimo", "vuelve al ultimo"),
                              ("ejemplo", "dame un ejemplo"), ("repite", "repite el ejemplo"),
                              ("simple", "mas sencillo"), ("ficha", "que mide"),
                              ("referencia", "que significa promedio"), ("base", "formula"),
                              ("sube", "que pasa si sube"), ("baja", "si baja"),
                              ("ficha", "calcula 12 de 9"), ("ficha", "mis cifras son 12 y 9"),
                              ("referencia", "fija una meta de 8"), ("ficha", "que significa 83")):
            with self.subTest(texto=texto):
                self.assertFalse(es_consulta(self.ficha, texto, self.memoria))
                self.assertIsNone(aportar(self.ficha, accion, texto, self.memoria))

    def test_escala_y_tamano_de_muestra(self):
        for pregunta in ("por que se multiplica por 100", "que significa por mil",
                         "que es un porcentaje", "tienen que ser 100 o 1000 para usar por mil",
                         "de que sirve dividir por el total en los porcentajes",
                         "por ciento o por mil", "la muestra debe ser de 1000",
                         "hacen falta mil casos", "por mil requiere mil casos",
                         "se necesitan cien casos", "debo tener 100 registros para usar por ciento",
                         "por cada cien significa que hay cien registros"):
            with self.subTest(pregunta=pregunta):
                texto = escala(pregunta)["texto"].lower()
                for palabra in ("100", "1000", "muestra", "denominador", "multiplica"):
                    self.assertIn(palabra, texto)
        for pregunta in ("como se calcula", "cuanto es el 12 por ciento de 100",
                         "que representa ese porcentaje", "que es el porcentaje del ejercicio",
                         "multiplica 100 por 1000", "dame mi porcentaje", "que significa 92 por ciento"):
            self.assertIsNone(escala(pregunta))
