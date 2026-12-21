# Uso de la IA en el proyecto

El enunciado permite y fomenta el uso de la IA generativa, siempre que esté documentado y que los alumnos entendamos el resultado. En este documento recogemos, sesión a sesión, para qué la usamos, qué parte del trabajo hizo la IA y qué parte hicimos nosotros, y cómo comprobamos lo que proponía.

## Herramientas utilizadas

| Herramienta | Quién la usó | Para qué |
|---|---|---|
| Claude (Anthropic) | Juan Bautista | Planificación, guía paso a paso del código Python y C++ (incluido Dijkstra), revisión y corrección del pull request, scripts de gráficas, visualización del grafo y explorador web, y redacción de borradores de la documentación |
| [Herramienta que usó Pedro] | Pedro | Primera versión del preprocesado, scripts de validación y estadísticas, pruebas automáticas y borrador del README |

## Cómo trabajamos con la IA

- **No le pedimos el código completo de golpe.** En la mayor parte del proyecto, la IA explicaba primero qué íbamos a hacer y por qué, y daba el código con huecos en las partes clave para que los completáramos nosotros. Cuando nos equivocábamos, nos explicaba el error en lugar de corregirlo directamente.
- **Antes de ejecutar algo, predecíamos el resultado.** Por ejemplo, en qué campo diferirían los FEN de una transposición, o cuántos arcos de retroceso detectaría el DFS en el grafo con ciclo.
- **Comprobamos todo con datos.** Ningún resultado se dio por bueno sin una verificación: cálculos a mano con el grafo de prueba, comandos de terminal para contar los datos, el script de validación de los CSV y la comparación de los resultados de Python y C++.
- **Nos ayudó a dar formato Markdown a nuestra memoria**.

## 18/12: planteamiento, entorno y datos

**Planteamiento.** Le presentamos nuestra idea (analizar aperturas de ajedrez con grafos) y le pedimos que la evaluara. Confirmó que el tema era adecuado y detectó varios problemas que cambiamos:

- Convertir las partidas en posiciones requiere un motor de reglas completo. En lugar de programarlo en C++, el preprocesado se hace en Python con la librería `python-chess`, y C++ se encarga del grafo y los algoritmos.
- Para que Dijkstra tuviera sentido propuso usar como coste −log(probabilidad de la jugada).
- Propuso construir un grafo por franja de ELO para conectar la pregunta sobre el nivel con los algoritmos de grafos y comparar el mismo algoritmo sobre distintos datasets, como pide el criterio de evaluación.
- Propuso limitar la profundidad y usar un mes antiguo de Lichess por tamaño y reproducibilidad.

**Entorno.** Nos guió para crear la estructura de carpetas, el entorno virtual, `requirements.txt`, Git y GitHub. Al revisar `git status` detectamos que se iba a subir el entorno virtual porque el `.gitignore` no existía; lo creamos y lo corregimos.

**Datos.** La IA explicó los formatos PGN, FEN y EPD. Lo comprobamos nosotros con `prueba_transposicion.py`: predijimos que los FEN de `d4 d5 Nf3` y `Nf3 d5 d4` diferirían en el campo 5 y los EPD serían iguales, y así fue. De ahí la decisión de identificar los nodos por EPD. El análisis exploratorio (resultados, terminaciones, ELO desconocidos) lo hicimos con comandos de terminal (`zstdcat`, `grep`, `sort`, `uniq`) que propuso la IA, y a partir de los resultados decidimos juntos los filtros: descartar las partidas sin ELO y mantener las perdidas por tiempo.

**Scripts.** `download.py` y `explorar.py`: la IA dio la estructura y nosotros completamos las partes clave (URL y condición de verificación, cabeceras de ELO, corte en `MAX_PLY`, cálculo del destino). Probamos la descarga con el fichero ya descargado y tras borrarlo.

## 19/12: implementación en C++

**Grafo de prueba.** La IA propuso un grafo de 9 nodos con una transposición. Nosotros lo dibujamos y calculamos a mano todos los resultados esperados, simulando el BFS con una tabla del estado de la cola, antes de programar nada.

**Estructuras y lectura.** La IA explicó la decisión entre matriz y lista de adyacencia a partir de las diapositivas de teoría, y dio el código de `grafo.h` y `grafo.cpp` con huecos que completamos nosotros. Errores nuestros que corrigió: declarar `ady` como `vector<Arista>` en lugar de `vector<vector<Arista>>`, y usar `using namespace std` en un fichero de cabecera.

