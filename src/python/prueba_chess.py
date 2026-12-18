import chess

# Crea un tablero en la posición inicial
tablero = chess.Board()
print(tablero)
print("FEN inicial:", tablero.fen())

# Ejecutamos dos jugadas en notación algebraica (SAN), como vienen en las partidas
tablero.push_san("e4")
tablero.push_san("e5")

print()
print(tablero)
print("FEN tras 1.e4 e5:", tablero.fen())