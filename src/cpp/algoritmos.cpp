#include "algoritmos.h"
#include <algorithm>
#include <cmath>
#include <limits>
#include <sstream>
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

// ---------------------------------------------------------------------------
// DIJKSTRA: CAMINOS MAS PROBABLES
// ---------------------------------------------------------------------------

// Probabilidad como porcentaje con 2 decimales, p. ej. 0.1234 -> "12.34 %"
static string pct(double p) {
    ostringstream os;
    os.setf(ios::fixed);
    os.precision(2);
    os << 100 * p << " %";
    return os.str();
}

// Reconstruye el camino desde el origen hasta "destino" siguiendo los padres
// (como en la diapositiva "Algoritmo de Dijkstra: recuperar el camino").
static string reconstruir(int destino, const vector<int>& padre, const vector<string>& jugada) {
    vector<string> jugadas;
    for (int v = destino; padre[v] != v; v = padre[v]) jugadas.push_back(jugada[v]);
    reverse(jugadas.begin(), jugadas.end());
    string texto;
    for (const string& j : jugadas) texto += (texto.empty() ? "" : " ") + j;
    return texto;
}

// Sigue una secuencia de jugadas desde el nodo 0 usando las aristas del grafo.
// Devuelve el nodo al que llega (o -1 si alguna jugada no aparece en el grafo)
// y la probabilidad de esa secuencia concreta.
static int seguirSecuencia(const Grafo& g, const vector<long>& salen, const string& secuencia,
                           double& probabilidad) {
    int v = 0;
    probabilidad = 1.0;
    stringstream ss(secuencia);
    string san;
    while (ss >> san) {
        int siguiente = -1;
        for (const Arista& a : g.ady[v]) {
            if (a.san == san) {
                siguiente = a.destino;
                probabilidad *= (double)a.partidas / salen[v];
                break;
            }
        }
        if (siguiente == -1) return -1;
        v = siguiente;
    }
    return v;
}

