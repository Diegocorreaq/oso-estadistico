"""Reglas de conversación. Cada llamada recibe y devuelve un estado JSON."""
import re

from .catalogo import normalizar
from .respuestas import CONCEPTOS, bloque, ejercicio, explicar

EJERCICIOS = {"ejemplo", "primero", "previo", "repite", "otro"}
ACCIONES = EJERCICIOS | {"ficha", "simple", "mayor", "menor", "mayor_meta",
                        "menor_meta", "referencia", "interpretar", "base", "sube", "baja"}


def estado_nuevo(cat, datos):
    """Copia mínima validada. Nunca se guarda la pregunta ni texto libre."""
    if datos is None or datos == {}:
        return {"actual": "", "anterior": "", "ejercicios": {}, "pendiente": []}

    def comprobar(condicion):
        if not condicion:
            raise ValueError("Estado inválido. Inicia otra conversación.")

    comprobar(isinstance(datos, dict) and
              set(datos) == {"actual", "anterior", "ejercicios", "pendiente"})
    for campo in ("actual", "anterior"):
        clave = datos[campo]
        comprobar(isinstance(clave, str) and (not clave or clave in cat.grupos))
    pendiente = datos["pendiente"]
    comprobar(isinstance(pendiente, list))
    if pendiente:
        comprobar(len(pendiente) == 2 and all(isinstance(x, str) for x in pendiente)
                  and pendiente[0] in cat.modulos and pendiente[1] in ACCIONES)
    memoria = datos["ejercicios"]
    comprobar(isinstance(memoria, dict))
    for clave, par in memoria.items():
        comprobar(clave in cat.fichas and isinstance(par, list) and len(par) == 2)
        comprobar(all(type(i) is int and 0 <= i < len(cat.fichas[clave]["ejemplos"])
                      for i in par))
    return {**datos, "ejercicios": dict(memoria)}


def contiene(texto, opciones):
    return bool(re.search(r"\b(?:" + opciones + r")\b", texto))


def dividir(cat, mensaje):
    # Sustituir nombres completos primero protege expresiones como «Altas y bajas».
    nombres = sorted(cat.alias, key=len, reverse=True)
    patron = re.compile(r"\b(?:" + "|".join(map(re.escape, nombres)) + r")\b")
    for frase in re.split(r"[;¿?¡!.,\n]+", mensaje):
        plano = normalizar(frase)
        marcado = patron.sub(lambda m: "@" + cat.alias[m[0]], plano)
        for parte in re.split(r"\b(?:y|pero|luego|ademas|tambien|despues)\b", marcado):
            parte = parte.strip()
            if not parte or parte in ("hola", "por favor", "gracias", "ahora", "no"):
                continue
            ids = list(dict.fromkeys(re.findall(r"@(\w+)", parte)))
            # «Cumplimiento de entregas» debe elegir la ficha dentro del módulo.
            grupos = {cat.grupos[k] for k in ids if k in cat.fichas}
            destinos = [k for k in ids if k not in grupos]
            yield re.sub(r"@\w+", " ", parte).strip(), destinos


def limite(t):
    if contiene(t, r"diagnostic\w*|diagnosis|receta\w*|tratamiento\w*"):
        return "No doy diagnósticos ni recomendaciones personales."
    if contiene(t, r"datos? reales?|datos? actuales?|hoy|en vivo|mis datos|"
                   r"(?:valor|dato|resultado|cifra|promedio|porcentaje|cantidad) (?:actual|real)|"
                   r"conect\w*|consulta la base|en mi (?:empresa|equipo|negocio)"):
        return "No accedo a datos reales ni a sistemas externos."
    if contiene(t, r"(?:invent\w*|fij\w*|propon\w*|recomiend\w*|dame|establece|sugier\w*|"
                   r"deberia ser|debe ser|asign\w*|cual es) (?:mi |una |la )?meta|mi meta|meta real"):
        return "No fijo metas. Una meta debe acordarse antes de evaluar."
    operacion = re.sub(r"\bcomo se calcula\b", "", t)
    if (re.search(r"\d", t) or contiene(operacion, r"calcula|calculame|calcularme|suma|divide|"
                                                 r"mi resultado|mi porcentaje|haz la cuenta|con mis cifras")):
        return "No calculo resultados con cifras personales."
    return ""


def intencion(t):
    if contiene(t, "primero|primer|primera|inicial"):
        return "primero"
    if contiene(t, "anterior|previo") and contiene(t, "ejemplo|ejercicio|repite|repetir"):
        return "previo"
    if contiene(t, "otro|otra|siguiente|diferente") and not contiene(t, "otra vez"):
        return "otro"
    if contiene(t, "repite|repitelo|repetir|mismo|otra vez|de nuevo"):
        return "repite"
    if contiene(t, r"ejemplos?|ejercicios?|practicar|practica|caso"):
        return "ejemplo"
    if contiene(t, r"sencill\w*|facil\w*|simple\w*|no entendi|no entiendo|en corto"):
        return "simple"
    arriba = contiene(t, r"sub[eaio]\w*|aument\w*|supera\w*|superior|encima|mayor\w*|mas alt\w*|alto|crece")
    abajo = contiene(t, r"baj\w*|disminu\w*|debajo|menor\w*|menos|reduce\w*|cae|inferior")
    if arriba and abajo:
        return "interpretar"
    if (arriba or abajo) and not contiene(t, "promedio|media|meta|objetivo|referencia|encima|debajo"):
        return "sube" if arriba else "baja"
    if arriba:
        return "mayor_meta" if contiene(t, "meta|objetivo") else "mayor"
    if abajo:
        return "menor_meta" if contiene(t, "meta|objetivo") else "menor"
    if contiene(t, r"base|unidad\w*|formula|denominador|como se calcula|como calcular"):
        return "base"
    if contiene(t, r"interpret\w*|compar\w*|favorable|conviene|es mejor"):
        return "interpretar"
    if contiene(t, r"promedios?|metas?|media|referencia\w*|objetivo"):
        return "referencia"
    return "ficha"


