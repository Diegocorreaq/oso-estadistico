"""Texto educativo y ejercicios. Los valores siempre provienen de la ficha."""

CONCEPTOS = ("El promedio resume lo observado en un grupo comparable. "
             "Una meta es un objetivo acordado. Superar el promedio, por sí solo, "
             "no demuestra que se haya cumplido una meta.")
UNIDAD = {"porcentaje": "porcentaje (%)", "cantidad": "cantidad (unidades)"}


def bloque(titulo, texto):
    return {"titulo": titulo, "texto": texto}


def cantidad(valor, unidad):
    cifra = str(valor).replace(".", ",")
    if unidad == "porcentaje":
        return cifra + " %"
    if unidad == "cantidad":
        return cifra + (" unidad" if valor == 1 else " unidades")
    return cifra + " " + (unidad[:-1] if valor == 1 else unidad)


def lectura(ficha, direccion):
    if direccion == "igual":
        return "Coincide con la referencia."
    if ficha["sentido"] == "contexto":
        return "El contexto determina si el cambio conviene."
    if direccion == ficha["sentido"]:
        return "Puede ser favorable si la base es comparable."
    return "Puede ser desfavorable si la base es comparable."


def explicar(ficha, accion):
    titulo = ficha["nombre"]
    unidad = UNIDAD.get(ficha["unidad"], ficha["unidad"])
    if accion == "simple":
        return bloque(titulo, ficha["simple"] + f" Se expresa en {unidad}.")
    if accion == "base":
        return bloque(titulo, f'{ficha["base"]} La unidad es {unidad}.')
    if accion in ("sube", "baja"):
        sentido = "mayor" if accion == "sube" else "menor"
        return bloque(titulo, f'{ficha[accion]} {lectura(ficha, sentido)} {ficha["cautela"]} '
                      "Para comparar con el promedio o la meta necesitas conocer esa referencia.")
    if accion in ("mayor", "menor"):
        donde = "por encima" if accion == "mayor" else "por debajo"
        cambio = ficha["sube" if accion == "mayor" else "baja"]
        return bloque(titulo, f"Imagina un valor {donde} del promedio de un grupo comparable. "
                      f"{cambio} {lectura(ficha, accion)} "
                      f'{ficha["cautela"]} El promedio no es una meta.')
    if accion in ("mayor_meta", "menor_meta"):
        sentido = accion.split("_")[0]
        lado = "por encima" if sentido == "mayor" else "por debajo"
        cambio = ficha["sube" if sentido == "mayor" else "baja"]
        return bloque(titulo, f"Imagina un valor {lado} de la meta del ejercicio. "
                      f"{cambio} {lectura(ficha, sentido)} "
                      f'{ficha["cautela"]} Usa la meta definida para ese periodo.')
    if accion == "referencia":
        return bloque(titulo, f'{CONCEPTOS} {ficha["cautela"]}')
    if accion == "interpretar":
        arriba = lectura(ficha, "mayor").lower()
        abajo = lectura(ficha, "menor").lower()
        return bloque(titulo, f"Por encima de la referencia, {arriba} "
                      f"Por debajo, {abajo} " + ficha["cautela"])
    return bloque(titulo, f'{ficha["mide"]} Se expresa en {unidad}.\n{ficha["base"]}')


def ejercicio(ficha, accion, memoria, elegido=None):
    clave = ficha["id"]
    ejemplos = ficha["ejemplos"]
    actual, previo = memoria.get(clave, [0, 0])
    indice = actual
    if elegido is not None:
        indice = elegido
    elif accion == "primero":
        indice = 0
    elif accion == "segundo":
        indice = 1
    elif accion == "ultimo":
        indice = len(ejemplos) - 1
    elif accion == "otro" and clave in memoria:
        indice = (actual + 1) % len(ejemplos)
    elif accion == "previo":
        indice = previo
    memoria[clave] = [indice, actual if indice != actual else previo]
    caso = ejemplos[indice]
    tipo = caso["referencia"]["tipo"]
    referencia = caso["referencia"]["valor"]
    valor = caso["valor"]
    unidad = ficha["unidad"]
    a, b = cantidad(valor, unidad), cantidad(referencia, unidad)
    if valor == referencia:
        sentido, relacion = "igual", "igual al"
    elif valor > referencia:
        sentido, relacion = "mayor", "por encima del"
    else:
        sentido, relacion = "menor", "por debajo del"
    if tipo == "meta":
        relacion = "igual a la" if sentido == "igual" else relacion.removesuffix("del") + "de la"
    titulo = f'{ficha["nombre"]} · Ejemplo ficticio {indice + 1}'
    nota = " El promedio describe lo observado, sin fijar una meta." if tipo == "promedio" else ""
    texto = (f'{caso["caso"]} · {a}, {relacion} {tipo} de {b}. '
             f'{lectura(ficha, sentido)}{nota}\n{ficha["cautela"]}')
    return {**bloque(titulo, texto),
            "grafico": {"valor": valor, "referencia": referencia, "tipo": tipo,
                        "etiquetas": [a, b], "unidad": unidad}}
