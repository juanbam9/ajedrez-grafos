---
title: "Análisis de aperturas de ajedrez mediante teoría de grafos"
subtitle: "Algoritmos y Estructuras de Datos I · Actividad del tema 4: Grafos"
author:
  - "Juan Bautista Martínez García"
  - "Pedro Zamora Abellán"
date: "Grado en Ingeniería Informática · Universidad de Murcia · Curso 2026/27 · Diciembre de 2026"
---

**Repositorio:** https://github.com/juanbam9/ajedrez-grafos

## Índice

1. Introducción
2. Objetivos y preguntas de investigación
3. Datos
4. Modelado del problema como grafo
5. Organización del proyecto y reproducibilidad
6. Implementación en C++
7. Validación
8. Diseño de los experimentos
9. Resultados
10. Conclusiones
11. Limitaciones y trabajo futuro
12. Uso de la IA
13. Aportación de cada miembro

---

## 1. Introducción

Toda partida de ajedrez empieza en la misma posición, y en cada jugada los jugadores eligen entre varias continuaciones. Las primeras jugadas, la **apertura**, se han estudiado durante siglos, y existe una amplia "teoría" sobre qué líneas son mejores. Este trabajo estudia cómo juegan realmente las aperturas los jugadores de una plataforma en línea, y si su comportamiento cambia con el nivel.

El conjunto de aperturas se presta de forma natural a ser modelado como un **grafo dirigido**: cada posición del tablero es un vértice y cada jugada es una arista que lleva de una posición a otra. Sobre este grafo, construido a partir de 121.114 partidas reales, aplicamos algoritmos vistos en la asignatura (recorrido en anchura, recorrido en profundidad con detección de ciclos, cálculo de grados y el algoritmo de Dijkstra) para medir la popularidad, la diversidad y la convergencia de las aperturas.

El proyecto no programa un jugador de ajedrez: **analiza cómo juegan las personas** a partir de sus partidas.

## 2. Objetivos y preguntas de investigación

El objetivo general es estudiar la estructura del grafo de aperturas construido a partir de partidas reales y responder a cuatro preguntas:

1. **Popularidad:** ¿qué jugadas y aperturas se juegan más?
2. **Ramificación:** ¿cuántas alternativas reales se juegan en cada posición y cómo evoluciona la variedad de posiciones según avanza la partida?
3. **Resultados:** ¿obtienen las aperturas resultados distintos?
4. **Nivel:** ¿cambian las aperturas, su variedad y su estructura según el nivel (ELO) de los jugadores?

Además, buscamos **la secuencia de jugadas más probable** para llegar a cada posición, y comprobamos si coincide con la que se obtiene eligiendo siempre la jugada más popular.

Para responder a la cuarta pregunta construimos un grafo por cada franja de nivel y les aplicamos **los mismos algoritmos**, de forma que las diferencias se deban a los datos y no al método.

## 3. Datos

### 3.1. Origen y selección

