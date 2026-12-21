"""
Graficas y tabla resumen de los experimentos.

Lee los resultados del programa en C++ (results/bfs_<franja>.csv,
results/grados_<franja>.csv y results/salida_<franja>.txt) y los grafos de
data/processed/, y genera en results/graficos/:

  1_posiciones_por_nivel.png     nodos por nivel del BFS, una linea por franja
  2_ramificacion_por_nivel.png   ramificacion media por nivel (sin el nivel del corte)
  3_distribucion_grados.png      distribucion del grado de salida (log-log)
  4_primeras_jugadas.png         primeras jugadas mas jugadas en cada franja (%)
  5_resultados_aperturas.png     resultados de las 10 aperturas (2 medias jugadas) mas jugadas

y results/tabla_resumen.csv con las cifras de cada franja.

Python solo lee y dibuja: todos los algoritmos de grafos se ejecutan en C++.

Uso (despues de ejecutar ./bin/grafo para las 4 franjas):
  python src/python/graficasResultados.py
"""

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / "data" / "processed"
RESULTADOS = RAIZ / "results"
GRAFICOS = RESULTADOS / "graficos"

FRANJAS = ["total", "bajo", "medio", "alto"]
NOMBRES = {
    "total": "Total",
    "bajo": "ELO bajo (<1518)",
    "medio": "ELO medio (1518-1672)",
    "alto": "ELO alto (>=1673)",
}
# Un color fijo por franja (el total en gris, como referencia).
COLORES = {"total": "#666666", "bajo": "#257de0", "medio": "#f47230", "alto": "#00b894"}

TINTA = "#191919"
TINTA_SECUNDARIA = "#666666"
REJILLA = "#e6e6e6"

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": TINTA_SECUNDARIA,
    "axes.labelcolor": TINTA,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": REJILLA,
    "grid.linewidth": 0.8,
    "xtick.color": TINTA_SECUNDARIA,
    "ytick.color": TINTA_SECUNDARIA,
    "legend.frameon": False,
    "lines.linewidth": 2,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


# --------------------------------------------------
# LECTURA DE DATOS
# --------------------------------------------------