void caminosMasProbables(const Grafo& g, const string& ficheroSalida, const string& ficheroAperturas) {
    int n = g.numNodos();
    const double INF = numeric_limits<double>::infinity();

    // Partidas que salen de cada posicion (denominador de la probabilidad)
    vector<long> salen(n, 0);
    for (int u = 0; u < n; u++)
        for (const Arista& a : g.ady[u]) salen[u] += a.partidas;

    // --- Dijkstra con cola de prioridad ---
    // dist[v] = -log(probabilidad del camino mas probable hasta v)
    vector<double> dist(n, INF);
    vector<int> padre(n, -1);
    vector<string> jugada(n);              // jugada con la que se llega a v en ese camino
    vector<int> longitud(n, 0);            // numero de jugadas de ese camino
    vector<bool> escogido(n, false);       // conjunto S de las diapositivas

    // Elementos (distancia, nodo); "greater" hace que salga primero la menor distancia
    priority_queue<pair<double, int>, vector<pair<double, int>>, greater<pair<double, int>>> cola;
    dist[0] = 0;
    padre[0] = 0;
    cola.push({0.0, 0});

    while (!cola.empty()) {
        int v = cola.top().second;         // nodo no escogido con menor distancia
        cola.pop();
        if (escogido[v]) continue;         // entrada antigua de la cola: ya se proceso
        escogido[v] = true;

        for (const Arista& a : g.ady[v]) {
            int w = a.destino;
            double coste = -log((double)a.partidas / salen[v]);   // -log(p) >= 0
            if (!escogido[w] && dist[v] + coste < dist[w]) {                  // relajacion
                dist[w] = dist[v] + coste;
                padre[w] = v;
                jugada[w] = a.san;
                longitud[w] = longitud[v] + 1;
                cola.push({dist[w], w});
            }
        }
    }

    // --- Algoritmo voraz: elegir siempre la jugada mas popular ---
    vector<double> probVoraz = {1.0};
    vector<string> secVoraz = {""};
    vector<int> nodoVoraz = {0};
    int v = 0;
    double p = 1.0;
    string sec;
    while (!g.ady[v].empty() && (int)probVoraz.size() <= 12) {
        const Arista* mejor = &g.ady[v][0];
        for (const Arista& a : g.ady[v])
            if (a.partidas > mejor->partidas) mejor = &a;
        p *= (double)mejor->partidas / salen[v];
        sec += (sec.empty() ? "" : " ") + mejor->san;
        probVoraz.push_back(p);
        secVoraz.push_back(sec);
        v = mejor->destino;
        nodoVoraz.push_back(v);
    }

    // --- Comparacion por profundidad: posicion mas probable de cada nivel ---
    // El nivel de una posicion es el numero de jugadas de su camino mas probable.
    int maxPly = 0;
    for (int i = 0; i < n; i++) if (dist[i] < INF) maxPly = max(maxPly, longitud[i]);
    maxPly = min(maxPly, 12);   // como en el preprocesado (MAX_PLY = 12)
    vector<int> mejorNodo(maxPly + 1, -1);
    for (int i = 0; i < n; i++) {
        // Sin camino, o camino mas largo que los niveles que analizamos: se ignora
        // (sin esta comprobacion se escribiria fuera del vector mejorNodo)
        if (dist[i] == INF || longitud[i] > maxPly) continue;
        int k = longitud[i];
        if (mejorNodo[k] == -1 || dist[i] < dist[mejorNodo[k]]) mejorNodo[k] = i;
    }

    ofstream f(ficheroSalida);
    f << "nivel,prob_voraz,secuencia_voraz,prob_dijkstra,secuencia_dijkstra\n";
    cout << "Camino mas probable (Dijkstra) frente al voraz, por profundidad:" << endl;
    for (int k = 1; k <= maxPly; k++) {
        int m = mejorNodo[k];
        double pd = exp(-dist[m]);
        string sd = reconstruir(m, padre, jugada);
        bool hayVoraz = k < (int)probVoraz.size();
        // Si el voraz llega a una posicion que se alcanza con menos jugadas
        // (ha repetido una posicion), no es comparable con este nivel.
        bool repite = hayVoraz && longitud[nodoVoraz[k]] != k;
        f << k << "," << (hayVoraz ? probVoraz[k] : 0) << "," << (hayVoraz ? secVoraz[k] : "")
          << "," << pd << "," << sd << "\n";
        cout << "  nivel " << k << ": voraz "
             << (hayVoraz ? pct(probVoraz[k]) + " \"" + secVoraz[k] + "\"" : string("-"))
             << " | Dijkstra " << pct(pd) << " \"" << sd << "\""
             << (repite ? "  (el voraz repite una posicion anterior)"
                        : (hayVoraz && sd != secVoraz[k]) ? "  <-- DISTINTO" : "") << endl;
    }

    // --- Caminos mas probables hasta aperturas conocidas ---
    if (ficheroAperturas.empty()) return;
    ifstream fa(ficheroAperturas);
    if (!fa) { cerr << "No se puede abrir " << ficheroAperturas << endl; return; }
    cout << "Camino mas probable hasta aperturas conocidas:" << endl;
    string linea;
    while (getline(fa, linea)) {
        size_t sep = linea.find(';');
        if (linea.empty() || linea[0] == '#' || sep == string::npos) continue;
        string nombre = linea.substr(0, sep), secuencia = linea.substr(sep + 1);
        double pSecuencia;
        int destino = seguirSecuencia(g, salen, secuencia, pSecuencia);
        if (destino == -1) {
            cout << "  " << nombre << ": no aparece en este grafo" << endl;
            continue;
        }
        string masProbable = reconstruir(destino, padre, jugada);
        cout << "  " << nombre << ": orden habitual \"" << secuencia << "\" "
             << pct(pSecuencia) << " | mas probable \"" << masProbable << "\" "
             << pct(exp(-dist[destino]))
             << (masProbable != secuencia ? "  <-- OTRO ORDEN" : "") << endl;
    }
}
