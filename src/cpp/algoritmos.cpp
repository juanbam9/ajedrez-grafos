// algoritmos.cpp
// Implementación de BFS, DFS, Dijkstra y detección de transposiciones.

#include "algoritmos.h"

#include <algorithm>
#include <cmath>
#include <functional>
#include <queue>
#include <stack>
#include <utility>

std::vector<int> bfs(const Grafo& g, int origen) {
    std::vector<int> nivel(g.numNodos(), NO_ALCANZADO);
    std::queue<int> cola;

    nivel[origen] = 0;
    cola.push(origen);

    while (!cola.empty()) {
        int u = cola.front();
        cola.pop();
        for (const Arista& a : g.sucesores(u)) {
            // Control de visitados: un nodo descubierto dos veces
            // (transposición) solo entra en la cola la primera vez.
            if (nivel[a.destino] == NO_ALCANZADO) {
                nivel[a.destino] = nivel[u] + 1;
                cola.push(a.destino);
            }
        }
    }
    return nivel;
}

std::vector<int> dfs(const Grafo& g, int origen) {
    std::vector<bool> visitado(g.numNodos(), false);
    std::vector<int> orden;
    std::stack<int> pila;

    pila.push(origen);
    while (!pila.empty()) {
        int u = pila.top();
        pila.pop();
        if (visitado[u]) continue;
        visitado[u] = true;
        orden.push_back(u);

        // Se apilan en orden inverso para visitar los sucesores en el mismo
        // orden en que aparecen en el CSV (igual que la versión recursiva).
        const std::vector<Arista>& suc = g.sucesores(u);
        for (auto it = suc.rbegin(); it != suc.rend(); ++it)
            if (!visitado[it->destino]) pila.push(it->destino);
    }
    return orden;
}

ResultadoDijkstra dijkstra(const Grafo& g, int origen) {
    int n = g.numNodos();
    ResultadoDijkstra r;
    r.distancia.assign(n, INFINITO);
    r.previo.assign(n, -1);

    // Cola de prioridad de mínimos: pares (distancia, nodo).
    using Par = std::pair<double, int>;
    std::priority_queue<Par, std::vector<Par>, std::greater<Par>> cola;

    r.distancia[origen] = 0.0;
    cola.push({0.0, origen});

    while (!cola.empty()) {
        auto [d, u] = cola.top();
        cola.pop();
        if (d > r.distancia[u]) continue;  // entrada obsoleta

        int total = g.partidasSalientes(u);
        if (total == 0) continue;

        for (const Arista& a : g.sucesores(u)) {
            if (a.partidas <= 0) continue;
            double p = static_cast<double>(a.partidas) / total;
            double nueva = d - std::log(p);
            if (nueva < r.distancia[a.destino]) {
                r.distancia[a.destino] = nueva;
                r.previo[a.destino] = u;
                cola.push({nueva, a.destino});
            }
        }
    }
    return r;
}

std::vector<int> reconstruirCamino(const ResultadoDijkstra& r, int destino) {
    std::vector<int> camino;
    if (r.distancia[destino] == INFINITO) return camino;
    for (int v = destino; v != -1; v = r.previo[v]) camino.push_back(v);
    std::reverse(camino.begin(), camino.end());
    return camino;
}

const Arista* buscarArista(const Grafo& g, int u, int v) {
    for (const Arista& a : g.sucesores(u))
        if (a.destino == v) return &a;
    return nullptr;
}

std::vector<int> transposiciones(const Grafo& g) {
    std::vector<int> res;
    for (int v = 0; v < g.numNodos(); ++v)
        if (g.gradoEntrada(v) > 1) res.push_back(v);
    return res;
}
