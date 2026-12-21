"""
Validacion de los CSV generados por procesaPartidas.py (Bloque 6).

Comprueba:
  1. nodes.csv: ids consecutivos 0..n-1 y nodo 0 = posicion inicial.
  2. Cada edges_<franja>.csv: extremos validos, blancas + tablas + negras = partidas
     y ningun campo con comas o comillas (el C++ no las entiende).
  3. Las partidas que salen del nodo 0 en cada franja son al menos las partidas
     validas de resumen.txt (son mas solo si alguna partida vuelve a la posicion
     inicial y sale de ella dos veces), y bajo + medio + alto = total.
"""

import csv
import re
from pathlib import Path

import chess

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "processed"

FRANJAS = ["total", "bajo", "medio", "alto"]

errores = 0


def comprobar(condicion, mensaje):
    global errores
    print(("  OK    " if condicion else "  ERROR ") + mensaje)
    if not condicion:
        errores += 1


# --------------------------------------------------
# 1. NODOS
# --------------------------------------------------

print("--- COMPROBACION DE NODOS ---")

with open(CARPETA / "nodes.csv", encoding="utf-8", newline="") as f:
    nodos = list(csv.DictReader(f))

ids = [int(nodo["id"]) for nodo in nodos]

comprobar(ids == list(range(len(ids))),
          f"{len(ids)} nodos con ids consecutivos 0..{len(ids) - 1}")
comprobar(nodos[0]["epd"] == chess.Board().epd() and nodos[0]["ply"] == "0",
          "el nodo 0 es la posicion inicial (ply 0)")


# --------------------------------------------------
# 2. ARISTAS DE CADA FRANJA
# --------------------------------------------------

with open(CARPETA / "nodes.csv", encoding="utf-8", newline="") as f:
    texto_nodos = f.read().splitlines()[1:]

comprobar(all(linea.count(",") == 3 and '"' not in linea for linea in texto_nodos),
          "nodes.csv: ningun campo contiene comas ni comillas")

partidas_desde_0 = {}

for franja in FRANJAS:

    print(f"\n--- COMPROBACION DE edges_{franja}.csv ---")

    fichero = CARPETA / f"edges_{franja}.csv"

    with open(fichero, encoding="utf-8", newline="") as f:
        lineas = f.read().splitlines()

    comprobar(all(linea.count(",") == 6 and '"' not in linea for linea in lineas),
              "ningun campo contiene comas ni comillas")

    with open(fichero, encoding="utf-8", newline="") as f:
        aristas = list(csv.DictReader(f))

    extremos_mal = 0
    resultados_mal = 0
    desde_0 = 0

    for arista in aristas:
        origen = int(arista["origen"])
        destino = int(arista["destino"])
        partidas = int(arista["partidas"])

        if not (0 <= origen < len(ids) and 0 <= destino < len(ids)):
            extremos_mal += 1

        suma = int(arista["blancas"]) + int(arista["tablas"]) + int(arista["negras"])
        if suma != partidas:
            resultados_mal += 1

        if origen == 0:
            desde_0 += partidas

    claves = [(int(a["origen"]), int(a["destino"]), a["san"]) for a in aristas]

    print(f"  {len(aristas)} aristas")
    comprobar(extremos_mal == 0, "todas las aristas apuntan a nodos existentes")
    comprobar(resultados_mal == 0, "blancas + tablas + negras = partidas en todas las aristas")
    comprobar(claves == sorted(claves), "aristas ordenadas por (origen, destino, san)")

    partidas_desde_0[franja] = desde_0


# --------------------------------------------------
# 3. NUMERO DE PARTIDAS
# --------------------------------------------------

print("\n--- COMPROBACION DEL NUMERO DE PARTIDAS ---")

resumen = (CARPETA / "resumen.txt").read_text(encoding="utf-8")

for franja in FRANJAS:
    encontrado = re.search(rf"- {franja}: (\d+)\n", resumen)
    validas = int(encontrado.group(1)) if encontrado else -1
    extra = partidas_desde_0[franja] - validas
    comprobar(validas > 0 and extra >= 0,
              f"{franja}: {validas} partidas validas; salen {partidas_desde_0[franja]} "
              f"del nodo 0 ({extra} salidas extra de partidas que vuelven a la posicion inicial)")

suma_franjas = sum(partidas_desde_0[f] for f in ["bajo", "medio", "alto"])
comprobar(suma_franjas == partidas_desde_0["total"],
          f"bajo + medio + alto = {suma_franjas} = total")


# --------------------------------------------------
# RESULTADO FINAL
# --------------------------------------------------

print("\n--- RESULTADO FINAL ---")

if errores == 0:
    print("TODAS LAS COMPROBACIONES HAN SIDO SUPERADAS.")
else:
    print(f"HAY {errores} ERRORES QUE DEBEMOS REVISAR.")
    raise SystemExit(1)
