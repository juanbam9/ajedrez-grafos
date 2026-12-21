"""
Preprocesado de las partidas de Lichess.

Lee el PGN comprimido, recorre las primeras MAX_PLY medias jugadas de cada
partida valida y genera los ficheros que carga el programa en C++:

  data/processed/nodes.csv          id,ply,epd,secuencia   (comun a todos)
  data/processed/edges_total.csv    origen,destino,san,partidas,blancas,tablas,negras
  data/processed/edges_bajo.csv     media de ELO < 1518      (primer tercio)
  data/processed/edges_medio.csv    media de ELO 1518 - 1672 (segundo tercio)
  data/processed/edges_alto.csv     media de ELO >= 1673     (tercer tercio)
  data/processed/resumen.txt        estadisticas del procesamiento

Uso:
  python src/python/procesaPartidas.py                    # todas las partidas
  python src/python/procesaPartidas.py --max-games 1000   # prueba rapida
"""

import argparse
import io
from pathlib import Path

import chess
import chess.pgn
import zstandard


# --------------------------------------------------
# 1. CONFIGURACION
# --------------------------------------------------

RAIZ = Path(__file__).resolve().parents[2]

FICHERO = (
    RAIZ / "data" / "raw"
    / "lichess_db_standard_rated_2013-01.pgn.zst"
)

SALIDA = RAIZ / "data" / "processed"

FRANJAS = ["total", "bajo", "medio", "alto"]

RESULTADOS_VALIDOS = ["1-0", "0-1", "1/2-1/2"]

# Cortes de las franjas de ELO: terciles de la media de ELO de las 121.114
# partidas validas (1517.5 y 1673). Asi cada franja tiene un tercio de las
# partidas y la comparacion entre ellas es justa. Con cortes fijos en 1500 y
# 2000, la franja alta solo tenia 1.812 partidas (1,5 %).
CORTE_BAJO = 1518   # media < 1518          -> bajo
CORTE_ALTO = 1673   # 1518 <= media < 1673  -> medio; media >= 1673 -> alto


def leer_argumentos():
    parser = argparse.ArgumentParser(
        description="Construye el grafo de aperturas a partir del PGN de Lichess."
    )
    parser.add_argument(
        "--max-ply", type=int, default=12,
        help="Numero maximo de medias jugadas por partida (por defecto 12)"
    )
    parser.add_argument(
        "--max-games", type=int, default=None,
        help="Numero maximo de partidas a leer (por defecto, todas)"
    )
    return parser.parse_args()


# --------------------------------------------------
# 2. ESTRUCTURAS PARA GUARDAR EL GRAFO
# --------------------------------------------------

# Cada posicion EPD tiene un identificador unico, comun a todas las franjas.
nodos = {}

# Un diccionario de aristas por franja:
# aristas[franja][(origen, destino, san)] = contadores
aristas = {franja: {} for franja in FRANJAS}

# Contadores de partidas.
leidas = 0
validas = {franja: 0 for franja in FRANJAS}
resultados = {franja: {"1-0": 0, "1/2-1/2": 0, "0-1": 0} for franja in FRANJAS}
descartes = {
    "errores de lectura": 0,
    "resultado no valido": 0,
    "ELO desconocido": 0,
    "sin jugadas": 0,
}


# --------------------------------------------------
# 3. FUNCION PARA REGISTRAR NODOS
# --------------------------------------------------

def registrar_nodo(epd, ply, secuencia):

    if epd not in nodos:

        identificador = len(nodos)

        nodos[epd] = {
            "id": identificador,
            "ply": ply,
            "secuencia": secuencia
        }

    else:

        nodo = nodos[epd]

        # Conservamos la profundidad minima y su secuencia.
        if ply < nodo["ply"]:
            nodo["ply"] = ply
            nodo["secuencia"] = secuencia

    return nodos[epd]["id"]


# --------------------------------------------------
# 4. COMPROBAR LOS DATOS DE UNA PARTIDA
# --------------------------------------------------

def motivo_descarte(partida):
    """Devuelve el motivo por el que se descarta la partida, o None si es valida."""

    if partida.errors:
        return "errores de lectura"

    if partida.headers.get("Result", "?") not in RESULTADOS_VALIDOS:
        return "resultado no valido"

    elo_blancas = partida.headers.get("WhiteElo", "?")
    elo_negras = partida.headers.get("BlackElo", "?")

    if not elo_blancas.isdigit() or not elo_negras.isdigit():
        return "ELO desconocido"

    if partida.next() is None:
        return "sin jugadas"

    return None


def franja_elo(partida):
    """Franja segun la media del ELO de los dos jugadores."""

    media = (
        int(partida.headers["WhiteElo"])
        + int(partida.headers["BlackElo"])
    ) / 2

    if media < CORTE_BAJO:
        return "bajo"
    if media < CORTE_ALTO:
        return "medio"
    return "alto"


# --------------------------------------------------
# 5. PROCESAR UNA PARTIDA
# --------------------------------------------------

