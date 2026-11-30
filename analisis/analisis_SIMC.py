"""Análisis completo de los registros para todos los tramoas
Para cada voltaje del barrido y cada temopar: 
- ajuste exponencial T(t) = T1 + (T0-T1)exp(-beta*t) sin y con retardo
- derivada dT/dt y su valor máximo
-ganancia local k entre tramos consecutivos y constantes del PI ( SIMC)

Además, ajuste lineal de T1 frente al voltaje con los tramos de calentamiento
Se guarda CSV, graficas e informe en PDF en la carpeta processed
"""

import numpy as np
import pandas as pd
from scipy.stats import linregress
from sklearn.metrics import r2_score
from horno.config import TERMOPARES,PERIODO_CONTROL_PI,TAU_C_PI
from horno.analisis import CARPETA_PROCESADOS, elegir_archivo,ajustes,constantes_pi,ganancias,velocidad_maxima
from horno.graficas import COLORES, grafica_ajuste_expo, guardar, plt,grafica_derivadas, grafica_derivadas_comparadas
from horno import informe_pdf as pdf


MINUTOS_AMPLIADOS = 20      # tramo inicial que se amplía en la comparación de derivadas
FASE_ABREVIATURAS ={"calentamiento":"cal.","enfriamiento":"enf."} 

#separamos trmoas en una lista modo (tramo,fase,datos_tramo)
def separar_tramos (datos): 
    datos = datos.copy()
   #como el enfriamiento no le puse numero se lo pongo 
    ultimo = datos["numero_tramo"].max()
    datos["numero_tramo"] = datos["numero_tramo"].fillna(0 if pd.isna(ultimo) else ultimo + 1).astype(int)
    return [(tramo, fase, d) for (tramo, fase), d in datos.groupby(["numero_tramo", "fase"], sort=False)]

#Funcion para que el analisis no se pare si un tramoa falla. Intenta hacer los dos ajustes exp ( con y sin retardo y si no va pues devuelve los datos como NaN)
def ajustar(t,T): 
    try: 
        return ajustes(t,T)
    except ( RuntimeError,ValueError)as error: 
         print(f"    ¡No se ha podido ajustar! ({error})")
         claves = ["T0_C", "error_T0_C", "T1_C", "error_T1_C", "beta_1_s", "error_beta_1_s", "tau_s",
                  "error_tau_s", "R2", "T_inicio_C", "T1_ret_C", "error_T1_ret_C", "tau1_s", "error_tau1_s",
                  "theta_s", "error_theta_s", "R2_ret"]
         return {clave: np.nan for clave in claves}

#---------- ajuste lineal de T1 frente al voltaje    T1 = a + b*V

def ajuste_lineal(resultados):
   #el ajuste lineal es solo paralos datos de T1 de equilibrio de l calentamiento
    calentamiento = resultados[resultados["fase"] == "calentamiento"].dropna(subset=["T1_C"])
    filas = [] 
        
    for nombre, datos in calentamiento.groupby("termopar", sort=False):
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

def grafica_ajuste_lineal(resultados,rectas,ruta):
    fig, eje = plt.subplots(figsize=(6.4, 4))
    V = np.linspace(resultados["V_control_V"].min(), resultados["V_control_V"].max(), 50)
    for _, recta in rectas.iterrows():
        nombre = recta["termopar"] 
        datos = resultados[resultados["termopar"] == nombre] 
        color = COLORES.get(nombre)
        for fase, marcador in (("calentamiento", "o"), ("enfriamiento", "v")):
            d = datos[datos["fase"] == fase]
            eje.errorbar(d["V_control_V"], d["T1_C"], yerr=d["error_T1_C"], fmt=marcador, capsize=3,
                         color=color, label=f"{nombre} ({fase})" if len(d) else None)
        eje.plot(V, recta["ordenada_C"] + recta["pendiente_C_V"] * V, "--", color=color,
                 label=f"{nombre}: T1 = {recta['ordenada_C']:.0f} + {recta['pendiente_C_V']:.0f}·V")
    eje.set_xlabel("V_control (V)")
    eje.set_ylabel("T1 (°C)")
    eje.set_title("Temperatura de equilibrio frente al voltaje")
    eje.grid(alpha=0.3)
    eje.legend(frameon=False, fontsize=7)
    guardar(fig, ruta)

