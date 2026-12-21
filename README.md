# Análisis de aperturas de ajedrez mediante grafos

Proyecto de la asignatura Algoritmos y Estructuras de Datos I (Universidad de Murcia, curso 26/27), actividad del tema 4.

## 1. Descripción

Estudiamos cómo evolucionan las partidas de ajedrez desde la posición inicial, a partir de partidas reales de Lichess. Las primeras jugadas de todas las partidas se representan como un **grafo dirigido y ponderado**, y sobre él se aplican algoritmos de grafos implementados en **C++**: recorrido en anchura (BFS), recorrido en profundidad (DFS), grados de los nodos, detección de ciclos y el algoritmo de Dijkstra para encontrar las secuencias de jugadas más probables.

Reparto entre lenguajes:

- **Python**: descarga y preprocesado de las partidas (generación del grafo en CSV), validación de los datos, gráficas y un explorador web para recorrer los resultados.
- **C++**: núcleo del proyecto. Carga el grafo y ejecuta los algoritmos.

## 2. Datos

Fichero de partidas puntuables de Lichess de enero de 2013 (`lichess_db_standard_rated_2013-01.pgn.zst`, 121.332 partidas), descargado de la Lichess Open Database. Se descartan las partidas sin ELO de alguno de los jugadores, con resultado no válido, con errores de lectura o sin jugadas.

## 3. Modelo del grafo

- **Nodos:** posiciones distintas del tablero, identificadas por su EPD (el FEN sin los contadores de jugadas), para que las transposiciones lleguen al mismo nodo. El nodo 0 es la posición inicial.
- **Aristas:** jugadas (en notación SAN) que llevan de una posición a otra.
- **Peso:** número de partidas que realizan esa jugada desde esa posición. Cada arista guarda además cuántas de esas partidas ganaron blancas, cuántas acabaron en tablas y cuántas ganaron negras. Una partida que repite posiciones cuenta una sola vez en cada arista.
- **Profundidad:** las 12 primeras medias jugadas de cada partida.
- **Franjas de ELO** (media de los dos jugadores), definidas por los terciles del dataset para que cada una tenga un tercio de las partidas: `bajo` < 1518, `medio` 1518–1672, `alto` ≥ 1673. Se genera un grafo por franja más el grafo `total`.

## 4. Estructura del proyecto

```
ajedrez-grafos/
├── src/python/
│   ├── download.py                 descarga y verifica el dataset
│   ├── procesaPartidas.py          PGN -> nodes.csv y edges_<franja>.csv
│   ├── validarCSV.py               validación de los CSV generados
│   ├── validarResultado.py         coherencia de los resultados de las aristas
│   ├── informeEstadistico.py       informe general del grafo total
│   ├── movimientosFrecuentes.py    jugadas más frecuentes
│   ├── porcentajesTransiciones.py  resultados de las jugadas más frecuentes
│   ├── graficosEstadisticos.py     gráficas en results/graficos/
│   ├── graficasResultados.py       gráficas de los experimentos y tabla resumen
│   ├── visualizarGrafo.py          subgrafo de aperturas y transposiciones (imágenes e interactivo)
│   └── explorador.py               explorador web de aperturas (results/explorador.html)
├── src/cpp/
│   ├── grafo.h / grafo.cpp         grafo con listas de adyacencia y lectura de CSV
│   ├── algoritmos.h / .cpp         grados, BFS por niveles, DFS con colores, Dijkstra y voraz
│   └── main.cpp                    programa principal
├── test/                           grafos de prueba con resultados conocidos
├── data/aperturas.txt              aperturas conocidas para Dijkstra y el explorador
├── data/raw/                       dataset descargado (no se incluye en Git)
├── data/processed/                 CSV generados (no se incluyen en Git)
├── results/                        resultados de los algoritmos, gráficas y explorador web
├── docs/                           documentación y uso de la IA
├── ejecutar_pruebas.py             pruebas automáticas del programa C++
└── makefile
```

## 5. Formato de los ficheros intermedios

`data/processed/nodes.csv` (común a todas las franjas):
```
id,ply,epd,secuencia
```
`ply` es la profundidad mínima a la que aparece la posición en alguna partida, y `secuencia` las jugadas de esa partida hasta llegar a ella.

`data/processed/edges_<franja>.csv` (`total`, `bajo`, `medio`, `alto`):
```
origen,destino,san,partidas,blancas,tablas,negras
```
Las aristas están ordenadas por `(origen, destino, san)`, así que cada ejecución produce exactamente los mismos ficheros.

## 6. Ejecución

Requisitos: Python 3.10 o superior y `g++` con soporte de C++17.

```bash
# 1. Entorno de Python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Datos
python src/python/download.py
python src/python/procesaPartidas.py           # unos minutos; --max-games 1000 para una prueba rápida
python src/python/validarCSV.py

# 3. Programa en C++
make
python ejecutar_pruebas.py                     # pruebas con los grafos de test/
for f in total bajo medio alto; do
  ./bin/grafo data/processed/nodes.csv data/processed/edges_$f.csv $f data/aperturas.txt | tee results/salida_$f.txt
done

# 4. Informes y gráficas
python src/python/validarResultado.py
python src/python/informeEstadistico.py
python src/python/movimientosFrecuentes.py
python src/python/porcentajesTransiciones.py
python src/python/graficosEstadisticos.py
python src/python/graficasResultados.py
python src/python/visualizarGrafo.py
python src/python/explorador.py
```

El programa en C++ recibe el fichero de nodos, el de aristas, una etiqueta y, opcionalmente, una lista de aperturas (`data/aperturas.txt`, una por línea con el formato `Nombre;jugadas`). Escribe `results/grados_<etiqueta>.csv`, `results/bfs_<etiqueta>.csv` y `results/dijkstra_<etiqueta>.csv`, y muestra por pantalla las transposiciones, el BFS por niveles, la comprobación frente al `ply` de Python, los ciclos y la comparación entre el camino más probable (Dijkstra) y el algoritmo voraz.

## 7. Explorar los resultados

Abre en el navegador (no requiere conexión ni instalar nada):

- **`results/explorador.html`**: explorador de aperturas. Muestra un tablero con la posición actual y las jugadas siguientes con sus partidas y resultados; al pulsar una jugada se recorre esa arista del grafo. Permite cambiar de franja de ELO, avisa de las transposiciones y muestra la probabilidad del orden de jugadas recorrido.
- **`results/graficos/grafo_interactivo.html`**: el subgrafo de las jugadas más populares, con zoom y arrastre.
- **`results/graficos/`**: las gráficas de los experimentos, incluidas en la memoria.

```bash
xdg-open results/explorador.html
```

## 8. Validación

- `test/` contiene un grafo de 9 nodos con una transposición cuyos resultados se calcularon a mano, y una variante con un ciclo. `ejecutar_pruebas.py` comprueba que el programa los reproduce.
- `validarCSV.py` comprueba los ids, el nodo inicial, que no haya comas ni comillas en los campos, que blancas + tablas + negras = partidas, el orden de las aristas y la coherencia del número de partidas entre franjas.
- El nivel BFS de cada nodo se compara con el `ply` calculado en Python. El BFS da la distancia mínima en el grafo, que puede combinar trozos de partidas distintas, así que en el grafo total siempre se cumple nivel ≤ ply. Los nodos con nivel < ply corresponden a "atajos" por transposición (por ejemplo, `d4 c6 c4 c5` frente a `d4 c5 c4`).

## 9. Uso de la IA

El uso de herramientas de IA generativa durante el proyecto está documentado en `docs/uso_ia.md`.
