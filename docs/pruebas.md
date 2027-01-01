# Cómo verificar el Oso

Usa una carpeta recién extraída o un clon local sin cambios. No hace falta conexión para las pruebas. `requirements.txt` declara que no se instalan paquetes. Un entorno sin pip permite comprobarlo.

## Comprobar la conversación

Las pruebas de [lectura](../pruebas/test_lectura.py) comprueban el orden de las solicitudes, los límites de una consulta mixta, la selección por posición, el reinicio y la conservación del ejemplo. Las pruebas de [evidencia](../pruebas/test_evidencia.py) cubren referencias, igualdad, cifras ambiguas, escalas y fichas editadas.

Para una comprobación manual en el catálogo de demostración, pide «Ejemplo de calidad», elige «La segunda» e intenta «Envía el gráfico». Prueba **Retomar ejemplo** y verifica que se recuperan las mismas cifras. Pide «Calcula mi porcentaje con 27 y 42» y elige **Explicar la base**. Debes obtener una explicación de qué registros se cuentan. Cambia al catálogo de biblioteca, abre «Ejemplo de circulación» y comprueba que «la segunda» lleva a la espera de reservas en días.

## Windows con PowerShell

```powershell
python -m venv --without-pip .venv
.\.venv\Scripts\python.exe -B -m oso --validar
.\.venv\Scripts\python.exe -B -m oso --validar --catalogo catalogos\biblioteca.json
.\.venv\Scripts\python.exe -B -m unittest discover -s pruebas -v
.\Iniciar.bat --sin-abrir
```

Si usas el lanzador de Python, cambia el primer `python` por `py -3`. El último comando muestra la dirección local y deja la consola abierta. Con Ctrl+C se detiene el proceso.

## Linux

```sh
python3 -m venv --without-pip .venv
.venv/bin/python -B -m oso --validar
.venv/bin/python -B -m oso --validar --catalogo catalogos/biblioteca.json
.venv/bin/python -B -m unittest discover -s pruebas -v
.venv/bin/python -B -m oso
```

La suite usa `unittest` y puertos efímeros de bucle local. Debe terminar con `OK`. Comprueba la carga de JSON, errores de validación, dirección de las comparaciones, consultas mixtas, correcciones, paso del estado por JSON, sesiones intercaladas, límites de la API y arranque. La [integración continua](../.github/workflows/pruebas.yml) ejecuta las pruebas sin secretos del proyecto.

## Recorrido web

1. Abre la URL de la consola en dos pestañas. Sigue la [conversación de ejemplo](../README.md) en la primera y pide un ejemplo de registros incompletos en la segunda.
2. Minimiza el chat de la primera, vuelve y pide «Otro». Debe conservar su indicador. En la segunda deben seguir apareciendo registros.
3. Elige «Nueva conversación» y escribe «Otro». El Oso debe pedir un tema. Recarga tras elegir un indicador. El historial y la selección deben desaparecer. La otra pestaña debe continuar con sus propios ejemplos.
4. Pide «Calcula mi resultado con 17 de 28 y explícame qué mide el cumplimiento». Comprueba que rechaza el cálculo y explica el plazo. Prueba también «Un ejemplo de calidad y qué mide el tiempo de espera» y luego «Incompletos».
5. En una ventana estrecha abre «Explorar indicadores», elige un indicador y comprueba que los textos y la comparación se leen sin desplazar la página horizontalmente.
6. Detén el proceso y realiza la [adaptación de la biblioteca](catalogos.md). Comprueba los dos lotes y vuelve a la demo.

Estas son pruebas de comportamiento con datos inventados. No miden la precisión del Oso ante cualquier frase. Para registrar una diferencia, anota la versión de Python, el sistema, las frases ficticias mínimas y el resultado esperado.
