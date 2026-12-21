
import csv
from pathlib import Path
from collections import Counter

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "processed"

ARCHIVO_NODOS = CARPETA / "nodes.csv"
ARCHIVO_ARISTAS = CARPETA / "edges_total.csv"
ARCHIVO_SALIDA = CARPETA / "informe_estadistico.txt"

# Analizar nodos
total_nodos = 0
distribucion_ply = Counter()

with open(ARCHIVO_NODOS, encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo):
        total_nodos += 1
        distribucion_ply[int(fila["ply"])] += 1

# Analizar aristas
total_aristas = 0
total_partidas = 0
blancas = 0
tablas = 0
negras = 0

with open(ARCHIVO_ARISTAS, encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo):
        total_aristas += 1

        # Sumamos solo las aristas que salen de la posicion inicial: asi cada
        # partida cuenta una vez (sumando todas las aristas contaria hasta 12
        # veces). Solo cuentan de mas las partidas que vuelven a la posicion
        # inicial; los totales exactos de partidas estan en resumen.txt.
        if int(fila["origen"]) == 0:
            total_partidas += int(fila["partidas"])
            blancas += int(fila["blancas"])
            tablas += int(fila["tablas"])
            negras += int(fila["negras"])

# Crear informe
lineas = [
    "INFORME ESTADISTICO DEL GRAFO DE AJEDREZ",
    "=" * 45,
    "",
    f"Total de nodos: {total_nodos}",
    f"Total de aristas: {total_aristas}",
    f"Partidas que salen de la posicion inicial: {total_partidas}",
    "",
    "RESULTADOS (aristas que salen de la posicion inicial)",
    f"Victorias blancas: {blancas}",
    f"Tablas: {tablas}",
    f"Victorias negras: {negras}",
    "",
    "DISTRIBUCION DE NODOS POR PLY MINIMO"
]

for ply, cantidad in sorted(distribucion_ply.items()):
    lineas.append(f"Ply {ply}: {cantidad} nodos")

# Los grados de salida y entrada, las transposiciones y el BFS por niveles
# los calcula el programa en C++ (results/).

lineas.append("")
lineas.append("FIN DEL INFORME")

with open(ARCHIVO_SALIDA, "w", encoding="utf-8") as archivo:
    archivo.write("\n".join(lineas))

print("\n".join(lineas))
print("\nInforme guardado en:", ARCHIVO_SALIDA)