def leer_csv(fichero):
    with open(fichero, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def leer_nodos():
    nodos = {}
    for fila in leer_csv(DATOS / "nodes.csv"):
        nodos[int(fila["id"])] = {"ply": int(fila["ply"]), "secuencia": fila["secuencia"]}
    return nodos


def leer_salida(franja):
    """Extrae del texto que imprime el C++ los ciclos y los atajos por transposicion."""
    fichero = RESULTADOS / f"salida_{franja}.txt"
    if not fichero.exists():
        return {}
    texto = fichero.read_text(encoding="utf-8")
    datos = {}
    for clave, patron in [
        ("ciclos", r"Arcos de retroceso \(ciclos\): (\d+)"),
        ("atajos", r"nivel < ply \(atajos por transposicion\): (\d+)"),
        ("nivel_mayor", r"nivel > ply \(en el grafo total seria un ERROR\): (\d+)"),
    ]:
        encontrado = re.search(patron, texto)
        if encontrado:
            datos[clave] = int(encontrado.group(1))
    return datos


# --------------------------------------------------
# GRAFICA 1 Y 2: BFS POR NIVELES
# --------------------------------------------------

def graficas_bfs():
    bfs = {f: leer_csv(RESULTADOS / f"bfs_{f}.csv") for f in FRANJAS}

    # 1. Posiciones distintas por nivel
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for franja in FRANJAS:
        niveles = [int(fila["nivel"]) for fila in bfs[franja]]
        nodos = [int(fila["nodos"]) for fila in bfs[franja]]
        ax.plot(niveles, nodos, color=COLORES[franja], marker="o", markersize=5,
                label=NOMBRES[franja])
    ax.set_yscale("log")
    ax.set_xlabel("Nivel del BFS (medias jugadas desde la posicion inicial)")
    ax.set_ylabel("Posiciones distintas (escala logaritmica)")
    ax.set_title("Crecimiento del numero de posiciones por nivel")
    ax.set_xticks(range(0, max(int(fila["nivel"]) for fila in bfs["total"]) + 1))
    ax.legend()
    fig.savefig(GRAFICOS / "1_posiciones_por_nivel.png")
    plt.close(fig)

    # 2. Ramificacion media por nivel (el ultimo nivel es el corte en MAX_PLY:
    #    todos sus nodos son hojas por construccion, asi que no se dibuja)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for franja in FRANJAS:
        filas = bfs[franja][:-1]
        niveles = [int(fila["nivel"]) for fila in filas]
        ramificacion = [float(fila["ramificacion_media"]) for fila in filas]
        ax.plot(niveles, ramificacion, color=COLORES[franja], marker="o", markersize=5,
                label=NOMBRES[franja])
    ax.axhline(1, color=TINTA_SECUNDARIA, linewidth=1, linestyle="--")
    ax.text(0.2, 1.05, "1 continuacion por posicion", color=TINTA_SECUNDARIA, fontsize=9)
    ax.set_yscale("log")
    ax.set_xlabel("Nivel del BFS")
    ax.set_ylabel("Jugadas distintas por posicion (media, escala log.)")
    ax.set_title("Ramificacion media por nivel (sin el nivel del corte)")
    ax.legend()
    fig.savefig(GRAFICOS / "2_ramificacion_por_nivel.png")
    plt.close(fig)

    return bfs


# --------------------------------------------------
# GRAFICA 3: DISTRIBUCION DE GRADOS
# --------------------------------------------------

def grafica_grados():
    grados = {f: leer_csv(RESULTADOS / f"grados_{f}.csv") for f in FRANJAS}

    fig, ax = plt.subplots(figsize=(9, 5.5))
    for franja in FRANJAS:
        # Solo los nodos con continuacion en esta franja (grado de salida >= 1):
        # las hojas y los nodos que no pertenecen a la franja no cuentan.
        conteo = Counter(int(f["grado_salida"]) for f in grados[franja]
                         if int(f["grado_salida"]) > 0)
        ks = sorted(conteo)
        ax.plot(ks, [conteo[k] for k in ks], color=COLORES[franja], marker="o",
                markersize=5, linewidth=1.5, label=NOMBRES[franja])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Grado de salida (jugadas distintas desde la posicion)")
    ax.set_ylabel("Numero de posiciones")
    ax.set_title("Distribucion del grado de salida (escala log-log)")
    ax.legend()
    fig.savefig(GRAFICOS / "3_distribucion_grados.png")
    plt.close(fig)

    return grados


# --------------------------------------------------
# GRAFICA 4: PRIMERAS JUGADAS POR FRANJA
# --------------------------------------------------

def grafica_primeras_jugadas():
    porcentajes = {}
    for franja in FRANJAS:
        desde_inicio = Counter()
        for fila in leer_csv(DATOS / f"edges_{franja}.csv"):
            if fila["origen"] == "0":
                desde_inicio[fila["san"]] += int(fila["partidas"])
        total = sum(desde_inicio.values())
        porcentajes[franja] = {san: 100 * n / total for san, n in desde_inicio.items()}

    # Las 6 primeras jugadas mas frecuentes en el total; el resto, "Otras"
    top = sorted(porcentajes["total"], key=porcentajes["total"].get, reverse=True)[:6]
    categorias = top + ["Otras"]
    franjas_elo = ["bajo", "medio", "alto"]

    fig, ax = plt.subplots(figsize=(10, 5.5))
    ancho = 0.26
    for i, franja in enumerate(franjas_elo):
        valores = [porcentajes[franja].get(san, 0) for san in top]
        valores.append(100 - sum(valores))
        xs = [j + (i - 1) * ancho for j in range(len(categorias))]
        barras = ax.bar(xs, valores, width=ancho - 0.03, color=COLORES[franja],
                        label=NOMBRES[franja])
        ax.bar_label(barras, fmt="%.0f", fontsize=8, color=TINTA_SECUNDARIA, padding=2)
    ax.set_xticks(range(len(categorias)))
    ax.set_xticklabels(["1." + san if san != "Otras" else san for san in categorias])
    ax.set_ylabel("% de las partidas de la franja")
    ax.set_title("Primera jugada de las blancas segun el nivel de los jugadores")
    ax.grid(axis="x", visible=False)
    ax.legend()
    fig.savefig(GRAFICOS / "4_primeras_jugadas.png")
    plt.close(fig)

    return porcentajes, top


# --------------------------------------------------
# GRAFICA 5: RESULTADOS DE LAS APERTURAS MAS JUGADAS
# --------------------------------------------------

def grafica_resultados(nodos):
    # Aperturas de 2 medias jugadas: aristas de una posicion de ply 1 a una de
    # ply 2, sumadas por posicion de destino (p. ej. "e4 e5").
    aperturas = defaultdict(lambda: [0, 0, 0, 0])   # partidas, blancas, tablas, negras
    for fila in leer_csv(DATOS / "edges_total.csv"):
        origen, destino = int(fila["origen"]), int(fila["destino"])
        if nodos[origen]["ply"] == 1 and nodos[destino]["ply"] == 2:
            a = aperturas[destino]
            a[0] += int(fila["partidas"])
            a[1] += int(fila["blancas"])
            a[2] += int(fila["tablas"])
            a[3] += int(fila["negras"])

    top = sorted(aperturas, key=lambda d: aperturas[d][0], reverse=True)[:10]
    top.reverse()   # la mas jugada arriba

    etiquetas = [f"{nodos[d]['secuencia']}  ({aperturas[d][0]} partidas)" for d in top]
    pct = [[100 * aperturas[d][k] / aperturas[d][0] for d in top] for k in (1, 2, 3)]

    fig, ax = plt.subplots(figsize=(10, 6))
    izquierda = [0] * len(top)
    for valores, nombre, color in zip(
        pct,
        ["Ganan blancas", "Tablas", "Ganan negras"],
        ["#d9d9d9", "#9c9c9c", "#404040"],
    ):
        ax.barh(etiquetas, valores, left=izquierda, color=color, label=nombre,
                edgecolor="white", linewidth=2, height=0.7)
        izquierda = [a + b for a, b in zip(izquierda, valores)]
    for i, valor in enumerate(pct[0]):
        ax.text(valor - 1.5, i, f"{valor:.0f}%", ha="right", va="center",
                fontsize=9, color=TINTA)
    ax.axvline(50, color=TINTA, linewidth=1, linestyle=":")
    ax.set_xlim(0, 100)
    ax.set_xlabel("% de las partidas")
    ax.set_title("Resultados de las 10 aperturas (2 medias jugadas) mas jugadas")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3)
    fig.savefig(GRAFICOS / "5_resultados_aperturas.png")
    plt.close(fig)


