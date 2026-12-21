"""
Visualizacion del "esqueleto" del grafo de aperturas.

El grafo completo (436.169 nodos) no se puede dibujar, asi que se dibuja el
subgrafo de las jugadas populares: aristas jugadas en al menos UMBRAL partidas,
hasta una profundidad maxima, y siempre conectadas con la posicion inicial.

Genera en results/graficos/:
  grafo_interactivo.html   grafo interactivo (abrir en el navegador)
  6_subgrafo_aperturas.png imagen estatica para la memoria

Codificacion visual:
  - tamano del nodo:  partidas que llegan a la posicion
  - color del nodo:   % de victorias de las blancas (azul = favorece a blancas,
                      naranja = favorece a negras, gris = equilibrado)
  - grosor de arista: partidas que hacen la jugada
  - borde negro:      transposicion (se llega por mas de un camino del subgrafo)

Uso:
  python src/python/visualizarGrafo.py
  python src/python/visualizarGrafo.py --umbral 300 --profundidad 6 --franja alto
"""

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from pyvis.network import Network

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / "data" / "processed"
GRAFICOS = RAIZ / "results" / "graficos"

# Escala divergente: naranja (ganan negras) - gris (50 %) - azul (ganan blancas)
ESCALA = LinearSegmentedColormap.from_list(
    "resultado", ["#f47230", "#bdbdbd", "#257de0"]
)
NORMA = Normalize(vmin=40, vmax=60)   # % de victorias de blancas


def leer_argumentos():
    p = argparse.ArgumentParser(description="Dibuja el subgrafo de aperturas populares.")
    p.add_argument("--franja", default="total", choices=["total", "bajo", "medio", "alto"])
    p.add_argument("--umbral", type=int, default=1000,
                   help="partidas minimas de una arista en el grafo interactivo (por defecto 1000)")
    p.add_argument("--profundidad", type=int, default=6,
                   help="profundidad maxima del grafo interactivo (por defecto 6)")
    p.add_argument("--umbral-png", type=int, default=2000,
                   help="partidas minimas en la imagen estatica (por defecto 2000)")
    p.add_argument("--profundidad-png", type=int, default=4,
                   help="profundidad maxima de la imagen estatica (por defecto 4)")
    return p.parse_args()


