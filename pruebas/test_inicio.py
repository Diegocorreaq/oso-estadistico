import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from oso.catalogo import DEMO, cargar
from oso.servidor import iniciar

RAIZ = Path(__file__).resolve().parents[1]


class Inicio(unittest.TestCase):
    def ejecutar(self, *argumentos):
        return subprocess.run(
            [sys.executable, "-B", "-m", "oso", *argumentos],
            cwd=RAIZ, timeout=10, encoding="utf-8", capture_output=True,
            env={**os.environ, "PYTHONUTF8": "1"},
        )

    def test_cli(self):
        salida = self.ejecutar("--validar")
        self.assertEqual(salida.returncode, 0)
        self.assertIn("6 indicadores", salida.stdout)
        salida = self.ejecutar("--validar", "--catalogo", "catalogos/biblioteca.json")
        self.assertEqual(salida.returncode, 0)
        self.assertIn("Biblioteca", salida.stdout)

    def test_invalido_sin_traza(self):
        with tempfile.TemporaryDirectory() as tmp:
            archivo = Path(tmp) / "prueba local.json"
            archivo.write_text('{"nombre": "Demo"}', encoding="utf-8")
            salida = self.ejecutar("--catalogo", str(archivo))
        self.assertEqual(salida.returncode, 2)
        self.assertIn("modulos", salida.stderr)
        self.assertNotIn("Traceback", salida.stderr)

    def test_puerto_ocupado(self):
        with iniciar(cargar(DEMO)) as primero:
            salida = self.ejecutar("--puerto", str(primero.server_address[1]))
            self.assertEqual(salida.returncode, 1)
            self.assertIn("puerto", salida.stderr)
            self.assertGreater(primero.fileno(), -1)

    def test_fuera_de_rango(self):
        self.assertEqual(2, self.ejecutar("--puerto", "65536").returncode)
