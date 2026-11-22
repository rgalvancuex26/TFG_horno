import numpy as np
import pandas as pd

from scipy.stats import linregress
from sklearn.metrics import r2_score

from horno.config import TERMOPARES,PERIODO_CONTROL_PI,TAU_C_PI
from horno.analisis import CARPETA_PROCESADOS, ajuste_exp, elegir_archivo,ajustes,constantes_pi,ganancias,constantes_pi 
from horno.graficas import COLORES, grafica_ajuste_expo, guardar, plt
from horno import informe_pdf as pdf

"""analisis de las curvas de calentamiento del horno

para cada voltaje y cada termopar hacemos un ajuste del tipo T(t)= T1 + (T0-T1)exp(-beta*t)
- obtener la temperatura de equlibrio y la constante de rapidez termica (beta)
- mirar incertidumbres según GUM ( consultar bibliografia)
- guardamos en CSV, graficas e informe PDF
"""



#---------- ajuste lineal de T1 frente al voltaje    T1 = a + b*V

def ajuste_lineal(resultados):
    
    filas = []
    for nombre, datos in resultados.groupby("termopar", sort=False):
        V = datos["V_control_V"]
        T1 = datos["T1_C"]

        recta = linregress(V, T1)                         
        T1_recta = recta.intercept + recta.slope * V      

        filas.append({
            "termopar": nombre,
            "pendiente_C_V": recta.slope, "error_pendiente_C_V": recta.stderr,
            "ordenada_C": recta.intercept, "error_ordenada_C": recta.intercept_stderr,
            "R2": r2_score(T1, T1_recta),
        })
    return pd.DataFrame(filas)


#-----------graficas


def grafica_ajuste_lineal(resultados,rectas,ruta):
    fig, eje = plt.subplots(figsize=(6.4, 4))
    V = np.linspace(resultados["V_control_V"].min(), resultados["V_control_V"].max(), 50)
    for (nombre, datos), (_, recta) in zip(resultados.groupby("termopar", sort=False), rectas.iterrows()):
        color = COLORES.get(nombre)
        eje.errorbar(datos["V_control_V"], datos["T1_C"], yerr=datos["error_T1_C"],
                     fmt="o", capsize=3, color=color, label=f"{nombre} (datos)")
        eje.plot(V, recta["ordenada_C"] + recta["pendiente_C_V"] * V, "--", color=color,
                 label=f"{nombre}: T1 = {recta['ordenada_C']:.0f} + {recta['pendiente_C_V']:.0f}·V")
    eje.set_xlabel("V_control (V)")
    eje.set_ylabel("T1 (°C)")
    eje.set_title("Temperatura de equilibrio frente al voltaje")
    eje.grid(alpha=0.3)
    eje.legend(frameon=False, fontsize=8)
    guardar(fig,ruta)


#-----------------pdf
  
def generar_pdf(ruta_pdf, ruta_csv, resultados, rectas, pi,figuras_tramos, figura_recta):
    contenido = pdf.encabezado("Análisis de las curvas de calentamiento del horno", ruta_csv) + [
        pdf.descripcion_ajuste_exp(),
        pdf.Spacer(1, 8),
        pdf.titulo("Tabla 1. Ajuste exponencial de cada tramo"),
        pdf.tabla_ajuste_exp(resultados, "numero_tramo", "Tramo"),
        pdf.PageBreak(),
        pdf.titulo("Tabla 2. Ajuste lineal T1 = a + b·V"),
        pdf.tabla(["Termopar", "Pendiente b (°C/V)", "Ordenada a (°C)", pdf.R2],
                  [[f["termopar"],
                    f"{f['pendiente_C_V']:.1f} ± {f['error_pendiente_C_V']:.1f}",
                    f"{f['ordenada_C']:.1f} ± {f['error_ordenada_C']:.1f}",
                    f"{f['R2']:.4f}"] for _, f in rectas.iterrows()]),
        pdf.Spacer(1, 10),
        pdf.imagen(figura_recta, 15 * pdf.cm),
        pdf.PageBreak(),
        pdf.titulo("Tabla 3. Ajuste con retardo y ganancia local de cada tramo"),
        pdf.descripcion_pi(PERIODO_CONTROL_PI, TAU_C_PI),
        pdf.Spacer(1, 6),
        pdf.tabla_retardo(resultados, "numero_tramo", "Tramo"),
        pdf.PageBreak(),
        pdf.titulo("Tabla 4. Constantes del PI (SIMC) de cada tramo"),
        pdf.tabla_pi(pi, "numero_tramo", "Tramo"),
        pdf.PageBreak(),
        pdf.titulo("Ajuste de cada tramo (completo y primeros 20 minutos)"),
    ] + pdf.figuras(figuras_tramos)
    pdf.guardar_pdf(ruta_pdf, contenido)




