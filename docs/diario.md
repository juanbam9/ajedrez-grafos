# Diario del proyecto

## Configuración del entorno

### 1. Crear la estructura del proyecto

Crear la jerarquía de carpetas y archivos necesaria para organizar el desarrollo del proyecto.

### 2. Crear el entorno virtual de Python

Desde la carpeta raíz del proyecto, ejecutar:

```bash
python3 -m venv .venv
```

Activar el entorno virtual:

```bash
source .venv/bin/activate
```

### 3. Instalar las dependencias

Las principales librerías utilizadas son:

- **chess**: gestión de partidas y movimientos de ajedrez.
- **zstandard**: compresión y descompresión de datos.

Instalarlas con:

```bash
pip install chess zstandard
```

> **Nota:** si se utiliza un archivo `requirements.txt`, las dependencias pueden instalarse con `pip install -r requirements.txt`.

---

## Dependencias y control de versiones

hemos creado `requirements.txt` que contiene una lista con las librerías y su versión exacta ---> con hacer `pip install -r requirements.txt` se conseguirían las mismas librerías con las mismas versiones que hemos usado nosotros.

Tambien hemos instalado **git**, creado el `.gitignore` y creado un repositorio en **github**.

Hemos usado `prueba_transposición.py` para entender FEN y EPD (explicado al completo en [docs/FEN_EPD.md](FEN_EPD.md)) y como los vamos a usar en nuestro proyecto.

Pasamos a descargar los datos desde la base de datos Lichess <https://database.lichess.org>. En nuestro caso vamos a usar un fichero antiguo (Enero de 2013), esto se debe a que el tamaño de ficheros recientes es de decenas de GBs, lo que hace que sea inmanejable para nuestro proyecto. Sin embargo con el fichero 2013-1 conseguimos un tamaño manejable y partidas "rated" por lo que todas tienen ELO.

Los ficheros vienen comprimidos en `.zst`, por lo que para ver los datos desde la terminal instalamos zst (`sudo apt install zstd`). Utilizamos `wget` para descargar el fichero.

El fichero contiene 121.332 partidas en total.

Lo primero que vemos es el formato de cada partida y como están escritos los datos.

## 2. Datos

### 2.1. Origen y selección del dataset