Los datos proceden de la **Lichess Open Database** (https://database.lichess.org), que publica todas las partidas jugadas en el servidor Lichess en un fichero por mes. Utilizamos el fichero de partidas puntuables de **enero de 2013** (`lichess_db_standard_rated_2013-01.pgn.zst`, 121.332 partidas), por tres motivos:

- **Tamaño manejable:** los meses recientes contienen decenas de millones de partidas y ocupan decenas de gigabytes.
- **Reproducibilidad:** es un fichero fijo publicado en una URL estable. El script `download.py` lo descarga y verifica, de modo que cualquiera obtiene exactamente los mismos datos.
- **Partidas puntuables:** todas incluyen el ELO de ambos jugadores.

### 3.2. Formato

Las partidas están en formato **PGN** (*Portable Game Notation*), comprimido con Zstandard. Cada partida tiene unas cabeceras `[Clave "Valor"]` y la secuencia de jugadas en notación algebraica estándar (SAN). De las cabeceras utilizamos `Result` (resultado), `WhiteElo` y `BlackElo` (nivel). El resto (nombres, fechas, enlaces) no aporta información para nuestros objetivos. El fichero se lee descomprimiéndolo al vuelo, sin guardar en disco la versión descomprimida.

### 3.3. Análisis exploratorio y filtrado

Antes de procesar los datos los exploramos con herramientas de línea de comandos (`zstdcat`, `grep`, `sort`, `uniq`):

- **Resultados:** 62.129 victorias de blancas (51,2 %), 55.221 de negras (45,5 %) y 3.982 tablas (3,3 %). Ninguna partida tiene resultado desconocido.
- **Terminación:** el 69 % terminó con normalidad y el 31 % por tiempo. No hay partidas abandonadas.
- **ELO:** 218 partidas no tienen el ELO de alguno de los jugadores.

| Criterio | Decisión | Justificación |
|---|---|---|
| ELO desconocido | Descartar | No se puede asignar la partida a una franja de nivel (218 partidas, 0,18 %). |
| Resultado desconocido, errores de lectura o partidas sin jugadas | Descartar | Se comprueban por robustez; en este fichero no hay ninguna. |
| Derrota por tiempo | **Mantener** | Ocurre al final de la partida y no afecta a la apertura. Descartarlas eliminaría casi un tercio del dataset. |

Tras el filtrado quedan **121.114 partidas válidas**: 62.009 victorias de blancas, 3.966 tablas y 55.139 victorias de negras.

### 3.4. Franjas de nivel

Cada partida se clasifica según la **media del ELO** de sus dos jugadores. Inicialmente usamos cortes fijos (1500 y 2000), pero la franja alta solo reunía 1.812 partidas (1,5 %), frente a 83.431 de la media: en 2013 muy pocos jugadores de Lichess superaban los 2000 puntos. Con esa diferencia de tamaño la comparación no era válida, ya que el número de posiciones distintas crece con el número de partidas.

Por ello definimos las franjas por **terciles** de la media de ELO, de modo que cada una reúne un tercio de las partidas:

| Franja | ELO medio de la partida | Partidas |
|---|---|---|
| Bajo | < 1518 | 40.397 |
| Medio | 1518 – 1672 | 40.322 |
| Alto | ≥ 1673 | 40.395 |

Las franjas representan, por tanto, el tercio de partidas de menor, intermedio y mayor nivel **de este dataset**, no categorías absolutas de jugadores.

## 4. Modelado del problema como grafo

### 4.1. Definición

El problema se modela como un **grafo dirigido y ponderado** G = (V, E, W):

- **Vértices (V):** cada posición distinta del tablero que aparece en el dataset.
- **Aristas (E):** cada jugada que lleva de una posición a otra. El grafo es dirigido porque una jugada transforma una posición en otra en un solo sentido.
- **Pesos (W):** el número de partidas que realizan esa jugada desde esa posición. Cada arista guarda además cuántas de esas partidas ganaron las blancas, cuántas acabaron en tablas y cuántas ganaron las negras.

Con este modelo, **cada partida es un camino** que parte del vértice de la posición inicial (vértice 0), y el dataset es la unión de todos esos caminos. Una partida que repite posiciones cuenta una sola vez en cada arista que recorre, para no inflar los pesos.

### 4.2. Identificación de las posiciones: EPD

Las posiciones se describen con la notación **FEN**, que tiene seis campos: la disposición de las piezas, el turno, los enroques disponibles, la casilla de captura al paso y dos contadores (jugadas desde la última captura o movimiento de peón, y número de jugada). Los dos contadores dependen del camino seguido para llegar a la posición, no de la posición en sí. Como identificador usamos el formato **EPD**, que contiene solo los cuatro primeros campos.

Lo comprobamos experimentalmente con las secuencias `1.d4 d5 2.Nf3` y `1.Nf3 d5 2.d4`: producen la misma posición, pero sus FEN difieren en el quinto campo (1 frente a 0). Sus EPD, en cambio, son idénticos.

### 4.3. Transposiciones: por qué un grafo y no un árbol

Una **transposición** se produce cuando dos órdenes de jugadas distintos llegan a la misma posición, como en el ejemplo anterior. En un árbol cada posición tendría un único camino desde la raíz y las transposiciones aparecerían duplicadas. En nuestro grafo llegan al mismo vértice, que tendrá **grado de entrada mayor que 1**, lo que permite estudiarlas directamente.

### 4.4. Profundidad

Analizamos las **12 primeras medias jugadas** (6 jugadas de cada bando) de cada partida. El objeto de estudio es la apertura, y, como muestran los resultados (apartado 9.2), a partir de esa profundidad casi todas las partidas siguen caminos únicos. La profundidad es un parámetro del preprocesado (`--max-ply`).

## 5. Organización del proyecto y reproducibilidad

El trabajo se divide entre dos lenguajes:

- **Python** descarga los datos, interpreta las partidas con la biblioteca `python-chess` (que implementa las reglas del ajedrez), construye el grafo y lo exporta a CSV. También valida los ficheros y genera las gráficas.
- **C++** es el núcleo del proyecto: carga el grafo y ejecuta todos los algoritmos.

```
download.py ──► procesaPartidas.py ──► nodes.csv + edges_<franja>.csv ──► validarCSV.py
                                                   │
                                                   ▼
                           bin/grafo (C++): grados, BFS, DFS, Dijkstra
                                                   │
                                                   ▼
                  results/ ──► graficasResultados.py, visualizarGrafo.py ──► gráficas
                           └──► explorador.py ──► explorador web (explorador.html)
```

El preprocesado genera un `nodes.csv` común (identificador, profundidad mínima, EPD y secuencia de jugadas de cada posición) y un fichero de aristas por grafo: `edges_total.csv`, `edges_bajo.csv`, `edges_medio.csv` y `edges_alto.csv`.

**Reproducibilidad.** Para que cualquiera obtenga exactamente los mismos resultados:

- El dataset es un fichero fijo que se descarga con un script.
- Las versiones de las bibliotecas están fijadas en `requirements.txt`.
- **Las aristas se escriben ordenadas.** En una primera versión, el orden de las filas cambiaba entre ejecuciones (Python recorre los conjuntos de cadenas en un orden que varía en cada ejecución). Eso alteraba el orden en que el C++ visitaba los vecinos, así que lo corregimos.
- En C++, la ordenación de nodos usa `stable_sort`, que mantiene el orden de los empates.
- La compilación se hace con `make` y todos los pasos están documentados en el README.

## 6. Implementación en C++

### 6.1. Representación: listas de adyacencia

```cpp
struct Arista { int destino; std::string san; long partidas, blancas, tablas, negras; };
struct Nodo   { int ply; std::string secuencia; };

class Grafo {
public:
    std::vector<Nodo> nodos;
    std::vector<std::vector<Arista>> ady;   // ady[i] = aristas que salen de i
    std::vector<int> gradoEntrada;
};
```

El grafo total tiene 436.169 vértices y 469.418 aristas, apenas 1,08 aristas por vértice. Una **matriz de adyacencia** necesitaría 436.169² ≈ 1,9·10¹¹ casillas (unos 190 GB aunque cada una ocupara un byte), y casi todas estarían vacías. La **lista de adyacencia** ocupa O(|V| + |E|) y permite recorrer los vecinos de un vértice en tiempo proporcional a su grado. Es la representación adecuada para grafos dispersos, como se vio en teoría.

Decisiones de diseño:

- La arista no almacena su origen: lo indica la lista en la que está.
- El vértice no almacena el EPD, que solo sirve en el preprocesado para detectar posiciones repetidas. En C++ los vértices se identifican por un entero.
- Como obtener las aristas entrantes con listas de adyacencia es costoso, y solo necesitamos contarlas, el grado de entrada se precalcula durante la lectura.

### 6.2. Algoritmos

| Algoritmo | Qué calcula | Pregunta | Coste |
|---|---|---|---|
| Lectura de CSV | Construye el grafo | — | O(\|V\| + \|E\|) |
| Grados | Grado de salida (alternativas), grado de entrada (transposiciones), popularidad de cada posición | 1, 2 y 4 | O(\|V\| + \|E\|) + O(\|V\| log \|V\|) para el ranking |
| BFS por niveles | Posiciones, aristas, hojas y ramificación media en cada nivel | 2 y 4 | O(\|V\| + \|E\|) |
| DFS con colores | Arcos de retroceso (ciclos) y reconstrucción de un ciclo | Estructura del grafo | O(\|V\| + \|E\|) |
| Dijkstra (coste −log p) | Camino más probable desde la posición inicial hasta cada posición | Popularidad de las secuencias | O((\|V\| + \|E\|) log \|V\|) |
| Voraz | Secuencia que elige siempre la jugada más popular | Comparación con Dijkstra | O(longitud × grado) |

**BFS por niveles.** Es el recorrido en anchura de teoría, con una cola. En lugar de un vector de visitados se usa un vector `nivel` inicializado a −1: un valor −1 indica que el vértice no se ha visitado, y al visitarlo se guarda su nivel (`nivel[v] + 1`). Para cada nivel se calculan los vértices, las aristas salientes, la **ramificación media** (aristas / vértices) y el número de **hojas**. Contamos las hojas porque un vértice puede no tener continuación por dos motivos distintos: que la partida terminara de verdad o que la cortáramos en la media jugada 12. En el último nivel todos los vértices son hojas por construcción, así que ese nivel se excluye del análisis de ramificación.

**DFS con colores.** Es la detección de ciclos en grafos dirigidos de teoría, con tres estados: no visitado, en proceso y terminado. Una arista hacia un vértice en proceso es un arco de retroceso y cierra un ciclo. Hacen falta tres estados y no dos porque a un vértice terminado se puede volver a llegar sin que haya ciclo, que es justo lo que ocurre en una transposición. Respecto a la versión de clase, el algoritmo no se detiene en el primer ciclo, sino que cuenta todos, y guarda el padre de cada vértice para reconstruir el primer ciclo como secuencia de jugadas.

**Dijkstra: caminos más probables.** La probabilidad de una jugada desde una posición es p(u → v) = partidas que realizan la jugada / partidas que salen de u, y la probabilidad de una secuencia es el producto de las probabilidades de sus jugadas. Dijkstra suma costes y busca el mínimo, así que usamos como coste de cada arista **−log p**:

- −log(p₁·p₂·…·pₖ) = −log p₁ − log p₂ − … − log pₖ: el producto de probabilidades se convierte en una suma de costes.
- Minimizar −log(probabilidad) equivale a maximizar la probabilidad.
- Como p ≤ 1, el coste es siempre ≥ 0, que es la condición que exige Dijkstra.

La implementación sigue el esquema de teoría (distancias provisionales, conjunto de escogidos, relajación `dist[v] + coste < dist[w]` y vector de padres para recuperar el camino). Para seleccionar el nodo de menor distancia usa una **cola de prioridad** en lugar de recorrer todos los vértices: con 436.169 vértices, la versión O(|V|²) requeriría del orden de 2·10¹¹ operaciones, mientras que la versión con montículo, O((|V| + |E|) log |V|), resulta prácticamente inmediata.

Comparamos Dijkstra con un **algoritmo voraz** que, partiendo de la posición inicial, elige en cada paso la jugada más popular. Además, para una lista de aperturas conocidas (`data/aperturas.txt`), el programa compara la probabilidad del orden de jugadas habitual con la del camino más probable hasta la misma posición, lo que permite detectar si los jugadores llegan a ella por transposición.

**Uso del programa:**

```bash
./bin/grafo data/processed/nodes.csv data/processed/edges_total.csv total data/aperturas.txt
```

El cuarto argumento (la lista de aperturas) es opcional.

## 7. Validación

### 7.1. Grafo de prueba

Como el grafo real no se puede comprobar a mano, construimos un **grafo de prueba** de 9 vértices y 9 aristas, con el mismo formato que los datos reales. Representa 10 partidas ficticias e incluye a propósito una transposición (`d4 d5 Nf3` y `Nf3 d5 d4`), una bifurcación y la conservación del número de partidas en cada vértice. Calculamos los resultados esperados a mano, simulando el BFS paso a paso:

![Grafo de prueba y simulación del recorrido BFS](Photo%20from%202026-12-19%2010-14-17.557199.jpeg)

| Propiedad | Esperado y obtenido |
|---|---|
| Vértices y aristas | 9 y 9 |
| Vértices por nivel (BFS) | 1, 3, 4 y 1 |
| Ramificación media por nivel | 3; 1,33; 0,5 y 0 |
| Hojas por nivel | 0, 0, 2 y 1 |
| Transposiciones | 1 (vértice 5) |
| Ciclos | 0 (es un DAG) |

El programa reprodujo todos los valores. Gracias a este grafo detectamos dos errores en el BFS que compilaban sin avisos (una condición de visitado incorrecta y el uso de `nivel[v]++`, que modifica el nivel del vértice actual, en lugar de `nivel[v] + 1`). Para el DFS añadimos una variante con un ciclo artificial, porque un programa que respondiera siempre "es un DAG" pasaría la prueba sin ciclos. El programa detectó el ciclo y lo reconstruyó correctamente. Para Dijkstra calculamos a mano que el camino más probable hasta la transposición del vértice 5 es `d4 d5 Nf3` (30 %) y no `Nf3 d5 d4` (20 %), y que el voraz (`e4 e5`) se queda sin continuación en el nivel 3. El programa obtiene exactamente esos valores. Las pruebas del grafo normal y del grafo con ciclo están automatizadas en `ejecutar_pruebas.py`.

### 7.2. Validación de los datos

`validarCSV.py` comprueba que los identificadores son consecutivos, que el vértice 0 es la posición inicial, que ningún campo contiene comas ni comillas (el lector de C++ no las admite), que en cada arista se cumple victorias + tablas + derrotas = partidas, que las aristas están ordenadas y que las partidas que salen de la posición inicial coinciden con las partidas válidas de cada franja. Todas las comprobaciones se superan con los datos reales.

### 7.3. Comprobación cruzada entre Python y C++

Python calcula para cada posición la **profundidad mínima** (`ply`) a la que aparece en alguna partida, y el BFS en C++ calcula su **distancia mínima** desde la posición inicial. Al principio esperábamos que coincidieran siempre, pero en el grafo total no coinciden en **288 posiciones**. La razón es que un camino del grafo puede combinar trozos de partidas distintas. Por ejemplo, en `d4 c6 c4 c5` las negras llevan el peón a c5 en dos jugadas, mientras que otra partida llega a esa misma posición jugando `c5` directamente. Desde ahí, el grafo alcanza las posiciones siguientes antes que cualquier partida real.

La propiedad correcta es, por tanto, **nivel BFS ≤ ply**, y se cumple en todos los vértices: hay 435.881 iguales, 288 menores y **ninguno mayor**. En los 288 casos la diferencia es de 2 o 4 medias jugadas, siempre par, porque en la posición tiene que tocar mover al mismo bando. Estas posiciones reflejan partidas que "pierden tiempos" en la apertura.

## 8. Diseño de los experimentos

Aplicamos **los mismos algoritmos** (grados, BFS por niveles, DFS y Dijkstra) a **cuatro grafos**: el total y los de las tres franjas de nivel. Las tres franjas tienen el mismo número de partidas (unas 40.400), así que sus métricas son directamente comparables. Además, en el grafo total contrastamos los resultados de dos algoritmos distintos en dos ocasiones: la profundidad calculada al recorrer las partidas en Python frente al BFS en C++, y el algoritmo voraz frente a Dijkstra.

## 9. Resultados

### 9.1. Resumen por grafo

| Grafo | Partidas | Vértices | Aristas | Transposiciones | % transp. | Ciclos |
|---|---|---|---|---|---|---|
| Total | 121.114 | 436.169 | 469.418 | 29.091 | 6,67 % | 20 |
| Bajo | 40.397 | 200.092 | 210.141 | 9.057 | 4,53 % | 8 |
| Medio | 40.322 | 174.922 | 186.139 | 10.099 | 5,77 % | 5 |
| Alto | 40.395 | 141.200 | 152.977 | 10.502 | 7,44 % | 5 |

### 9.2. Crecimiento y ramificación (BFS)

![Posiciones distintas por nivel del BFS](../results/graficos/1_posiciones_por_nivel.png)

En el grafo total, el número de posiciones distintas pasa de 20 tras la primera jugada a 285 en el nivel 2, 5.428 en el 4 y 93.491 en el 12. El crecimiento, muy rápido al principio, se frena con la profundidad. En el nivel 12 hay 93.491 posiciones distintas para 121.114 partidas: **el 77 % de las partidas ya siguen un camino único tras 6 jugadas de cada bando**.

En los tres grafos de nivel, con el mismo número de partidas, **la franja baja genera más posiciones en todos los niveles**, y la alta, menos. La franja alta tiene un 29 % menos de vértices que la baja.

![Ramificación media por nivel](../results/graficos/2_ramificacion_por_nivel.png)

La ramificación media cae de 20 alternativas en la posición inicial a unas 1,1 en el nivel 11. A partir de la jugada 8–10, cada posición tiene en la práctica una sola continuación, lo que justifica limitar el análisis a 12 medias jugadas.

Al comparar las franjas, las curvas **se cruzan**. En los primeros niveles (0–3), la franja alta tiene menos alternativas por posición (10,9 en el nivel 1, frente a 12,8 en la baja): sus jugadores se concentran en las líneas establecidas. A partir del nivel 5 la situación se invierte, y la franja alta tiene una ramificación mayor que la baja. Los jugadores de más nivel comparten secuencias de apertura más largas y se separan más tarde, de modo que sus posiciones profundas siguen siendo comunes a varias partidas. Las partidas de nivel bajo se vuelven únicas antes.

### 9.3. Distribución de grados

![Distribución del grado de salida](../results/graficos/3_distribucion_grados.png)

En escala log-log, la distribución del grado de salida es aproximadamente una recta: se trata de una distribución de **cola larga**. La gran mayoría de las posiciones tienen una sola continuación, y unas pocas posiciones "centrales" concentran muchas alternativas. Las de mayor grado en el grafo total son `1.e4 b6` (30 continuaciones distintas), `1.e4 e6 2.d4` (29), `1.e4 e5` (29) y `1.e4 e6` (28). Es un patrón habitual en redes reales.

### 9.4. Popularidad y nivel

![Primera jugada según la franja de nivel](../results/graficos/4_primeras_jugadas.png)

`1.e4` es la primera jugada dominante en todas las franjas (59,8 % en total), aunque pierde peso en la alta (56,5 %). `1.d4` crece claramente con el nivel (20,3 % → 22,9 % → 28,7 %), igual que `1.c4` y `1.Nf3`. En cambio, `1.e3`, una jugada más pasiva y típica de principiantes, baja del 5,7 % al 2,0 %. La franja alta además solo utiliza 18 de las 20 primeras jugadas posibles.

### 9.5. Resultados de las aperturas

![Resultados de las aperturas más jugadas](../results/graficos/5_resultados_aperturas.png)

Entre las diez aperturas de dos medias jugadas más frecuentes, la **Defensa Siciliana** (`1.e4 c5`, 11.457 partidas) es la que mejor resultado da a las negras: las blancas solo ganan el 45 % de esas partidas. Le siguen `1.d4 Nf6` (46 %) y `1.e4 c6` (47 %). En el extremo contrario, en `1.d4 e6` las blancas ganan el 56 % y en `1.d4 d5`, el 55 %. Estos porcentajes describen lo observado en las partidas: son una **correlación** y no demuestran que la apertura cause el resultado, que depende también del nivel de los jugadores y del resto de la partida.

Por franjas, al subir el nivel aumentan las tablas (2,7 % → 3,2 % → 3,9 %) y se reduce la ventaja de las blancas (52,1 % → 51,5 % → 50,0 % de victorias).

### 9.6. Visualización del esqueleto del grafo

![Subgrafo de las jugadas con al menos 2.000 partidas](../results/graficos/6_subgrafo_aperturas.png)

El grafo completo no se puede representar, así que dibujamos su "esqueleto": las jugadas realizadas en al menos 2.000 partidas, hasta la cuarta media jugada y siempre conectadas con la posición inicial (script `visualizarGrafo.py`). El tamaño de cada vértice indica las partidas que llegan a la posición, el grosor de cada arista las partidas que realizan la jugada y el color el porcentaje de victorias de las blancas (azul si las favorece, naranja si favorece a las negras).

El dibujo muestra cómo se concentran las partidas en unas pocas líneas: `1.e4` y `1.d4` acumulan casi todo el flujo, y `1.e4 e5 2.Nf3 Nc6` es la línea principal. Los colores resumen los resultados del apartado 9.5: la Defensa Siciliana (`1...c5`) favorece a las negras, igual que la primera jugada `1.e3`, mientras que la Defensa Escandinava (`1.e4 d5 2.exd5 Qxd5`) es la línea más favorable a las blancas.

Este dibujo parece un árbol, pero es un efecto del filtro: en una transposición, uno de los caminos suele ser mucho más jugado que el otro, y el camino minoritario no supera el umbral de 2.000 partidas. Para mostrar la estructura de grafo, la siguiente figura selecciona las seis transposiciones más jugadas (posiciones a las que se llega por al menos dos caminos de 100 partidas o más) y dibuja todos los caminos que llevan a ellas:

![Las seis transposiciones más jugadas y todos sus caminos](../results/graficos/7_transposiciones.png)

Cada transposición forma un "rombo": dos caminos que se separan desde una misma posición y se vuelven a juntar, algo que un árbol no puede representar. Todas son transposiciones clásicas de la teoría:

| Posición | Caminos | Partidas |
|---|---|---|
| `1.e4 e5 2.Nf3 Nc6` | `1.e4 e5 2.Nf3 Nc6` y `1.e4 Nc6 2.Nf3 e5` | 11.374 |
| `1.e4 e5 2.Nf3 d6` (Defensa Philidor) | `1.e4 e5 2.Nf3 d6` y `1.e4 d6 2.Nf3 e5` | 4.452 |
| `1.e4 e5 2.Nf3 Nc6 3.Bc4` (Apertura Italiana) | `… 2.Nf3 Nc6 3.Bc4` y `… 2.Bc4 Nc6 3.Nf3` | 4.135 |
| `1.e4 e6 2.d4` (Defensa Francesa) | `1.e4 e6 2.d4` y `1.d4 e6 2.e4` | 3.701 |
| `1.d4 d5 2.Nf3` | `1.d4 d5 2.Nf3` y `1.Nf3 d5 2.d4` | 2.798 |
| `1.d4 d5 2.e3` | `1.d4 d5 2.e3` y `1.e3 d5 2.d4` | 2.198 |

La quinta es precisamente la transposición que utilizamos en el grafo de prueba (apartado 7.1), que en los datos reales reúne 2.798 partidas. El repositorio incluye además una versión interactiva (`results/graficos/grafo_interactivo.html`) con las jugadas de al menos 1.000 partidas hasta la sexta media jugada, en la que pueden explorarse las secuencias y los resultados de cada posición.

Por último, `explorador.py` genera un **explorador web** (`results/explorador.html`) que permite recorrer el grafo jugada a jugada sobre un tablero: cada posición es un vértice y cada jugada de la tabla una arista que se recorre al pulsarla. Para cada posición muestra las partidas que llegan a ella, los resultados y las jugadas siguientes en la franja de nivel elegida, avisa cuando la posición es una transposición (con enlaces a cada camino) e indica la probabilidad del orden de jugadas recorrido, la misma medida que utiliza Dijkstra. La página solo presenta los datos del grafo; todos los cálculos del análisis se realizan en C++.

### 9.7. Caminos más probables: Dijkstra frente al algoritmo voraz

| Nivel | Voraz (jugada más popular) | Prob. | Dijkstra (camino más probable) | Prob. |
|---|---|---|---|---|
| 1–5 | `1.e4 e5 2.Nf3 Nc6 3.Bc4` | 59,75 % → 3,10 % | Coincide | — |
| 6 | `… 3.Bc4 Nf6` | 0,91 % | `… 3.d4 exd4` (Escocesa) | 1,08 % |
| 7 | `… 3.Bc4 Nf6 4.Ng5` | 0,32 % | `… 3.d4 exd4 4.Nxd4` | 0,78 % |
| 8 | `… 4.Ng5 d5` | 0,25 % | `1.e4 c5 2.Nf3 d6 3.d4 cxd4 4.Nxd4 Nf6` | 0,35 % |
| 10 | `… 4.Ng5 d5 5.exd5 Nxd5` | 0,13 % | `… 5.Nc3 a6` (Siciliana Najdorf) | 0,19 % |
| 12 | `… 5.exd5 Nxd5 6.Nxf7 Kxf7` (Fegatello) | 0,04 % | `1.e4 e5 2.Nf3 Nc6 3.Bb5 a6 4.Ba4 Nf6 5.O-O Be7 6.Re1 b5` (Española Cerrada) | 0,06 % |

Hasta la quinta media jugada, elegir siempre la jugada más popular coincide con el camino más probable. En la sexta se separan, y el motivo ilustra bien por qué un algoritmo voraz no es óptimo. Tras `3.Bc4`, las negras reparten sus respuestas entre varias jugadas, así que incluso la más popular (`3...Nf6`) solo conserva un 0,91 % de las partidas. `3.d4` es menos popular que `3.Bc4`, pero su respuesta `3...exd4` es casi obligada, y por eso la Escocesa mantiene más probabilidad (1,08 %). El voraz solo mira un paso y no puede anticiparlo; Dijkstra sí.

A mayor profundidad, Dijkstra encuentra las líneas principales de la teoría: la Siciliana Najdorf, a pesar de que empieza con `1...c5`, menos popular que `1...e5`, y la Española Cerrada. El voraz, en cambio, desemboca en el ataque Fegatello (`4.Ng5` y `6.Nxf7`), una línea agresiva muy propia de partidas entre aficionados. La diferencia llega a ser de más del doble (0,78 % frente a 0,32 % en la séptima media jugada), y en la duodécima el camino de Dijkstra sigue siendo un 50 % más probable que el del voraz.

En las diez aperturas conocidas analizadas (Najdorf, Dragón, Española, Italiana, Philidor, Francesa, Caro-Kann, Escandinava, Gambito de Dama e India de Rey), el orden de jugadas habitual coincide con el camino más probable: en este dataset, los jugadores llegan a ellas por su orden estándar y no por transposición. Las más probables son el Gambito de Dama (4,66 %), la Defensa Philidor (3,58 %) y la Escandinava (2,51 %).

**Por franjas de nivel.** Aplicando los mismos algoritmos a los tres grafos de nivel, el camino más probable cambia con el nivel de los jugadores:

| Franja | Primera divergencia con el voraz | Camino más probable a mayor profundidad |
|---|---|---|
| Bajo | Media jugada 7: Escocesa (0,74 % frente a 0,38 %) | Desde la media jugada 10 vuelve a la línea del voraz (`4.Ng5 d5 5.exd5 Nxd5`) y termina en el ataque Fegatello (`6.Nxf7 Kxf7`) |
| Medio | Media jugada 6: Escocesa (1,15 % frente a 1,02 %) | Najdorf (nivel 10) y Fegatello (nivel 12) |
| Alto | Media jugada 6: Siciliana abierta, `1.e4 c5 2.Nf3 Nc6 3.d4 cxd4` (1,58 % frente a 0,93 %) | Najdorf (niveles 8–10) y Española Cerrada (niveles 11–12) |

En la franja alta la ventaja de Dijkstra sobre el voraz es la mayor: en la séptima media jugada, el camino más probable es cinco veces más probable que el del voraz (1,42 % frente a 0,28 %). Las líneas más probables de la franja baja desembocan en un ataque típico de aficionados, mientras que las de la franja alta siguen las líneas principales de la teoría.

La probabilidad de las aperturas conocidas también cambia con el nivel:

| Apertura | Bajo | Medio | Alto |
|---|---|---|---|
| Defensa India de Rey | 0,03 % | 0,09 % | 0,32 % |
| Siciliana Najdorf | 0,05 % | 0,19 % | 0,33 % |
| Defensa Caro-Kann | 0,21 % | 0,56 % | 1,50 % |
| Defensa Francesa | 0,66 % | 0,98 % | 2,69 % |
| Gambito de Dama | 3,60 % | 4,77 % | 5,61 % |
| Defensa Escandinava | 2,96 % | 2,34 % | 2,23 % |
| Defensa Philidor | 4,48 % | 3,93 % | 2,33 % |

Las aperturas más teóricas multiplican su probabilidad con el nivel (la India de Rey por diez, la Caro-Kann por siete, la Najdorf por más de seis), mientras que la Philidor y la Escandinava, más habituales entre aficionados, pierden peso.

### 9.8. Ciclos

El grafo total contiene solo **20 arcos de retroceso** entre 469.418 aristas, todos ellos debidos a piezas (sobre todo caballos) que van y vuelven, como en `… Ne5 Qd4 Nf3`. El grafo es, en la práctica, un DAG: las repeticiones de posiciones en la apertura son anecdóticas y apenas afectan al recuento de transposiciones (20 de 29.091).

## 10. Conclusiones

1. **Popularidad.** Las aperturas se concentran en muy pocas jugadas: `1.e4` y `1.d4` suman más del 80 % de las partidas, y `1.e4 e5` aparece en 32.777 de las 121.114. La distribución de grados tiene cola larga: unas pocas posiciones centrales concentran las alternativas.
2. **Ramificación.** La variedad se agota muy pronto. La ramificación cae de 20 a cerca de 1 en 10 medias jugadas, y el 77 % de las partidas ya son únicas en la media jugada 12. El estudio de aperturas tiene sentido, por tanto, en las primeras 8–10 medias jugadas.
3. **Resultados.** Las aperturas muestran diferencias de hasta 11 puntos en el porcentaje de victorias de las blancas, con la Siciliana como la más favorable a las negras, en línea con la teoría del ajedrez.
4. **Nivel.** Con el mismo número de partidas, a más nivel:
   - **menos variedad**: un 29 % menos de posiciones y menos alternativas en las primeras jugadas;
   - **más transposiciones**: del 4,5 % al 7,4 % de las posiciones, ya que los jugadores fuertes llegan a las mismas posiciones estándar por distintos órdenes de jugadas;
   - **líneas compartidas más largas**: la ramificación se cruza a partir de la quinta media jugada;
   - **más jugadas "de teoría"** (`1.d4`, `1.c4`, `1.Nf3`) y menos jugadas pasivas (`1.e3`);
   - más tablas y menos ventaja de las blancas.
5. **Caminos más probables.** Elegir siempre la jugada más popular no da la secuencia más probable: a partir de la sexta media jugada, Dijkstra encuentra caminos más probables (más del doble en la séptima media jugada: 0,78 % frente a 0,32 %), que corresponden a las líneas principales de la teoría (Escocesa, Najdorf, Española Cerrada), mientras que la estrategia voraz acaba en un ataque típico de aficionados. Por franjas, el camino más probable de los jugadores de nivel bajo es precisamente ese ataque, mientras que en la franja alta es la Siciliana abierta, cinco veces más probable que la línea voraz; y aperturas teóricas como la Najdorf, la Caro-Kann o la India de Rey multiplican su probabilidad entre seis y diez veces del nivel bajo al alto.
6. **Modelo.** Que haya decenas de miles de transposiciones (29.091), entre ellas líneas tan jugadas como la Italiana o la Francesa, confirma que el ajedrez de aperturas debe modelarse como un grafo y no como un árbol. Por otra parte, la práctica ausencia de ciclos lo convierte, a efectos prácticos, en un DAG.

## 11. Limitaciones y trabajo futuro

- **Representatividad.** En 2013 Lichess tenía pocos usuarios, y el nivel de la franja alta (ELO medio ≥ 1673) no corresponde a jugadores expertos. Sería interesante repetir el análisis con un mes reciente o con una base de partidas de maestros.
- **Correlación frente a causa.** Los resultados por apertura no aíslan el efecto del nivel de los jugadores.
- **Ritmo de juego.** No hemos distinguido entre partidas bala, relámpago y clásicas, que podrían mostrar patrones distintos.
- **Coste de Dijkstra.** El coste −log p mide la popularidad de las jugadas, no su calidad. Una extensión natural sería ponderar las aristas por los resultados (por ejemplo, buscar la secuencia que maximiza el porcentaje de victorias de un bando).

## 12. Uso de la IA

Utilizamos Claude (Anthropic), y Pedro utilizó además [herramienta], como apoyo durante todo el proyecto. El detalle por sesiones está en `docs/uso_ia.md`. En resumen:

- **Planificación:** la IA revisó la idea inicial y propuso cambios clave: preprocesar con `python-chess`, construir un grafo por franja de nivel y limitar la profundidad.
- **Programación guiada:** en la mayor parte del código Python y C++, la IA explicaba el objetivo y daba la estructura con huecos que completábamos nosotros, corrigiendo nuestros errores. Antes de ejecutar algo predecíamos el resultado, y validamos todos los algoritmos con el grafo de prueba calculado a mano.
- **Dijkstra:** la IA propuso usar −log(p) como coste y escribió el código; nosotros completamos la relajación y validamos el resultado con el grafo de prueba calculado a mano.
- **Trabajo hecho directamente por la IA:** la corrección del preprocesado y de la validación al integrar el pull request, los scripts de gráficas, de visualización del grafo y del explorador web, y los borradores de esta memoria y de la documentación, que revisamos nosotros.
- **Verificación:** ningún resultado de la IA se aceptó sin comprobarlo con datos. Un ejemplo: la IA afirmó al principio que el nivel BFS y la profundidad de Python coincidirían siempre. Los datos lo desmintieron y la propiedad correcta (nivel ≤ ply) se convirtió en un resultado del trabajo. Otro: un cambio propuesto por la IA en Dijkstra introdujo una escritura fuera de los límites de un vector, que detectamos porque el programa fallaba al ejecutarlo sobre las franjas; se corrigió y se verificó con AddressSanitizer, una herramienta que detecta accesos indebidos a memoria.

## 13. Aportación de cada miembro

| Miembro | Aportación |
|---|---|
| **Juan Bautista Martínez García** | Planteamiento y planificación del proyecto. Entorno, estructura y repositorio. Análisis exploratorio de los datos y decisiones de filtrado. Script de descarga y exploración. Implementación en C++ (estructuras, lectura, grados, BFS, DFS y Dijkstra). Grafo de prueba y validación de los algoritmos. Revisión e integración del pull request. Franjas por terciles. Ejecución de los experimentos, análisis de los resultados y redacción de la memoria. Propuesta de las visualizaciones del grafo y del explorador web. |
| **Pedro Zamora Abellán** | Primera versión del preprocesado (`procesaPartidas.py`), base de la versión final, incluida la decisión de contar cada arista una vez por partida. Pruebas automáticas (`ejecutar_pruebas.py`). Scripts de validación y estadísticas (`validarCSV.py`, `validarResultado.py`, `informeEstadistico.py`, `movimientosFrecuentes.py`, `porcentajesTransiciones.py`, `graficosEstadisticos.py`). Detección de las 288 discrepancias entre el BFS y la profundidad de Python. Borrador del README. |

El historial de commits del repositorio refleja el trabajo de cada miembro.

## Referencias

- Lichess Open Database: https://database.lichess.org
- Biblioteca python-chess: https://python-chess.readthedocs.io
- Apuntes de la asignatura AED1, tema 4: Grafos. Universidad de Murcia, 2026.
