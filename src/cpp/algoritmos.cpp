#include "algoritmos.h"
#include <algorithm>
#include <fstream>
#include <iostream>
#include <numeric>
#include <queue>

using namespace std;

void analizarGrados(const Grafo& g, const string& ficheroSalida) {
    int n = g.numNodos();

    // 1. Contar transposiciones: nodos con grado de entrada mayor que 1
    int transposiciones = 0;
    for (int i = 0; i < n; i++) {
        if (g.gradoEntrada[i] > 1) transposiciones++;
    }

    // 2. Guardar un CSV con los datos de cada nodo
    ofstream f(ficheroSalida);
    f << "id,ply,grado_salida,grado_entrada,partidas,secuencia\n";
    for (int i = 0; i < n; i++) {
        long partidas = 0;                       // partidas que continúan desde i
        for (const Arista& a : g.ady[i]) partidas += a.partidas;
        f << i << "," << g.nodos[i].ply << ","
          << g.ady[i].size() << "," << g.gradoEntrada[i] << ","
          << partidas << "," << g.nodos[i].secuencia << "\n";
    }

    // 3. Top 10 de nodos con más alternativas (mayor grado de salida)
    vector<int> ids(n);
    iota(ids.begin(), ids.end(), 0);             // ids = {0, 1, 2, ..., n-1}
    stable_sort(ids.begin(), ids.end(), [&](int a, int b) {
        return g.ady[a].size() > g.ady[b].size();  // de mayor a menor grado
    });

    // 4. Resumen por pantalla
    cout << "Transposiciones (grado de entrada > 1): " << transposiciones << endl;
    cout << "Top 10 por grado de salida:" << endl;
    for (int k = 0; k < min(10, n); k++) {
        int i = ids[k];
        cout << "  nodo " << i << " | grado " << g.ady[i].size()
             << " | \"" << g.nodos[i].secuencia << "\"" << endl;
    }
}

vector<int> bfsNiveles(const Grafo& g, int origen, const string& ficheroSalida) {
    int n = g.numNodos();
    vector<int> nivel(n, -1);              // -1 = no visitado
    queue<int> cola;

    // --- BFS (traducción del pseudocódigo de clase) ---
    nivel[origen] = 0;
    cola.push(origen);
    while (!cola.empty()) {                          // mientras la cola no esté vacía
        int v = cola.front();              // miramos el primero...
        cola.pop();                        // ...y lo sacamos
        for (const Arista& a : g.ady[v]) {
            int u = a.destino;
            if (nivel[u] ==-1) {                     // si u no está visitado
                nivel[u] = nivel[v] + 1;            // su nivel es uno más que el de v
                cola.push(u);
            }
        }
    }

    // --- Estadísticas por nivel ---
    int maxNivel = *max_element(nivel.begin(), nivel.end());
    vector<long> nodosNivel(maxNivel + 1, 0), aristasNivel(maxNivel + 1, 0), hojasNivel(maxNivel + 1, 0);
    for (int i = 0; i < n; i++) {
        if (nivel[i] == -1) continue;      // nodo no alcanzable desde el origen
        nodosNivel[nivel[i]]++;
        aristasNivel[nivel[i]] += g.ady[i].size();
        if (g.ady[i].empty()) hojasNivel[nivel[i]]++;   // nodo sin continuación
    }

    ofstream f(ficheroSalida);
    f << "nivel,nodos,aristas,hojas,ramificacion_media\n";
    cout << "BFS por niveles:" << endl;
    for (int k = 0; k <= maxNivel; k++) {
        double ram = (double)aristasNivel[k] / nodosNivel[k];
        f << k << "," << nodosNivel[k] << "," << aristasNivel[k] << ","
          << hojasNivel[k] << "," << ram << "\n";
        cout << "  nivel " << k << ": " << nodosNivel[k] << " nodos, "
             << aristasNivel[k] << " aristas, " << hojasNivel[k] << " hojas, ramificacion " << ram << endl;
    }
    return nivel;
}

// Función recursiva auxiliar
static void dfsColores(const Grafo& g, int v, vector<int>& estado, vector<int>& padre,
                       long& retrocesos, vector<int>& ciclo) {
    estado[v] = 1;                               // v pasa a "en proceso"
    for (const Arista& a : g.ady[v]) {
        int u = a.destino;
        if (estado[u] == 0) {                    // u no visitado: bajamos
            padre[u] = v;
            dfsColores(g, u, estado, padre, retrocesos, ciclo);
        } else if (estado[u] == 1) {             // u en proceso: ¡arco de retroceso!
            retrocesos++;
            if (ciclo.empty()) {                   // guardamos solo el primer ciclo
                for (int w = v; w != u; w = padre[w]) ciclo.push_back(w);
                ciclo.push_back(u);
                reverse(ciclo.begin(), ciclo.end());   // ciclo = u -> ... -> v (-> u)
            }
        }
        // si estado[u] == 2, ya está terminado: no hay ciclo por ese lado
    }
    estado[v] = 2;                               // v pasa a "terminado"
}

bool detectarCiclos(const Grafo& g) {
    int n = g.numNodos();
    vector<int> estado(n, 0), padre(n, -1), ciclo;
    long retrocesos = 0;

    for (int v = 0; v < n; v++) {                  // como en clase: desde todos los nodos
        if (estado[v] == 0) dfsColores(g, v, estado, padre, retrocesos, ciclo);
    }

    cout << "Arcos de retroceso (ciclos): " << retrocesos << endl;
    if (retrocesos == 0) {
        cout << "El grafo es un DAG" << endl;
    } else {
        cout << "Primer ciclo encontrado:" << endl;
        for (int w : ciclo) cout << "  nodo " << w << " \"" << g.nodos[w].secuencia << "\"" << endl;
        cout << "  (y vuelta al nodo " << ciclo[0] << ")" << endl;
    }
    return retrocesos == 0;
}