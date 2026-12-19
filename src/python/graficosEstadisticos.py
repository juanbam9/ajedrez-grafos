
import csv
from pathlib import Path
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "processed"
CARPETA_GRAFICOS = RAIZ / "results" / "graficos"

CARPETA_GRAFICOS.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------
# GRAFICO 1: TOP 10 TRANSICIONES MAS FRECUENTES
# ------------------------------------------------

transiciones = []

with open(CARPETA / "movimientos_frecuentes.csv",
          encoding="utf-8-sig", newline="") as archivo:

    for fila in csv.DictReader(archivo):
        transiciones.append(fila)

top10 = transiciones[:10]

etiquetas = [
    (fila["secuencia_origen"] or "Inicio") + " → " + fila["movimiento"]
    for fila in top10
]

frecuencias = [
    int(fila["partidas"]) for fila in top10
]

plt.figure(figsize=(12, 7))
plt.barh(etiquetas[::-1], frecuencias[::-1])
plt.title("Top 10 transiciones más frecuentes")
plt.xlabel("Número de partidas")
plt.ylabel("Transición")
plt.tight_layout()
plt.savefig(CARPETA_GRAFICOS / "top10_transiciones.png", dpi=300)
plt.close()

# ------------------------------------------------
# GRAFICO 2: PORCENTAJES DE RESULTADOS
# ------------------------------------------------

porcentajes = []

with open(CARPETA / "porcentajes_transiciones.csv",
          encoding="utf-8-sig", newline="") as archivo:

    for fila in csv.DictReader(archivo):
        porcentajes.append(fila)

top10_porcentajes = porcentajes[:10]

# Leer las secuencias de los nodos
secuencias = {}

with open(CARPETA / "nodes.csv",
          encoding="utf-8-sig", newline="") as archivo:

    for fila in csv.DictReader(archivo):
        identificador = int(fila["id"])
        secuencias[identificador] = fila["secuencia"]

# Crear etiquetas comprensibles
etiquetas = [
    (secuencias.get(int(fila["origen"]), "") or "Inicio")
    + " → " + fila["movimiento"]
    for fila in top10_porcentajes
]

blancas = [
    float(fila["porcentaje_blancas"])
    for fila in top10_porcentajes
]

tablas = [
    float(fila["porcentaje_tablas"])
    for fila in top10_porcentajes
]

negras = [
    float(fila["porcentaje_negras"])
    for fila in top10_porcentajes
]

plt.figure(figsize=(12, 7))

plt.barh(etiquetas, blancas, label="Victorias blancas")
plt.barh(etiquetas, tablas, left=blancas, label="Tablas")

acumulado = [
    blancas[i] + tablas[i]
    for i in range(len(blancas))
]

plt.barh(etiquetas, negras, left=acumulado,
         label="Victorias negras")

plt.xlabel("Porcentaje")
plt.title("Resultados de las 10 transiciones más frecuentes")
plt.legend()
plt.tight_layout()
plt.savefig(CARPETA_GRAFICOS / "porcentajes_resultados.png", dpi=300)
plt.close()

# ------------------------------------------------
# GRAFICO 3: DISTRIBUCION DE NODOS POR PLY
# ------------------------------------------------

distribucion = {}

with open(CARPETA / "nodes.csv",
          encoding="utf-8-sig", newline="") as archivo:

    for fila in csv.DictReader(archivo):
        ply = int(fila["ply"])
        distribucion[ply] = distribucion.get(ply, 0) + 1

niveles = sorted(distribucion.keys())
cantidades = [distribucion[nivel] for nivel in niveles]

plt.figure(figsize=(12, 7))
plt.bar(niveles, cantidades)
plt.title("Distribución de nodos por nivel de ply")
plt.xlabel("Ply")
plt.ylabel("Número de nodos")
plt.xticks(niveles)
plt.tight_layout()
plt.savefig(CARPETA_GRAFICOS / "distribucion_nodos.png", dpi=300)
plt.close()

# ------------------------------------------------
# FINAL
# ------------------------------------------------

print("\n--- GRAFICOS GENERADOS CORRECTAMENTE ---")

print("1. top10_transiciones.png")
print("2. porcentajes_resultados.png")
print("3. distribucion_nodos.png")

print("\nCarpeta:", CARPETA_GRAFICOS)
