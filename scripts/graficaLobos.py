import matplotlib.pyplot as plt

import argparse

# ============================================================
# CONFIGURACIÓN
# ============================================================

parser = argparse.ArgumentParser(
    description="Genera las gráficas de ejecución del algoritmo WSA."
)

parser.add_argument(
    "archivo",
    type=str,
    help="Ruta del archivo de evaluaciones aceptadas."
)

parser.add_argument(
    "tamano_poblacion",
    type=int,
    help="Número de lobos de la población."
)

args = parser.parse_args()

ARCHIVO = args.archivo
TAMANO_POBLACION = args.tamano_poblacion

if TAMANO_POBLACION <= 0:
    parser.error("El tamaño de la población debe ser mayor que cero.")

TOLERANCIA = 1e-7


# ============================================================
# LECTURA DEL ARCHIVO
# ============================================================

def leer_evaluaciones(ruta):
    evaluaciones = []

    with open(ruta, "r", encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()

            if not linea.startswith("E:"):
                continue

            costo = float(
                linea.split(":", 1)[1]
            )

            evaluaciones.append(costo)

    return evaluaciones


# ============================================================
# PROCESAMIENTO
# ============================================================

evaluaciones = leer_evaluaciones(ARCHIVO)

if len(evaluaciones) == 0:
    raise ValueError(
        "No se encontraron evaluaciones en el archivo."
    )


# La primera evaluación corresponde a la solución inicial.
costo_inicial = evaluaciones[0]

evaluaciones_wsa = evaluaciones[1:]


# Verificamos que podamos dividir las evaluaciones
# exactamente entre el número de lobos.
sobrantes = (
    len(evaluaciones_wsa)
    % TAMANO_POBLACION
)

if sobrantes != 0:
    print(
        "ADVERTENCIA:",
        sobrantes,
        "evaluaciones no forman una iteración completa."
    )

    # Ignoramos únicamente la parte incompleta.
    evaluaciones_wsa = evaluaciones_wsa[
        :len(evaluaciones_wsa) - sobrantes
    ]


numero_iteraciones = (
    len(evaluaciones_wsa)
    // TAMANO_POBLACION
)


mejor_costo_global = []

lobos_factibles = []


mejor_hasta_ahora = costo_inicial


for iteracion in range(numero_iteraciones):

    inicio = (
        iteracion
        * TAMANO_POBLACION
    )

    fin = (
        inicio
        + TAMANO_POBLACION
    )

    costos_iteracion = evaluaciones_wsa[
        inicio:fin
    ]


    # --------------------------------------------------------
    # 1. Mejor costo global
    # --------------------------------------------------------

    mejor_iteracion = min(
        costos_iteracion
    )

    mejor_hasta_ahora = min(
        mejor_hasta_ahora,
        mejor_iteracion
    )

    mejor_costo_global.append(
        mejor_hasta_ahora
    )


    # --------------------------------------------------------
    # 2. Número de lobos factibles
    # --------------------------------------------------------

    cantidad_factibles = sum(
        costo <= 1.0 + TOLERANCIA
        for costo in costos_iteracion
    )

    lobos_factibles.append(
        cantidad_factibles
    )


# Iteraciones 1, 2, ..., n
iteraciones = range(
    1,
    numero_iteraciones + 1
)


# ============================================================
# GRÁFICA 1
# MEJOR COSTO GLOBAL CONTRA ITERACIÓN
# ============================================================

plt.figure(
    figsize=(12, 6)
)

plt.plot(
    iteraciones,
    mejor_costo_global
)

plt.xlabel(
    "Iteración"
)

plt.ylabel(
    "Mejor costo global"
)

plt.title(
    "Evolución del mejor costo global"
)

plt.grid(
    True,
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    "mejorCostoGlobal.png",
    dpi=300
)

plt.show()


# ============================================================
# GRÁFICA 2
# NÚMERO DE LOBOS FACTIBLES POR ITERACIÓN
# ============================================================

plt.figure(
    figsize=(12, 6)
)

plt.plot(
    iteraciones,
    lobos_factibles
)

plt.xlabel(
    "Iteración"
)

plt.ylabel(
    "Número de lobos factibles"
)

plt.title(
    "Lobos factibles por iteración"
)

plt.ylim(
    0,
    TAMANO_POBLACION + 1
)

plt.yticks(
    range(
        0,
        TAMANO_POBLACION + 1,
        2
    )
)

plt.grid(
    True,
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    "lobosFactibles.png",
    dpi=300
)

plt.show()


# ============================================================
# RESUMEN
# ============================================================

print(
    "Costo inicial:",
    costo_inicial
)

print(
    "Número de iteraciones:",
    numero_iteraciones
)

print(
    "Mejor costo encontrado:",
    min(mejor_costo_global)
)

print(
    "Iteración del mejor costo:",
    mejor_costo_global.index(
        min(mejor_costo_global)
    ) + 1
)

print(
    "Lobos factibles al final:",
    lobos_factibles[-1],
    "/",
    TAMANO_POBLACION
)