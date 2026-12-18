import chess

def jugar(jugadas):
    """Recibe una lista de jugadas y devuelve el tablero resultante."""
    tablero = chess.Board()
    for jugada in jugadas:
        tablero.push_san(jugada)
    return tablero

a = jugar(["d4", "d5", "Nf3"])
b = jugar(["Nf3", "d5", "d4"])

print("FEN completo A:", a.fen())
print("FEN completo B:", b.fen())
print("¿FEN iguales?", a.fen() == b.fen())
print()
print("EPD A:", a.epd())
print("EPD B:", b.epd())
print("¿EPD iguales?", a.epd() == b.epd())