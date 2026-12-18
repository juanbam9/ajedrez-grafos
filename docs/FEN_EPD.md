# Qué son FEN y EPD, cómo funcionan y cómo las usamos en nuestro proyecto

**FEN** (*Forsyth-Edwards Notation*) es una forma de **escribir una posición de ajedrez en una sola línea de texto**. Es como hacerle una "foto" al tablero y convertirla en texto, para que un ordenador pueda guardarla y compararla. Por ejemplo, la posición inicial es:

```
rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1
└──────────────── 1 ────────────────────┘ 2  3   4 5 6
```

1. **Dónde está cada pieza.** Cada trozo separado por `/` es una fila del tablero, de arriba (fila 8) a abajo (fila 1). Las minúsculas son piezas negras, las mayúsculas blancas y los números indican casillas vacías seguidas (`8` = fila vacía).
2. **A quién le toca mover**: `w` (blancas) o `b` (negras).
3. **Qué enroques quedan disponibles.**
4. **Si se puede capturar al paso** (`-` = no).
5. **Cuántas medias jugadas llevan sin capturas ni movimientos de peón** (sirve para la regla de tablas de las 50 jugadas).
6. **El número de jugada** de la partida.

**EPD** es **el mismo texto pero solo con los 4 primeros campos**, sin los dos contadores del final:

```
rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -
```

## ¿Por qué nos importa la diferencia?

Pensad en dos personas que llegan al mismo bar, una por la calle de la izquierda y otra por la de la derecha. **Están en el mismo sitio**, pero si cada una apunta en su ficha "he andado 5 minutos" o "he andado 8 minutos", sus fichas serán distintas.

- Los campos 1 a 4 dicen **dónde estás** (qué hay en el tablero, a quién le toca y qué se puede hacer).
- Los campos 5 y 6 dicen **cómo has llegado** (cuánto has tardado).

En nuestro grafo cada nodo tiene que ser **un sitio**, no un camino. Por eso usaremos el **EPD** como identificador de cada nodo: así, si dos partidas llegan a la misma posición por caminos distintos, caerán en **el mismo nodo**. Eso es una transposición, y es lo que hace que nuestro modelo sea un grafo y no un simple árbol.

El ejercicio de `prueba_transposicion.py` sirve justo para **comprobarlo con vuestros propios ojos**: las partidas A y B llegan al mismo sitio por caminos distintos.