# Oso Estadístico

Aprende a leer un indicador, comparar un resultado con su referencia y distinguir un promedio de una meta. Oso es un chat educativo en español para estudiantes, docentes y equipos que quieren practicar sin usar datos reales. Funciona con reglas y fichas editables.

**English.** A local Spanish-language tutor for reading indicators. Try fictional exercises and adapt the JSON catalog without changing Python. Runs offline with the standard library.

![El Oso explica el tiempo de espera y compara 12 minutos ficticios con un promedio de 9](docs/demo.png)

## Novedades de la versión 0.2.0

El Oso reconoce pedidos combinados, permite elegir opciones por posición y distingue cifras de una práctica de una solicitud de cálculo personal. Si una tarea queda fuera del chat, puedes aceptar el ejemplo ofrecido con «Sí» o pedir «Mejor explícame eso».

## Empezar en Windows

Necesitas **Python 3.11 o posterior** y un navegador moderno con JavaScript. Basta una CPU convencional. No se requiere GPU, modelos, claves ni paquetes adicionales. El programa no necesita Internet después de obtener los archivos y Python.

1. Descarga el ZIP del proyecto y extrae todos los archivos en una carpeta nueva. Si ya tienes una copia local, abre la carpeta que contiene `Iniciar.bat`.
2. Abre PowerShell allí y comprueba `python --version` o `py -3 --version`. Si falta Python, instálalo desde [python.org](https://www.python.org/downloads/) y habilita su uso desde la terminal.
3. Haz doble clic en **Iniciar.bat**. Deja la consola abierta. Si no se abre una pestaña, copia en tu navegador la dirección que aparece en la consola.
4. Para terminar, pulsa Ctrl+C en esa consola y cierra la pestaña.

También puedes ejecutar `.\Iniciar.bat` desde PowerShell o `python -B -m oso --abrir` desde la carpeta del proyecto. Para elegir el navegador tú mismo, usa `.\Iniciar.bat --sin-abrir`.

## Empezar en Linux

Extrae el ZIP, abre la terminal en la carpeta que contiene `catalogos` y comprueba la versión antes de arrancar.

```sh
python3 --version
python3 -B -m oso --abrir
```

Si el navegador no se abre, copia la URL impresa. Ctrl+C detiene el servidor. Las pruebas locales de esta versión se hicieron en Windows. La integración continua incluye Windows y Linux.

## Prueba esta conversación

| Escribe | Qué observar |
| --- | --- |
| ¿Qué mide el tiempo de espera? | Minutos desde la solicitud hasta el inicio de la atención y qué turnos se cuentan. |
| ¿Y si supera el promedio? | Más espera que en el grupo de referencia. Eso no establece una meta. |
| Dame un ejemplo | El lunes ficticio la espera fue de 12 minutos frente a 9 de promedio. |
| Otro | El viernes ficticio la espera fue de 6 minutos frente a una meta de 8. |
| Vuelve al primero | Recupera el lunes con las mismas cifras. |
| Más sencillo | Una definición breve del indicador. |

Para probar dos pedidos juntos, escribe «Explica el cumplimiento de entregas y dame un ejemplo de registros incompletos». Puedes cambiar de tema con «Ahora veamos calidad», corregir con «Me refería a entregas» y regresar con «Vuelve al módulo anterior». Cuando el Oso te ofrezca varios indicadores, elige uno por nombre o posición.

## Sigue una misma idea

Empieza una conversación nueva y prueba esta secuencia.

| Escribe | Qué observar |
| --- | --- |
| Dame un ejemplo de calidad | El Oso ofrece dos indicadores. |
| La segunda | Muestra un ejercicio de registros duplicados. |
| Envía el gráfico por correo | Explica el límite y ofrece retomar el ejemplo. |
| Sí | Recupera el ejercicio con sus cifras. |
| ¿Qué representa el 4 en el ejemplo? | Distingue el valor observado de su referencia. |

También puedes preguntar «¿Por mil requiere mil casos?» o «Si la espera baja, ¿se cumple la meta?». El Oso explica la escala o el criterio de comparación. Suponer que un indicador bajó no basta para saber si alcanzó una meta.

Al escribir «reiniciar» el Oso olvida las selecciones y ejercicios, aunque el texto anterior sigue visible. **Nueva conversación** también limpia la pantalla.

## Usa tu propio catálogo

La demostración tiene tres módulos y seis indicadores. Para explorar una biblioteca vecinal, detén primero el servidor y elige uno de estos comandos.

```powershell
.\Iniciar.bat --catalogo catalogos\biblioteca.json
```

```sh
python3 -B -m oso --abrir --catalogo catalogos/biblioteca.json
```

Pregunta «Dame un ejemplo de devoluciones puntuales». La [guía de adaptación](docs/catalogos.md) enseña a añadir un tercer indicador, validar el JSON y probarlo sin editar Python.

## Alcance y privacidad

- Usa solo ejemplos ficticios. Oso no consulta bases de datos, calcula resultados con tus cifras, establece metas reales ni ofrece diagnósticos. Su vocabulario es limitado y puede confundir frases. Prueba con el nombre del indicador y una pregunta breve.
- El servidor escucha únicamente en `127.0.0.1` en un puerto libre. No incluye modo de depuración, telemetría, cuentas ni servicios externos. Está pensado para uso personal en el equipo local.
- Cada pestaña conserva su conversación en memoria. El servidor recibe el mensaje actual y un estado JSON de identificadores, acciones e índices de ejercicios. No guarda historial. Minimizar conserva el contexto. Recargar, abrir otra pestaña o elegir **Nueva conversación** empieza de cero.
- No escribas información privada. El texto que envías se muestra en pantalla. Cerrar el servidor no borra una pestaña que siga abierta. Consulta [Seguridad](SECURITY.md).

## Desarrollo y licencia

Consulta las [pruebas reproducibles](docs/pruebas.md), la [guía de contribución](CONTRIBUTING.md) y el [historial de cambios](CHANGELOG.md). El proyecto se distribuye bajo la [licencia MIT](LICENSE). Consulta también los [avisos de terceros](AVISOS.md).
