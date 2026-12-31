# Añadir un indicador sin programar

Este recorrido parte de la biblioteca de ejemplo. Al terminar, el chat explicará el tiempo de catalogación y mostrará dos ejercicios. Todos los nombres y números del ejercicio son ficticios.

## 1. Haz una copia

En la carpeta que contiene `Iniciar.bat`, abre PowerShell y ejecuta lo siguiente. Elige un nombre libre si ya has creado la copia.

```powershell
Copy-Item -LiteralPath .\catalogos\biblioteca.json -Destination .\catalogos\ampliada.json
```

En Linux, usa `cp -n catalogos/biblioteca.json catalogos/ampliada.json`. La copia queda excluida de Git. No guardes datos reales, ni siquiera en una copia privada.

## 2. Inserta la ficha

Abre `catalogos/ampliada.json` con un editor de texto sencillo. Busca `"indicadores": [`. Pega el bloque siguiente en la línea inmediatamente posterior al corchete, antes de la primera ficha existente. **Añade una coma después de la última llave del bloque** para separar las dos fichas. Guarda como UTF-8 y conserva la extensión `.json`.

```json
{
  "id": "catalogacion",
  "nombre": "Tiempo de catalogación",
  "sinonimos": ["catalogación", "demora de alta"],
  "unidad": "horas",
  "mide": "El tiempo medio entre recibir un libro y publicarlo en el catálogo.",
  "base": "Horas acumuladas entre recepción y alta divididas entre los libros dados de alta esa semana.",
  "simple": "En promedio, cuántas horas tarda un libro nuevo en aparecer en el catálogo.",
  "sentido": "menor",
  "sube": "Los libros tardan más horas en aparecer en el catálogo.",
  "baja": "Los libros tardan menos horas en aparecer en el catálogo.",
  "cautela": "Compara lotes parecidos y comprueba que se hizo la misma revisión.",
  "ejemplos": [
    {
      "caso": "Lote azul",
      "valor": 16,
      "referencia": {"tipo": "promedio", "valor": 12}
    },
    {
      "caso": "Lote verde",
      "valor": 8,
      "referencia": {"tipo": "meta", "valor": 10}
    }
  ]
}
```

## 3. Comprueba y abre

Cierra con Ctrl+C la consola del Oso si sigue abierta. En Windows ejecuta estos dos comandos desde la carpeta del proyecto. El primero debe informar que hay tres indicadores.

```powershell
.\Iniciar.bat --validar --catalogo catalogos\ampliada.json
.\Iniciar.bat --catalogo catalogos\ampliada.json
```

En Linux usa los comandos equivalentes.

```sh
python3 -B -m oso --validar --catalogo catalogos/ampliada.json
python3 -B -m oso --abrir --catalogo catalogos/ampliada.json
```

Prueba «¿Qué mide el tiempo de catalogación?», «Dame un ejemplo», «Otro» y «¿Y si baja?». Debes ver horas, el lote azul de 16 frente a un promedio de 12, el verde de 8 frente a una meta de 10 y la advertencia sobre la revisión. Las cifras proceden de la ficha. Para volver a la demo, inicia el Oso sin `--catalogo`.

## Contrato del archivo

El objeto raíz contiene `nombre` y `modulos`, una lista con al menos un módulo. Cada módulo tiene `id`, `nombre`, `sinonimos` e `indicadores`, con al menos una ficha. Puedes cambiar esos campos para empezar otro sector. Los campos de cada nivel son obligatorios. Se rechazan las claves desconocidas o repetidas.

| Campo de la ficha | Qué escribir |
| --- | --- |
| `id` | Identificador único en todo el catálogo. Empieza con una letra de a a z y usa minúsculas sin tildes, dígitos o guion bajo. Máximo 40 caracteres. |
| `nombre`, `sinonimos` | Título y lista de alternativas. La lista puede ser `[]`. Usa términos distintivos, sin cifras ni órdenes del chat, de hasta 70 caracteres. Los títulos y sinónimos de módulos e indicadores no pueden coincidir tras normalizarlos. |
| `unidad` | `minutos`, `horas`, `días`, `cantidad` o `porcentaje`. La cantidad es entera. Un porcentaje va de 0 a 100. |
| `mide`, `base` | Define el indicador y especifica quién entra en la comparación, el periodo y el denominador si corresponde. |
| `simple` | Una frase en lenguaje cotidiano. |
| `sentido` | `menor` si un valor más bajo puede convenir, `mayor` en el caso inverso o `contexto` si la dirección sola no permite concluir. |
| `sube`, `baja` | Qué significa en la práctica que el valor sea más alto o más bajo. Escribe una frase completa para cada dirección. |
| `cautela` | La condición que se debería revisar antes de interpretar el resultado. |
| `ejemplos` | Al menos dos objetos con nombres de `caso` diferentes. Cada uno contiene `valor` y `referencia`. El caso admite hasta 65 caracteres. |
| `referencia` | Objeto con `tipo` igual a `promedio` o `meta` y un `valor` en la misma unidad que el ejercicio. El promedio representa observaciones comparables. La meta es un objetivo ficticio acordado para ese caso. |

Usa números sin comillas, no negativos y hasta mil millones. Escribe decimales con punto. No repitas la misma combinación de valor, tipo y referencia. Cada texto explicativo admite hasta 340 caracteres en una línea.

## Revisar un error

El validador cuenta desde 1. Por ejemplo, `modulos[1].indicadores[2].unidad` señala la unidad de la segunda ficha del primer módulo. Si ves «JSON inválido», revisa las comas entre objetos y usa comillas dobles rectas. JSON no admite comentarios.

La validación estructural no juzga la corrección de una definición ni el sentido pedagógico de una meta. Revisa la coherencia de unidades, sinónimos, periodos y la orientación con otra persona. Ensaya el nombre, cada sinónimo y las dos direcciones antes de compartir un catálogo.