def main():
    ruta_csv = elegir_archivo()
    print(f"Analizando {ruta_csv.name}")

    carpeta = CARPETA_PROCESADOS / ruta_csv.stem
    carpeta.mkdir(parents=True, exist_ok=True)

    datos = pd.read_csv(ruta_csv)
    calentamiento = datos[datos["fase"] == "calentamiento"]

    # --- Ajuste exponencial de cada tramo y termopar ---
    filas, figuras_tramos = [], []
    for tramo, datos_tramo in calentamiento.groupby("numero_tramo"):
        tramo = int(tramo)
        voltaje = datos_tramo["V_control_V"].iloc[0]
        t = datos_tramo["tiempo_tramo_s"].to_numpy()
        curvas = []

        for nombre, info in TERMOPARES.items():
            T = datos_tramo[info["columna_csv_temperatura"]].to_numpy()
           # r = ajuste_exp(t, T)
            r = ajustes(t,T)
            filas.append({"numero_tramo": tramo, "V_control_V": voltaje, "termopar": nombre, **r})
            curvas.append((nombre, T, r))
            print(f"Tramo {tramo} ({voltaje:.2f} V) {nombre:>2}:  "
                  f"T1 = {r['T1_C']:.2f} ± {r['error_T1_C']:.2f} °C   "
                  f"beta = {r['beta_1_s']:.3e} ± {r['error_beta_1_s']:.1e} 1/s   R² = {r['R2']:.4f}"
                  f"theta = {r['theta_s']:.0f} ± {r['error_theta_s']:.0f} s")

        titulo = f"Tramo {tramo} · V_control = {voltaje:.2f} V"
        grafica_ajuste_expo(titulo, t, curvas, carpeta / f"tramo_{tramo:02d}.png")
        grafica_ajuste_expo(f"{titulo} · primeros 20 min", t, curvas, carpeta / f"tramo_{tramo:02d}_inicio.png", 20)
        figuras_tramos += [carpeta / f"tramo_{tramo:02d}.png", carpeta / f"tramo_{tramo:02d}_inicio.png"]

    resultados = ganancias(pd.DataFrame(filas))               # añade dV, dT_inf y k
    resultados.to_csv(carpeta / "resultados_ajuste_exponencial.csv", index=False)

    # --- Constantes del PI (SIMC) ---
    pi = constantes_pi(resultados, "numero_tramo")
    pi.to_csv(carpeta / "resultados_pi_simc.csv", index=False)
    print("\nConstantes del PI (SIMC)")
    print(pi.to_string(index=False, float_format="%.4g"))

    # --- Ajuste lineal T1 frente a V ---
    rectas = ajuste_lineal(resultados)
    rectas.to_csv(carpeta / "resultados_ajuste_lineal_T1_V.csv", index=False)
    print("\nAjuste lineal T1 = a + b·V")
    print(rectas.to_string(index=False))

    figura_recta = carpeta / "T1_vs_V.png"
    grafica_ajuste_lineal(resultados, rectas, figura_recta)

    # --- Informe PDF ---
    ruta_pdf = carpeta / f"informe_calentamiento_{ruta_csv.stem}.pdf"
    generar_pdf(ruta_pdf, ruta_csv, resultados, rectas, pi, figuras_tramos, figura_recta)
    print(f"\nResultados guardados en {carpeta}")


if __name__ == "__main__":
    main()
