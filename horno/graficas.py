"""Gráficas comunes de los análisis del horno.

En todas, «curvas» es una lista de (nombre_termopar, T, r), donde r es lo que devuelve ajuste_exp.
"""
import matplotlib
matplotlib.use("Agg")              # guardar figuras en archivo sin abrir ventanas
import matplotlib.pyplot as plt

from horno.analisis import derivada, derivada_ajuste, modelo,modelo_retardo

COLORES = {"K": "#f4c15b", "S1": "#eb80c9", "S2": "#aedaca"}


def guardar(fig, ruta):
    """Ajusta márgenes, guarda la figura y la cierra."""
    fig.tight_layout()
    fig.savefig(ruta, dpi=200)
    plt.close(fig)


def grafica_ajuste_expo(titulo, t, curvas, ruta,minutos = None):
    """Una gráfica por termopar: datos (puntos) y ajuste exponencial (línea)."""
    fig, ejes = plt.subplots(1, len(curvas), figsize=(11, 3.6))
    for eje, (nombre, T, r) in zip(ejes, curvas):
        eje.plot(t / 60, T, "o", ms=2.5, alpha=0.45, color=COLORES.get(nombre), label="Datos")
        eje.plot(t / 60, modelo(t, r["T0_C"], r["T1_C"], r["beta_1_s"]), "k", lw=1.3, label="Ajuste")
       #para el modelo con el retardo
        if "theta_s" in r:
            eje.plot(t / 60, modelo_retardo(t, r["T_inicio_C"], r["T1_ret_C"], 1 / r["tau1_s"], r["theta_s"]),
                     "--", color="tab:blue", lw=1.3, label=f"Con retardo (θ = {r['theta_s']:.0f} s)")
        if minutos:
            zona = t <= minutos * 60
            eje.set_xlim(0, minutos)
            eje.set_ylim(T[zona].min() - 2, T[zona].max() + 2)
        eje.set_title(f"Termopar {nombre}  (R² = {r['R2']:.4f})")
        eje.set_xlabel("Tiempo (min)")
        eje.grid(alpha=0.3)
        eje.legend(loc="best", frameon=False, fontsize=8)
    ejes[0].set_ylabel("Temperatura (°C)")
    fig.suptitle(titulo)
    guardar(fig, ruta)


def grafica_derivadas(titulo, t, curvas, ruta):
    """Una gráfica por termopar: derivada de los datos (puntos) y del ajuste (línea)."""
    fig, ejes = plt.subplots(1, len(curvas), figsize=(11, 3.6))
    for eje, (nombre, T, r) in zip(ejes, curvas):
        eje.plot(t / 60, derivada(t, T), "o", ms=2.5, alpha=0.45, color=COLORES.get(nombre), label="Datos")
        eje.plot(t / 60, derivada_ajuste(t, r), "k", lw=1.3, label="Ajuste")
        eje.set_title(f"Termopar {nombre}")
        eje.set_xlabel("Tiempo (min)")
        eje.axhline(0, color="gray", lw=0.6)
        eje.grid(alpha=0.3)
        eje.legend(frameon=False)
    ejes[0].set_ylabel("dT/dt (°C/min)")
    fig.suptitle(titulo)
    guardar(fig, ruta)


def grafica_derivadas_comparadas(series, ruta, minutos_ampliados=20):
    """Derivadas de los termopares juntas para comparar.

    series: diccionario {nombre de la curva (fase o tramo): (t, curvas)}. Una columna por curva;
    arriba completa y abajo los primeros minutos ampliados.
    """
    fig, ejes = plt.subplots(2, len(series), figsize=(6 * len(series), 7), squeeze=False)
    for columna, (nombre_curva, (t, curvas)) in enumerate(series.items()):
        for nombre, T, r in curvas:
            for fila in (0, 1):
                ejes[fila, columna].plot(t / 60, derivada(t, T), "o-", ms=2.5, lw=1,
                                         color=COLORES.get(nombre), label=nombre)
        ejes[0, columna].set_title(f"{nombre_curva}: los tres termopares")
        ejes[1, columna].set_title(f"{nombre_curva}: primeros {minutos_ampliados} minutos")
        ejes[1, columna].set_xlim(0, minutos_ampliados)
    for eje in ejes.flat:
        eje.set_xlabel("Tiempo (min)")
        eje.set_ylabel("dT/dt (°C/min)")
        eje.axhline(0, color="gray", lw=0.6)
        eje.grid(alpha=0.3)
        eje.legend(frameon=False, fontsize=8)
    guardar(fig, ruta)

# Representacion global de las derivadas y el voltaje
def grafica_derivadas_global(derivadas, datos, ruta,
                             ajuste=False):

    fig, eje = plt.subplots(figsize=(10, 4.2))
    eje_V = eje.twinx()

    for nombre, datos_tc in derivadas.groupby("termopar",
                                               sort=False):

        primero = True

        for _, tramo in datos_tc.groupby(
            ["i", "fase"], sort=False
        ):

            t = tramo["tiempo_total_s"] / 3600

            eje.plot(
                t,
                tramo["derivada_savgol_C_min"],
                color=COLORES.get(nombre),
                lw=1.2,
                label=f"Termopar {nombre}" if primero else None
            )

            primero = False

            # Derivada analitica del ajuste exponencial
            if ajuste:
                eje.plot(
                    t,
                    tramo["derivada_ajuste_C_min"],
                    "k--",
                    lw=0.8
                )

    if ajuste:
        eje.plot([], [], "k--", label="Derivada del ajuste")

    # Voltaje de control en el eje secundario
    eje_V.step(
        datos["tiempo_total_s"] / 3600,
        datos["V_control_V"],
        where="post",
        color="gray",
        lw=1,
        label="Voltaje de control"
    )

    eje.axhline(0, color="gray", linestyle=":", lw=0.8)

    eje.set_xlabel("Tiempo (h)")
    eje.set_ylabel("dT/dt (°C/min)")
    eje_V.set_ylabel("Voltaje de control (V)")

    eje_V.set_ylim(0, datos["V_control_V"].max() * 1.1)

    eje.grid(alpha=0.3)

    # Unimos las leyendas de ambos ejes
    lineas_T, etiquetas_T = eje.get_legend_handles_labels()
    lineas_V, etiquetas_V = eje_V.get_legend_handles_labels()

    eje.legend(
        lineas_T + lineas_V,
        etiquetas_T + etiquetas_V,
        loc="upper left",
        ncol=5,
        frameon=False,
        fontsize=8
    )

    guardar(fig, ruta)