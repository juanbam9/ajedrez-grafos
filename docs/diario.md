# Diario del proyecto

## Configuración del entorno

### 1. Crear la estructura del proyecto

Crear la jerarquía de carpetas y archivos necesaria para organizar el desarrollo del proyecto.

### 2. Crear el entorno virtual de Python

Desde la carpeta raíz del proyecto, ejecutar:

```bash
python3 -m venv .venv
```

Activar el entorno virtual:

```bash
source .venv/bin/activate
```

### 3. Instalar las dependencias

Las principales librerías utilizadas son:

- **chess**: gestión de partidas y movimientos de ajedrez.
- **zstandard**: compresión y descompresión de datos.

Instalarlas con:

```bash
pip install chess zstandard
```

> **Nota:** si se utiliza un archivo `requirements.txt`, las dependencias pueden instalarse con `pip install -r requirements.txt`.

---

## Estado del proyecto

- [ ] Entorno virtual creado.
- [ ] Dependencias instaladas.
- [ ] Jerarquía de carpetas preparada.


hemos creado requirements.txt que contiene una lista con las librerías y su versión exacta ---> con hacer pip install -r requirements.txt se conseguirían las mismas librerías con las mismas versiones que hemos usado nosotros.