def generar_pdf(ruta_pdf, ruta_csv, resultados, rectas, pi, figura_recta, figuras_tramos):
        contenido = pdf.encabezado("Análisis del horno: calentamiento y enfriamiento por tramos", ruta_csv) + [
            pdf.descripcion_ajuste_exp(),
            pdf.parrafo("Derivada de los datos con numpy.gradient (diferencias centradas); derivada del ajuste: "
                        "dT/dt = beta·(T1 - T). Tramos: «cal.» = calentamiento, «enf.» = enfriamiento (0 V)."),
            pdf.Spacer(1, 8),
            pdf.titulo("Tabla 1. Ajuste exponencial de cada tramo"),
            pdf.tabla_ajuste_exp(resultados, "curva", "Tramo"),
            pdf.PageBreak(),
            pdf.titulo("Tabla 2. Velocidad máxima de cada tramo (derivada de los datos)"),
            pdf.tabla(["Tramo", "V (V)", "TC", "dT/dt máxima (°C/min)", "Instante (min)"],
                    [[f["curva"], f"{f['V_control_V']:.2f}", f["termopar"],
                        f"{f['dTdt_max_C_min']:.2f}", f"{f['t_dTdt_max_min']:.1f}"]
                    for _, f in resultados.iterrows()]),
            pdf.PageBreak(),
            pdf.titulo("Tabla 3. Ajuste lineal T1 = a + b·V (tramos de calentamiento)"),
            pdf.tabla(["Termopar", "Pendiente b (°C/V)", "Ordenada a (°C)", pdf.R2],
                    [[f["termopar"],
                        f"{f['pendiente_C_V']:.1f} ± {f['error_pendiente_C_V']:.1f}",
                        f"{f['ordenada_C']:.1f} ± {f['error_ordenada_C']:.1f}",
                        f"{f['R2']:.4f}"] for _, f in rectas.iterrows()]),
            pdf.Spacer(1, 10),
            pdf.imagen(figura_recta, 15 * pdf.cm),
            pdf.PageBreak(),
            pdf.titulo("Tabla 4. Ajuste con retardo y ganancia local de cada tramo"),
            pdf.descripcion_pi(PERIODO_CONTROL_PI, TAU_C_PI),
            pdf.Spacer(1, 6),
            pdf.tabla_retardo(resultados, "curva", "Tramo"),
            pdf.PageBreak(),
            pdf.titulo("Tabla 5. Constantes del PI (SIMC) de cada tramo"),
            pdf.tabla_pi(pi, "curva", "Tramo"),
            pdf.PageBreak(),
            pdf.titulo("Ajuste y derivada de cada tramo"),
        ] + pdf.figuras(figuras_tramos)
        pdf.guardar_pdf(ruta_pdf, contenido)

        
def main():
    ruta_csv = elegir_archivo()
    print(f"Analizando {ruta_csv.name}")
    carpeta = CARPETA_PROCESADOS / ruta_csv.stem
    carpeta.mkdir(parents=True, exist_ok=True)
    datos = pd.read_csv(ruta_csv)

    # --- Ajuste y derivada de cada tramo y termopar ---
    filas, figuras_tramos = [], []
    for tramo, fase, datos_tramo in separar_tramos(datos):
        voltaje = datos_tramo["V_control_V"].iloc[0]
        t = datos_tramo["tiempo_tramo_s"].to_numpy()
        curva = f"{tramo} ({FASE_ABREVIATURAS.get(fase, fase)})"
        print(f"\nTramo {tramo} · {fase} · {voltaje:.2f} V")
        curvas = []

        for nombre, info in TERMOPARES.items():
            T = datos_tramo[info["columna_csv_temperatura"]].to_numpy()
            r = ajustar(t, T)
            v = velocidad_maxima(t, T)
            filas.append({"numero_tramo": tramo, "fase": fase, "curva": curva, "V_control_V": voltaje,
                          "termopar": nombre, **r, **v})
            curvas.append((nombre, T, r))
            print(f"  {nombre:>2}: T1 = {r['T1_C']:.2f} ± {r['error_T1_C']:.2f} °C   "
                  f"tau = {r['tau_s']:.0f} ± {r['error_tau_s']:.0f} s   R² = {r['R2']:.4f}   "
                  f"theta = {r['theta_s']:.0f} ± {r['error_theta_s']:.0f} s   "
                  f"dT/dt máx = {v['dTdt_max_C_min']:.2f} °C/min (a los {v['t_dTdt_max_min']:.1f} min)")

        # gráficas del tramo
        titulo = f"Tramo {tramo} · {fase} · V_control = {voltaje:.2f} V"
        base = carpeta / f"tramo_{tramo:02d}_{fase}"
        rutas = [base.with_name(base.name + sufijo + ".png")
                 for sufijo in ("_ajuste", "_ajuste_inicio", "_derivada", "_derivadas_comparadas")]
        grafica_ajuste_expo(titulo, t, curvas, rutas[0])
        grafica_ajuste_expo(f"{titulo} · primeros {MINUTOS_AMPLIADOS} min", t, curvas, rutas[1], MINUTOS_AMPLIADOS)
        grafica_derivadas(f"Derivada · {titulo}", t, curvas, rutas[2])
        grafica_derivadas_comparadas({f"Tramo {tramo} ({fase})": (t, curvas)}, rutas[3], MINUTOS_AMPLIADOS)
        figuras_tramos += rutas

    # --- Ganancias y constantes del PI (SIMC) ---
    resultados = ganancias(pd.DataFrame(filas))
    resultados["k_C_V"] = resultados["k_C_V"].replace([np.inf, -np.inf], np.nan)   # dV = 0: no hay ganancia
    resultados.to_csv(carpeta / "resultados_tramos.csv", index=False)

    pi = constantes_pi(resultados, "curva")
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
    ruta_pdf = carpeta / f"informe_{ruta_csv.stem}.pdf"
    generar_pdf(ruta_pdf, ruta_csv, resultados, rectas, pi, figura_recta, figuras_tramos)
    print(f"\nResultados guardados en {carpeta}")

if __name__ == "__main__":
    main()
