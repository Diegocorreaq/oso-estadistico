# Cómo contribuir

Una buena primera contribución puede ser una expresión que el Oso no entienda, una definición más clara o una mejora de accesibilidad. Reproduce el caso con el catálogo de demostración antes de proponer el cambio.

1. Comprueba los [límites del chat](README.md) y el [formato de las fichas](docs/catalogos.md). Usa solo contenido propio o con autorización compatible y conserva los avisos necesarios.
2. Crea una rama para un único cambio. Escribe primero una prueba con una conversación inventada y un resultado esperado. Mantén las reglas generales en `oso/motor.py` y el contenido del sector en JSON.
3. Ejecuta las [pruebas](docs/pruebas.md). Para un cambio de interfaz, comprueba también el teclado, la vista estrecha, la recarga y el reinicio con dos pestañas.
4. Revisa `git diff --cached` y los archivos nuevos. No incluyas datos reales, conversaciones personales, catálogos internos, credenciales, rutas de equipos, material de terceros sin permiso ni capturas del escritorio.
5. Explica el problema, el cambio y las pruebas realizadas en la solicitud. Señala lo que no hayas podido verificar.

Para un posible problema de seguridad, sigue [SECURITY.md](SECURITY.md).
