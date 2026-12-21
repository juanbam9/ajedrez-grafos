
import csv
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ARCHIVO = RAIZ / "data" / "processed" / "edges_total.csv"

total_aristas = 0
total_partidas = 0
total_blancas = 0
total_tablas = 0
total_negras = 0

errores = []
suma_resultados = 0

with open(ARCHIVO, encoding="utf-8-sig", newline="") as archivo:
    lector = csv.DictReader(archivo)

    for numero, fila in enumerate(lector, start=2):
        partidas = int(fila["partidas"])
        blancas = int(fila["blancas"])
        tablas = int(fila["tablas"])
        negras = int(fila["negras"])

        total_aristas += 1
        total_partidas += partidas
        total_blancas += blancas
        total_tablas += tablas
        total_negras += negras

        suma = blancas + tablas + negras
        suma_resultados += suma

        if suma != partidas:
            errores.append((numero, partidas, suma))

print("\n--- VALIDACION DE RESULTADOS ---")
print("Total de aristas:", total_aristas)
print("Total de partidas contabilizadas en aristas:", total_partidas)
print("Victorias blancas:", total_blancas)
print("Tablas:", total_tablas)
print("Victorias negras:", total_negras)
print("Suma de resultados:", suma_resultados)

print("\nErrores encontrados:", len(errores))

if errores:
    print("Primeros errores:")
    for error in errores[:10]:
        print(error)
else:
    print("\nTODOS LOS RESULTADOS SON COHERENTES.")

print("\nValidacion terminada.")
