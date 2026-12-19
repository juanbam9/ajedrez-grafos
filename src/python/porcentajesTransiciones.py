
import csv
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "processed"

ARCHIVO_ENTRADA = CARPETA / "movimientos_frecuentes.csv"
ARCHIVO_SALIDA = CARPETA / "porcentajes_transiciones.csv"

resultados = []

with open(ARCHIVO_ENTRADA, encoding="utf-8-sig", newline="") as archivo:
    lector = csv.DictReader(archivo)

    for fila in lector:
        partidas = int(fila["partidas"])
        blancas = int(fila["blancas"])
        tablas = int(fila["tablas"])
        negras = int(fila["negras"])

        if partidas == 0:
            continue

        resultados.append({
            "origen": fila["origen"],
            "movimiento": fila["movimiento"],
            "partidas": partidas,
            "blancas": blancas,
            "tablas": tablas,
            "negras": negras,
            "porcentaje_blancas": round(blancas / partidas * 100, 2),
            "porcentaje_tablas": round(tablas / partidas * 100, 2),
            "porcentaje_negras": round(negras / partidas * 100, 2)
        })

# Mostrar resultados
print("\n--- PORCENTAJES DE RESULTADOS: TOP 20 ---")

for i, fila in enumerate(resultados, start=1):
    print(f"\n{i}. Movimiento: {fila['movimiento']}")
    print("Partidas:", fila["partidas"])
    print("Victorias blancas:", fila["porcentaje_blancas"], "%")
    print("Tablas:", fila["porcentaje_tablas"], "%")
    print("Victorias negras:", fila["porcentaje_negras"], "%")

# Guardar CSV
with open(ARCHIVO_SALIDA, "w", encoding="utf-8-sig", newline="") as archivo:
    campos = list(resultados[0].keys())
    escritor = csv.DictWriter(archivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)

print("\nArchivo generado:", ARCHIVO_SALIDA)
print("\nAnalisis terminado.")
