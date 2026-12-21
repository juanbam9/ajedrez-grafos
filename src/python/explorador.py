"""
Explorador web de aperturas.

Genera results/explorador.html, una pagina que se abre en el navegador (sin
conexion ni instalacion) para recorrer el grafo de aperturas jugada a jugada:

  - tablero con la posicion actual y la ultima jugada resaltada
  - planilla con las jugadas recorridas (clic para volver atras)
  - jugadas siguientes con partidas, porcentaje y resultados
  - selector de franja de ELO (total, bajo, medio, alto)
  - aviso de transposicion cuando se llega a la posicion por varios caminos
  - probabilidad del camino recorrido y nombre de la apertura (data/aperturas.txt)

La pagina no calcula ningun algoritmo del analisis: solo presenta los datos del
grafo (nodes.csv y edges_<franja>.csv). Para que el fichero sea manejable se
incluyen solo las posiciones a las que llegan al menos --minimo partidas.

Uso:
  python src/python/explorador.py               # posiciones con >= 30 partidas
  python src/python/explorador.py --minimo 10   # mas posiciones (fichero mayor)
"""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import chess

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / "data" / "processed"
SALIDA = RAIZ / "results" / "explorador.html"
APERTURAS = RAIZ / "data" / "aperturas.txt"

FRANJAS = ["total", "bajo", "medio", "alto"]
NOMBRES_FRANJA = {
    "total": "Todas",
    "bajo": "ELO bajo (<1518)",
    "medio": "ELO medio (1518-1672)",
    "alto": "ELO alto (>=1673)",
}


def leer_argumentos():
    p = argparse.ArgumentParser(description="Genera el explorador web de aperturas.")
    p.add_argument("--minimo", type=int, default=30,
                   help="partidas minimas para incluir una posicion (por defecto 30)")
    return p.parse_args()


