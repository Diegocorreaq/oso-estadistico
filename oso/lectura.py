"""Lectura de solicitudes sobre el texto original, sin consultar el estado del chat."""
import re
from dataclasses import dataclass

from .catalogo import normalizar


@dataclass(frozen=True)
class Solicitud:
    inicio: int
    fin: int
    texto: str  # Texto normalizado sin los nombres ya reconocidos.
    destinos: tuple[str, ...]
    limite: str = ""


def contiene(texto, opciones):
    return bool(re.search(r"\b(?:" + opciones + r")\b", texto))


# Una coma entre dígitos pertenece a una cifra. El índice original permite
# componer varios pedidos aunque la normalización cambie su longitud.
PALABRA = re.compile(r"\d+(?:[.,]\d+)?|[^\W\d_]+|[%‰]|[¿?¡!;:.,\n]")
CORTES = {"y", "e", "pero", "luego", "ademas", "tambien", "despues", "sino"}
PUNTOS = set("¿?¡!;:.,\n")
ESCALAS = {"%": "por ciento", "‰": "por mil"}
CORTESIA = {"hola", "gracias", "por favor", "ahora", "vale", "porfa", "no", "oye",
            "entonces", "bueno", "una duda", "me corrijo", "perdon"}
PREGUNTA = (r"que|como|cual\w*|por que|donde|cuant\w*|cuando|si|es|puedo|debo|"
            r"el primero|la segunda|nuevo ejemplo|otro|un ejemplo|mejor|ahora|"
            r"me referia|me equivoque|en realidad|solo|vuelv\w*|retom\w*")
PEDIDO = (r"explic\w*|ensena\w*|dime|dame|muestra\w*|repite\w*|compara\w*|"
          r"calcul\w*|saca\w*|envia\w*|escribe\w*|manda\w*|abre\w*|comprueba\w*|"
          r"busca\w*|haz\w*|descarga\w*|revisa\w*|consulta\w*|necesito|quisiera|"
          r"quiero|ayuda\w*|redact\w*|prepara\w*|ponme|puedes|me puedes")
NEGADO = (r"no (?:quiero que |me |hace falta |necesito que )?(?:calcul\w*|hagas|saques|"
          r"envies|busques|consultes|uses|fijes|mandes)|sin (?:calcular|enviar|hacer|usar)")


def palabras(cat, mensaje):
    """Reconocer primero el alias completo más largo, incluso si contiene «y»."""
    tokens = []
    for m in PALABRA.finditer(mensaje):
        s = m[0]
        plano = s if s in PUNTOS or s[0].isdigit() else ESCALAS.get(s) or normalizar(s)
        if plano:
            tokens.append((m.start(), m.end(), plano))
    largos = {}
    for nombre in cat.alias:
        inicio = nombre.split()[0]
        largos[inicio] = max(largos.get(inicio, 0), len(nombre.split()))
    i = 0
    while i < len(tokens):
        a, b, s = tokens[i]
        for j in range(min(len(tokens), i + largos.get(s, 0)), i, -1):
            clave = cat.alias.get(" ".join(p[2] for p in tokens[i:j]))
            if clave:
                yield a, tokens[j-1][1], "", clave
                i = j
                break
        else:
            yield a, b, s, ""
            i += 1


