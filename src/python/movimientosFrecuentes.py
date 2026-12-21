
import csv
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "processed"

ARCHIVO_NODOS = CARPETA / "nodes.csv"
ARCHIVO_ARISTAS = CARPETA / "edges_total.csv"
ARCHIVO_SALIDA = CARPETA / "movimientos_frecuentes.csv"

# Leer las posiciones
nodos = {}

with open(ARCHIVO_NODOS, encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo):
        identificador = int(fila["id"])
        nodos[identificador] = fila["secuencia"]

# Leer las transiciones y ordenarlas por frecuencia
movimientos = []

with open(ARCHIVO_ARISTAS, encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo):
        origen = int(fila["origen"])
        destino = int(fila["destino"])

        partidas = int(fila["partidas"])
        blancas = int(fila["blancas"])
        tablas = int(fila["tablas"])
        negras = int(fila["negras"])

        movimientos.append({
            "origen": origen,
            "destino": destino,
            "secuencia_origen": nodos[origen],
            "movimiento": fila["san"],
            "secuencia_destino": nodos[destino],
            "partidas": partidas,
            "blancas": blancas,
            "tablas": tablas,
            "negras": negras
        })

# Ordenar de mayor a menor frecuencia
movimientos.sort(
    key=lambda x: x["partidas"],
    reverse=True
)

# Seleccionar los 20 movimientos más frecuentes
top = movimientos[:20]

print("\n--- TOP 20 TRANSICIONES MAS FRECUENTES ---")

for posicion, movimiento in enumerate(top, start=1):
    print(f"\n{posicion}. {movimiento['secuencia_origen'] or 'Posición inicial'}")
    print("Movimiento:", movimiento["movimiento"])
    print("Partidas:", movimiento["partidas"])
    print("Victorias blancas:", movimiento["blancas"])
    print("Tablas:", movimiento["tablas"])
    print("Victorias negras:", movimiento["negras"])

# Guardar CSV
with open(ARCHIVO_SALIDA, "w", encoding="utf-8-sig", newline="") as archivo:
    campos = [
        "origen",
        "destino",
        "secuencia_origen",
        "movimiento",
        "secuencia_destino",
        "partidas",
        "blancas",
        "tablas",
        "negras"
    ]

    escritor = csv.DictWriter(archivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(top)

print("\nArchivo generado:", ARCHIVO_SALIDA)
