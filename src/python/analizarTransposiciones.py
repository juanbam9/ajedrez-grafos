
import csv
from pathlib import Path
from collections import defaultdict, Counter

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "processed"

ARCHIVO_NODOS = CARPETA / "nodes.csv"
ARCHIVO_ARISTAS = CARPETA / "edges.csv"
ARCHIVO_SALIDA = CARPETA / "transposiciones.csv"

# Leer nodos
nodos = {}

with open(ARCHIVO_NODOS, encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo):
        identificador = int(fila["id"])
        nodos[identificador] = fila

# Contar aristas entrantes distintas por nodo
entradas = defaultdict(list)

with open(ARCHIVO_ARISTAS, encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo):
        origen = int(fila["origen"])
        destino = int(fila["destino"])

        entradas[destino].append(origen)

# Identificar transposiciones
transposiciones = []

for identificador, origenes in entradas.items():
    origenes_distintos = sorted(set(origenes))

    if len(origenes_distintos) > 1:
        transposiciones.append({
            "id": identificador,
            "ply": nodos[identificador]["ply"],
            "numero_entradas": len(origenes_distintos),
            "origenes": ";".join(map(str, origenes_distintos)),
            "secuencia": nodos[identificador]["secuencia"]
        })

# Guardar CSV
with open(ARCHIVO_SALIDA, "w", encoding="utf-8-sig", newline="") as archivo:
    campos = [
        "id", "ply", "numero_entradas",
        "origenes", "secuencia"
    ]

    escritor = csv.DictWriter(archivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(transposiciones)

# Resumen
distribucion = Counter(
    fila["numero_entradas"] for fila in transposiciones
)

print("\n--- ANALISIS DE TRANSPOSICIONES ---")
print("Total de transposiciones:", len(transposiciones))

print("\nDistribucion por numero de entradas:")

for numero, cantidad in sorted(distribucion.items()):
    print(f"{numero} entradas: {cantidad} nodos")

print("\nPrimeros 10 ejemplos:")

for fila in transposiciones[:10]:
    print(
        f"ID {fila['id']} | "
        f"Entradas: {fila['numero_entradas']} | "
        f"Secuencia: {fila['secuencia']}"
    )

print("\nArchivo generado:", ARCHIVO_SALIDA)