# --------------------------------------------------
# TABLA RESUMEN
# --------------------------------------------------

def tabla_resumen(bfs, grados):
    filas = []
    for franja in FRANJAS:
        g = grados[franja]
        # Nodos del grafo de la franja: los que tienen alguna arista, mas el inicial
        usados = [f for f in g if int(f["grado_entrada"]) > 0 or int(f["grado_salida"]) > 0
                  or f["id"] == "0"]
        aristas = sum(int(f["grado_salida"]) for f in g)
        transposiciones = sum(1 for f in g if int(f["grado_entrada"]) > 1)
        partidas = sum(int(f["partidas"]) for f in g if f["id"] == "0")
        salida = leer_salida(franja)
        filas.append({
            "franja": franja,
            "partidas_desde_inicio": partidas,
            "nodos": len(usados),
            "aristas": aristas,
            "transposiciones": transposiciones,
            "pct_transposiciones": round(100 * transposiciones / len(usados), 2),
            "nodos_ultimo_nivel": bfs[franja][-1]["nodos"],
            "ciclos": salida.get("ciclos", ""),
            "atajos": salida.get("atajos", ""),
        })

    with open(RESULTADOS / "tabla_resumen.csv", "w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        escritor.writeheader()
        escritor.writerows(filas)

    print("\n--- TABLA RESUMEN POR FRANJA ---")
    cabecera = list(filas[0].keys())
    print(" | ".join(cabecera))
    for fila in filas:
        print(" | ".join(str(fila[c]) for c in cabecera))


# --------------------------------------------------
# PROGRAMA PRINCIPAL
# --------------------------------------------------

def main():
    GRAFICOS.mkdir(parents=True, exist_ok=True)
    nodos = leer_nodos()

    bfs = graficas_bfs()
    grados = grafica_grados()
    porcentajes, top = grafica_primeras_jugadas()
    grafica_resultados(nodos)
    tabla_resumen(bfs, grados)

    print("\n--- PRIMERA JUGADA (% de partidas) ---")
    print("jugada | " + " | ".join(FRANJAS))
    for san in top:
        print(f"1.{san} | " + " | ".join(f"{porcentajes[f].get(san, 0):.1f}" for f in FRANJAS))

    print("\nGraficas guardadas en:", GRAFICOS)


if __name__ == "__main__":
    main()
