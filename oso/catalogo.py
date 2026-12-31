"""Contrato del catálogo. Se valida antes de abrir el puerto."""
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

DEMO = Path(__file__).resolve().parents[1] / "catalogos" / "demo.json"
UNIDADES = {"minutos", "horas", "días", "porcentaje", "cantidad"}
SENTIDOS = {"menor", "mayor", "contexto"}


def normalizar(texto):
    plano = unicodedata.normalize("NFD", texto.casefold())
    limpio = "".join(c for c in plano if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", limpio))


@dataclass
class Catalogo:
    nombre: str
    modulos: dict
    fichas: dict
    alias: dict
    grupos: dict

    def indice(self):
        return {
            "nombre": self.nombre,
            "modulos": [
                {"id": m["id"], "nombre": m["nombre"],
                 "indicadores": [{"id": f["id"], "nombre": f["nombre"]}
                                 for f in m["indicadores"]]}
                for m in self.modulos.values()
            ],
        }


def exigir(ok, lugar, explicacion):
    if not ok:
        raise ValueError(f"{lugar} — {explicacion}.")


def campos(obj, ruta, lista):
    exigir(isinstance(obj, dict), ruta, "se esperaba un objeto")
    claves = set(lista.split())
    for clave in sorted(claves):
        exigir(clave in obj, f"{ruta}.{clave}", "falta el campo obligatorio")
    for clave in obj:
        exigir(clave in claves, f"{ruta}.{clave}", "campo desconocido")


def texto(s, ruta, largo=340):
    exigir(isinstance(s, str) and s.strip() == s and s.isprintable()
           and 0 < len(s) <= largo and normalizar(s), ruta,
           f"escribe de 1 a {largo} caracteres legibles sin espacios en los extremos")


def lista(datos, ruta, minimo):
    exigir(isinstance(datos, list) and len(datos) >= minimo, ruta,
           f"se requiere una lista de al menos {minimo} elementos")
    return enumerate(datos, start=1)


def numero(valor, ruta, unidad):
    exigir(type(valor) in (int, float) and 0 <= valor <= 1_000_000_000,
           ruta, "usa un número finito entre 0 y 1000000000")
    exigir(unidad != "porcentaje" or valor <= 100, ruta, "un porcentaje no supera 100")
    exigir(unidad != "cantidad" or type(valor) is int, ruta, "una cantidad debe ser entera")


def validar_ejemplos(ficha, ruta):
    casos, pares = set(), set()
    for n, ejemplo in lista(ficha["ejemplos"], ruta, 2):
        lugar = f"{ruta}[{n}]"
        campos(ejemplo, lugar, "caso valor referencia")
        texto(ejemplo["caso"], lugar + ".caso", 65)
        caso = normalizar(ejemplo["caso"])
        exigir(caso not in casos, lugar + ".caso", "el nombre del ejercicio está repetido")
        casos.add(caso)
        numero(ejemplo["valor"], lugar + ".valor", ficha["unidad"])
        ref = ejemplo["referencia"]
        campos(ref, lugar + ".referencia", "tipo valor")
        exigir(ref["tipo"] in ("meta", "promedio"), lugar + ".referencia.tipo",
               "elige promedio o meta")
        numero(ref["valor"], lugar + ".referencia.valor", ficha["unidad"])
        par = (ejemplo["valor"], ref["tipo"], ref["valor"])
        exigir(par not in pares, lugar, "cambia el valor o la referencia del ejercicio repetido")
        pares.add(par)


def registrar(cat, obj, ruta):
    clave = obj["id"]
    exigir(isinstance(clave, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,39}", clave),
           ruta + ".id", "empieza por una letra minúscula y usa a-z, 0-9 o _ (máximo 40)")
    exigir(clave not in cat.fichas and clave not in cat.modulos, ruta + ".id", "id repetido")
    lista(obj["sinonimos"], ruta + ".sinonimos", 0)
    for n, termino in enumerate([obj["nombre"], *obj["sinonimos"]]):
        campo = f"{ruta}.sinonimos[{n}]" if n else ruta + ".nombre"
        texto(termino, campo, 70)
        nombre = normalizar(termino)
        exigir(nombre not in cat.alias, campo, "nombre o sinónimo repetido al quitar tildes")
        exigir(not re.search(r"\d", nombre) and nombre not in {
            "y", "o", "el", "de", "la", "mas", "menos", "otro", "otra", "anterior",
            "ejemplo", "repite", "ayuda", "promedio", "meta", "primero", "modulo",
        }, campo, "evita números y palabras reservadas del chat")
        cat.alias[nombre] = clave
    return clave


def validar(datos):
    campos(datos, "catálogo", "nombre modulos")
    texto(datos["nombre"], "nombre", 70)
    cat = Catalogo(datos["nombre"], {}, {}, {}, {})
    for i, modulo in lista(datos["modulos"], "modulos", 1):
        ruta = f"modulos[{i}]"
        campos(modulo, ruta, "id nombre sinonimos indicadores")
        grupo = registrar(cat, modulo, ruta)
        cat.modulos[grupo] = modulo
        cat.grupos[grupo] = grupo
        for j, ficha in lista(modulo["indicadores"], ruta + ".indicadores", 1):
            lugar = f"{ruta}.indicadores[{j}]"
            campos(ficha, lugar, "id nombre sinonimos mide unidad base simple sentido sube baja cautela ejemplos")
            clave = registrar(cat, ficha, lugar)
            for nombre in ("mide", "base", "simple", "sube", "baja", "cautela"):
                texto(ficha[nombre], lugar + "." + nombre)
            exigir(normalizar(ficha["sube"]) != normalizar(ficha["baja"]),
                   lugar + ".baja", "distingue la subida de la bajada")
            for campo, opciones in (("unidad", UNIDADES), ("sentido", SENTIDOS)):
                exigir(isinstance(ficha[campo], str) and ficha[campo] in opciones,
                       lugar + "." + campo, "elige entre " + ", ".join(sorted(opciones)))
            validar_ejemplos(ficha, lugar + ".ejemplos")
            cat.fichas[clave] = ficha
            cat.grupos[clave] = grupo
    return cat


def sin_duplicados(pares):
    resultado = {}
    for clave, valor in pares:
        exigir(clave not in resultado, clave, "clave JSON duplicada")
        resultado[clave] = valor
    return resultado


def cargar(ruta):
    try:
        contenido = Path(ruta).read_text(encoding="utf-8-sig")
        datos = json.loads(contenido, object_pairs_hook=sin_duplicados)
    except UnicodeDecodeError:
        raise ValueError("Guarda el catálogo en UTF-8.") from None
    except json.JSONDecodeError as error:
        raise ValueError(f"JSON inválido en línea {error.lineno}, columna {error.colno}. "
                         "Comprueba comas, llaves y comillas.") from None
    except RecursionError:
        raise ValueError("Hay demasiados niveles en el JSON.") from None
    except OSError:
        raise ValueError("No se pudo leer el catálogo. Revisa la ruta y los permisos.") from None
    return validar(datos)
