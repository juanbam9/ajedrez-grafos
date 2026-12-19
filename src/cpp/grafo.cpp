#include "grafo.h"
#include <fstream>
#include <iostream>
#include <sstream>

using namespace std;

// Divide una línea por comas. "0,1,d4,3" -> {"0","1","d4","3"}
static vector<string> partir(const string& linea) {
    vector<string> campos;
    stringstream ss(linea);
    string campo;
    while (getline(ss, campo, ',')) campos.push_back(campo);
    if (!linea.empty() && linea.back() == ',') campos.push_back("");  // último campo vacío (nodo 0)
    return campos;
}

bool Grafo::cargarNodos(const string& fichero) {
    ifstream f(fichero);
    if (!f) { cerr << "No se puede abrir " << fichero << endl; return false; }

    string linea;
    getline(f, linea);                       // saltamos la cabecera
    while (getline(f, linea)) {
        vector<string> c = partir(linea);    // c[0]=id, c[1]=ply, c[2]=epd, c[3]=secuencia
        Nodo n;
        n.ply = stoi(c[1]);
        n.secuencia = c[3];
        nodos.push_back(n);
    }
    // Ahora que sabemos cuántos nodos hay, preparamos los vectores
    ady.resize(nodos.size());                // una lista vacía por nodo
    gradoEntrada.assign(nodos.size(), 0);    // todos los grados de entrada a 0
    return true;
}

bool Grafo::cargarAristas(const string& fichero) {
    ifstream f(fichero);
    if (!f) { cerr << "No se puede abrir " << fichero << endl; return false; }

    string linea;
    getline(f, linea);                       // saltamos la cabecera
    while (getline(f, linea)) {
        vector<string> c = partir(linea);    // origen,destino,san,partidas,blancas,tablas,negras
        int origen = stoi(c[0]);
        Arista a;
        a.destino  = stoi(c[1]);
        a.san      = c[2];
        a.partidas = stol(c[3]);
        a.blancas  = stol(c[4]);
        a.tablas   = stol(c[5]);
        a.negras   = stol(c[6]);

        ady[origen].push_back(a);               // la arista se guarda en la lista de su origen
        gradoEntrada[a.destino]++;                 // y suma 1 al grado de entrada de su destino
    }
    return true;
}

long Grafo::numAristas() const {
    long total = 0;
    for (const auto& lista : ady) total += lista.size();
    return total;
}