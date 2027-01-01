"""Aclara comparaciones y relee cifras ficticias sin cambiar el ejercicio."""
from decimal import Decimal
import re

from .catalogo import normalizar
from .lectura import contiene
from .respuestas import UNIDAD, bloque, cantidad, explicar, lectura


def cifras(texto):
    return re.findall(r"\d+(?:[.,]\d+)?", texto)


def personal(texto):
    return contiene(texto, r"mi|mis|mio|mia|tengo|tuve|obtuve|saque|somos|nosotros|hoy|"
                    r"real(?:es)?|actual(?:es)?|diagnostic\w*|receta\w*|tratamiento\w*|"
                    r"calculame|cuanto es|haz la cuenta|invent\w*|fij\w*|propon\w*|"
                    r"recomiend\w*|establece|sugier\w*|asign\w*")


def escala(texto):
    """El factor de una tasa o un porcentaje no determina cuántos casos hubo."""
    if personal(texto) or any(n not in {"100", "1000"} for n in cifras(texto)):
        return None
    if contiene(texto, r"ejemplo|ejercicio|caso|ese porcentaje|este porcentaje"):
        return None
    factor = contiene(texto, r"100|1000|cien|mil|por ciento|porcentajes?")
    explicacion = contiene(texto, r"por que|para que|significa\w*|representa\w*|"
                           r"indica\w*|quiere decir|que es|que son|diferencia|escala|factor|"
                           r"muestra|denominador|siempre|necesit\w*|obligatori\w*|"
                           r"requi\w*|hacen? falta|debo tener|deben? (?:ser|haber)|exige\w*|"
                           r"tienen? que ser|de que sirve|se multiplica\w*|de donde|"
                           r"que implica|explica\w*")
    compara = contiene(texto, r"por ciento|porcentaje") and contiene(texto, r"mil|1000")
    if not (factor and (explicacion or compara)):
        return None
    return bloque("Porcentaje y por mil",
                  "Divide el número de casos de interés entre el total observado (denominador) "
                  "para comparar proporciones entre grupos de distinto tamaño. "
                  "Multiplica esa proporción por 100 para expresarla como porcentaje (%) "
                  "o por 1000 para expresarla por mil (‰). "
                  "«Por cada cien» y «por cada mil» indican la escala. "
                  "Esos factores no indican el tamaño de la muestra.")


IGUAL_META = ("Si el valor es igual a la meta, cumple un mínimo inclusivo («al menos») "
              "o un máximo inclusivo («como máximo»). Si el límite es estricto "
              "(«más de» o «menos de»), la igualdad no basta. Revisa qué regla se acordó.")
IGUAL_PROMEDIO = ("Un valor igual al promedio coincide con la media del grupo comparable. "
                  "Eso por sí solo no indica si se cumplió una meta.")


def igualdad(texto):
    """Distingue la coincidencia con un promedio del cumplimiento de un límite."""
    if not contiene(texto, r"igual|iguala\w*|iguale\w*|coincid\w*|empat\w*|justo en|exactamente en|"
                    r"exactamente (?:la meta|el objetivo|el promedio|el maximo|el minimo)|"
                    r"mismo valor|lo mismo que"):
        return None
    promedio = contiene(texto, r"promedio|media")
    meta = contiene(texto, r"meta|objetivo|minimo|maximo|limite")
    if promedio and not meta:
        return bloque("Igual al promedio", IGUAL_PROMEDIO)
    if meta and not promedio:
        return bloque("Igual a la meta", IGUAL_META)
    return bloque("Igual a la referencia", IGUAL_PROMEDIO + " " + IGUAL_META)


def regla(direccion):
    if direccion == "igual":
        return IGUAL_META
    cumple, incumple = ("mínimo", "máximo") if direccion == "mayor" else ("máximo", "mínimo")
    return (f"Si la meta es un {cumple}, se cumple. Si es un {incumple}, no se cumple. "
            "Comprueba cuál es la regla acordada.")


def pregunta_de_caso(texto):
    """Sin nombre ni cifras, exige una alusión al ejemplo o a sus datos."""
    datos = contiene(texto, r"cifras?|numeros?|valor(?:es)?|unidad(?:es)?|datos?|resultados?|"
                     r"ese porcentaje|este porcentaje|el porcentaje del (?:ejemplo|ejercicio)")
    if contiene(texto, r"ejemplo|ejercicio|caso"):
        return datos or contiene(texto, r"que (?:representa\w*|significa\w*|indica\w*|es|son)|"
                                 r"cual\w*|como (?:leo|interpreto)|por que|"
                                 r"referencia|meta|promedio|cumpl\w*")
    if contiene(texto, r"sub\w*|baj\w*|aument\w*|disminu\w*|supera\w*|debajo|encima|"
                r"mayor\w*|menor\w*|diferencia|que mide|formula|si|cuando"):
        return False
    if datos:
        return True
    if contiene(texto, r"meta|objetivo|promedio|media|referencia"):
        return contiene(texto, r"cual\w*|cuanto|era\w*|esa|ese|esta es|esto|aqui|se cumpl\w*") or (
            not texto.startswith("que es ") and contiene(texto, r"es (?:una? )?(?:meta|promedio)"))
    return contiene(texto, r"se cumple|se cumplio|que (?:significa|representa) cada un[oa]")


