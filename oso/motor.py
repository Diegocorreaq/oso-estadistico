"""Reglas de conversación. Cada llamada recibe y devuelve un estado JSON."""
import re

from .catalogo import normalizar
from .evidencia import aportar, buscar_caso, escala, es_consulta, igualdad
from .lectura import contiene, interpretar
from .respuestas import CONCEPTOS, bloque, ejercicio, explicar

EJERCICIOS = {"ejemplo", "primero", "segundo", "ultimo", "previo", "repite", "otro"}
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
              set(datos) - {"oferta"} == {"actual", "anterior", "ejercicios", "pendiente"})
    if "oferta" in datos:
        oferta = datos["oferta"]
        comprobar(isinstance(oferta, list) and len(oferta) == 2
                  and all(isinstance(x, str) for x in oferta)
                  and oferta[0] in cat.fichas and oferta[1] in ("ejemplo", "repite"))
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


def intencion(t):
    if contiene(t, "segundo|segunda"):
        return "segundo"
    if contiene(t, "ultimo|ultima") and contiene(t, "ejemplo|ejercicio"):
        return "ultimo"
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
    if contiene(t, r"base|unidad\w*|formula|denominador|numerador|como se calcula|como calcular|"
                   r"como se obtiene|que se cuenta|entran|incluye\w*|que se excluye|que se divide|"
                   r"que se suma|que va arriba|que va abajo|se cuentan|se consideran"):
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


def resolver(cat, estado, clave, accion, texto=""):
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
    # Solo elegir una práctica cambia el cursor. Una pregunta sobre sus cifras es de lectura.
    if accion == "ejemplo" and contiene(texto, r"muestra\w*|ensena\w*|dame|quiero ver|ponme|ver el"):
        caso = buscar_caso(ficha, texto, estado["ejercicios"])
        if caso is None:
            nombres = [e for e in ficha["ejemplos"] if contiene(texto, normalizar(e["caso"]))]
            if len(nombres) == 1 and not re.search(r"\d", texto):
                caso = nombres[0]
        if caso is not None:
            return ejercicio(ficha, accion, estado["ejercicios"], ficha["ejemplos"].index(caso))
    detalle = aportar(ficha, accion, texto, estado["ejercicios"])
    if detalle:
        return detalle
    if accion in EJERCICIOS:
        return ejercicio(ficha, accion, estado["ejercicios"])
    return explicar(ficha, accion)


LIMITES = {
    "salud": "No doy diagnósticos ni recomendaciones personales.",
    "personal": "No calculo ni verifico resultados con cifras personales.",
    "meta": "No fijo metas reales. Hay que acordar el objetivo y el criterio antes de evaluar.",
    "datos": "No consulto datos reales ni sistemas en vivo. No calculo resultados particulares.",
    "envio": "No puedo enviar, descargar ni preparar archivos.",
    "acceso": "No puedo acceder a cuentas, permisos ni sistemas externos.",
    "externo": "No puedo realizar esa tarea. Puedo ayudarte a leer indicadores y sus referencias.",
}
ORDEN = {"primer": 0, "primero": 0, "primera": 0, "segundo": 1, "segunda": 1,
         "tercero": 2, "tercera": 2, "ultimo": -1, "ultima": -1}


def reconducir(cat, estado, clase, destino):
    """La oferta no reemplaza la ficha ni el ejercicio que se está viendo."""
    clave = destino if destino in cat.fichas else estado["actual"]
    if clave not in cat.fichas:
        grupo = destino if destino in cat.modulos else next(iter(cat.modulos))
        clave = cat.modulos[grupo]["indicadores"][0]["id"]
    ficha = cat.fichas[clave]
    repite = clave in estado["ejercicios"]
    estado["oferta"] = [clave, "repite" if repite else "ejemplo"]
    razon = LIMITES[clase]
    if clase == "personal":
        razon += " Puedo explicarte la base del indicador."
    elif clase == "datos":
        razon += " Puedo enseñarte a interpretar una referencia ficticia."
    verbo = "retomar el" if repite else "ver un"
    return bloque("Alcance del Oso", f'{razon} ¿Quieres {verbo} ejemplo de {ficha["nombre"]}?')


