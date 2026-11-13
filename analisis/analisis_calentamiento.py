import math
import sys
from datetime import datetime
from pathlib import Path
import matplotlib
matplotlib.use("Agg") 
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy.stats import linregress 
from sklearn.metrics import r2_score
from horno.config import TERMOPARES

"""analisis de las curvas de calentamiento del horno

para cada voltaje y cada termopar hacemos un ajuste del tipo T(t)= T1 + (T0-T1)exp(-beta*t)
- obtener la temperatura de equlibrio y la constante de rapidez termica (beta)
- mirar incertidumbres según GUM ( consultar bibliografia)
- guardamos en CSV, graficas e informe PDF
"""

CARPETA_PROYECTO = Path(__file__).resolve().parents[1]
CARPETA_RAW = CARPETA_PROYECTO / "data" / "raw"
CARPETA_PROCESADOS = CARPETA_PROYECTO / "data" / "processed"


COLORES = {"K": "#f4c15b", "S1": "#eb80c9", "S2": "#aedaca"}

"""Para seleccionar un fichero en especifico: 
     python3 -m analisis.analisis_calentamiento fichero_X.csv  TODO: HACER INTERFRAZ
"""

def elegir_archivo(): 
    if len(sys.argv) > 1: 
        ruta = Path(sys.argv[1])
        if not ruta.exists(): 
            ruta = CARPETA_RAW / ruta.name
        return ruta
    registros = sorted(CARPETA_RAW.glob("*.csv"), reverse=True)   # más reciente primero
    for i, registro in enumerate(registros, start=1):
        print(f"  [{i}] {registro.name}")
    respuesta = input("Número del registro (Enter = el más reciente): ").strip()
    return registros[int(respuesta) - 1 if respuesta else 0]


#----------------------------------- ajuste exponencial de cada curva para sacar T1,beta

def modelo(t,T0,T1,beta): 
    return T1 + (T0-T1) * np.exp(-beta * t)


def ajuste_exp(t,T): 

   #valores iniciales
   T0_ini = T[0]
   T1_ini = T[-20].mean()
   t_63 = t[np.argmax(T >= T0_ini + 0.632 * (T1_ini - T0_ini))]  
   beta_ini = 1 / t_63 if t_63 > 0 else 1 / 3000

   parametros,covarianza = curve_fit(
       modelo,t,T,
       p0 =[T0_ini,T1_ini,beta_ini], 
        bounds=([-np.inf, -np.inf, 0], [np.inf, np.inf, np.inf]), 
   )

   T0,T1,beta = parametros
   error_T0,error_T1,error_beta = np.sqrt(np.diag(covarianza))

   r2 = r2_score(T,modelo(t,T0,T1,beta))
   return {
        "T0_C": T0, "error_T0_C": error_T0,
        "T1_C": T1, "error_T1_C": error_T1,
        "beta_1_s": beta, "error_beta_1_s": error_beta,
        "tau_s": 1 / beta, "error_tau_s": error_beta / beta**2,   # tau = 1/beta
        "R2": r2,
    }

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

def grafica_ajuste_expo(tramo,voltaje,t,curvas,ruta): 
    fig, ejes = plt.subplots(1, len(curvas), figsize=(11, 3.6))
    for eje, (nombre, T, r) in zip(ejes, curvas):
        eje.plot(t / 60, T, "o", ms=2.5, alpha=0.45, color=COLORES.get(nombre), label="Datos")
        eje.plot(t / 60, modelo(t, r["T0_C"], r["T1_C"], r["beta_1_s"]), "k", lw=1.3, label="Ajuste")
        eje.set_title(f"Termopar {nombre}  (R² = {r['R2']:.4f})")
        eje.set_xlabel("Tiempo en el tramo (min)")
        eje.grid(alpha=0.3)
        eje.legend(loc="lower right", frameon=False)
    ejes[0].set_ylabel("Temperatura (°C)")
    fig.suptitle(f"Tramo {tramo} · V_control = {voltaje:.2f} V")
    fig.tight_layout()
    fig.savefig(ruta, dpi=200)
    plt.close(fig)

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
    fig.tight_layout()
    fig.savefig(ruta, dpi=200)
    plt.close(fig)


#-----------------pdf
  