Los datos proceden de la [Lichess Open Database](https://database.lichess.org), una base de datos pública que recoge todas las partidas jugadas en el servidor de ajedrez en línea Lichess, organizadas en un fichero por mes. Hemos utilizado el fichero de partidas puntuables de ajedrez estándar de enero de 2013 (`lichess_db_standard_rated_2013-01.pgn.zst`), que contiene 121.332 partidas.

La elección de este fichero responde a tres motivos. En primer lugar, su tamaño es manejable: los meses recientes contienen decenas de millones de partidas y ocupan decenas de gigabytes, lo que haría inviable el procesamiento en el tiempo disponible. En segundo lugar, se trata de un fichero fijo e inmutable publicado en una URL estable, lo que garantiza la reproducibilidad de los experimentos: cualquier persona que ejecute nuestro script de descarga obtendrá exactamente los mismos datos. Por último, al tratarse de partidas puntuables, todas incluyen la puntuación ELO de ambos jugadores, imprescindible para el análisis por niveles.

### 2.2. Formato de las partidas: PGN

Las partidas se almacenan en formato PGN (Portable Game Notation), el estándar para representar partidas de ajedrez en texto, comprimido con el algoritmo Zstandard (`.zst`). Cada partida consta de dos partes:

- **Cabeceras:** una serie de líneas con la forma `[Clave "Valor"]` que contienen los metadatos de la partida.
- **Movimientos:** la secuencia de jugadas en notación algebraica estándar (SAN), por ejemplo `1. e4 e5 2. Nf3 Nc6 ...`, seguida del resultado.

Un ejemplo real de las cabeceras de una partida del dataset es:

```pgn
[Event "Rated Classical game"]
[Site "https://lichess.org/a9tcp02g"]
[White "Desmond_Wilson"]
[Black "savinka59"]
[Result "1-0"]
[UTCDate "2012.12.31"]
[UTCTime "23:04:12"]
[WhiteElo "1654"]
[BlackElo "1919"]
[WhiteRatingDiff "+19"]
[BlackRatingDiff "-22"]
[ECO "D04"]
[Opening "Queen's Pawn Game: Colle System, Anti-Colle"]
[TimeControl "480+2"]
[Termination "Normal"]
```

### 2.3. Información utilizada

De toda la información disponible, solo utilizamos la que es necesaria para responder a las preguntas de investigación:

| Campo | Uso en el proyecto |
|---|---|
| Movimientos | Construcción del grafo: cada jugada es una arista entre dos posiciones. Base del análisis de popularidad y ramificación. |
| Result | Resultado de la partida (`1-0` ganan blancas, `0-1` ganan negras, `1/2-1/2` tablas). Se acumula en las aristas para estudiar qué aperturas obtienen mejores resultados. |
| WhiteElo, BlackElo | Nivel de los jugadores. Permiten clasificar cada partida en una franja de ELO y construir un grafo por franja para compararlos. |
| ECO, Opening | Código y nombre de la apertura. Se usan para identificar y agrupar las aperturas al presentar los resultados. |
| Termination | Forma en que terminó la partida. Se utiliza para analizar la calidad de los datos. |

El resto de cabeceras (nombres de los jugadores, fecha, enlace, variación de puntuación) no aportan información relevante para nuestros objetivos y se descartan. La cabecera Event y el control de tiempo (`TimeControl`) podrían utilizarse en una ampliación para comparar aperturas según el ritmo de juego, pero quedan fuera del alcance de este trabajo.

### 2.4. Análisis exploratorio y filtrado

Antes de procesar los datos realizamos un análisis exploratorio con herramientas de línea de comandos (`zstdcat`, `grep`, `sort`, `uniq`) para detectar posibles problemas:

- **Resultados:** 62.129 victorias de blancas (51,2 %), 55.221 de negras (45,5 %) y 3.982 tablas (3,3 %). No hay ninguna partida con resultado desconocido (`*`). El bajo porcentaje de tablas es un indicio del nivel medio del dataset, ya que en el ajedrez de alto nivel las tablas son mucho más frecuentes.
- **Forma de terminación:** 83.449 partidas terminaron normalmente (69 %) y 37.883 por agotamiento del tiempo (31 %). No hay partidas abandonadas.
- **ELO:** 78 partidas no tienen ELO de blancas y 140 no tienen ELO de negras (marcado con `?`).

A partir de este análisis aplicamos los siguientes criterios de filtrado:

| Criterio | Decisión | Justificación |
|---|---|---|
| Resultado desconocido (`*`) | Descartar | No permite estudiar los resultados. No aparece en este fichero, pero el filtro se mantiene para que el programa funcione con otros meses. |
| ELO desconocido de cualquiera de los jugadores | Descartar | La partida no se puede asignar a ninguna franja. Afecta como máximo a 218 partidas (0,18 %). |
| Derrota por tiempo | Mantener | La pérdida por tiempo ocurre al final de la partida y no afecta a los movimientos de apertura, que son el objeto de estudio. Descartarlas eliminaría casi un tercio del dataset sin justificación. |
| Partidas cortas | Mantener | Simplemente aportan menos aristas al grafo. Se contabilizan en las estadísticas. |

Tras el filtrado, el dataset final consta de `[N]` partidas.

### 2.5. Limitaciones del dataset

En enero de 2013 Lichess era una plataforma con pocos usuarios, por lo que la muestra no es necesariamente representativa del ajedrez en línea actual ni del ajedrez de alto nivel. Las conclusiones deben interpretarse en ese contexto. Una posible ampliación sería repetir el análisis con un mes más reciente para comparar la evolución de las aperturas.

### 2.6. Descarga reproducible de los datos

Para garantizar que cualquier persona pueda reproducir los experimentos con exactamente los mismos datos, la obtención del dataset está automatizada en el script `src/python/download.py`. Este script cumple tres funciones:

- **Descarga desde una fuente fija.** La URL del fichero está definida como una constante en el código. Lichess publica sus ficheros mensuales en direcciones estables y no los modifica una vez publicados, de modo que el script siempre obtiene los mismos datos.
- **Evita descargas innecesarias.** Antes de descargar, el script comprueba si el fichero ya existe en la carpeta `data/raw/`. Si existe, no lo vuelve a descargar, lo que permite ejecutarlo varias veces sin coste.
- **Verifica la integridad del fichero.** Tras la descarga, el script abre el fichero comprimido y lee su primera línea, comprobando que empieza por `[Event`, la cabecera con la que comienza toda partida en formato PGN. Esta comprobación detecta tanto descargas incompletas o corruptas (que provocarían un error al descomprimir) como respuestas erróneas del servidor (que no tendrían formato PGN).

Para la descarga se utiliza el módulo `urllib.request` de la biblioteca estándar de Python, y para la lectura la biblioteca `zstandard`, que permite descomprimir el fichero al vuelo, sin necesidad de guardar en disco la versión descomprimida. Esta misma técnica se emplea después en el preprocesado, lo que reduce el espacio ocupado y simplifica la gestión de los ficheros.

Las rutas se construyen de forma relativa a la ubicación del propio script (mediante `pathlib`), de modo que el programa funciona correctamente independientemente del directorio desde el que se ejecute.

**Uso:**

```bash
python src/python/download.py
```

**Salida esperada:**

```text
Descargando https://database.lichess.org/standard/lichess_db_standard_rated_2013-01.pgn.zst ...
Descarga completada.
Verificación OK. Primera línea: [Event "Rated Classical game"]
```

En ejecuciones posteriores, el script indica que el fichero ya existe y se limita a verificarlo.

**Commit de lo que llevamos hasta ahora.**

## 3. Modelado del problema como grafo

### 3.1. Lectura de las partidas

Para interpretar las partidas utilizamos la biblioteca de Python **chess** (`python-chess`), que implementa todas las reglas del ajedrez: legalidad de los movimientos, enroques, capturas al paso, promociones, etc. Esto nos permite reconstruir la posición del tablero tras cada jugada sin tener que programar un motor de reglas, una tarea compleja y ajena a los objetivos de la asignatura. Por este motivo, la conversión de partidas a posiciones se realiza en la fase de preprocesado en Python, mientras que la construcción del grafo y los algoritmos se implementan en C++.

Las partidas se leen una a una mediante la función `chess.pgn.read_game`, que procesa el fichero de forma secuencial. Así no es necesario cargar en memoria las más de 120.000 partidas a la vez. Para cada partida se recorren sus jugadas en orden y, por cada una, se obtienen tres datos:

1. La posición de origen, antes de realizar la jugada.
2. La jugada en notación algebraica estándar (SAN). Debe obtenerse antes de ejecutar el movimiento, porque su notación depende de la pieza que ocupa la casilla de origen.
3. La posición de destino, tras realizar la jugada.

### 3.2. Definición del grafo

A partir de lo anterior, el problema se modela como un grafo dirigido y ponderado:

- **Vértices:** cada posición distinta del tablero que aparece en el dataset.
- **Aristas:** cada jugada que lleva de una posición a otra. El grafo es dirigido porque una jugada transforma una posición en otra en un único sentido.
- **Pesos:** el número de partidas del dataset en las que se ha realizado esa jugada desde esa posición. Además, cada arista almacena cuántas de esas partidas terminaron en victoria de blancas, tablas o victoria de negras.

Con este modelo, cada partida es un camino en el grafo que parte del vértice de la posición inicial, y el dataset completo es la unión de todos esos caminos. Cuando varias partidas comparten una jugada, no se crea una arista nueva, sino que se incrementa el peso de la existente.

### 3.3. Identificación de las posiciones: FEN frente a EPD

Para identificar cada vértice necesitamos una representación textual única de cada posición. El formato estándar es **FEN** (Forsyth-Edwards Notation), que describe una posición en una línea con seis campos:

| Campo | Ejemplo (posición inicial) | Significado |
|---|---|---|
| 1. Piezas | `rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR` | Ubicación de cada pieza, fila a fila |
| 2. Turno | `w` | Bando al que le toca mover |
| 3. Enroques | `KQkq` | Enroques aún disponibles |
| 4. Captura al paso | `-` | Casilla en la que es posible capturar al paso |
| 5. Reloj de 50 jugadas | `0` | Medias jugadas desde la última captura o movimiento de peón |
| 6. Número de jugada | `1` | Contador de jugadas de la partida |

Los cuatro primeros campos determinan completamente la posición (qué hay en el tablero y qué movimientos son legales), mientras que los dos últimos son contadores que dependen del camino seguido para llegar a ella. Si se usara el FEN completo como identificador, una misma posición alcanzada por caminos distintos generaría vértices diferentes.

Por ello utilizamos el formato **EPD** (Extended Position Description), que contiene únicamente los cuatro primeros campos.

### 3.4. Transposiciones: por qué un grafo y no un árbol

Una transposición se produce cuando dos secuencias de jugadas distintas conducen a la misma posición. Lo comprobamos experimentalmente con estas dos secuencias:

- **Secuencia A:** `1. d4 d5 2. Nf3`
- **Secuencia B:** `1. Nf3 d5 2. d4`

Ambas producen exactamente la misma disposición de piezas, pero sus FEN difieren en el campo 5: en la secuencia A la última jugada es de caballo y el contador vale 1, mientras que en la B es de peón y el contador se reinicia a 0. En cambio, sus EPD son idénticos, por lo que en nuestro grafo ambas secuencias llegan al mismo vértice.

Esta es la razón por la que el modelo adecuado es un grafo y no un árbol: en un árbol, cada posición tendría un único camino desde la raíz, y las transposiciones aparecerían como nodos duplicados. En nuestro grafo, los vértices con más de una arista entrante (grado de entrada mayor que 1) corresponden precisamente a transposiciones, lo que nos permite estudiarlas de forma directa.

### 3.5. Profundidad del análisis

Limitamos el análisis a las 12 primeras medias jugadas (6 movimientos de cada bando) de cada partida, por dos motivos:

- **Objetivo del estudio:** el proyecto se centra en las aperturas, y las primeras jugadas son las que definen la apertura y sus variantes principales.
- **Tamaño del grafo:** el número de posiciones distintas crece muy rápidamente con la profundidad. Pasadas las primeras jugadas, casi cada partida genera posiciones únicas que no comparte con ninguna otra, lo que aumentaría el tamaño del grafo sin aportar información sobre patrones comunes.

La profundidad está definida como un parámetro del programa (`MAX_PLY`), por lo que puede modificarse fácilmente para estudiar su efecto en experimentos posteriores.

## 4. Validación con un grafo de prueba

Antes de ejecutar los algoritmos sobre el dataset real, que contiene cientos de miles de nodos y cuyos resultados no se pueden comprobar manualmente, construimos un grafo de prueba de pequeño tamaño cuyos resultados conocemos de antemano. Si la implementación en C++ produce sobre este grafo los mismos resultados que el cálculo manual, tenemos una garantía razonable de que funciona correctamente.

El grafo de prueba (`tests/mini_nodes.csv` y `tests/mini_edges.csv`) sigue exactamente el mismo formato que los ficheros generados por el preprocesado y representa 10 partidas ficticias con tres primeras jugadas distintas (`d4`, `Nf3` y `e4`). Consta de 9 nodos y 9 aristas y se diseñó para incluir deliberadamente los casos relevantes para nuestro análisis:

- Una transposición: las secuencias `d4 d5 Nf3` y `Nf3 d5 d4` conducen a la misma posición (nodo 5), que por tanto tiene grado de entrada 2.
- Una bifurcación: tras `e4`, el nodo 6 tiene dos continuaciones (`e5` y `c5`).
- Conservación del flujo: el número de partidas que entra en cada nodo coincide con la suma de las que salen por sus aristas (por ejemplo, al nodo 6 llegan 5 partidas y salen `3 + 2`).

![Grafo de prueba y simulación del recorrido BFS](Photo%20from%202026-12-19%2010-14-17.557199.jpeg)

Calculamos a mano los resultados esperados, simulando paso a paso el recorrido en anchura (BFS) desde el nodo 0 con la ayuda de una tabla del estado de la cola:

La simulación del BFS pone de manifiesto un aspecto fundamental del recorrido de grafos frente al de árboles: el nodo 5 se descubre dos veces (desde el nodo 3 y desde el nodo 4), pero gracias al control de nodos visitados solo se introduce en la cola la primera vez. Esto garantiza que cada nodo se procese una única vez y que el coste del recorrido sea $O(|V| + |E|)$.

Además, el nivel BFS de cada nodo corresponde a la distancia mínima desde la posición inicial. En los datos reales, una misma posición puede alcanzarse a distintas profundidades (por ejemplo, la secuencia `Nf3 Nf6 Ng1 Ng8` vuelve a la posición inicial tras cuatro medias jugadas), por lo que utilizaremos la coincidencia entre el nivel BFS calculado en C++ y la profundidad mínima (`ply`) calculada en Python como comprobación cruzada entre ambas fases del proyecto.

## Estado del proyecto

- [x] Entorno virtual creado.
- [x] Dependencias instaladas.
- [x] Jerarquía de carpetas preparada.
- [x] Archivo `requirements.txt` creado.
- [x] Git instalado.
- [x] Archivo `.gitignore` creado.
- [x] Repositorio creado en GitHub.
- [x] Dataset de enero de 2013 seleccionado y documentado.
- [x] Formato FEN, EPD y PGN estudiado.
- [x] Script de descarga reproducible creado en `src/python/download.py`.
- [x] Integridad del fichero descargado verificada.
- [x] Modelo de grafo dirigido y ponderado definido.
- [x] Posiciones identificadas mediante EPD.
- [x] Transposiciones y comportamiento frente a un árbol estudiados.
- [x] Profundidad de análisis limitada a 12 medios movimientos (`MAX_PLY`).
- [x] Grafo de prueba creado con nodos y aristas ficticios.
- [x] Resultados esperados calculados manualmente.
- [x] Recorrido BFS simulado y documentado.