def ordinal(texto):
    m = re.fullmatch(r"(?:(?:prefiero|elijo|quiero|mejor|muestrame|dame) )?"
                     r"(?:(?:el|la|opcion|la opcion|numero) )?(\w+)"
                     r"(?: opcion| indicador)?(?: por favor)?", texto)
    if m:
        if m[1] in ORDEN:
            return ORDEN[m[1]]
        if re.fullmatch("[1-9][0-9]?", m[1]):
            return int(m[1]) - 1
    return None


def continuar(cat, estado, texto):
    """Solo se resuelven ordinales contra las opciones mostradas o un ejercicio."""
    pendiente = estado["pendiente"]
    indice = ordinal(texto)
    if pendiente and indice is not None:
        modulo, accion = pendiente
        opciones = cat.modulos[modulo]["indicadores"]
        if indice >= len(opciones):
            return resolver(cat, estado, modulo, accion)
        estado.pop("oferta", None)
        return resolver(cat, estado, opciones[indice]["id"], accion)
    if "oferta" in estado and re.fullmatch(
            r"(?:si |mejor )?(?:si|vale|dale|claro|muestrame|muestramelo|adelante|"
            r"el primero|explica(?:me|melo)?(?: eso)?|ver el ejemplo|quiero verlo)"
            r"(?: por favor)?", texto):
        clave, accion = estado.pop("oferta")
        return resolver(cat, estado, clave, "base" if "explica" in texto else accion)
    return None


def seguimiento(texto, accion):
    """Evitar responder sobre una ficha anterior si se pidió un tema desconocido."""
    if contiene(texto, r"al ejemplo|al ejercicio|lo anterior|al tema|la practica|vuelve|"
                       r"volver|regresa|retoma|sigamos|volvamos"):
        return True
    complemento = re.search(r"\b(?:de|del|sobre|mide) (?:(?:el|la|los|las|un|una) )?(\w+)", texto)
    if complemento and complemento[1] not in {
        "promedio", "media", "meta", "objetivo", "referencia", "indicador", "ejemplo",
        "ejercicio", "anterior", "eso", "esto", "nuevo", "primero", "misma", "mismo",
        "unidad", "base", "comparacion", "forma", "manera", "este", "ese", "calculo",
    }:
        return False
    return accion != "ficha" or contiene(
        texto, r"explica\w*|que mide|que significa|como funciona|como era|que incluye|"
               r"que se cuenta|para que sirve|que representa|ese indicador|eso|y ahora")


