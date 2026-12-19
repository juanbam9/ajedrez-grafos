
import csv
from pathlib import Path
from collections import Counter

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "processed"

ARCHIVO_NODOS = CARPETA / "nodes.csv"
ARCHIVO_ARISTAS = CARPETA / "edges.csv"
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
grados_salida = Counter()

with open(ARCHIVO_ARISTAS, encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo):
        total_aristas += 1

        origen = int(fila["origen"])
        partidas = int(fila["partidas"])

        total_partidas += partidas
        blancas += int(fila["blancas"])
        tablas += int(fila["tablas"])
        negras += int(fila["negras"])

        grados_salida[origen] += 1

# Crear informe
lineas = [
    "INFORME ESTADISTICO DEL GRAFO DE AJEDREZ",
    "=" * 45,
    "",
    f"Total de nodos: {total_nodos}",
    f"Total de aristas: {total_aristas}",
    f"Total de partidas contabilizadas en aristas: {total_partidas}",
    "",
    "RESULTADOS DE LAS PARTIDAS",
    f"Victorias blancas: {blancas}",
    f"Tablas: {tablas}",
    f"Victorias negras: {negras}",
    "",
    "DISTRIBUCION DE NODOS POR PLY"
]

for ply, cantidad in sorted(distribucion_ply.items()):
    lineas.append(f"Ply {ply}: {cantidad} nodos")

lineas.extend([
    "",
    "TOP 10 NODOS POR GRADO DE SALIDA"
])

for identificador, grado in grados_salida.most_common(10):
    lineas.append(
        f"Nodo {identificador}: {grado} salidas"
    )

lineas.append("")
lineas.append("FIN DEL INFORME")

with open(ARCHIVO_SALIDA, "w", encoding="utf-8") as archivo:
    archivo.write("\n".join(lineas))

print("\n".join(lineas))
print("\nInforme guardado en:", ARCHIVO_SALIDA)
