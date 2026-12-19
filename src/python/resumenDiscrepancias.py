
import csv
from pathlib import Path
from collections import Counter

RAIZ = Path(__file__).resolve().parents[2]
ARCHIVO = RAIZ / "data" / "processed" / "discrepancias_bfs.csv"

diferencias = Counter()
menor_bfs = 0
mayor_bfs = 0
iguales = 0

with open(ARCHIVO, "r", encoding="utf-8-sig", newline="") as archivo:
    lector = csv.DictReader(archivo)

    for fila in lector:
        python = int(fila["ply_python"])
        bfs = int(fila["nivel_bfs"])
        diferencia = int(fila["diferencia"])

        diferencias[diferencia] += 1

        if bfs < python:
            menor_bfs += 1
        elif bfs > python:
            mayor_bfs += 1
        else:
            iguales += 1

print("\n--- RESUMEN DE DISCREPANCIAS ---")
print("Total de discrepancias:", sum(diferencias.values()))
print("BFS menor que Python:", menor_bfs)
print("BFS mayor que Python:", mayor_bfs)
print("Niveles iguales:", iguales)

print("\nDistribucion de las diferencias:")

for diferencia, cantidad in sorted(diferencias.items()):
    print(f"Diferencia {diferencia}: {cantidad} nodos")

print("\nAnalisis terminado.")
