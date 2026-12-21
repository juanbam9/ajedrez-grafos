#include "grafo.h"
#include "algoritmos.h"
#include <iostream>

using namespace std;

int main(int argc, char* argv[]) {
    if (argc < 3) {
        cerr << "Uso: " << argv[0] << " <nodes.csv> <edges.csv> [etiqueta] [aperturas.txt]" << endl;
        cerr << "  etiqueta: nombre para los ficheros de results/ (por defecto \"mini\")" << endl;
        cerr << "  aperturas.txt: aperturas para buscar su camino mas probable (opcional)" << endl;
        return 1;
    }
    string etiqueta = (argc >= 4) ? argv[3] : "mini";
    string aperturas = (argc >= 5) ? argv[4] : "";

    Grafo g;
    if (!g.cargarNodos(argv[1])) return 1;
    if (!g.cargarAristas(argv[2])) return 1;

    cout << "Nodos:   " << g.numNodos() << endl;
    cout << "Aristas: " << g.numAristas() << endl;
    analizarGrados(g, "results/grados_" + etiqueta + ".csv");
    vector<int> nivel = bfsNiveles(g, 0, "results/bfs_" + etiqueta + ".csv");

    // Comprobación cruzada con el ply mínimo calculado en Python.
    // El BFS da la distancia mínima en el GRAFO, que puede combinar trozos de
    // partidas distintas (atajos por transposición), así que solo se cumple
    // nivel <= ply. Nivel > ply indicaría un error. Solo tiene sentido en el
    // grafo total: en una franja faltan partidas y los caminos pueden ser más largos.
    int iguales = 0, atajos = 0, mayores = 0, inalcanzables = 0;
    for (int i = 0; i < g.numNodos(); i++) {
        if (nivel[i] == -1) inalcanzables++;
        else if (nivel[i] == g.nodos[i].ply) iguales++;
        else if (nivel[i] < g.nodos[i].ply) atajos++;
        else mayores++;
    }
    cout << "Comprobacion BFS frente a ply de Python:" << endl;
    cout << "  nivel = ply: " << iguales << endl;
    cout << "  nivel < ply (atajos por transposicion): " << atajos << endl;
    cout << "  nivel > ply (en el grafo total seria un ERROR): " << mayores << endl;
    cout << "  no alcanzables desde el nodo 0: " << inalcanzables << endl;

    detectarCiclos(g);
    caminosMasProbables(g, "results/dijkstra_" + etiqueta + ".csv", aperturas);
    return 0;
}
