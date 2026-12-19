
import csv
from pathlib import Path

# Localizamos los archivos
RAIZ = Path(__file__).resolve().parents[2]

CARPETA = RAIZ / "data" / "processed"

FICHERO_NODOS = CARPETA / "nodes.csv"
FICHERO_ARISTAS = CARPETA / "edges.csv"


# Leemos los nodos
with open(FICHERO_NODOS, encoding="utf-8") as f:
    nodos = list(csv.DictReader(f))

# Leemos las aristas
with open(FICHERO_ARISTAS, encoding="utf-8") as f:
    aristas = list(csv.DictReader(f))


print("--- COMPROBACION DE NODOS ---")

ids = [int(nodo["id"]) for nodo in nodos]

print("Numero de nodos:", len(nodos))
print("IDs repetidos:", len(ids) != len(set(ids)))


print("\n--- COMPROBACION DE ARISTAS ---")

ids_validos = set(ids)

errores_extremos = 0
errores_resultados = 0

for arista in aristas:

    origen = int(arista["origen"])
    destino = int(arista["destino"])

    # Comprobamos que los nodos existen.
    if origen not in ids_validos or destino not in ids_validos:
        errores_extremos += 1

    # Comprobamos que los resultados suman
    # el total de partidas de la arista.
    total = (
        int(arista["blancas"])
        + int(arista["tablas"])
        + int(arista["negras"])
    )

    if total != int(arista["partidas"]):
        errores_resultados += 1


print("Numero de aristas:", len(aristas))
print("Aristas con nodos inexistentes:", errores_extremos)
print("Aristas con resultados incorrectos:", errores_resultados)


print("\n--- RESULTADO FINAL ---")

if (
    len(ids) == len(set(ids))
    and errores_extremos == 0
    and errores_resultados == 0
):
    print("TODAS LAS COMPROBACIONES HAN SIDO SUPERADAS.")

else:
    print("HAY ERRORES QUE DEBEMOS REVISAR.")

