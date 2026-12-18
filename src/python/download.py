"""Descarga el dataset de Lichess usado en el proyecto (enero 2013)."""
import io
import urllib.request
from pathlib import Path

import zstandard

# --- Configuración fija: garantiza la reproducibilidad ---
URL = "https://database.lichess.org/standard/lichess_db_standard_rated_2013-01.pgn.zst"
RAIZ = Path(__file__).resolve().parents[2]       # carpeta ajedrez-grafos/
DESTINO = RAIZ / "data" / "raw" / "lichess_db_standard_rated_2013-01.pgn.zst"


def descargar():
    if DESTINO.exists():
        print(f"Ya existe {DESTINO.name}, no se descarga de nuevo.")
        return
    DESTINO.parent.mkdir(parents=True, exist_ok=True)   # crea data/raw si no existe
    print(f"Descargando {URL} ...")
    urllib.request.urlretrieve(URL, DESTINO)
    print("Descarga completada.")


def verificar():
    """Lee la primera línea del fichero comprimido; debe ser una cabecera PGN."""
    with open(DESTINO, "rb") as f:                       # "rb" = leer en binario
        lector = zstandard.ZstdDecompressor().stream_reader(f)
        texto = io.TextIOWrapper(lector, encoding="utf-8")
        primera = texto.readline()
    if primera.startswith("[Event"):
        print("Verificación OK. Primera línea:", primera.strip())
    else:
        print("ERROR: el fichero no parece un PGN válido.")


if __name__ == "__main__":
    descargar()
    verificar()