
#ifndef GRAFO_H
#define GRAFO_H

#include <string>
#include <vector>

// Una jugada: arista que sale de un nodo y llega a "destino"
struct Arista {
    int destino;          // id del nodo al que se llega
    std::string san;              // la jugada, p. ej. "Nf3"
    long partidas;        // peso: nº de partidas que hicieron esta jugada
    long blancas;         // de ellas, cuántas ganaron blancas
    long tablas;
    long negras;
};

// Una posición del tablero
struct Nodo {
    int ply;              // profundidad mínima a la que aparece
    std::string secuencia;        // jugadas para llegar, p. ej. "d4 d5 Nf3"
};

class Grafo {
public:
    std::vector<Nodo> nodos;                     // nodos[i] = datos del nodo i
    std::vector<std::vector<Arista>> ady;                        // ady[i] = aristas que salen de i
    std::vector<int> gradoEntrada;               // gradoEntrada[i] = nº de aristas que llegan a i

    bool cargarNodos(const std::string& fichero);
    bool cargarAristas(const std::string& fichero);

    int numNodos() const { return nodos.size(); }
    long numAristas() const;
};

#endif