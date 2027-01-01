"use strict";

const $ = (id) => document.getElementById(id);
const mensaje = $("mensaje");
const aviso = $("aviso").textContent;
let estado = {};
let catalogo;
let peticion;

function elemento(tipo, texto, clase) {
  const nodo = document.createElement(tipo);
  if (texto !== undefined) nodo.textContent = texto;
  if (clase) nodo.className = clase;
  return nodo;
}

function informar(error = "") {
  $("aviso").textContent = error || aviso;
  $("aviso").classList.toggle("error", Boolean(error));
}

function dibujar(contenido) {
  const turno = elemento("div", undefined, "respuesta");
  turno.append(document.querySelector(".marca .cara").cloneNode(true), contenido);
  $("turnos").append(turno);
}

function mostrarGrafico(datos) {
  const panel = elemento("div", undefined, "grafico");
  const valores = [datos.valor, datos.referencia];
  const maximo = datos.unidad === "porcentaje" ? 100 : Math.max(...valores, 1);
  const nombres = ["Resultado", datos.tipo === "meta" ? "Meta" : "Promedio"];
  valores.forEach((valor, i) => {
    const fila = elemento("div", undefined, "barra");
    const barra = elemento("progress");
    barra.max = maximo;
    barra.value = valor;
    barra.setAttribute("aria-hidden", "true");
    fila.append(elemento("span", nombres[i]), barra, elemento("span", datos.etiquetas[i]));
    panel.append(fila);
  });
  return panel;
}

function mostrarRespuesta(respuestas) {
  const contenido = elemento("div", undefined, "contenido");
  for (const parte of respuestas) {
    const articulo = elemento("article");
    articulo.append(elemento("strong", parte.titulo), elemento("p", parte.texto));
    if (parte.grafico) articulo.append(mostrarGrafico(parte.grafico));
    contenido.append(articulo);
  }
  dibujar(contenido);
}

function boton(texto, pregunta) {
  const b = elemento("button", texto);
  b.type = "button";
  b.addEventListener("click", () => enviar(pregunta));
  return b;
}

function sugerir() {
  const panel = $("sugerencias");
  panel.replaceChildren();
  const modulo = catalogo.modulos.find(m => m.id === estado.actual);
  if (estado.oferta) {
    panel.append(boton(estado.oferta[1] === "repite" ? "Retomar ejemplo" : "Ver ejemplo", "Sí"),
                 boton("Explicar la base", "Mejor explícame eso"));
  } else if (!estado.actual) {
    const primero = catalogo.modulos[0].indicadores[0].nombre;
    panel.append(boton("Ver un ejemplo", "Dame un ejemplo de " + primero.toLowerCase()),
                 boton("Promedio y meta", "¿En qué se diferencian el promedio y la meta?"));
  } else if (modulo) {
    for (const ficha of modulo.indicadores) panel.append(boton(ficha.nombre, ficha.nombre));
  } else {
    const hayEjemplo = Boolean(estado.ejercicios[estado.actual]);
    if (hayEjemplo) {
      panel.append(boton("Otro ejemplo", "Otro ejemplo"),
                   boton("Volver al primero", "Vuelve al primero"));
    } else {
      panel.append(boton("Dame un ejemplo", "Dame un ejemplo"),
                   boton("Si sube", "¿Y si supera el promedio?"),
                   boton("Si baja", "¿Y si baja?"));
    }
    panel.append(boton("Más sencillo", "Explícalo más sencillo"));
  }
  for (const b of $("temas").querySelectorAll("button")) {
    b.setAttribute("aria-current", String(b.dataset.id === estado.actual));
  }
}

function menu(abierto) {
  $("menu").setAttribute("aria-expanded", String(abierto));
  $("chat").inert = abierto;
}

function habilitar() {
  mensaje.disabled = !catalogo;
  $("enviar").disabled = !catalogo || Boolean(peticion) || !mensaje.value.trim();
  $("historial").setAttribute("aria-busy", String(Boolean(peticion)));
  document.querySelectorAll("nav button, #sugerencias button").forEach(b => {
    b.disabled = Boolean(peticion);
  });
}

