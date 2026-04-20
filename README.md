# Módulo 9 - Consultas a la PokeAPI con Python y requests

## Descripción del proyecto
Este proyecto responde automáticamente las preguntas del **Módulo 9** utilizando la **PokeAPI** y la biblioteca **requests** en Python.

El programa realiza consultas HTTP, procesa los datos recibidos en formato JSON y responde preguntas sobre:

- clasificación por tipos
- evoluciones
- estadísticas de batalla
- hábitats
- pesos
- filtrado por región
- búsquedas y ordenamientos

## Preguntas resueltas
1. ¿Cuántos Pokémon de tipo fuego existen en la región de Kanto?
2. ¿Cuáles son los nombres de los Pokémon tipo agua con una altura mayor a 10?
3. Seleccionar un Pokémon inicial y describir su cadena evolutiva completa.
4. ¿Qué Pokémon de tipo eléctrico no tienen evoluciones?
5. ¿Cuál es el Pokémon con el mayor ataque base en la región de Johto?
6. ¿Cuál es el Pokémon con la velocidad más alta que no sea legendario?
7. ¿Cuál es el hábitat más común entre los Pokémon de tipo planta?
8. ¿Qué Pokémon tiene el menor peso registrado en toda la API?

## Tecnologías usadas
- Python 3
- requests
- PokeAPI

## Estructura del proyecto
```text
Modulo_9/
├── app.py
├── README.md
├── requirements.txt
├── .gitignore
├── entrega_plataforma.txt
└── pasos_para_subir_a_github.md
```

## Instalación
1. Tener Python 3 instalado.
2. Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Ejecución
Ejecuta el programa con:

```bash
python app.py
```

## Salida del programa
El programa:
- muestra las respuestas en consola
- guarda un archivo llamado `resultados_modulo_9.json` con todas las respuestas

## Características técnicas implementadas
- uso de `requests.Session()` para reutilizar conexiones
- reintentos automáticos ante errores HTTP temporales
- manejo de errores de red o JSON inválido
- procesamiento de datos incompletos o nulos
- uso de paginación para recorrer recursos completos
- filtrado, ordenamiento, condicionales y bucles

## Endpoints principales usados
- `pokemon`
- `pokemon-species`
- `type`
- `pokedex`
- `region`
- `evolution-chain`

## Notas importantes
- El programa usa las **formas por defecto** (`is_default = true`) para evitar duplicados por variantes alternas.
- Para la región de Johto, se prioriza la Pokédex `original-johto`.
- La velocidad más alta “no legendaria” excluye solamente especies marcadas como legendarias.

## Entrega sugerida en la plataforma
Puedes pegar el enlace del repositorio GitHub y acompañarlo con un texto como este:

> Se adjunta el repositorio del Módulo 9, el cual contiene el programa en Python, el archivo README y la resolución automatizada de las preguntas utilizando la PokeAPI y la biblioteca requests.

## Autor
Proyecto preparado para entrega académica.
