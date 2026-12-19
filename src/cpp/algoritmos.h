// algoritmos.h
// Declaración de los algoritmos sobre el grafo de posiciones.

#ifndef ALGORITMOS_H
#define ALGORITMOS_H

#include <limits>
#include <vector>

#include "grafo.h"

const int NO_ALCANZADO = -1;
const double INFINITO = std::numeric_limits<double>::infinity();

// ---------------------------------------------------------------------------
// BFS (recorrido en anchura) desde 'origen'.
// Devuelve nivel[v] = nº mínimo de jugadas desde el origen hasta v
// (NO_ALCANZADO si v no es alcanzable). Coste O(|V| + |E|).
// ---------------------------------------------------------------------------
std::vector<int> bfs(const Grafo& g, int origen);

// ---------------------------------------------------------------------------
// DFS (recorrido en profundidad) desde 'origen'.
// Devuelve los nodos en el orden en que se visitan. Implementado con una pila
// explícita para no desbordar la pila de llamadas en grafos grandes.
// Coste O(|V| + |E|).
// ---------------------------------------------------------------------------
std::vector<int> dfs(const Grafo& g, int origen);

// ---------------------------------------------------------------------------
// Dijkstra: línea más probable.
// Coste de una arista u->v = -log(P(jugada)), con
//     P(jugada) = partidas(u->v) / partidas que salen de u.
// Minimizar la suma de -log(p) equivale a maximizar el producto de las
// probabilidades, es decir, a encontrar la secuencia de jugadas más probable.
// Como p está en (0, 1], los costes son >= 0 y Dijkstra es aplicable.
// Coste O((|V| + |E|) log |V|) con cola de prioridad.
// ---------------------------------------------------------------------------
struct ResultadoDijkstra {
    std::vector<double> distancia;  // suma de -log(p); INFINITO si no alcanzable
    std::vector<int> previo;        // nodo anterior en el camino óptimo (-1 si no hay)
};

ResultadoDijkstra dijkstra(const Grafo& g, int origen);

// Reconstruye el camino origen -> destino a partir del vector 'previo'.
// Devuelve un vector vacío si el destino no es alcanzable.
std::vector<int> reconstruirCamino(const ResultadoDijkstra& r, int destino);

// Busca la arista u->v (nullptr si no existe). Útil para mostrar las jugadas
// de un camino.
const Arista* buscarArista(const Grafo& g, int u, int v);

// ---------------------------------------------------------------------------
// Transposiciones: nodos con grado de entrada mayor que 1, es decir,
// posiciones a las que se llega por más de una jugada distinta.
// ---------------------------------------------------------------------------
std::vector<int> transposiciones(const Grafo& g);

#endif
