"""Análisis de las curvas de calentamiento 2 V y enfriamiento 0 V).

Se hace lo mismo que en analisis_calentamiento.py, reutilizando sus funciones:
  - para cada fase y cada termopar se ajusta T(t) = T1 + (T0 - T1)·exp(-beta·t)
  - se calcula la derivada dT/dt: la velocidad a la que sube o baja la temperatura
  - se comparan las derivadas de los tres termopares (completa y primeros 20 minutos)
  - se guardan CSV, gráficas e informe PDF

"""
import pandas as pd

from horno import informe_pdf as pdf
from horno.analisis import CARPETA_PROCESADOS, ajuste_exp, elegir_archivo, velocidad_maxima,ajustes,constantes_pi,ganancias
from horno.config import TERMOPARES,PERIODO_CONTROL_PI,TAU_C_PI
from horno.graficas import grafica_ajuste_expo, grafica_derivadas, grafica_derivadas_comparadas

MINUTOS_AMPLIADOS = 20      # tramo inicial que se amplía en la comparación de derivadas





#-----------------pdf (mismo formato que el de analisis_calentamiento)
def generar_pdf(ruta_pdf, ruta_csv, resultados, pi,figura_comparada, figuras_fases):
    contenido = pdf.encabezado("Análisis de la dinámica del horno: calentamiento y enfriamiento", ruta_csv) + [
        pdf.descripcion_ajuste_exp(),
        pdf.parrafo("Derivada de los datos con numpy.gradient (diferencias centradas); derivada del ajuste: "
                    "dT/dt = beta·(T1 - T)."),
        pdf.Spacer(1, 8),
        pdf.titulo("Tabla 1. Ajuste exponencial de cada fase"),
        pdf.tabla_ajuste_exp(resultados, "fase", "Fase"),
        pdf.Spacer(1, 8),
        pdf.titulo("Tabla 2. Velocidad máxima de cada fase (derivada de los datos)"),
        pdf.tabla(["Fase", "TC", "dT/dt máxima (°C/min)", "Instante (min)"],
                  [[f["fase"], f["termopar"], f"{f['dTdt_max_C_min']:.2f}", f"{f['t_dTdt_max_min']:.1f}"]
                   for _, f in resultados.iterrows()]),

        pdf.PageBreak(),
        pdf.titulo("Tabla 3. Ajuste con retardo y ganancia de cada fase"),
        pdf.descripcion_pi(PERIODO_CONTROL_PI, TAU_C_PI),
        pdf.Spacer(1, 6),
        pdf.tabla_retardo(resultados, "fase", "Fase"),
        pdf.Spacer(1, 8),
        pdf.titulo("Tabla 4. Constantes del PI (SIMC) de cada fase"),
        pdf.tabla_pi(pi, "fase", "Fase"),
        pdf.PageBreak(),
        pdf.titulo("Comparación de las derivadas de los tres termopares"),
        pdf.imagen(figura_comparada),
        pdf.PageBreak(),
        pdf.titulo("Ajuste y derivada de cada fase"),
    ] + pdf.figuras(figuras_fases)
    pdf.guardar_pdf(ruta_pdf, contenido)


def main():
    ruta_csv = elegir_archivo()
    print(f"Analizando {ruta_csv.name}")
    carpeta = CARPETA_PROCESADOS / ruta_csv.stem
    carpeta.mkdir(parents=True, exist_ok=True)
    datos = pd.read_csv(ruta_csv)

    filas, series, figuras_fases = [], {}, []
    for fase, datos_fase in datos.groupby("fase", sort=False):      # calentamiento y enfriamiento
        voltaje = datos_fase["V_control_V"].iloc[0]
        t = datos_fase["tiempo_total_s"].to_numpy()
        t = t - t[0]                                                # tiempo desde el inicio de la fase
        curvas = []

        for nombre, info in TERMOPARES.items():
            T = datos_fase[info["columna_csv_temperatura"]].to_numpy()
           # r = ajuste_exp(t, T)
            r = ajustes(t,T)
            v = velocidad_maxima(t, T)
            filas.append({"fase": fase, "V_control_V": voltaje, "termopar": nombre, **r, **v})
            curvas.append((nombre, T, r))
            print(f"{fase} ({voltaje:.2f} V) {nombre:>2}:  "
                  f"T1 = {r['T1_C']:.2f} ± {r['error_T1_C']:.2f} °C   "
                  f"tau = {r['tau_s']:.0f} ± {r['error_tau_s']:.0f} s   R² = {r['R2']:.4f}   "
                  f"dT/dt máx = {v['dTdt_max_C_min']:.2f} °C/min (a los {v['t_dTdt_max_min']:.1f} min)"
                  f"theta = {r['theta_s']:.0f} ± {r['error_theta_s']:.0f} s")

        series[fase.capitalize()] = (t, curvas)
        titulo = f"{fase.capitalize()} · V_control = {voltaje:.2f} V"
        grafica_ajuste_expo(titulo, t, curvas, carpeta / f"ajuste_{fase}.png")
        grafica_ajuste_expo(f"{titulo} · primeros {MINUTOS_AMPLIADOS} min", t, curvas,
                            carpeta / f"ajuste_{fase}_inicio.png", MINUTOS_AMPLIADOS)
        grafica_derivadas(f"Derivada · {titulo}", t, curvas, carpeta / f"derivada_{fase}.png")
        figuras_fases += [carpeta / f"ajuste_{fase}.png", carpeta / f"derivada_{fase}.png"]

    resultados = ganancias(pd.DataFrame(filas))
    resultados.to_csv(carpeta / "resultados_dinamica.csv", index=False)

    pi = constantes_pi(resultados,"fase")
    pi.to_csv(carpeta/"resultados_pi_simc.csv",index=False)
    print("\nConstantes del PI (SIMC)")
    print(pi.to_string(index=False, float_format="%.4g"))
    figura_comparada = carpeta / "derivadas_comparadas.png"
    grafica_derivadas_comparadas(series, figura_comparada, MINUTOS_AMPLIADOS)

    # --- Informe PDF ---
    ruta_pdf = carpeta / f"informe_dinamica_{ruta_csv.stem}.pdf"
    generar_pdf(ruta_pdf, ruta_csv, resultados, pi,figura_comparada, figuras_fases)
    print(f"\nResultados guardados en {carpeta}")


if __name__ == "__main__":
    main()