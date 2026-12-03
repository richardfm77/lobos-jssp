#!/usr/bin/env python3
"""Genera un diagrama de Gantt de una solución JSSP en SVG y PDF.

Uso: python graficar_gantt.py INSTANCIA.txt SOLUCION.txt
Requiere Python 3.10+ y Matplotlib.
"""

import argparse
import ast
from collections import deque
from dataclasses import dataclass
from pathlib import Path
import sys


@dataclass(frozen=True)
class Operacion:
    trabajo: int
    indice: int
    maquina: int
    duracion: int


def leer_instancia(ruta):
    """Lee encabezados n m y n m cu ci; las cotas no se utilizan."""
    lineas = [linea.split() for linea in ruta.read_text(encoding="utf-8").splitlines()
              if linea.strip()]
    if not lineas or len(lineas[0]) not in (2, 4):
        raise ValueError("El encabezado debe ser n m o n m cu ci.")
    encabezado = list(map(int, lineas[0]))
    n, m = encabezado[:2]
    if n <= 0 or m <= 0 or len(lineas) != n + 1:
        raise ValueError("Dimensiones o número de trabajos incorrectos.")

    operaciones = {}
    trabajos = []
    for j, linea in enumerate(lineas[1:]):
        valores = list(map(int, linea))
        if len(valores) != 2 * m:
            raise ValueError(f"El trabajo {j} debe contener {m} pares máquina-tiempo.")
        trabajo = []
        for k in range(m):
            maquina, duracion = valores[2*k:2*k+2]
            if not 0 <= maquina < m or duracion <= 0:
                raise ValueError(f"Máquina o duración inválida en la operación ({j}, {k}).")
            op = Operacion(j, k, maquina, duracion)
            operaciones[j, k] = op
            trabajo.append(op)
        trabajos.append(trabajo)
    return n, m, operaciones, trabajos


def leer_solucion(ruta, m, operaciones):
    """Lee una lista por máquina y verifica todas las operaciones."""
    lineas = [linea.strip() for linea in ruta.read_text(encoding="utf-8").splitlines()
              if linea.strip()]
    if len(lineas) != m:
        raise ValueError(f"La solución debe contener exactamente {m} secuencias de máquina.")

    maquinas = []
    vistas = set()
    for k, linea in enumerate(lineas):
        try:
            secuencia = ast.literal_eval(linea)
        except (ValueError, SyntaxError) as exc:
            raise ValueError(f"Formato inválido en la secuencia de M{k}.") from exc
        if not isinstance(secuencia, list):
            raise ValueError(f"La secuencia de M{k} debe ser una lista.")
        maquina = []
        for datos in secuencia:
            if (not isinstance(datos, list) or len(datos) != 3
                    or any(type(x) is not int for x in datos)):
                raise ValueError(f"Tripleta [trabajo, operación, tiempo] inválida en M{k}.")
            j, i, duracion = datos
            clave = (j, i)
            op = operaciones.get(clave)
            if op is None:
                raise ValueError(f"Operación inexistente: {clave}.")
            if clave in vistas:
                raise ValueError(f"Operación repetida: {clave}.")
            if op.maquina != k or op.duracion != duracion:
                raise ValueError(f"Máquina o duración incorrecta para la operación {clave}.")
            vistas.add(clave)
            maquina.append(op)
        maquinas.append(maquina)
    if len(vistas) != len(operaciones):
        raise ValueError(f"Faltan {len(operaciones) - len(vistas)} operaciones en la solución.")
    return maquinas


def calcular_programacion(trabajos, maquinas):
    """Kahn con propagación de tiempos tempranos: O(V + E)."""
    operaciones = [op for trabajo in trabajos for op in trabajo]
    vecinos = {op: set() for op in operaciones}
    grados = dict.fromkeys(operaciones, 0)
    inicio = dict.fromkeys(operaciones, 0)

    # Las aristas duplicadas se contabilizan una sola vez.
    for secuencia in [*trabajos, *maquinas]:
        for u, v in zip(secuencia, secuencia[1:]):
            if v not in vecinos[u]:
                vecinos[u].add(v)
                grados[v] += 1

    cola = deque(op for op in operaciones if grados[op] == 0)
    procesadas = 0
    while cola:
        u = cola.popleft()
        procesadas += 1
        fin = inicio[u] + u.duracion
        for v in vecinos[u]:
            inicio[v] = max(inicio[v], fin)
            grados[v] -= 1
            if grados[v] == 0:
                cola.append(v)

    if procesadas != len(operaciones):
        raise ValueError("Solución infactible: la gráfica contiene ciclos; "
                         f"{len(operaciones) - procesadas} operaciones bloqueadas.")
    makespan = max(inicio[op] + op.duracion for op in operaciones)
    return inicio, makespan


