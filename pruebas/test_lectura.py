"""Pruebas de interpretación en los dos catálogos de ejemplo."""
import json
import unittest

from oso.catalogo import DEMO, cargar
from oso.lectura import interpretar
from oso.motor import responder


class Lectura(unittest.TestCase):
    def setUp(self):
        self.cat = cargar(DEMO)
        self.estado = {}

    def preguntar(self, mensaje):
        antes = json.dumps(self.estado)
        r = responder(self.cat, mensaje, self.estado)
        self.assertEqual(antes, json.dumps(self.estado))
        self.estado = json.loads(json.dumps(r["estado"]))
        self.partes = r["respuestas"]
        return " ".join(p["titulo"] + " " + p["texto"] for p in self.partes).lower()

    def test_posiciones_y_decimal(self):
        q = "¿Qué mide la espera? Calcula mi resultado con 3,5 y 7."
        solicitudes = interpretar(self.cat, q)
        self.assertEqual(2, len(solicitudes))
        a, b = solicitudes
        self.assertLessEqual(a.fin, b.inicio)
        self.assertIn("Qué mide la espera", q[a.inicio:a.fin])
        self.assertIn("3,5 y 7", q[b.inicio:b.fin])
        self.assertIn("3,5", b.texto)
        self.assertEqual("personal", b.limite)

    def test_orden_de_las_dos_solicitudes(self):
        for a, b in [("Explícame los duplicados", "envía el gráfico por correo"),
                     ("Envía el gráfico por correo", "explícame los duplicados")]:
            with self.subTest(a=a):
                self.estado = {}
                t = self.preguntar(a + " y " + b)
                self.assertEqual(2, len(self.partes))
                self.assertIn("copias", t)
                self.assertIn("no ", t)
                self.assertEqual(a.startswith("Envía"), self.partes[0]["titulo"] == "Alcance del Oso")

    def test_tres_solicitudes(self):
        self.preguntar("Explica retraso, calcula mis datos y dame un ejemplo de duplicados")
        a, b, c = self.partes
        self.assertIn("horas", a["texto"])
        self.assertEqual(b["titulo"], "Alcance del Oso")
        self.assertIn("grafico", c)

    def test_aclarar_por_posicion(self):
        self.preguntar("Quiero un ejemplo de calidad")
        t = self.preguntar("la segunda")
        self.assertIn("duplicados", t)
        self.assertIn("grafico", self.partes[0])
        self.assertIn("ficticio", self.preguntar("el segundo ejemplo"))
        self.assertIn("viernes", self.partes[0]["texto"].lower())

    def test_elegir_tras_interrupcion(self):
        self.preguntar("Dame un ejemplo de entregas")
        self.preguntar("Traduce mi carta al alemán")
        self.assertIn("retraso", self.preguntar("la segunda"))
        self.assertIn("grafico", self.partes[0])

    def test_opcion_fuera_de_rango(self):
        self.preguntar("Ejemplo de calidad")
        self.assertIn("?", self.preguntar("la tercera"))
        self.assertIn("incompletos", self.preguntar("el primero"))
        self.assertIn("grafico", self.partes[0])

    def test_ordinal_biblioteca(self):
        self.cat = cargar(DEMO.with_name("biblioteca.json"))
        self.preguntar("Enséñame un ejemplo de circulación")
        self.assertIn("reservas", self.preguntar("la segunda"))
        self.assertIn("días", self.partes[0]["texto"])

    def test_escala(self):
        for q in ("¿Por mil requiere mil casos?", "¿Debo tener 100 registros para usar %?"):
            with self.subTest(q=q):
                self.assertNotIn("no calculo", self.preguntar(q))
                self.assertNotEqual("Alcance del Oso", self.partes[0]["titulo"])

    def test_cifras_del_ejercicio(self):
        self.preguntar("Ejemplo de espera")
        antes = self.estado["ejercicios"]
        self.preguntar("Haz una reserva de hotel")
        t = self.preguntar("En el ejemplo, ¿qué representa el 9?")
        self.assertIn("promedio", t)
        self.assertNotIn("no calculo", t)
        self.assertEqual(antes, self.estado["ejercicios"])

    def test_confirmacion_con_alternativa(self):
        self.preguntar("Calcula mi retraso con 18 y 23")
        for frase in ("Sí", "muéstrame"):
            with self.subTest(frase=frase):
                self.preguntar("Calcula mi retraso con 18 y 23")
                self.assertIn("retraso", self.preguntar(frase))
                self.assertIn("grafico", self.partes[0])

    def test_reinicio(self):
        self.preguntar("Calcula mi retraso con 18 y 23")
        self.preguntar("reiniciar")
        self.assertFalse(self.estado["actual"])
        self.assertNotIn("grafico", responder(self.cat, "Sí", self.estado)["respuestas"][0])

    def test_aceptacion_no_guarda_mensaje(self):
        self.preguntar("Escribe un poema sobre nubes de algodón")
        self.assertNotIn("algodón", str(self.estado))
        self.estado["oferta"] = ["objeto_no_disponible", "ejemplo"]
        with self.assertRaises(ValueError):
            self.preguntar("sí")

    def test_negacion(self):
        t = self.preguntar("No calcules mis datos, solo explica la fórmula del cumplimiento")
        self.assertIn("pendientes", t)
        self.assertNotIn("no calculo", t)
        self.assertEqual(1, len(self.partes))

    def test_ejercicio_no_valida_datos_propios(self):
        self.preguntar("Ejemplo de espera")
        t = self.preguntar("Calcula mi propia media con 12 y 9")
        self.assertIn("no calculo", t)
        self.assertNotIn("grafico", self.partes[0])

    def test_igualdad_y_cambio_de_indicador(self):
        self.preguntar("¿Qué mide cumplimiento?")
        t = self.preguntar("Me corrijo, era el retraso. ¿Si iguala el máximo, cumple?")
        self.assertIn("retraso", t)
        self.assertIn("máximo", t)
        self.assertNotIn("cumplimiento de entregas", t)

    def test_propiedad_compartida(self):
        self.preguntar("¿Cómo calcular el cumplimiento y la espera?")
        a, b = self.partes
        for parte in (a, b):
            self.assertIn("La unidad es", parte["texto"])

    def test_meta_de_un_caso_con_nombre(self):
        self.preguntar("Dame un ejemplo de espera")
        t = self.preguntar("¿Cuál es la meta del viernes?")
        self.assertIn("8 minutos", t)
        self.assertNotIn("no fijo", t)
        self.assertIn("lunes", self.preguntar("repite"))

    def test_coordinacion_de_conceptos(self):
        self.preguntar("¿Qué es el promedio y qué es una meta?")
        self.assertEqual(1, len(self.partes))
        self.assertIn("objetivo", self.partes[0]["texto"])

    def test_verbo_de_archivo(self):
        t = self.preguntar("En la espera, explícame cómo se calcula y súbeme el archivo")
        self.assertIn("minutos", t)
        self.assertEqual("Alcance del Oso", self.partes[-1]["titulo"])

    def test_dos_valores_de_la_misma_practica(self):
        self.preguntar("Ejemplo de espera")
        for q in ("¿Qué representan los 12 y 9 del ejemplo?",
                  "Dime las cifras del ejemplo", "Dame el resultado del ejemplo"):
            with self.subTest(q=q):
                t = self.preguntar(q)
                self.assertIn("12 minutos", t)
                self.assertIn("9 minutos", t)
                self.assertNotIn("alcance del oso", t)

    def test_datos_propios_siguen_fuera(self):
        self.preguntar("Ejemplo de espera")
        t = self.preguntar("Calcula mi resultado con los datos del ejemplo")
        self.assertIn("no calculo", t)
        self.assertNotIn("12 minutos", t)

    def test_tendencia_no_prueba_cumplimiento(self):
        for q in ("Si baja la espera, ¿se cumple la meta?",
                  "Si sube el cumplimiento, ¿superó el objetivo?"):
            with self.subTest(q=q):
                t = self.preguntar(q)
                self.assertIn("por sí", t)
                self.assertNotIn("imagina un valor", t)

    def test_una_sola_tarjeta_por_explicacion_identica(self):
        self.preguntar("¿Qué mide el retraso? Explica el retraso. ¿Y su unidad?")
        self.assertEqual(2, len(self.partes))
        self.assertIn("unidad", self.partes[1]["texto"])

    def test_seleccionar_por_nombre_y_avanzar(self):
        for dia, otro in (("lunes", "viernes"), ("viernes", "lunes")):
            with self.subTest(dia=dia):
                self.estado = {}
                t = self.preguntar("Enséñame el caso del " + dia + " de espera")
                self.assertIn(dia, t)
                self.assertIn("grafico", self.partes[0])
                self.assertIn(otro, self.preguntar("Dame otro ejemplo"))

    def test_marco_de_una_sola_pregunta(self):
        for q in ("Al medir la espera, ¿desde cuándo se cuenta?",
                  "En la fórmula del cumplimiento, ¿qué va arriba y qué va abajo?",
                  "Para medir el retraso, ¿también se consideran los que llegan a tiempo?"):
            with self.subTest(q=q):
                self.preguntar(q)
                self.assertEqual(1, len(self.partes))
                self.assertNotEqual("Alcance del Oso", self.partes[0]["titulo"])

    def test_brecha_personal(self):
        t = self.preguntar("Mi objetivo era 90 %. ¿Cuántos puntos me faltan si logré 75 %?")
        self.assertIn("no calculo", t)
        self.assertNotIn("15", t)

    def test_comparacion_y_umbral(self):
        t = self.preguntar("Si el retraso baja del promedio, ¿eso prueba que se cumplió la meta?")
        self.assertIn("promedio", t)
        self.assertIn("meta", t)
        self.assertNotIn("por debajo de la meta", t)

    def test_posicion_frente_a_la_media_y_meta(self):
        for tema, posicion, lectura in [
            ("la espera", "por encima", "desfavorable"),
            ("el cumplimiento", "por encima", "ser favorable"),
            ("el retraso", "por debajo", "ser favorable"),
        ]:
            with self.subTest(tema=tema):
                t = self.preguntar(f"Si {tema} está {posicion} del promedio, ¿cumple la meta?")
                self.assertIn(lectura, t)
                self.assertIn("promedio", t)
                self.assertIn("meta", t)
