import argparse
import webbrowser
from pathlib import Path

from . import __version__
from .catalogo import DEMO, cargar
from .servidor import iniciar


def main():
    parser = argparse.ArgumentParser(description="Oso Estadístico · chat educativo local")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--catalogo", type=Path, default=DEMO, help="archivo JSON")
    parser.add_argument("--validar", action="store_true", help="verificar catálogo y salir")
    parser.add_argument("--puerto", type=int, default=0, help="0 elige un puerto libre")
    parser.add_argument("--abrir", action="store_true", help="abrir el navegador")
    parser.add_argument("--sin-abrir", dest="abrir", action="store_false", help="solo mostrar la URL")
    args = parser.parse_args()
    try:
        catalogo = cargar(args.catalogo)
    except ValueError as error:
        parser.exit(2, f"Error de catálogo. {error}\n")
    if args.validar:
        print(f"Catálogo válido. {catalogo.nombre} · {len(catalogo.fichas)} indicadores.")
        return
    if not 0 <= args.puerto <= 65535:
        parser.error("El puerto debe estar entre 0 y 65535.")
    try:
        servidor = iniciar(catalogo, args.puerto)
    except OSError:
        parser.exit(1, "No se pudo abrir ese puerto. Prueba sin --puerto.\n")
    with servidor:
        url = f"http://{servidor.autoridad}/"
        print(f"Oso Estadístico {__version__} · {url}", flush=True)
        print("Para cerrar el servidor pulsa Ctrl+C.", flush=True)
        if args.abrir:
            webbrowser.open(url)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