def procesar_partida(partida, max_ply):

    tablero = partida.board()

    resultado = partida.headers["Result"]

    blancas = 1 if resultado == "1-0" else 0
    tablas = 1 if resultado == "1/2-1/2" else 0
    negras = 1 if resultado == "0-1" else 0

    secuencia = []

    # La posicion inicial se registra primero: es siempre el nodo 0.
    registrar_nodo(tablero.epd(), 0, "")

    # Una partida que repite posiciones puede usar dos veces la misma
    # arista: la contamos una sola vez por partida.
    aristas_partida = set()

    for ply, movimiento in enumerate(
        partida.mainline_moves(), start=1
    ):

        if ply > max_ply:
            break

        # Posicion antes del movimiento.
        origen_id = registrar_nodo(
            tablero.epd(),
            ply - 1,
            " ".join(secuencia)
        )

        # Notacion del movimiento (antes de ejecutarlo).
        san = tablero.san(movimiento)

        tablero.push(movimiento)
        secuencia.append(san)

        # Posicion despues del movimiento.
        destino_id = registrar_nodo(
            tablero.epd(),
            ply,
            " ".join(secuencia)
        )

        aristas_partida.add((origen_id, destino_id, san))

    # Cada partida suma en el grafo total y en el de su franja de ELO.
    for franja in ["total", franja_elo(partida)]:

        validas[franja] += 1
        resultados[franja][resultado] += 1

        for clave in aristas_partida:

            if clave not in aristas[franja]:
                aristas[franja][clave] = {
                    "partidas": 0,
                    "blancas": 0,
                    "tablas": 0,
                    "negras": 0
                }

            datos = aristas[franja][clave]
            datos["partidas"] += 1
            datos["blancas"] += blancas
            datos["tablas"] += tablas
            datos["negras"] += negras


# --------------------------------------------------
# 6. EXPORTAR LOS CSV
# --------------------------------------------------
# El C++ parte cada linea por comas y no entiende comillas, asi que
# escribimos las lineas a mano. Ningun campo contiene comas (EPD, SAN y
# secuencias de jugadas no las usan).

def exportar_nodos(fichero):

    with open(fichero, "w", encoding="utf-8", newline="\n") as f:

        f.write("id,ply,epd,secuencia\n")

        # Los nodos se escriben en orden de id (0, 1, 2, ...).
        for epd, nodo in sorted(nodos.items(), key=lambda par: par[1]["id"]):
            f.write(f"{nodo['id']},{nodo['ply']},{epd},{nodo['secuencia']}\n")


def exportar_aristas(fichero, aristas_franja):

    with open(fichero, "w", encoding="utf-8", newline="\n") as f:

        f.write("origen,destino,san,partidas,blancas,tablas,negras\n")

        # Orden fijo por (origen, destino, san): la salida es identica en
        # cada ejecucion (el orden de un set de Python cambia entre
        # ejecuciones).
        for clave in sorted(aristas_franja):

            origen, destino, san = clave
            d = aristas_franja[clave]

            f.write(
                f"{origen},{destino},{san},{d['partidas']},"
                f"{d['blancas']},{d['tablas']},{d['negras']}\n"
            )


def escribir_resumen(fichero, args):

    nodos_franja = {}
    for franja in FRANJAS:
        usados = {0}
        for origen, destino, _ in aristas[franja]:
            usados.add(origen)
            usados.add(destino)
        nodos_franja[franja] = len(usados)

    lineas = [
        "RESUMEN DEL PREPROCESADO",
        "=" * 40,
        f"Fichero: {FICHERO.name}",
        f"Profundidad maxima (max-ply): {args.max_ply}",
        f"Limite de partidas (max-games): {args.max_games or 'todas'}",
        "",
        f"Partidas leidas: {leidas}",
        f"Partidas descartadas: {sum(descartes.values())}",
    ]
    for motivo, cantidad in descartes.items():
        lineas.append(f"  - {motivo}: {cantidad}")

    lineas += ["", "Partidas validas por franja:"]
    for franja in FRANJAS:
        lineas.append(f"  - {franja}: {validas[franja]}")

    lineas += ["", "Resultados por franja (blancas / tablas / negras):"]
    for franja in FRANJAS:
        r = resultados[franja]
        lineas.append(
            f"  - {franja}: {r['1-0']} / {r['1/2-1/2']} / {r['0-1']}"
        )

    lineas += ["", f"Nodos en nodes.csv: {len(nodos)}", "",
               "Grafo por franja (nodos usados / aristas):"]
    for franja in FRANJAS:
        lineas.append(
            f"  - {franja}: {nodos_franja[franja]} nodos, "
            f"{len(aristas[franja])} aristas"
        )

    texto = "\n".join(lineas) + "\n"

    with open(fichero, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)

    return texto


# --------------------------------------------------
# 7. PROGRAMA PRINCIPAL
# --------------------------------------------------

def main():
    global leidas

    args = leer_argumentos()

    print("Comprobando archivo...")

    if not FICHERO.exists():
        raise FileNotFoundError(
            f"{FICHERO}\nEjecuta antes: python src/python/download.py"
        )

    print("Comenzando procesamiento...")

    archivo = open(FICHERO, "rb")
    lector = zstandard.ZstdDecompressor().stream_reader(archivo)
    texto = io.TextIOWrapper(lector, encoding="utf-8")

    try:

        while args.max_games is None or leidas < args.max_games:

            partida = chess.pgn.read_game(texto)

            if partida is None:
                break

            leidas += 1

            motivo = motivo_descarte(partida)

            if motivo is not None:
                descartes[motivo] += 1
            else:
                procesar_partida(partida, args.max_ply)

            if leidas % 10000 == 0:
                print("Partidas leidas:", leidas)

    finally:
        texto.close()

    SALIDA.mkdir(parents=True, exist_ok=True)

    exportar_nodos(SALIDA / "nodes.csv")

    for franja in FRANJAS:
        exportar_aristas(SALIDA / f"edges_{franja}.csv", aristas[franja])

    print()
    print(escribir_resumen(SALIDA / "resumen.txt", args))
    print("Ficheros creados en:", SALIDA)


if __name__ == "__main__":
    main()
