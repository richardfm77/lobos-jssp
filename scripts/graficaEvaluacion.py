import matplotlib.pyplot as plt

import argparse


parser = argparse.ArgumentParser(
    description="Genera la gráfica de evaluaciones aceptadas del WSA."
)

parser.add_argument(
    "archivo",
    type=str,
    help="Ruta del archivo de evaluaciones aceptadas."
)

args = parser.parse_args()

ruta = args.archivo

archivo = ruta

evaluaciones = []

with open(archivo, "r", encoding="utf-8") as f:
    for linea in f:
        linea = linea.strip()

        if linea.startswith("E:"):
            evaluacion = float(linea.split(":", 1)[1])
            evaluaciones.append(evaluacion)

x = range(1, len(evaluaciones) + 1)

plt.figure(figsize=(12, 6))

plt.plot(
    x,
    evaluaciones,
    linewidth=0.8
)

plt.xlabel("Número de evaluación aceptada")
plt.ylabel("Evaluación f(s')")
plt.title("Evaluaciones de soluciones aceptadas")

plt.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()