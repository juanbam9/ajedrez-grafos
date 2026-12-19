
import csv
from pathlib import Path
from collections import Counter

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "processed"

ARCHIVO_NODOS = CARPETA / "nodes.csv"
ARCHIVO_ARISTAS = CARPETA / "edges.csv"
ARCHIVO_SALIDA = CARPETA / "top_movimientos.csv"

# Leer nodos
nodos = {}

with open(ARCHIVO_NODOS, encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo):
        identificador = int(fila["id"])
        nodos[identificador] = fila

# Contar movimientos salientes
grados = Counter()

with open(ARCHIVO_ARISTAS, encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo):
        grados[int(fila["origen"])] += 1

# Obtener los 10 nodos con mayor grado
top = grados.most_common(10)

resultados = []

for identificador, grado in top:
    nodo = nodos[identificador]

    resultados.append({
        "id": identificador,
        "grado_salida": grado,
        "ply": nodo["ply"],
        "secuencia": nodo["secuencia"],
        "epd": nodo["epd"]
    })

# Mostrar resultados
print("\n--- TOP 10 POSICIONES CON MAS MOVIMIENTOS ---")

for fila in resultados:
    print(f"\nNodo {fila['id']}")
    print("Grado de salida:", fila["grado_salida"])
    print("Ply:", fila["ply"])
    print("Secuencia:", fila["secuencia"])

# Guardar CSV
with open(ARCHIVO_SALIDA, "w", encoding="utf-8-sig", newline="") as archivo:
    campos = ["id", "grado_salida", "ply", "secuencia", "epd"]
    escritor = csv.DictWriter(archivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)

print("\nArchivo generado:", ARCHIVO_SALIDA)
