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

// DFS con colores (0 blanco, 1 gris, 2 negro). Cuenta los arcos de retroceso
// (ciclos) y muestra el primero encontrado. Devuelve true si el grafo es un DAG.
bool detectarCiclos(const Grafo& g);

#endif