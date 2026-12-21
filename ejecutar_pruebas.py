
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
# En Windows el ejecutable lleva extension .exe; en Linux y macOS, no.
EJECUTABLE = RAIZ / "bin" / ("grafo.exe" if os.name == "nt" else "grafo")

def ejecutar_comando(comando):
    return subprocess.run(
        comando,
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

def main():
    print("=== COMPILANDO C++ ===")

    (RAIZ / "bin").mkdir(exist_ok=True)

    compilacion = ejecutar_comando([
        "g++", "-std=c++17", "-O2", "-Wall",
        "-o", str(EJECUTABLE),
        "src/cpp/main.cpp",
        "src/cpp/grafo.cpp",
        "src/cpp/algoritmos.cpp"
    ])

    if compilacion.returncode != 0:
        print(compilacion.stderr)
        print("ERROR: no se pudo compilar.")
        sys.exit(1)

    print("Compilación correcta.\n")

    pruebas = [
        {
            "nombre": "Grafo normal",
            "archivo": "test/mini_edges.csv",
            "esperado": "El grafo es un DAG"
        },
        {
            "nombre": "Grafo con ciclo",
            "archivo": "test/mini_edges_ciclo.csv",
            "esperado": "Arcos de retroceso (ciclos): 1"
        }
    ]

    errores = 0

    for prueba in pruebas:
        print(f"=== {prueba['nombre']} ===")

        resultado = ejecutar_comando([
            str(EJECUTABLE),
            "test/mini_nodes.csv",
            prueba["archivo"]
        ])

        print(resultado.stdout)

        if resultado.returncode == 0 and prueba["esperado"] in resultado.stdout:
            print("PRUEBA SUPERADA\n")
        else:
            print("PRUEBA FALLIDA\n")
            if resultado.stderr:
                print(resultado.stderr)
            errores += 1

    print("=== RESUMEN ===")
    print(f"Pruebas superadas: {len(pruebas) - errores}/{len(pruebas)}")

    if errores:
        sys.exit(1)

    print("TODAS LAS PRUEBAS HAN SIDO SUPERADAS.")

if __name__ == "__main__":
    main()