def distinguir(t):
    """El límite depende de lo pedido. Un valor puede ser parte de una explicación."""
    if contiene(t, NEGADO):
        return ""
    if contiene(t, r"diagnostic\w*|diagnosis|receta\w*|tratamiento\w*"):
        return "salud"
    if contiene(t, r"envia\w*|mandame|mandalo|manda el|descarg\w*|imprim\w*|"
                   r"subeme|sube (?:mi |el |un )?archivo|exporta\w*|adjunta\w*|comparte\w*|por correo|en pdf"):
        return "envio"
    if contiene(t, r"cuant\w* (?:puntos|unidades|dias|horas|minutos) (?:me|nos)|"
                   r"(?:me|nos) (?:faltan|faltaron|sobran|sobraron)|(?:calcula|saca) mi brecha"):
        return "personal"
    if contiene(t, r"inicia sesion|conect\w*|accede\w*|abre mi|entra en|dame acceso|"
                   r"entra a mi cuenta|mi usuario|contrasena|credenciales"):
        return "acceso"
    ejemplo = contiene(t, r"ejempl\w*|ejercicio\w*|fictici\w*|hipotetic\w*|practica|supongamos")
    concepto = contiene(t, r"como se|como (?:puedo |debo )?calcular|como funciona|que significa|que mide|"
                           r"que representa|por que|formula|denominador|numerador|unidad\w*|"
                           r"en que se|que se (?:cuenta|incluye)|explica\w* (?:como|por que)")
    if contiene(t, r"(?:fij\w*|propon\w*|establec\w*|sugier\w*|recomiend\w*|pon\w*|asigna\w*|"
                   r"invent\w*|decide\w*) (?:para mi |mi |un |una |el |la )?(?:meta|objetivo|limite)|"
                   r"mi meta|mi objetivo|meta (?:real|oficial)|objetivo (?:real|oficial)") or (
            not ejemplo and not concepto and contiene(t, r"(?:dame|cual es|deberia ser|debe ser|"
                                                         r"necesito|quiero) (?:una |la |el |un )?"
                                                         r"(?:meta|objetivo)")):
        return "meta"
    if (ejemplo and contiene(t, r"(?:dime|dame|muestrame) (?:las |los |el |la )?"
                                 r"(?:datos|cifras|resultado|valor|referencia) del (?:ejemplo|ejercicio|caso)")
            and not contiene(t, r"mi|mis|real\w*|actual\w*|hoy|calcul\w*")):
        return ""
    if contiene(t, r"datos? reales?|datos? actuales?|en vivo|consulta la base|en tiempo real|"
                   r"(?:valor|dato|resultado|cifra|promedio|porcentaje|cantidad|tasa) (?:actual|real)|"
                   r"(?:dame|dime|busca|averigua|consulta|mira) (?:el |los |las |la )?(?:datos|cifras|"
                   r"resultados) (?:de|del|que)") or (
            not ejemplo and not concepto and contiene(t, r"hoy|ayer|esta semana|este mes|actualmente|"
                                                         r"ahora mismo|en mi (?:empresa|equipo|negocio)")):
        return "datos"
    if contiene(t, r"calculame|calcularme|sacame|hazme la cuenta|haz (?:la|mi) cuenta|mi resultado|"
                   r"mi porcentaje|mi propia|mi promedio|mis cifras|mis datos|con estos datos|"
                   r"obten mi|verifica mi|cuanto (?:es|da|sale|me da)|cuantos son|cuanto tengo") or (
            not concepto and contiene(t, r"calcula|suma|divide|multiplica|resta|resuelve|calcular|"
                                        r"haz el calculo|comprueba el calculo|dame el resultado")):
        return "personal"
    if re.search(r"\d", t) and not (concepto or ejemplo) and contiene(
            t, r"tengo|tuve|obtuve|saque|me salio|registramos|mi caso|venci\w*|"
               r"me da|nos da|esta bien|es correcto|que porcentaje|que proporcion"):
        return "personal"
    if contiene(t, r"escrib\w*|redact\w*|tradu\w*|programame|dibuja\w*|compra\w*|"
                   r"hazme un|crea\w*|cuentame un|recomiend\w*|agend\w*|cancel\w*|"
                   r"reservame|renueva\w*|organiz\w*|instala\w*|corrige mi|imprime\w*"):
        return "externo"
    return ""


def _solicitud(cat, tokens):
    texto = " ".join(p[2] for p in tokens if p[2])
    ids = tuple(dict.fromkeys(p[3] for p in tokens if p[3]))
    grupos = {cat.grupos[k] for k in ids if k in cat.fichas}
    destinos = tuple(k for k in ids if k not in grupos)
    return Solicitud(tokens[0][0], tokens[-1][1], texto, destinos, distinguir(texto))


