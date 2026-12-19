"""Exploración: leer partidas del PGN y recorrer sus jugadas."""
import io
from pathlib import Path

import chess.pgn
import zstandard

RAIZ = Path(__file__).resolve().parents[2]
FICHERO = RAIZ / "data" / "raw" / "lichess_db_standard_rated_2013-01.pgn.zst"
MAX_PLY = 12   # profundidad máxima: 12 medias jugadas


def abrir_pgn(ruta):
    """Abre el .zst y devuelve un flujo de texto que se lee como un PGN normal."""
    f = open(ruta, "rb")
    lector = zstandard.ZstdDecompressor().stream_reader(f)
    return io.TextIOWrapper(lector, encoding="utf-8")


texto = abrir_pgn(FICHERO)

# --- 4.1: cabeceras de las 5 primeras partidas ---
print("=== Cabeceras ===")
for i in range(5):
    partida = chess.pgn.read_game(texto)
    h = partida.headers 
    print(i, h["Result"], h["WhiteElo"], h["BlackElo"], h["ECO"], h["Opening"])

# --- 4.2 y 4.3: recorrer las jugadas de la siguiente partida ---
print("\n=== Jugadas de una partida ===")
partida = chess.pgn.read_game(texto)
tablero = partida.board()          # tablero en la posición inicial

for ply, jugada in enumerate(partida.mainline_moves(), start=1):
    if ply > MAX_PLY:
        break
    origen = tablero.epd()         # posición ANTES de la jugada
    san = tablero.san(jugada)      # texto de la jugada (antes de hacerla)
    tablero.push(jugada)           # ejecutamos la jugada
    destino = tablero.epd()        # posición DESPUÉS de la jugada
    print(f"{ply:2d}. {san:6s} {origen[:30]}...  ->  {destino[:30]}...")

texto.close()