def atender(cat, estado, pedido, anterior, siguiente):
    """Cada solicitud debe producir al menos un bloque, incluso cuando falta evidencia."""
    t, destinos = pedido.texto, pedido.destinos
    if not destinos:
        aceptada = continuar(cat, estado, t)
        if aceptada:
            return [aceptada]
    accion = intencion(t)
    if anterior and destinos and t in ("", "el", "la", "las", "los") and not anterior.limite:
        compartida = intencion(anterior.texto)
        if compartida in {"base", "simple", "ejemplo", "interpretar"}:
            accion = compartida
    if anterior and not destinos and anterior.limite and anterior.destinos:
        if seguimiento(t, accion):
            destinos = anterior.destinos
    clave = destinos[0] if destinos else estado["actual"]
    ficha = cat.fichas.get(clave)
    consulta = ficha and es_consulta(ficha, t, estado["ejercicios"])
    if pedido.limite:
        # Una meta de la práctica y un objetivo que se pide fijar tienen usos distintos.
        referencia_ficticia = (consulta and pedido.limite == "meta" and
                               (contiene(t, "ejemplo|ejercicio|caso") or any(
                                   contiene(t, normalizar(e["caso"])) for e in ficha["ejemplos"])))
        if not referencia_ficticia:
            sugerida = clave or (siguiente.destinos[0] if siguiente and siguiente.destinos else "")
            return [reconducir(cat, estado, pedido.limite, sugerida)]
    factor = escala(t)
    if factor and not consulta and (not destinos or contiene(t, r"100|1000|cien|mil|por ciento|escala")):
        return [factor]
    if not consulta and re.search(r"\d", t):
        if contiene(t, r"ejemplo|caso|ejercicio|representa|significa|referencia|ficticio"):
            return [bloque("Revisemos el ejemplo",
                           "¿De qué indicador y ejercicio hablas? Necesito ubicar esas cifras en la ficha.")]
        if re.search(r"\d+ (?:de |entre |sobre |por )?\d+", t):
            return [reconducir(cat, estado, "personal", clave)]
    estado.pop("oferta", None)
    if not destinos:
        if not ficha:
            comparacion = igualdad(t)
            if comparacion:
                return [comparacion]
        if accion == "referencia" and not estado["actual"]:
            return [bloque("Promedio y meta", CONCEPTOS)]
        if (accion == "ejemplo" and not estado["actual"] and
                re.fullmatch(r"(?:dame|muestrame|ponme|quiero|ver) (?:un )?(?:ejemplo|ejercicio)", t)):
            destinos = (next(iter(cat.fichas)),)
        elif (accion == "ficha" and "anterior" in t and not contiene(t, "modulo|tema")
              and estado["actual"] in estado["ejercicios"]):
            accion = "previo"
        elif accion == "ficha" and contiene(t, r"(?:modulo|tema|indicador) anterior|"
                                               r"anterior|volver|regresa|vuelve|retoma|volvamos"):
            if contiene(t, r"ejercicio|ejemplo|caso") and ficha:
                accion = "repite"
            elif not consulta:
                if not estado["anterior"]:
                    return [orientar(cat, "Todavía no hay otro módulo. ¿Cuál abrimos?")]
                destinos = (estado["anterior"],)
        if not destinos and not estado["actual"] and siguiente and t in (
                "explica", "explicame", "que mide"):
            destinos = siguiente.destinos
        if not destinos:
            if estado["actual"] and (consulta or igualdad(t) or seguimiento(t, accion)):
                destinos = (estado["actual"],)
            elif (accion == "ficha" and not contiene(t, r"indicador|grafico|tasa|porcentaje|"
                                                      r"que mide|explica\w*|modulo|ayuda|hola")
                  and len(t.split()) > 2) or contiene(t, r"ejemplo de \w+|precio de\w*"):
                return [reconducir(cat, estado, "externo", "")]
            else:
                return [orientar(cat)]
    return [resolver(cat, estado, k, accion, t) for k in destinos]


def responder(cat, mensaje, estado=None):
    if not isinstance(mensaje, str) or not mensaje.strip() or len(mensaje) > 700:
        raise ValueError("Escribe entre 1 y 700 caracteres.")
    nuevo = estado_nuevo(cat, estado)
    if normalizar(mensaje) in ("reiniciar", "reinicia", "nueva conversacion", "empezar de cero"):
        return {"respuestas": [orientar(cat)], "estado": estado_nuevo(cat, None)}
    solicitudes = interpretar(cat, mensaje)
    respuestas = []
    for i, pedido in enumerate(solicitudes):
        anterior = solicitudes[i-1] if i else None
        siguiente = solicitudes[i+1] if i+1 < len(solicitudes) else None
        partes = atender(cat, nuevo, pedido, anterior, siguiente)
        # Conservar en orden las explicaciones distintas, aunque compartan título.
        for parte in partes:
            if parte not in respuestas:
                respuestas.append(parte)
    return {"respuestas": respuestas or [orientar(cat)], "estado": nuevo}