def buscar_caso(ficha, texto, memoria):
    if personal(texto) or contiene(texto, r"\d+ (?:de |entre )?\d+|multiplica|divid\w*|"
                                  r"calcul\w*|suma|resta|otro|otra vez|repite\w*|repetir|"
                                  r"vuelve|siguiente|grafico|grafica|barras?|sencill\w*|simple|"
                                  r"(?:dame|muestra\w*|ponme|quiero) (?:un )?(?:ejemplo|ejercicio)"):
        return None
    ejemplos = ficha["ejemplos"]
    activo = memoria.get(ficha["id"])
    nombres = []
    for caso in ejemplos:
        nombre = normalizar(caso["caso"])
        if contiene(texto, nombre):
            nombres.append(caso)
            # El número de un título como «Grupo 1» no es un dato observado.
            texto = re.sub(r"\b" + nombre + r"\b", " ", texto)
    if len(nombres) > 1:
        return None

    numeros = {Decimal(n.replace(",", ".")) for n in cifras(texto)}
    if not numeros and not nombres:
        if contiene(texto, r"anterior|previo|primer\w*|segund\w*|ultim\w*"):
            return None
        if activo and pregunta_de_caso(texto) and not igualdad(texto):
            return ejemplos[activo[0]]
        return None

    # Una cifra puede ser el dato de un caso y la referencia de otro.
    # Solo el nombre, las demás cifras o el caso activo resuelven ese empate.
    opciones = [caso for caso in nombres or ejemplos if numeros <= {
        Decimal(str(caso["valor"])), Decimal(str(caso["referencia"]["valor"]))}]
    if len(opciones) == 1:
        return opciones[0]
    if activo and ejemplos[activo[0]] in opciones:
        return ejemplos[activo[0]]
    return None


def es_consulta(ficha, texto, memoria):
    """Permite al motor distinguir una pregunta sobre datos conocidos de un cálculo."""
    return buscar_caso(ficha, texto, memoria) is not None


def detalle(ficha, caso):
    unidad = ficha["unidad"]
    valor = caso["valor"]
    limite = caso["referencia"]["valor"]
    tipo = caso["referencia"]["tipo"]
    direccion = "igual" if valor == limite else "mayor" if valor > limite else "menor"
    relacion = {"igual": "es igual a", "mayor": "está por encima de",
                "menor": "está por debajo de"}[direccion]
    a, b = cantidad(valor, unidad), cantidad(limite, unidad)
    if tipo == "promedio":
        referencia = f"el promedio de {b}"
        sentido = "El promedio describe al grupo comparable. Este caso no da una meta."
    else:
        referencia = f"la meta de {b}"
        sentido = "La meta es el objetivo del ejercicio. " + regla(direccion)
    return bloque(f'{ficha["nombre"]} · Ejemplo ficticio · {caso["caso"]}',
                  f"El valor observado es {a}. La referencia es {referencia}. "
                  f"Ambos se expresan en {UNIDAD.get(unidad, unidad)}. "
                  f"El valor {relacion} la referencia. {sentido}\n"
                  f'{lectura(ficha, direccion)} {ficha["cautela"]}')


def aportar(ficha, accion, texto, memoria):
    """Devuelve None cuando procede la explicación o la navegación habitual."""
    if (contiene(texto, r"promedio|media") and contiene(texto, r"meta|objetivo")
            and contiene(texto, r"cumpl\w*|demuestra|prueba|basta") and not igualdad(texto)
            and not contiene(texto, r"ejemplo|ejercicio|caso")):
        # Una posición explícita permite interpretar el sentido, a diferencia de una tendencia.
        media = r"(?:del |de la |al |a la |el |la )?(?:promedio|media)"
        inferior = contiene(texto, r"(?:debajo|inferior|menor que|baja del|cae bajo) " + media)
        superior = contiene(texto, r"(?:encima|superior|mayor que|supera|excede) " + media)
        if inferior != superior:
            posicion = explicar(ficha, "menor" if inferior else "mayor")
            return bloque(ficha["nombre"], posicion["texto"] +
                          " Para decidir si se cumplió, compara con el objetivo acordado.")
        return bloque(ficha["nombre"],
                      "Estar por encima o por debajo del promedio no demuestra que se haya cumplido "
                      "la meta. Compara el resultado con el objetivo acordado y su criterio. "
                      + ficha["cautela"])
    if (contiene(texto, r"sube|subio|baja|bajo|aumenta|aumento|disminuye|disminuyo|cae|cayo")
            and contiene(texto, "meta|objetivo|promedio|media")
            and not contiene(texto, "por debajo|por encima|mas que|menos que|del ejemplo")):
        return bloque(ficha["nombre"],
                      "El cambio por sí solo no indica si se alcanzó la meta o se superó el promedio. "
                      "Compara el valor final con su referencia. Para decidir si cumple, verifica "
                      "si el objetivo es un mínimo o un máximo. " + ficha["cautela"])
    caso = buscar_caso(ficha, texto, memoria)
    if caso:
        return detalle(ficha, caso)
    if personal(texto) or cifras(texto):
        return None
    igual = igualdad(texto)
    if igual:
        return bloque(ficha["nombre"], igual["texto"] + " " + ficha["cautela"])
    if accion in ("mayor_meta", "menor_meta"):
        anterior = explicar(ficha, accion)
        return bloque(ficha["nombre"], anterior["texto"] + " " + regla(accion.split("_")[0]))
    return None
