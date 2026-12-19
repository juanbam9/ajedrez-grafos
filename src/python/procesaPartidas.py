

import chess
import chess.pgn
import zstandard
import io
import csv

from pathlib import Path


# --------------------------------------------------
# 1. CONFIGURACION
# --------------------------------------------------

RAIZ = Path(__file__).resolve().parents[2]

FICHERO = (
    RAIZ / "data" / "raw"
    / "lichess_db_standard_rated_2013-01.pgn.zst"
)

SALIDA = RAIZ / "data" / "processed"

MAX_PLY = 12
MAX_PARTIDAS = 121332


# --------------------------------------------------
# 2. ESTRUCTURAS PARA GUARDAR EL GRAFO
# --------------------------------------------------

# Cada posicion EPD tendra un identificador unico.
nodos = {}

# Cada movimiento conectara dos nodos.
aristas = {}

# Contadores de partidas.
leidas = 0
aceptadas = 0
descartadas = 0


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

        # Conservamos el camino mas corto conocido.
        if ply < nodo["ply"]:
            nodo["ply"] = ply
            nodo["secuencia"] = secuencia

    return nodos[epd]["id"]


# --------------------------------------------------
# 4. COMPROBAR LOS DATOS DE UNA PARTIDA
# --------------------------------------------------

def partida_valida(partida):

    resultado = partida.headers.get("Result", "?")

    elo_blancas = partida.headers.get("WhiteElo", "?")
    elo_negras = partida.headers.get("BlackElo", "?")

    if resultado not in ["1-0", "0-1", "1/2-1/2"]:
        return False

    if not elo_blancas.isdigit() or not elo_negras.isdigit():
        return False

    return True


# --------------------------------------------------
# 5. PROCESAR UNA PARTIDA
# --------------------------------------------------

def procesar_partida(partida):

    tablero = partida.board()

    resultado = partida.headers["Result"]

    # Guardamos el resultado de la partida.
    blancas = 1 if resultado == "1-0" else 0
    tablas = 1 if resultado == "1/2-1/2" else 0
    negras = 1 if resultado == "0-1" else 0

    secuencia = []

    # Registramos la posicion inicial.
    origen_epd = tablero.epd()

    origen_id = registrar_nodo(
        origen_epd, 0, ""
    )

    # Evitamos contar dos veces una misma arista
    # dentro de la misma partida.
    aristas_partida = set()

    for ply, movimiento in enumerate(
        partida.mainline_moves(), start=1
    ):

        if ply > MAX_PLY:
            break

        # Posicion antes del movimiento.
        origen_epd = tablero.epd()

        origen_id = registrar_nodo(
            origen_epd,
            ply - 1,
            " ".join(secuencia)
        )

        # Notacion del movimiento.
        san = tablero.san(movimiento)

        # Ejecutamos el movimiento.
        tablero.push(movimiento)

        # Posicion despues del movimiento.
        destino_epd = tablero.epd()

        secuencia.append(san)

        destino_id = registrar_nodo(
            destino_epd,
            ply,
            " ".join(secuencia)
        )

        # Identificamos la arista.
        clave = (origen_id, destino_id, san)

        aristas_partida.add(clave)

    # Sumamos una vez por partida cada arista utilizada.
    for clave in aristas_partida:

        if clave not in aristas:

            aristas[clave] = {
                "partidas": 0,
                "blancas": 0,
                "tablas": 0,
                "negras": 0
            }

        aristas[clave]["partidas"] += 1
        aristas[clave]["blancas"] += blancas
        aristas[clave]["tablas"] += tablas
        aristas[clave]["negras"] += negras


# --------------------------------------------------
# 6. LEER EL ARCHIVO DE LICHESS
# --------------------------------------------------

print("Comprobando archivo...")

if not FICHERO.exists():
    raise FileNotFoundError(FICHERO)

print("Archivo encontrado.")
print("Comenzando procesamiento...")

archivo = open(FICHERO, "rb")

lector = zstandard.ZstdDecompressor().stream_reader(archivo)

texto = io.TextIOWrapper(lector, encoding="utf-8")

try:

    while leidas < MAX_PARTIDAS:

        partida = chess.pgn.read_game(texto)

        if partida is None:
            break

        leidas += 1

        if partida.errors or not partida_valida(partida):
            descartadas += 1
            continue

        procesar_partida(partida)

        aceptadas += 1

        if leidas % 10 == 0:
            print("Partidas leidas:", leidas)

finally:
    texto.close()


# --------------------------------------------------
# 7. CREAR LA CARPETA DE RESULTADOS
# --------------------------------------------------

SALIDA.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 8. EXPORTAR LOS NODOS A CSV
# --------------------------------------------------

fichero_nodos = SALIDA / "nodes.csv"

with open(fichero_nodos, "w", newline="", encoding="utf-8") as f:

    escritor = csv.writer(f)

    escritor.writerow([
        "id", "ply", "epd", "secuencia"
    ])

    for epd, nodo in nodos.items():

        escritor.writerow([
            nodo["id"],
            nodo["ply"],
            epd,
            nodo["secuencia"]
        ])


# --------------------------------------------------
# 9. EXPORTAR LAS ARISTAS A CSV
# --------------------------------------------------

fichero_aristas = SALIDA / "edges.csv"

with open(fichero_aristas, "w", newline="", encoding="utf-8") as f:

    escritor = csv.writer(f)

    escritor.writerow([
        "origen",
        "destino",
        "san",
        "partidas",
        "blancas",
        "tablas",
        "negras"
    ])

    for clave, datos in aristas.items():

        origen, destino, san = clave

        escritor.writerow([
            origen,
            destino,
            san,
            datos["partidas"],
            datos["blancas"],
            datos["tablas"],
            datos["negras"]
        ])


# --------------------------------------------------
# 10. RESUMEN FINAL
# --------------------------------------------------

print("\n--- RESUMEN DEL PROCESAMIENTO ---")

print("Partidas leidas:", leidas)
print("Partidas aceptadas:", aceptadas)
print("Partidas descartadas:", descartadas)

print("Numero de nodos:", len(nodos))
print("Numero de aristas:", len(aristas))

print("\nArchivos creados:")
print(fichero_nodos)
print(fichero_aristas)

print("\nProcesamiento terminado.")
