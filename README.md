# Proyecto de análisis de grafos de ajedrez

## 1. Descripción

Este proyecto analiza partidas de ajedrez mediante teoría de grafos. Se utiliza un conjunto de partidas de Lichess para construir un grafo dirigido y ponderado que representa las posiciones y los movimientos realizados.

El procesamiento de las partidas se realiza con Python y el análisis del grafo se complementa con programas desarrollados en C++.

## 2. Datos utilizados

Se utiliza el archivo de partidas de ajedrez de Lichess correspondiente a enero de 2013:

`lichess_db_standard_rated_2013-01.pgn.zst`

El archivo contiene 121.332 partidas.

## 3. Modelo del grafo

El grafo es dirigido y ponderado:

- **Nodos:** representan posiciones únicas de ajedrez, identificadas mediante EPD.
- **Aristas:** representan movimientos que llevan de una posición a otra.
- **Peso:** indica cuántas partidas contienen esa transición.
- **Resultados:** cada arista registra victorias blancas, tablas y victorias negras.

Para limitar el tamaño del análisis se procesan los primeros 12 medios movimientos de cada partida.

## 4. Procesamiento con Python

El programa `procesaPartidas.py` procesa el archivo PGN comprimido y genera:

- `data/processed/nodes.csv`
- `data/processed/edges.csv`

También se han desarrollado programas para validar los datos, analizar discrepancias entre niveles, detectar transposiciones y estudiar los movimientos más frecuentes.

## 5. Resultados principales

El procesamiento generó:

- 436.169 nodos.
- 469.418 aristas.
- 29.091 nodos con más de una posición de origen distinta.
- 288 nodos con discrepancias entre el nivel BFS y el nivel registrado durante el procesamiento.

La validación de los resultados de las aristas no detectó errores.

## 6. Análisis estadístico

Se han estudiado las transiciones más frecuentes, los grados de salida de los nodos y los porcentajes de resultados asociados a los movimientos.

Los gráficos generados se guardan en:

`results/graficos/`

Incluyen:

- `top10_transiciones.png`
- `porcentajes_resultados.png`
- `distribucion_nodos.png`

Los porcentajes describen los resultados observados en las partidas que contienen cada transición; no demuestran que un movimiento sea la causa de ganar o perder.

## 7. Ejecución

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

Procesar las partidas:

```bash
python src/python/procesaPartidas.py
```

Ejecutar los análisis estadísticos:

```bash
python src/python/validarCSV.py
python src/python/analizarDiscrepancias.py
python src/python/resumenDiscrepancias.py
python src/python/analizarTransposiciones.py
python src/python/validarResultado.py
python src/python/informeEstadistico.py
python src/python/topMovimientos.py
python src/python/movimientosFrecuentes.py
python src/python/porcentajesTransiciones.py
python src/python/graficosEstadisticos.py
```

## 8. Integración con C++

El programa en C++ carga los archivos CSV generados por Python y realiza análisis adicionales del grafo, como el cálculo de grados de entrada y salida, la búsqueda en anchura (BFS) y la detección de ciclos.

## 9. Conclusión

El proyecto permite representar y analizar partidas de ajedrez mediante un grafo dirigido y ponderado. El uso conjunto de Python y C++ facilita el procesamiento de los datos y el estudio de las propiedades estructurales del grafo.