def graficar(n, maquinas, inicio, makespan, destino, etiquetas=True):
    """Dibuja rectángulos vectoriales, agrupados en una PolyCollection."""
    import matplotlib
    matplotlib.use("Agg")  # Compatible con servidores sin interfaz gráfica.
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.colors import hsv_to_rgb
    from matplotlib.patches import Patch
    from matplotlib.ticker import MaxNLocator

    m = len(maquinas)
    total = len(inicio)
    if n <= 10:
        colores = list(plt.get_cmap("tab10").colors[:n])
    elif n <= 20:
        colores = list(plt.get_cmap("tab20").colors[:n])
    else:
        # Distribución determinista de tonos; no garantiza que 100 colores
        # puedan distinguirse visualmente a escala reducida.
        colores = [hsv_to_rgb(((j * 0.61803398875) % 1,
                               0.60 + 0.18 * (j % 2),
                               0.78 + 0.18 * ((j // 2) % 2)))
                   for j in range(n)]

    ancho = 12 if total <= 100 else min(24, 14 + m / 10)
    alto = max(3.8, 2.4 + 0.32 * m)
    fig, ax = plt.subplots(figsize=(ancho, alto))
    rectangulos, rellenos = [], []
    for k, secuencia in enumerate(maquinas):
        for op in secuencia:
            s = inicio[op]
            t = s + op.duracion
            rectangulos.append([(s, k-0.37), (t, k-0.37),
                                (t, k+0.37), (s, k+0.37)])
            rellenos.append(colores[op.trabajo])
            if etiquetas and total <= 100 and op.duracion / makespan >= 0.045:
                ax.text((s+t)/2, k, f"O({op.trabajo},{op.indice})",
                        ha="center", va="center", fontsize=8, color="#202020", zorder=5,
                        bbox=dict(facecolor="white", edgecolor="none", alpha=0.8,
                                  boxstyle="round,pad=0.13"))

    ax.add_collection(PolyCollection(rectangulos, facecolors=rellenos,
                                     edgecolors="white", linewidths=0.35,
                                     zorder=3))
    ax.set_xlim(0, makespan * 1.025)
    ax.set_ylim(m-0.5, -0.5)
    ax.set_yticks(range(m), [f"M{k}" for k in range(m)])
    ax.tick_params(axis="y", labelsize=9 if m <= 40 else 7, length=0)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=12, integer=True))
    ax.set_xlabel("Tiempo de procesamiento")
    ax.set_ylabel("Máquinas")
    ax.set_title(f"JSSP {n} × {m} | Diagrama de Gantt", loc="left", pad=15,
                 fontsize=15, fontweight="bold")
    ax.axvline(makespan, color="#b91c1c", linestyle="--", linewidth=1.2,
               zorder=4, label=f"Makespan = {makespan}")
    ax.text(0.995, 1.012, f"Makespan = {makespan}  |  {total} operaciones",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=10)
    ax.grid(axis="x", color="#b0b0b0", alpha=0.45, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)

    leyenda = [Patch(facecolor=colores[j], label=f"J{j}") for j in range(n)]
    ax.legend(handles=leyenda, title="Trabajos", loc="center left",
              bbox_to_anchor=(1.015, 0.5), ncol=max(1, (n+29)//30),
              frameon=False, fontsize=8, title_fontsize=9,
              handlelength=1.15, columnspacing=0.9)
    fig.tight_layout()
    rutas = [Path(str(destino) + extension) for extension in (".svg", ".pdf")]
    # Ambos archivos son vectoriales; SVG conserva texto seleccionable.
    with matplotlib.rc_context({"svg.fonttype": "none", "pdf.fonttype": 42}):
        for ruta in rutas:
            fig.savefig(ruta, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return rutas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instancia", type=Path, help="Archivo de la instancia JSSP")
    parser.add_argument("solucion", type=Path, help="Archivo de solución del programa Java")
    parser.add_argument("--sin-etiquetas", action="store_true",
                        help="Oculta las etiquetas de las operaciones incluso en instancias pequeñas")
    args = parser.parse_args()
    try:
        n, m, operaciones, trabajos = leer_instancia(args.instancia)
        maquinas = leer_solucion(args.solucion, m, operaciones)
        inicio, makespan = calcular_programacion(trabajos, maquinas)
        destino = args.solucion.with_name(args.solucion.stem + "_gantt")
        rutas = graficar(n, maquinas, inicio, makespan, destino,
                        etiquetas=not args.sin_etiquetas)
    except (OSError, ValueError, ImportError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Solución factible: {n} trabajos, {m} máquinas, {len(operaciones)} operaciones.")
    print(f"Makespan: {makespan}")
    for ruta in rutas:
        print(f"Archivo generado: {ruta.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