def leer_csv(fichero):
    with open(fichero, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    args = leer_argumentos()

    nodos = {int(f["id"]): f for f in leer_csv(DATOS / "nodes.csv")}

    # aristas[franja][(origen, destino, san)] = [partidas, blancas, tablas, negras]
    aristas = {}
    for franja in FRANJAS:
        aristas[franja] = {}
        for f in leer_csv(DATOS / f"edges_{franja}.csv"):
            clave = (int(f["origen"]), int(f["destino"]), f["san"])
            aristas[franja][clave] = [int(f["partidas"]), int(f["blancas"]),
                                      int(f["tablas"]), int(f["negras"])]

    # Partidas que llegan a cada posicion y partidas que salen de ella, por franja
    llegan = {fr: defaultdict(lambda: [0, 0, 0, 0]) for fr in FRANJAS}
    salen = {fr: defaultdict(int) for fr in FRANJAS}
    for fr in FRANJAS:
        for (o, d, _), v in aristas[fr].items():
            for i in range(4):
                llegan[fr][d][i] += v[i]
            salen[fr][o] += v[0]
        # A la posicion inicial "llegan" todas las partidas de la franja
        for (o, _, _), v in aristas[fr].items():
            if o == 0:
                for i in range(4):
                    llegan[fr][0][i] += v[i]

    # Posiciones incluidas: las que alcanzan el minimo de partidas en el total
    incluidos = {n for n, v in llegan["total"].items() if v[0] >= args.minimo}
    incluidos.add(0)

    # Indice compacto para la pagina
    orden = sorted(incluidos)
    indice = {n: i for i, n in enumerate(orden)}

    posiciones = []
    for n in orden:
        posiciones.append({
            "epd": nodos[n]["epd"],
            "sec": nodos[n]["secuencia"],
            "ply": int(nodos[n]["ply"]),
            "st": [llegan[fr][n] for fr in FRANJAS],          # [p, b, t, n] por franja
            "sal": [salen[fr][n] for fr in FRANJAS],          # partidas que salen, por franja
            "jug": [],                                       # jugadas siguientes
            "ent": [],                                       # jugadas que llegan aqui
        })

    for (o, d, san), v in aristas["total"].items():
        if o in incluidos and d in incluidos:
            tablero = chess.Board(nodos[o]["epd"] + " 0 1")
            movimiento = tablero.parse_san(san)
            jugada = {
                "san": san,
                "a": indice[d],
                "de": chess.square_name(movimiento.from_square),
                "ha": chess.square_name(movimiento.to_square),
                "st": [aristas[fr].get((o, d, san), [0, 0, 0, 0]) for fr in FRANJAS],
            }
            posiciones[indice[o]]["jug"].append(jugada)
            posiciones[indice[d]]["ent"].append({"desde": indice[o], "san": san})

    for p in posiciones:
        p["jug"].sort(key=lambda j: -j["st"][0][0])

    # Nombres de apertura: se recorren las secuencias de aperturas.txt por el grafo
    nombres = {}
    if APERTURAS.exists():
        por_san = {(o, san): d for (o, d, san) in aristas["total"]}
        for linea in APERTURAS.read_text(encoding="utf-8").splitlines():
            if not linea.strip() or linea.startswith("#") or ";" not in linea:
                continue
            nombre, secuencia = linea.split(";", 1)
            n = 0
            for san in secuencia.split():
                n = por_san.get((n, san))
                if n is None:
                    break
            if n is not None and n in indice:
                nombres[indice[n]] = nombre.strip()

    datos = {
        "franjas": [NOMBRES_FRANJA[fr] for fr in FRANJAS],
        "minimo": args.minimo,
        "pos": posiciones,
        "nombres": nombres,
    }

    html = PLANTILLA.replace("/*DATOS*/", json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(html, encoding="utf-8")

    num_jugadas = sum(len(p["jug"]) for p in posiciones)
    print(f"Explorador: {len(posiciones)} posiciones y {num_jugadas} jugadas "
          f"(minimo {args.minimo} partidas) -> {SALIDA}")
    print(f"Tamano: {SALIDA.stat().st_size / 1e6:.1f} MB. Abrelo con: xdg-open {SALIDA.relative_to(RAIZ)}")


PLANTILLA = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Explorador de aperturas · Lichess, enero de 2013</title>
<style>
  :root {
    --papel: #ffffff;
    --tinta: #1b2430;
    --tinta-suave: #5b6673;
    --linea: #d5dae0;
    --casilla-clara: #d9dee3;
    --casilla-oscura: #7c8b99;
    --marca: #e8c547;
    --accion: #2747a8;
    --blancas: #e9ecef;
    --tablas: #a7b0ba;
    --negras: #1b2430;
    --serif: "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif;
    --sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--papel); color: var(--tinta); font-family: var(--sans);
         font-size: 15px; line-height: 1.45; }
  .pagina { max-width: 1180px; margin: 0 auto; padding: 28px 24px 48px; }
  header { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between;
           gap: 12px 24px; border-bottom: 2px solid var(--tinta); padding-bottom: 14px; margin-bottom: 24px; }
  h1 { font-family: var(--serif); font-weight: 600; font-size: 30px; line-height: 1.1; margin: 0; }
  .origen { color: var(--tinta-suave); font-size: 14px; margin: 4px 0 0; }
  .franjas { display: flex; border: 1px solid var(--tinta); border-radius: 3px; overflow: hidden; }
  .franjas button { font: inherit; font-size: 13px; padding: 7px 12px; border: 0; background: var(--papel);
                    color: var(--tinta); cursor: pointer; border-left: 1px solid var(--tinta); }
  .franjas button:first-child { border-left: 0; }
  .franjas button[aria-pressed="true"] { background: var(--tinta); color: var(--papel); }
  .rejilla { display: grid; grid-template-columns: minmax(300px, 440px) 1fr; gap: 36px; align-items: start; }
  @media (max-width: 860px) { .rejilla { grid-template-columns: 1fr; } }

  /* Tablero */
  .tablero { display: grid; grid-template-columns: repeat(8, 1fr); aspect-ratio: 1; width: 100%;
             border: 2px solid var(--tinta); user-select: none; }
  .casilla { position: relative; display: flex; align-items: center; justify-content: center;
             font-size: clamp(26px, 4.6vw, 44px); line-height: 1; }
  .clara { background: var(--casilla-clara); } .oscura { background: var(--casilla-oscura); }
  .casilla.ultima::after, .casilla.previa::after { content: ""; position: absolute; inset: 0; }
  .casilla.ultima::after { background: rgba(232, 197, 71, .55); }
  .casilla.previa::after { box-shadow: inset 0 0 0 4px var(--accion); }
  .pieza { position: relative; z-index: 1; }
  .pieza.b { color: #fff; -webkit-text-stroke: 1.4px var(--tinta); paint-order: stroke fill; }
  .pieza.n { color: var(--tinta); }
  .coord { position: absolute; font-size: 10px; font-family: var(--sans); z-index: 1; opacity: .8; }
  .coord.fila { top: 2px; left: 3px; } .coord.col { bottom: 1px; right: 3px; }
  .clara .coord { color: var(--casilla-oscura); } .oscura .coord { color: var(--casilla-clara); }

  /* Planilla */
  .planilla { margin-top: 18px; border-top: 1px solid var(--tinta); }
  .planilla h2, .datos h2 { font-family: var(--serif); font-size: 18px; font-weight: 600; margin: 14px 0 8px; }
  .lista-jugadas { display: grid; grid-template-columns: 2.4em 1fr 1fr; font-family: var(--serif);
                   font-size: 17px; border-left: 1px solid var(--linea); }
  .lista-jugadas span, .lista-jugadas button { padding: 3px 8px; border-bottom: 1px solid var(--linea);
                   border-right: 1px solid var(--linea); text-align: left; }
  .lista-jugadas .num { color: var(--tinta-suave); text-align: right; font-variant-numeric: tabular-nums; }
  .lista-jugadas button { font: inherit; background: none; border-top: 0; border-left: 0; color: var(--tinta);
                          cursor: pointer; }
  .lista-jugadas button:hover { color: var(--accion); text-decoration: underline; }
  .lista-jugadas button.actual { background: var(--tinta); color: var(--papel); }
  .vacio { color: var(--tinta-suave); font-size: 14px; margin: 6px 0; }
  .botones { display: flex; gap: 8px; margin-top: 10px; }
  .boton { font: inherit; font-size: 13px; padding: 6px 12px; border: 1px solid var(--tinta); background: var(--papel);
           color: var(--tinta); border-radius: 3px; cursor: pointer; }
  .boton:disabled { opacity: .35; cursor: default; }

  /* Datos de la posicion */
  .nombre { font-family: var(--serif); font-size: 26px; line-height: 1.15; margin: 0 0 4px; font-weight: 600; }
  .secuencia { font-family: var(--serif); font-size: 17px; color: var(--tinta-suave); margin: 0 0 16px; }
  .cifras { display: flex; flex-wrap: wrap; gap: 8px 32px; margin-bottom: 12px; }
  .cifra b { display: block; font-size: 24px; font-variant-numeric: tabular-nums; font-weight: 600; }
  .cifra span { font-size: 13px; color: var(--tinta-suave); }
  .barra { display: flex; height: 22px; border: 1px solid var(--tinta); border-radius: 2px; overflow: hidden;
           font-size: 12px; font-variant-numeric: tabular-nums; }
  .barra div { display: flex; align-items: center; justify-content: center; white-space: nowrap; overflow: hidden; }
  .barra .w { background: var(--blancas); color: var(--tinta); }
  .barra .d { background: var(--tablas); color: var(--tinta); }
  .barra .l { background: var(--negras); color: var(--papel); }
  .leyenda { display: flex; gap: 16px; font-size: 12px; color: var(--tinta-suave); margin: 6px 0 0; }
  .leyenda i { display: inline-block; width: 10px; height: 10px; border: 1px solid var(--tinta); margin-right: 5px;
               vertical-align: -1px; }
  .aviso { border-left: 4px solid var(--accion); padding: 10px 14px; margin: 18px 0 4px; background: #f3f5fb; }
  .aviso p { margin: 0 0 6px; }
  .aviso button { font: inherit; font-family: var(--serif); background: none; border: 0; padding: 0;
                  color: var(--accion); text-decoration: underline; cursor: pointer; margin-right: 14px; }

  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th { text-align: left; font-weight: 600; font-size: 13px; color: var(--tinta-suave);
       border-bottom: 2px solid var(--tinta); padding: 6px 8px; }
  td { border-bottom: 1px solid var(--linea); padding: 6px 8px; vertical-align: middle; }
  td.n, th.n { text-align: right; }
  tbody tr { cursor: pointer; }
  tbody tr:hover, tbody tr:focus-visible { background: #eef1f6; outline: none; }
  td.jugada { font-family: var(--serif); font-size: 17px; font-weight: 600; color: var(--accion); white-space: nowrap; }
  td.resultado { width: 42%; }
  .resto td { color: var(--tinta-suave); cursor: default; }
  .resto:hover { background: none; }
  .nota { font-size: 13px; color: var(--tinta-suave); margin-top: 14px; max-width: 70ch; }
  button:focus-visible { outline: 3px solid var(--accion); outline-offset: 2px; }
</style>
</head>
<body>
<div class="pagina">
  <header>
    <div>
      <h1>Explorador de aperturas</h1>
      <p class="origen" id="origen"></p>
    </div>
    <div class="franjas" role="group" aria-label="Franja de ELO" id="franjas"></div>
  </header>

  <div class="rejilla">
    <section aria-label="Tablero y planilla">
      <div class="tablero" id="tablero" role="img" aria-label="Tablero"></div>
      <div class="botones">
        <button class="boton" id="inicio">Posición inicial</button>
        <button class="boton" id="atras">Deshacer jugada</button>
      </div>
      <div class="planilla">
        <h2>Planilla</h2>
        <div id="planilla"></div>
      </div>
    </section>

    <section class="datos" aria-live="polite">
      <p class="nombre" id="nombre"></p>
      <p class="secuencia" id="secuencia"></p>
      <div class="cifras" id="cifras"></div>
      <div id="barra"></div>
      <div class="leyenda">
        <span><i style="background:var(--blancas)"></i>Ganan blancas</span>
        <span><i style="background:var(--tablas)"></i>Tablas</span>
        <span><i style="background:var(--negras)"></i>Ganan negras</span>
      </div>
      <div id="aviso"></div>
      <h2>Jugadas siguientes</h2>
      <div id="jugadas"></div>
      <p class="nota" id="nota"></p>
    </section>
  </div>
</div>

<script>
const D = /*DATOS*/;
const PIEZAS = { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" };
const fmt = new Intl.NumberFormat("es-ES");
const pct = (x, total) => total ? (100 * x / total) : 0;
const p1 = x => x.toLocaleString("es-ES", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

let franja = 0;
let camino = [];        // lista de {de: posicion, j: jugada}
let marcadas = null;    // casillas resaltadas al pasar por una jugada

const actual = () => camino.length ? camino[camino.length - 1].j.a : 0;

function dibujarTablero() {
  const pos = D.pos[actual()];
  const filas = pos.epd.split(" ")[0].split("/");
  const ultima = camino.length ? camino[camino.length - 1].j : null;
  const tablero = document.getElementById("tablero");
  tablero.innerHTML = "";
  filas.forEach((fila, r) => {
    let c = 0;
    for (const ch of fila) {
      if (/\d/.test(ch)) { for (let k = 0; k < +ch; k++) tablero.appendChild(casilla(r, c++, null, ultima)); }
      else tablero.appendChild(casilla(r, c++, ch, ultima));
    }
  });
  tablero.setAttribute("aria-label", "Posición tras " + (pos.sec || "ninguna jugada"));
}

function casilla(r, c, pieza, ultima) {
  const nombre = "abcdefgh"[c] + (8 - r);
  const el = document.createElement("div");
  el.className = "casilla " + ((r + c) % 2 ? "oscura" : "clara");
  if (ultima && (nombre === ultima.de || nombre === ultima.ha)) el.classList.add("ultima");
  if (marcadas && (nombre === marcadas.de || nombre === marcadas.ha)) el.classList.add("previa");
  if (pieza) {
    const s = document.createElement("span");
    s.className = "pieza " + (pieza === pieza.toUpperCase() ? "b" : "n");
    s.textContent = PIEZAS[pieza.toLowerCase()];
    el.appendChild(s);
  }
  if (c === 0) el.insertAdjacentHTML("beforeend", `<span class="coord fila">${8 - r}</span>`);
  if (r === 7) el.insertAdjacentHTML("beforeend", `<span class="coord col">${"abcdefgh"[c]}</span>`);
  return el;
}

function textoJugadas(sans, desdePly) {
  return sans.map((s, i) => {
    const ply = desdePly + i + 1;
    return (ply % 2 === 1 ? Math.ceil(ply / 2) + ". " : (i === 0 ? Math.ceil(ply / 2) + "... " : "")) + s;
  }).join(" ");
}

function barra(st) {
  const [p, w, d, l] = st;
  if (!p) return '<div class="barra"></div>';
  const tramo = (cls, x) => {
    const v = pct(x, p);
    return `<div class="${cls}" style="width:${v}%">${v >= 9 ? p1(v) + " %" : ""}</div>`;
  };
  return `<div class="barra" role="img" aria-label="Blancas ${p1(pct(w, p))} %, tablas ${p1(pct(d, p))} %, negras ${p1(pct(l, p))} %">`
       + tramo("w", w) + tramo("d", d) + tramo("l", l) + "</div>";
}

function dibujarDatos() {
  const id = actual();
  const pos = D.pos[id];
  const st = pos.st[franja];
  const sans = camino.map(x => x.j.san);

  document.getElementById("nombre").textContent =
    D.nombres[id] || (camino.length ? "Tras " + camino.length + (camino.length === 1 ? " media jugada" : " medias jugadas")
                                    : "Posición inicial");
  document.getElementById("secuencia").textContent = sans.length ? textoJugadas(sans, 0) : "Todas las partidas empiezan aquí.";

  // Probabilidad del camino recorrido en la franja elegida (la misma medida que usa Dijkstra)
  let prob = 1;
  for (const x of camino) {
    const salen = D.pos[x.de].sal[franja];
    prob *= salen ? x.j.st[franja][0] / salen : 0;
  }
  const total0 = D.pos[0].st[franja][0];
  document.getElementById("cifras").innerHTML =
      `<div class="cifra"><b>${fmt.format(st[0])}</b><span>partidas llegan aquí</span></div>`
    + `<div class="cifra"><b>${p1(pct(st[0], total0))} %</b><span>del total de la franja</span></div>`
    + (camino.length ? `<div class="cifra"><b>${prob >= 0.0001 ? (100 * prob).toLocaleString("es-ES", {maximumSignificantDigits: 3}) : "<0,01"} %</b><span>probabilidad de este orden de jugadas</span></div>` : "");
  document.getElementById("barra").innerHTML = barra(st);

  // Transposicion: varias jugadas distintas llegan a esta posicion
  const aviso = document.getElementById("aviso");
  if (pos.ent.length > 1) {
    const enlaces = pos.ent.map(e => {
      const previa = D.pos[e.desde];
      const texto = textoJugadas((previa.sec ? previa.sec.split(" ") : []).concat(e.san), 0);
      return `<button data-desde="${e.desde}" data-san="${e.san}">${texto}</button>`;
    }).join("");
    aviso.innerHTML = `<div class="aviso"><p><b>Transposición.</b> A esta posición se llega por ${pos.ent.length} caminos distintos del grafo:</p>${enlaces}</div>`;
    aviso.querySelectorAll("button").forEach(b => b.addEventListener("click", () => {
      const previa = D.pos[+b.dataset.desde];
      irA((previa.sec ? previa.sec.split(" ") : []).concat(b.dataset.san));
    }));
  } else aviso.innerHTML = "";

  // Jugadas siguientes
  const cont = document.getElementById("jugadas");
  const salen = pos.sal[franja];
  const jugadas = pos.jug.filter(j => j.st[franja][0] > 0)
                         .sort((a, b) => b.st[franja][0] - a.st[franja][0]);
  if (!jugadas.length) {
    cont.innerHTML = `<p class="vacio">${pos.ply >= 12 || salen === 0
      ? "El análisis llega hasta la media jugada 12: aquí termina el grafo."
      : "Ninguna continuación supera el mínimo de " + D.minimo + " partidas en esta franja."}</p>`;
  } else {
    const plyJugada = camino.length + 1;
    const etiqueta = j => (plyJugada % 2 ? Math.ceil(plyJugada / 2) + ". " : Math.ceil(plyJugada / 2) + "... ") + j.san;
    const mostradas = jugadas.reduce((s, j) => s + j.st[franja][0], 0);
    cont.innerHTML = `<table><thead><tr><th>Jugada</th><th class="n">Partidas</th><th class="n">%</th><th>Resultados</th></tr></thead><tbody>`
      + jugadas.map((j, i) => `<tr tabindex="0" data-i="${i}"><td class="jugada">${etiqueta(j)}</td>`
          + `<td class="n">${fmt.format(j.st[franja][0])}</td><td class="n">${p1(pct(j.st[franja][0], salen))}</td>`
          + `<td class="resultado">${barra(j.st[franja])}</td></tr>`).join("")
      + (salen - mostradas > 0 ? `<tr class="resto"><td>Otras</td><td class="n">${fmt.format(salen - mostradas)}</td><td class="n">${p1(pct(salen - mostradas, salen))}</td><td></td></tr>` : "")
      + "</tbody></table>";
    cont.querySelectorAll("tbody tr[data-i]").forEach(tr => {
      const j = jugadas[+tr.dataset.i];
      tr.addEventListener("click", () => jugar(j));
      tr.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); jugar(j); } });
      tr.addEventListener("mouseenter", () => { marcadas = j; dibujarTablero(); });
      tr.addEventListener("mouseleave", () => { marcadas = null; dibujarTablero(); });
    });
  }
}

function dibujarPlanilla() {
  const cont = document.getElementById("planilla");
  if (!camino.length) { cont.innerHTML = '<p class="vacio">Elige una jugada para empezar a recorrer el grafo.</p>'; return; }
  let html = '<div class="lista-jugadas">';
  for (let i = 0; i < camino.length; i += 2) {
    html += `<span class="num">${i / 2 + 1}.</span>`;
    for (const k of [i, i + 1]) {
      html += k < camino.length
        ? `<button data-k="${k}" class="${k === camino.length - 1 ? "actual" : ""}">${camino[k].j.san}</button>`
        : "<span></span>";
    }
  }
  cont.innerHTML = html + "</div>";
  cont.querySelectorAll("button").forEach(b => b.addEventListener("click", () => {
    camino = camino.slice(0, +b.dataset.k + 1); dibujar();
  }));
}

function dibujar() {
  marcadas = null;
  dibujarTablero(); dibujarDatos(); dibujarPlanilla();
  document.getElementById("atras").disabled = !camino.length;
  document.getElementById("inicio").disabled = !camino.length;
}

function jugar(j) { camino.push({ de: actual(), j }); dibujar(); }

function irA(sans) {
  camino = [];
  for (const san of sans) {
    const j = D.pos[actual()].jug.find(x => x.san === san);
    if (!j) break;
    camino.push({ de: actual(), j });
  }
  dibujar();
}

// Controles
document.getElementById("origen").textContent =
  fmt.format(D.pos[0].st[0][0]) + " partidas de Lichess (enero de 2013) · posiciones con al menos " + D.minimo + " partidas";
const franjas = document.getElementById("franjas");
D.franjas.forEach((nombre, i) => {
  const b = document.createElement("button");
  b.textContent = nombre;
  b.setAttribute("aria-pressed", i === 0);
  b.addEventListener("click", () => {
    franja = i;
    franjas.querySelectorAll("button").forEach((x, k) => x.setAttribute("aria-pressed", k === i));
    dibujar();
  });
  franjas.appendChild(b);
});
document.getElementById("atras").addEventListener("click", () => { camino.pop(); dibujar(); });
document.getElementById("inicio").addEventListener("click", () => { camino = []; dibujar(); });
document.addEventListener("keydown", e => {
  if (e.key === "ArrowLeft" && camino.length) { camino.pop(); dibujar(); }
});
document.getElementById("nota").textContent =
  "Cada jugada es una arista del grafo y cada posición un vértice. Los porcentajes de la tabla se calculan sobre las partidas "
  + "que salen de la posición en la franja elegida. «Otras» agrupa las jugadas con menos de " + D.minimo + " partidas en total. "
  + "Usa la flecha izquierda del teclado para deshacer.";
dibujar();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
