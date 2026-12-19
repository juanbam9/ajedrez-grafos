#include "grafo.h"
#include "algoritmos.h"
#include <iostream>

using namespace std;

int main(int argc, char* argv[]) {
    if (argc < 3) {
        cerr << "Uso: " << argv[0] << " <nodes.csv> <edges.csv>" << endl;
        return 1;
    }

    Grafo g;
    if (!g.cargarNodos(argv[1])) return 1;
    if (!g.cargarAristas(argv[2])) return 1;

    cout << "Nodos:   " << g.numNodos() << endl;
    cout << "Aristas: " << g.numAristas() << endl;
    analizarGrados(g, "results/grados_mini.csv");
    vector<int> nivel = bfsNiveles(g, 0, "results/bfs_mini.csv");
    // Comprobación cruzada: el nivel BFS debe coincidir con el ply mínimo de Python
    int distintos = 0;
    for (int i = 0; i < g.numNodos(); i++) {
        if (nivel[i] != g.nodos[i].ply) distintos++;
    }
    cout << "Nodos con nivel BFS distinto del ply de Python: " << distintos << endl;
    detectarCiclos(g);
    return 0;
}