def orientar(cat, pregunta="¿Qué indicador quieres explorar?"):
    nombres = [m["nombre"] for m in cat.modulos.values()]
    muestra = next(iter(cat.fichas.values()))["nombre"]
    return bloque("Elige un tema", pregunta + " " + " · ".join(nombres) +
                  f". Prueba «Dame un ejemplo de {muestra}».")


def elegir(cat, estado, clave):
    if clave != estado["actual"]:
        if cat.grupos.get(estado["actual"]) != cat.grupos[clave]:
            estado["anterior"] = estado["actual"]
        estado["actual"] = clave


def resolver(cat, estado, clave, accion):
    if clave in cat.modulos:
        modulo = cat.modulos[clave]
        opciones = modulo["indicadores"]
        if len(opciones) > 1:
            elegir(cat, estado, clave)
            estado["pendiente"] = [clave, accion]
            nombres = " o ".join(f["nombre"] for f in opciones)
            return bloque(modulo["nombre"], f"¿Qué indicador te interesa, {nombres}?")
        clave = opciones[0]["id"]
    elegir(cat, estado, clave)
    pendiente = estado["pendiente"]
    if pendiente and pendiente[0] == cat.grupos[clave]:
        if accion == "ficha":
            accion = pendiente[1]
        estado["pendiente"] = []
    ficha = cat.fichas[clave]
    if accion in EJERCICIOS:
        return ejercicio(ficha, accion, estado["ejercicios"])
    return explicar(ficha, accion)


def responder(cat, mensaje, estado=None):
    if not isinstance(mensaje, str) or not mensaje.strip() or len(mensaje) > 700:
        raise ValueError("Escribe entre 1 y 700 caracteres.")
    nuevo = estado_nuevo(cat, estado)
    respuestas = []
    partes = list(dividir(cat, mensaje))
    aludido = ""
    for n, (t, destinos) in enumerate(partes):
        razon = limite(t)
        if razon:
            ficha = next((cat.fichas[k] for k in destinos if k in cat.fichas), None)
            aludido = ficha["id"] if ficha else ""
            ficha = ficha or cat.fichas.get(nuevo["actual"]) or next(iter(cat.fichas.values()))
            respuestas.append(bloque("Alcance del Oso", razon +
                              f' Prueba «Dame un ejemplo de {ficha["nombre"]}».'))
            continue
        accion = intencion(t)
        if not destinos and accion == "referencia" and "promedio" in t and n + 1 < len(partes):
            if partes[n + 1][0] in ("meta", "la meta", "una meta"):
                continue
        if not destinos and accion == "referencia" and not nuevo["actual"]:
            respuestas.append(bloque("Promedio y meta", CONCEPTOS))
            continue
        if not destinos and aludido and t in ("explica", "explicame", "explicame que mide",
                                              "que mide", "que significa", "dame un ejemplo"):
            destinos = [aludido]
        aludido = ""
        if (not destinos and accion == "ejemplo" and not nuevo["actual"]
                and re.fullmatch(r"(?:dame|muestrame|ponme|quiero|ver) (?:un )?(?:ejemplo|ejercicio)", t)):
            destinos = [next(iter(cat.fichas))]
        if (not destinos and accion == "ficha" and "anterior" in t
                and not contiene(t, "modulo|tema") and nuevo["actual"] in nuevo["ejercicios"]):
            accion = "previo"
        if not destinos and accion == "ficha" and contiene(t, "anterior|volver|regresa|vuelve|retoma"):
            if not nuevo["anterior"]:
                respuestas.append(orientar(cat, "Todavía no hay otro módulo. ¿Cuál abrimos?"))
                continue
            destinos = [nuevo["anterior"]]
        if not destinos and accion == "ficha" and t in ("explica", "explicame", "que mide"):
            if n + 1 < len(partes):
                destinos = partes[n + 1][1]
        if not destinos:
            # Desconocer el tema pedido no es permiso para sustituirlo por el anterior.
            complemento = re.search(r"\b(?:de|del|sobre|mide) (?:(?:el|la|los|las|un|una) )?(\w+)", t)
            ajeno = complemento and complemento[1] not in {
                "promedio", "media", "meta", "objetivo", "referencia", "indicador", "ejemplo",
                "ejercicio", "anterior", "eso", "esto", "nuevo", "primero", "misma", "mismo",
                "unidad", "base", "comparacion", "forma", "manera", "este", "ese",
            }
            if (not nuevo["actual"] or ajeno or
                    (accion == "ficha" and t not in ("explica", "explicame", "que mide",
                                                      "explicame que mide", "que significa",
                                                      "explicalo", "como funciona"))):
                respuestas.append(orientar(cat))
                continue
            destinos = [nuevo["actual"]]
        for clave in destinos:
            respuestas.append(resolver(cat, nuevo, clave, accion))
    if not respuestas:
        respuestas.append(orientar(cat))
    return {"respuestas": respuestas, "estado": nuevo}