async function enviar(texto) {
  if (!texto || peticion || !catalogo) return;
  menu(false);
  informar();
  const control = new AbortController();
  peticion = control;
  habilitar();
  try {
    const respuesta = await fetch("/api/chat", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({mensaje: texto, estado}), signal: control.signal
    });
    if (!respuesta.ok) throw new Error();
    const datos = await respuesta.json();
    if (peticion !== control) return;
    estado = datos.estado;
    $("turnos").append(elemento("p", texto, "usuario"));
    mostrarRespuesta(datos.respuestas);
    sugerir();
    $("historial").scrollTop = $("historial").scrollHeight;
  } catch (error) {
    if (peticion === control) {
      informar("No se pudo enviar. Comprueba que el Oso siga abierto o inicia otra conversación.");
    }
  } finally {
    if (peticion === control) {
      peticion = undefined;
      habilitar();
      if (window.innerWidth > 830 && $("pausa").hidden) mensaje.focus();
    }
  }
}

function pausa(activa) {
  menu(false);
  document.querySelector("main").hidden = activa;
  $("pausa").hidden = !activa;
  $("minimizar").hidden = activa;
  if (activa) $("retomar").focus();
  else mensaje.focus();
}

function reiniciar() {
  peticion?.abort();
  peticion = undefined;
  mensaje.value = "";
  estado = {};
  $("turnos").replaceChildren();
  const saludo = elemento("div", undefined, "contenido bienvenida");
  saludo.append(elemento("h2", "Hola, soy Oso."),
                elemento("p", "Elige un indicador o pregúntame qué mide. Podemos practicar con ejemplos ficticios y comparar cada resultado con su referencia."));
  dibujar(saludo);
  menu(false);
  if (catalogo) {
    sugerir();
    informar();
  }
  habilitar();
  pausa(false);
}

function mostrarIndice() {
  $("sector").textContent = catalogo.nombre;
  for (const modulo of catalogo.modulos) {
    const seccion = elemento("div", undefined, "grupo");
    const cabecera = elemento("h3");
    const icono = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const uso = document.createElementNS(icono.namespaceURI, "use");
    const simbolos = new Map([["tiempos", "reloj"], ["entregas", "caja"], ["calidad", "lista"]]);
    uso.setAttribute("href", "#" + (simbolos.get(modulo.id) || "libro"));
    icono.setAttribute("aria-hidden", "true");
    icono.append(uso);
    cabecera.append(icono, modulo.nombre);
    seccion.append(cabecera);
    for (const ficha of modulo.indicadores) {
      const b = boton(ficha.nombre, "¿Qué mide " + ficha.nombre.toLowerCase() + "?");
      b.dataset.id = ficha.id;
      seccion.append(b);
    }
    $("temas").append(seccion);
  }
}

$("formulario").addEventListener("submit", evento => {
  evento.preventDefault();
  if (!peticion && mensaje.value.trim()) {
    enviar(mensaje.value.trim());
    mensaje.value = "";
  }
});
mensaje.addEventListener("input", habilitar);
$("nuevo").addEventListener("click", reiniciar);
$("menu").addEventListener("click", () => menu($("menu").getAttribute("aria-expanded") !== "true"));
window.matchMedia("(max-width: 830px)").addEventListener("change", () => menu(false));
document.addEventListener("keydown", evento => {
  if (evento.key === "Escape") menu(false);
});
$("minimizar").addEventListener("click", () => pausa(true));
$("retomar").addEventListener("click", () => pausa(false));
window.addEventListener("pageshow", evento => {
  if (evento.persisted) reiniciar();
});

fetch("/api/catalogo")
  .then(respuesta => respuesta.json())
  .then(datos => {
    catalogo = datos;
    mostrarIndice();
    reiniciar();
  })
  .catch(() => {
    $("sector").textContent = "Sin conexión";
    informar("No se pudo abrir el catálogo. Inicia el Oso y recarga.");
  });
