#ifndef ALGORITMOS_H
#define ALGORITMOS_H

#include "grafo.h"
#include <string>
#include <vector>

// Grados de cada nodo, nº de transposiciones y top 10 por ramificación.
// Escribe un CSV con una fila por nodo.
void analizarGrados(const Grafo& g, const std::string& ficheroSalida);

// BFS desde "origen". Devuelve el nivel de cada nodo (-1 si no es alcanzable)
// y escribe en un CSV el número de nodos, aristas y ramificación media por nivel.
std::vector<int> bfsNiveles(const Grafo& g, int origen, const std::string& ficheroSalida);

#endif