def generar_pdf(ruta_pdf, ruta_csv, resultados, rectas, figuras_tramos, figura_recta):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                    Spacer, Table, TableStyle)

    BETA, TAU, R2 = "beta", "tau", "R<super>2</super>"

    estilos = getSampleStyleSheet()
    texto = estilos["BodyText"]
    cabecera = ParagraphStyle("cabecera", fontName="Helvetica-Bold", fontSize=8, alignment=1)

    def tabla(columnas, filas):
        # Las cabeceras van como Paragraph para poder usar superíndices
        t = Table([[Paragraph(c, cabecera) for c in columnas]] + filas, repeatRows=1)
        t.setStyle(TableStyle([
            ("FONT", (0, 1), (-1, -1), "Helvetica", 8),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e4e3df")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f6f4")]),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return t

    def imagen(ruta, ancho=17 * cm):
        img = Image(str(ruta))
        img.drawHeight *= ancho / img.drawWidth
        img.drawWidth = ancho
        return img

    contenido = [
        Paragraph("Análisis de las curvas de calentamiento del horno", estilos["Title"]),
        Paragraph(f"<b>Registro:</b> {ruta_csv.name} &nbsp;&nbsp; "
                  f"<b>Fecha del análisis:</b> {datetime.now():%Y-%m-%d %H:%M}", texto),
        Paragraph(f"Modelo: T(t) = T1 + (T0 - T1)·exp(-{BETA}·t), con {TAU} = 1/{BETA}. Ajuste por "
                  "mínimos cuadrados (scipy.optimize.curve_fit). Los errores son la raíz de la "
                  "diagonal de la matriz de covarianza del ajuste.", texto),
        Spacer(1, 8),
        Paragraph("Tabla 1. Ajuste exponencial de cada tramo", estilos["Heading2"]),
        tabla(["Tramo", "V (V)", "TC", "T1 (°C)", f"{BETA} (10<super>-4</super> s<super>-1</super>)",
               f"{TAU} (s)", R2],
              [[f["numero_tramo"], f"{f['V_control_V']:.2f}", f["termopar"],
                f"{f['T1_C']:.2f} ± {f['error_T1_C']:.2f}",
                f"{f['beta_1_s'] * 1e4:.3f} ± {f['error_beta_1_s'] * 1e4:.3f}",
                f"{f['tau_s']:.0f} ± {f['error_tau_s']:.0f}",
                f"{f['R2']:.4f}"] for _, f in resultados.iterrows()]),
        PageBreak(),
        Paragraph("Tabla 2. Ajuste lineal T1 = a + b·V", estilos["Heading2"]),
        tabla(["Termopar", "Pendiente b (°C/V)", "Ordenada a (°C)", R2],
              [[f["termopar"],
                f"{f['pendiente_C_V']:.1f} ± {f['error_pendiente_C_V']:.1f}",
                f"{f['ordenada_C']:.1f} ± {f['error_ordenada_C']:.1f}",
                f"{f['R2']:.4f}"] for _, f in rectas.iterrows()]),
        Spacer(1, 10),
        imagen(figura_recta, 15 * cm),
        PageBreak(),
        Paragraph("Ajuste de cada tramo", estilos["Heading2"]),
    ]
    for ruta in figuras_tramos:
        contenido += [imagen(ruta), Spacer(1, 8)]

    SimpleDocTemplate(str(ruta_pdf), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=1.8 * cm, bottomMargin=1.8 * cm).build(contenido)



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
            r = ajuste_exp(t, T)
            filas.append({"numero_tramo": tramo, "V_control_V": voltaje, "termopar": nombre, **r})
            curvas.append((nombre, T, r))
            print(f"Tramo {tramo} ({voltaje:.2f} V) {nombre:>2}:  "
                  f"T1 = {r['T1_C']:.2f} ± {r['error_T1_C']:.2f} °C   "
                  f"beta = {r['beta_1_s']:.3e} ± {r['error_beta_1_s']:.1e} 1/s   R² = {r['R2']:.4f}")

        ruta_grafica = carpeta / f"tramo_{tramo:02d}.png"
        grafica_ajuste_expo(tramo, voltaje, t, curvas, ruta_grafica)
        figuras_tramos.append(ruta_grafica)

    resultados = pd.DataFrame(filas)
    resultados.to_csv(carpeta / "resultados_ajuste_exponencial.csv", index=False)

    # --- Ajuste lineal T1 frente a V ---
    rectas = ajuste_lineal(resultados)
    rectas.to_csv(carpeta / "resultados_ajuste_lineal_T1_V.csv", index=False)
    print("\nAjuste lineal T1 = a + b·V")
    print(rectas.to_string(index=False))

    grafica_ajust_lineal = carpeta / "T1_vs_V.png"
    grafica_ajuste_lineal(resultados, rectas, grafica_ajust_lineal)

    # --- Informe PDF ---
    ruta_pdf = carpeta / f"informe_calentamiento_{ruta_csv.stem}.pdf"
    generar_pdf(ruta_pdf, ruta_csv, resultados, rectas, figuras_tramos, grafica_ajust_lineal)
    print(f"\nResultados guardados en {carpeta}")


if __name__ == "__main__":
    main()












