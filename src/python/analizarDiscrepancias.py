
import csv
from pathlib import Path
from collections import defaultdict, deque

# Rutas del proyecto
RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "processed"

ARCHIVO_NODOS = CARPETA / "nodes.csv"
ARCHIVO_ARISTAS = CARPETA / "edges.csv"
ARCHIVO_SALIDA = CARPETA / "discrepancias_bfs.csv"

# Leer nodos
nodos = {}

with open(ARCHIVO_NODOS, "r", encoding="utf-8", newline="") as archivo:
    lector = csv.DictReader(archivo)

    for fila in lector:
        identificador = int(fila["id"])
        nodos[identificador] = {
            "ply": int(fila["ply"]),
            "epd": fila["epd"],
            "secuencia": fila["secuencia"]
        }

# Construir el grafo dirigido
adyacencia = defaultdict(list)

with open(ARCHIVO_ARISTAS, "r", encoding="utf-8", newline="") as archivo:
    lector = csv.DictReader(archivo)

    for fila in lector:
        origen = int(fila["origen"])
        destino = int(fila["destino"])
        adyacencia[origen].append(destino)

# BFS desde el nodo inicial
distancias = {0: 0}
cola = deque([0])

while cola:
    actual = cola.popleft()

    for vecino in adyacencia[actual]:
        if vecino not in distancias:
            distancias[vecino] = distancias[actual] + 1
            cola.append(vecino)

# Comparar niveles
discrepancias = []
inalcanzables = []

for identificador, datos in nodos.items():
    if identificador not in distancias:
        inalcanzables.append(identificador)
        continue

    nivel_bfs = distancias[identificador]
    ply_python = datos["ply"]

    if nivel_bfs != ply_python:
        discrepancias.append({
            "id": identificador,
            "ply_python": ply_python,
            "nivel_bfs": nivel_bfs,
            "diferencia": nivel_bfs - ply_python,
            "secuencia": datos["secuencia"],
            "epd": datos["epd"]
        })

# Guardar discrepancias
with open(ARCHIVO_SALIDA, "w", encoding="utf-8-sig", newline="") as archivo:
    campos = [
        "id",
        "ply_python",
        "nivel_bfs",
        "diferencia",
        "secuencia",
        "epd"
    ]

    escritor = csv.DictWriter(archivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(discrepancias)

# Mostrar resumen
print("\n--- ANALISIS DE DISCREPANCIAS BFS ---")
print("Total de nodos:", len(nodos))
print("Nodos alcanzables desde el inicial:", len(distancias))
print("Nodos inalcanzables:", len(inalcanzables))
print("Nodos con niveles diferentes:", len(discrepancias))

print("\nPrimeros 15 casos:")

for caso in discrepancias[:15]:
    print(
        f"ID {caso['id']} | "
        f"Python: {caso['ply_python']} | "
        f"BFS: {caso['nivel_bfs']} | "
        f"Secuencia: {caso['secuencia']}"
    )

print("\nArchivo generado:")
print(ARCHIVO_SALIDA)