def _separar(cat, izq, der, signo):
    """Conservar complementos, condiciones, pares de cifras y referencias coordinadas."""
    a, b = _solicitud(cat, izq), _solicitud(cat, der)
    t, u = a.texto, b.texto
    # El encuadre previo, la condición y la pregunta forman una sola petición.
    if signo in (",", ":", "¿", "tambien") and not a.limite and not b.limite:
        if re.match(r"^(?:para |al |en la formula|en el caso|sobre el|volviendo|retomando|"
                    r"respecto |hablando |cuando |si |antes de |ahora si)", t) and not contiene(t, PEDIDO):
            return False
    if not b.limite and not b.destinos and not a.limite:
        if contiene(t, r"que va arriba|que va abajo|numerador|denominador") and contiene(
                u, r"que va arriba|que va abajo|numerador|denominador"):
            return False
        if re.match(r"^(?:aun|todavia|que no|no se|no han|sin |los que|las que)\b", u):
            return False
    if t in CORTESIA and not a.destinos:
        return True
    if re.search(r"\d$", t) and re.match(r"\d", u) and not b.limite:
        return False
    if not b.destinos and re.fullmatch(r"(?:el |la |un |una )?(?:promedio|media|meta|objetivo|"
                                       r"por mil|por ciento|referencia|denominador|numerador)", u):
        return False
    if re.match(r"^(?:sin |para |porque |es decir |en vez de |en lugar de )", u):
        return False
    if (not b.destinos and not b.limite and contiene(t, "meta|promedio")
            and re.fullmatch(r"(?:que es )?(?:una? |la |el )?(?:meta|promedio)", u)):
        return False
    if not a.destinos and not a.limite and re.fullmatch(
            r"(?:en |del |de |con |segun |sobre |para )?(?:el |la |ese |este |aquel )?"
            r"(?:ejercicio|caso|ejemplo|practica|grafico|ficha|misma ficha|otro ejemplo)"
            r"(?: (?:de|del|anterior|antes|ficticio|arriba|previo))*", t):
        return False
    if not a.limite and a.destinos and not b.destinos and signo in {",", ":", "¿", "."}:
        # Un indicador como encabezado comparte el predicado que viene después.
        if re.fullmatch(r"(?:y |en |de |para |sobre |respecto a |me referia a |era |hablo de )?"
                        r"(?:el|la|las|los|del|de|ese|este)?", t) or not t:
            return False
    if not b.destinos and not b.limite and re.match(r"^(?:si |cuando )", t):
        return False
    if (not a.destinos and not a.limite and signo in {",", "¿", ".", ":"}
            and not re.search(r"\b(?:" + PEDIDO + "|" + PREGUNTA + r")\b", t)):
        return False
    if b.destinos or b.limite or re.match(r"^(?:" + PREGUNTA + "|" + PEDIDO + r")\b", u):
        return True
    if signo in {",", ":", "¿"} and not u.startswith("el "):
        return False
    return True


def interpretar(cat, mensaje):
    grupos, separador = [], ""
    parte = []
    for token in palabras(cat, mensaje):
        s = token[2]
        if s in PUNTOS or s in CORTES:
            if parte:
                grupos.append((separador, parte))
                parte, separador = [], ""
            if not separador or s in CORTES:
                separador = s
        else:
            parte.append(token)
    if parte:
        grupos.append((separador, parte))
    unidos = []
    for signo, tramo in grupos:
        p = _solicitud(cat, tramo)
        if not p.destinos and p.texto in CORTESIA:
            continue
        if unidos and not _separar(cat, unidos[-1], tramo, signo):
            if signo in ("y", "e") and re.search(r"\d$", unidos[-1][-1][2]) and tramo[0][2][:1].isdigit():
                unidos[-1].append((unidos[-1][-1][1], tramo[0][0], signo, ""))
            unidos[-1].extend(tramo)
        else:
            unidos.append(tramo)
    solicitudes = [_solicitud(cat, tramo) for tramo in unidos]
    if len(solicitudes) > 1:
        solicitudes = [p for p in solicitudes if not contiene(p.texto, NEGADO)] or solicitudes
    return solicitudes
