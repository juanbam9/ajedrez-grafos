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