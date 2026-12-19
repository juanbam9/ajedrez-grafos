#include "grafo.h"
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
    return 0;
}