def leer_datos(franja):
    nodos = {}
    with open(DATOS / "nodes.csv", encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            nodos[int(fila["id"])] = {"ply": int(fila["ply"]), "secuencia": fila["secuencia"]}

    aristas = []
    with open(DATOS / f"edges_{franja}.csv", encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            aristas.append({
                "origen": int(fila["origen"]),
                "destino": int(fila["destino"]),
                "san": fila["san"],
                "partidas": int(fila["partidas"]),
                "blancas": int(fila["blancas"]),
                "tablas": int(fila["tablas"]),
                "negras": int(fila["negras"]),
            })
    return nodos, aristas


def seleccionar(nodos, aristas, umbral, profundidad):
    """Aristas populares conectadas con la posicion inicial.

    Se recorren por profundidad del origen; una arista entra si supera el
    umbral, no pasa de la profundidad maxima, avanza una media jugada y su
    origen ya esta en el subgrafo. Asi el dibujo nunca tiene trozos sueltos.
    """
    candidatas = [a for a in aristas
                  if a["partidas"] >= umbral
                  and nodos[a["destino"]]["ply"] <= profundidad
                  and nodos[a["destino"]]["ply"] == nodos[a["origen"]]["ply"] + 1]
    candidatas.sort(key=lambda a: (nodos[a["origen"]]["ply"], a["origen"], a["destino"]))

    incluidos = {0}
    elegidas = []
    for a in candidatas:
        if a["origen"] in incluidos:
            elegidas.append(a)
            incluidos.add(a["destino"])
    return incluidos, elegidas


def estadisticas_nodos(incluidos, elegidas, aristas):
    """Partidas que llegan a cada nodo y % de victorias de blancas (en todo el grafo)."""
    llegan = defaultdict(lambda: [0, 0, 0, 0])   # partidas, blancas, tablas, negras
    for a in aristas:
        if a["destino"] in incluidos:
            d = llegan[a["destino"]]
            d[0] += a["partidas"]; d[1] += a["blancas"]; d[2] += a["tablas"]; d[3] += a["negras"]
    # La posicion inicial: todas las partidas (las que salen de ella)
    for a in aristas:
        if a["origen"] == 0:
            d = llegan[0]
            d[0] += a["partidas"]; d[1] += a["blancas"]; d[2] += a["tablas"]; d[3] += a["negras"]

    entradas = defaultdict(int)
    for a in elegidas:
        entradas[a["destino"]] += 1
    return llegan, entradas


def color_hex(pct_blancas):
    r, g, b, _ = ESCALA(NORMA(pct_blancas))
    return "#{:02x}{:02x}{:02x}".format(int(r * 255), int(g * 255), int(b * 255))


def ultima_jugada(secuencia):
    if not secuencia:
        return "Inicio"
    jugadas = secuencia.split()
    n = len(jugadas)
    numero = (n + 1) // 2
    return f"{numero}.{jugadas[-1]}" if n % 2 == 1 else f"{numero}...{jugadas[-1]}"


# --------------------------------------------------
# GRAFO INTERACTIVO (pyvis)
# --------------------------------------------------

def grafo_interactivo(nodos, aristas, args):
    incluidos, elegidas = seleccionar(nodos, aristas, args.umbral, args.profundidad)
    llegan, entradas = estadisticas_nodos(incluidos, elegidas, aristas)
    maximo = max(d[0] for d in llegan.values())

    red = Network(height="850px", width="100%", directed=True,
                  cdn_resources="in_line", bgcolor="#ffffff", font_color="#191919")
    red.set_options("""
    {
      "layout": {"hierarchical": {"enabled": true, "direction": "LR",
                 "sortMethod": "directed", "levelSeparation": 230, "nodeSpacing": 45}},
      "physics": {"enabled": false},
      "edges": {"arrows": {"to": {"enabled": true, "scaleFactor": 0.5}},
                "color": {"color": "#9c9c9c", "highlight": "#191919"},
                "smooth": {"type": "cubicBezier", "forceDirection": "horizontal"}},
      "nodes": {"font": {"size": 16}},
      "interaction": {"hover": true, "tooltipDelay": 100}
    }
    """)

    for n in sorted(incluidos):
        partidas, b, t, ng = llegan[n]
        pct = 100 * b / partidas if partidas else 50
        transposicion = entradas[n] > 1
        info = (f"{nodos[n]['secuencia'] or 'Posicion inicial'}\n"
                f"Partidas: {partidas}\n"
                f"Blancas {pct:.1f} % · Tablas {100 * t / partidas:.1f} % · "
                f"Negras {100 * ng / partidas:.1f} %"
                + ("\nTRANSPOSICION: se llega por varios caminos" if transposicion else ""))
        red.add_node(
            n, label=ultima_jugada(nodos[n]["secuencia"]), title=info,
            level=nodos[n]["ply"], size=8 + 40 * math.sqrt(partidas / maximo),
            color={"background": color_hex(pct),
                   "border": "#191919" if transposicion else "#ffffff"},
            borderWidth=4 if transposicion else 1, shape="dot",
        )

    max_arista = max(a["partidas"] for a in elegidas)
    for a in elegidas:
        red.add_edge(a["origen"], a["destino"], title=f"{a['san']}: {a['partidas']} partidas",
                     width=1 + 9 * math.sqrt(a["partidas"] / max_arista))

    salida = GRAFICOS / "grafo_interactivo.html"
    red.write_html(str(salida), notebook=False)
    print(f"Grafo interactivo: {len(incluidos)} nodos, {len(elegidas)} aristas, "
          f"{sum(1 for n in incluidos if entradas[n] > 1)} transposiciones -> {salida}")


# --------------------------------------------------
# IMAGEN ESTATICA (matplotlib)
# --------------------------------------------------

def grafo_estatico(nodos, aristas, args):
    incluidos, elegidas = seleccionar(nodos, aristas, args.umbral_png, args.profundidad_png)
    llegan, entradas = estadisticas_nodos(incluidos, elegidas, aristas)

    # Posiciones por capas: x = profundidad; y = orden dentro de la capa,
    # colocando cada nodo cerca de sus padres para reducir cruces.
    padres = defaultdict(list)
    for a in elegidas:
        padres[a["destino"]].append(a["origen"])
    capas = defaultdict(list)
    for n in incluidos:
        capas[nodos[n]["ply"]].append(n)

    y = {0: 0.0}
    for ply in sorted(capas)[1:]:
        capa = capas[ply]
        capa.sort(key=lambda n: (sum(y[p] for p in padres[n]) / len(padres[n]), -llegan[n][0]))
        alto = len(capa) - 1
        for i, n in enumerate(capa):
            y[n] = i - alto / 2
    escala = max(len(c) for c in capas.values())
    pos = {n: (nodos[n]["ply"], y[n] * 10 / escala) for n in incluidos}

    fig, ax = plt.subplots(figsize=(14, 9))
    max_arista = max(a["partidas"] for a in elegidas)
    for a in elegidas:
        (x0, y0), (x1, y1) = pos[a["origen"]], pos[a["destino"]]
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color="#9c9c9c", shrinkA=9, shrinkB=9,
                                    lw=0.6 + 5 * math.sqrt(a["partidas"] / max_arista)))

    maximo = max(d[0] for d in llegan.values())
    for n in incluidos:
        partidas, b = llegan[n][0], llegan[n][1]
        pct = 100 * b / partidas
        transposicion = entradas[n] > 1
        ax.scatter(*pos[n], s=60 + 1400 * math.sqrt(partidas / maximo), color=color_hex(pct),
                   edgecolors="#191919" if transposicion else "white",
                   linewidths=2.5 if transposicion else 1.5, zorder=3)
        ax.annotate(ultima_jugada(nodos[n]["secuencia"]), pos[n], xytext=(0, -14),
                    textcoords="offset points", ha="center", va="top", fontsize=8,
                    color="#191919", zorder=4)

    ax.set_xticks(sorted(capas))
    ax.set_xticklabels([f"{p}" for p in sorted(capas)])
    ax.set_xlabel("Medias jugadas desde la posicion inicial")
    ax.set_yticks([])
    for lado in ["top", "right", "left"]:
        ax.spines[lado].set_visible(False)
    ax.set_title(f"Esqueleto del grafo de aperturas: jugadas con al menos "
                 f"{args.umbral_png} partidas", fontsize=13, fontweight="bold")

    barra = fig.colorbar(plt.cm.ScalarMappable(norm=NORMA, cmap=ESCALA), ax=ax,
                         fraction=0.025, pad=0.01)
    barra.set_label("% de victorias de las blancas")
    ax.text(0.0, -0.08, "Tamano: partidas que llegan a la posicion · Grosor: partidas que hacen "
            "la jugada · Borde negro: transposicion", transform=ax.transAxes,
            fontsize=9, color="#666666")

    salida = GRAFICOS / "6_subgrafo_aperturas.png"
    fig.savefig(salida, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Imagen estatica: {len(incluidos)} nodos, {len(elegidas)} aristas -> {salida}")


def main():
    args = leer_argumentos()
    GRAFICOS.mkdir(parents=True, exist_ok=True)
    nodos, aristas = leer_datos(args.franja)
    grafo_interactivo(nodos, aristas, args)
    grafo_estatico(nodos, aristas, args)


if __name__ == "__main__":
    main()