**Algoritmos.** Para los grados, el BFS y el DFS, la IA dio la estructura de cada función y nosotros escribimos las partes del algoritmo, traduciendo el pseudocódigo de clase. En el BFS cometimos dos errores (`nivel[u] != 1` y `nivel[v]++`) que la IA nos explicó, y nos ocurrió que el ejecutable no se había recompilado. La IA propuso dos mejoras que adoptamos: contar las hojas por nivel (para distinguir el efecto del corte en `MAX_PLY`) y cambiar `sort` por `stable_sort` para que la salida sea reproducible. Para el DFS propuso probar también un grafo con un ciclo artificial, porque un programa que siempre dijera "es un DAG" pasaría la prueba sin ciclos.

**Coordinación.** Como Pedro trabajaba con otra IA, Claude redactó un prompt con el contexto completo del proyecto y el formato exacto de los CSV, para que su trabajo encajara con el nuestro.

## 20/12: revisión y corrección del pull request

Pedro entregó la primera versión del preprocesado mediante un pull request. La IA lo revisó directamente desde el repositorio público y detectó que:

- faltaban las franjas de ELO;
- el orden de las aristas cambiaba en cada ejecución (lo comprobó ejecutando el script dos veces);
- se habían subido 57 MB de datos generados;
- había algoritmos de grafos implementados en Python.

Por falta de tiempo, **la IA hizo estas correcciones directamente**: el preprocesado con franjas y salida ordenada, la validación, el informe estadístico, el README y la comprobación cruzada del `main.cpp`. Además, reescribió los commits de Pedro sin los datos, manteniendo su autoría. Antes de entregarlo lo probó con partidas sintéticas que incluían los casos límite y ensayó la integración en un clon limpio del repositorio. Nosotros aplicamos los cambios, comprobamos que compilaba y pasaba las pruebas, y la IA revisó el resultado en GitHub (detectó que se habían subido por error ficheros temporales, uno de 42 MB, y los quitamos).

**Error de la IA corregido gracias a los datos.** La IA había afirmado que el nivel BFS de cada nodo debía coincidir con el `ply` calculado en Python. Los datos reales mostraron 288 nodos en los que no coincidía. Al analizarlo, la IA reconoció el error: el BFS puede combinar trozos de partidas distintas, así que la propiedad correcta es nivel ≤ ply. Comprobamos en los datos que en los 288 casos la diferencia era de 2 o 4 medias jugadas. Lo que parecía un fallo se convirtió en un resultado: posiciones alcanzadas "perdiendo tiempos".

## 21/12: experimentos y documentación

- Ejecutamos el preprocesado y la validación con los datos reales: 121.114 partidas válidas y todas las comprobaciones superadas.
- **Franjas de ELO.** Al ver los resultados detectamos que la franja alta solo tenía 1.812 partidas (1,5 %). La IA explicó por qué eso invalidaba la comparación y propuso usar terciles del ELO medio, que calculamos con un comando de terminal.
- **Gráficas.** El script `graficasResultados.py` lo escribió la IA, que lo probó con datos sintéticos. Python solo lee los resultados del programa en C++ y los dibuja.
- **Visualización del grafo.** `visualizarGrafo.py` lo escribió la IA. Al ver la primera imagen, nos pareció que el dibujo se parecía más a un árbol que a un grafo. La IA explicó que era un efecto del filtro (el camino minoritario de cada transposición no supera el umbral) y añadió una figura específica con las seis transposiciones más jugadas, que muestra los "rombos" que un árbol no puede representar.
- **Dijkstra.** La IA propuso usar −log(p) como coste para encontrar el camino más probable, compararlo con un algoritmo voraz, y escribió el código. Nosotros completamos la relajación a partir del pseudocódigo de clase y, antes de ejecutarlo, calculamos a mano el resultado esperado con el grafo de prueba (30 % frente a 20 % para la transposición), que el programa reprodujo.
- **Error de memoria.** Un cambio propuesto por la IA para limitar el análisis a 12 medias jugadas introdujo una escritura fuera de los límites de un vector. Lo detectamos porque el programa fallaba con mensajes como `corrupted size vs. prev_size` al ejecutarlo sobre las franjas. La IA identificó la causa, la corrigió y verificó con AddressSanitizer que la versión anterior fallaba y la nueva no. Volvimos a ejecutar todos los experimentos.
- **Explorador web.** La idea de visualizar los datos sobre un tablero fue nuestra; la IA diseñó y programó `explorador.py` y lo probó en un navegador sin interfaz. Nosotros lo revisamos con los datos reales.
- **Documentación.** La IA redactó los borradores del diario, de este documento y de las secciones de la memoria a partir del trabajo de cada sesión. Nosotros los revisamos.

## Qué hemos aprendido nosotros

[Completar con vuestras palabras. Por ejemplo: por qué EPD y no FEN, por qué lista de adyacencia, por qué el DFS necesita tres estados, por qué el nivel BFS puede ser menor que el ply, y qué os ha enseñado la revisión del pull request sobre la reproducibilidad.]
