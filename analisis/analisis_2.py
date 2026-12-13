"""Analisis para sacar la constante KO ( apartado 2.2)
Como lo otro es un jaleo, voy a empezar de nuevo. Voy a sacar: 
- Grafica global con las temperaturas y voltajes en funcion del tiempo
- LO mismo pero aplicandole el ajuste con el modelo exponencial T(t) = Ti + (Ti-1 - Ti)exp(-bi*t) ( ESO sn la s letras que le ha puesto ISidro )
- Respuesta lineal Ti = a+ b*v y K0 = ( Tp-a)/b ( Tablas y gráficas)
- lo guargo en data/ processed/<registro>/tfg"""
"""Derivadas y analisis del enfriamiento ( apartado 2.3)
- derivadas globales con np.gradient, la del ajuste y la de Savitzky ¿? COmparar metodods
- sensibilidad dinamica frente al voltaje (la grafica de Isidro)
- enfriamiento libre (V=0) eq 2.8 dTe/dt = -l(T,Ta)"""
import numpy as np
import pandas as pd
from scipy.stats import linregress


from horno.analisis import CARPETA_PROCESADOS,ajuste_exp,elegir_archivo,modelo,derivada,derivada_ajuste,derivada_media_movil
from horno.config import TERMOPARES
from horno.graficas import COLORES,guardar,plt,grafica_comparacion_derivadas,grafica_perdidas

#Temperaturas de consigna para sacar la KO ( entiendo que esto luego se calcula solo mediante el PI)
T_CONSIGNA = range(100,501,50)



"Ajuste de cada tramo y lo mostramos de manera global "
def ajustar_tramos(datos): 
    datos = datos.copy()
   #el enfriamiento final no tiene numero de tramo, se lo añado 
    ultimo = datos["numero_tramo"].max() 
    datos["numero_tramo"] = datos["numero_tramo"].fillna(ultimo + 1)
    filas =[]

    for (tramo,fase), datos_tramo in datos.groupby(["numero_tramo","fase"],sort = False ): 
        t = datos_tramo["tiempo_tramo_s"].to_numpy() 
        voltaje = datos_tramo["V_control_V"].iloc[0]

        for nombre,info in TERMOPARES.items (): 
            T = datos_tramo[info["columna_csv_temperatura"]].to_numpy() 
            #si algun tramo no converge lo salto para que no se pare todo
            try:
                r = ajuste_exp(t, T)#aqui llama al modelo sin el retardo 
            except (RuntimeError, ValueError):
                print(f"Tramo {int(tramo)} {nombre}: no se ha podido ajustar")
                continue
            fila = {
                "i": int(tramo),
                "fase": fase,
                "V_control_V": voltaje,
                "termopar": nombre,
                "t_inicio_s": datos_tramo["tiempo_total_s"].iloc[0],   # para dibujar el ajuste en la global
                "duracion_s": t[-1],
            }
            fila.update(r)    # le añado T0, T1, beta y sus errores
            filas.append(fila) 
    return pd.DataFrame(filas)

def grafica_global (datos,ruta,resultados = None): 
    t_horas = datos["tiempo_total_s"] /3600
    fig, eje = plt.subplots(figsize=(10, 4.2))
    eje_V = eje.twinx()
    for nombre, info in TERMOPARES.items():
        eje.plot(t_horas, datos[info["columna_csv_temperatura"]], lw=1.2, color=COLORES.get(nombre),
                 label=f"Termopar {nombre}")
    if resultados is not None:
        primero = True
        for _, f in resultados.iterrows():
            t = np.linspace(0, f["duracion_s"], 200)
            T_ajuste = modelo(t, f["T0_C"], f["T1_C"], f["beta_1_s"])
            #pongo la etiqueta solo una vez para que no salga repetida en la leyenda
            if primero:
                eje.plot((f["t_inicio_s"] + t) / 3600, T_ajuste, "k--", lw=0.8, label="Ajuste")
                primero = False
            else:
                eje.plot((f["t_inicio_s"] + t) / 3600, T_ajuste, "k--", lw=0.8)

    eje_V.step(t_horas, datos["V_control_V"], where="post", color="gray", lw=1, label="Voltaje de control")

    eje.set_ylim(bottom=0)
    eje_V.set_ylim(0, datos["V_control_V"].max() * 1.1)
    eje.set_xlabel("Tiempo (h)")
    eje.set_ylabel("Temperatura (°C)")
    eje_V.set_ylabel("V_control (V)")
    eje.grid(alpha=0.3)

    #junto las leyendas de los dos ejes en una
    lineas_T, etiquetas_T = eje.get_legend_handles_labels()
    lineas_V, etiquetas_V = eje_V.get_legend_handles_labels()
    eje.legend(lineas_T + lineas_V, etiquetas_T + etiquetas_V, loc="upper left", ncol=5, frameon=False, fontsize=8)

    guardar(fig, ruta)

def grafica_global_ampliada(datos,resultados,carpeta,voltaje):
    tramo = datos[(datos["fase"]=="calentamiento") & (datos["V_control_V"]==voltaje )] 
    horas = tramo["tiempo_tramo_s"]/3600
    ajustes = resultados[resultados["i"] == tramo["numero_tramo"].iloc[0] ]
    fig,eje = plt.subplots(figsize = (9,4.8)) 

    for nombre, info in TERMOPARES.items(): 
        temperatura = tramo[info["columna_csv_temperatura"]]
        eje.plot (horas,temperatura,color = COLORES[nombre],lw = 1.6, label = f"Termopar{nombre} " )
    
    t = np.linspace(0, tramo["tiempo_tramo_s"].max(), 500)
    etiqueta = "Ajuste exponencial"
    for _, fila in ajustes.iterrows():
        ajuste = modelo(t, fila["T0_C"], fila["T1_C"], fila["beta_1_s"])
        eje.plot(t / 3600, ajuste, "k--", lw=1, label=etiqueta)
        etiqueta = None  # Una sola entrada en la leyenda

    eje.set_title(f"Respuesta térmica del horno a {voltaje:g} V")
    eje.set_xlabel("Tiempo (h)")
    eje.set_ylabel("Temperatura (°C)")
    eje.set_xlim(0, 7)
    eje.grid(alpha=0.3)
    eje.legend(loc="lower right", ncol=2, frameon=False)

    guardar(fig, carpeta / f"escalon_{voltaje:g}V.png")


    

"Ajuste lineal  Ti = a + b*v con los tramos de calentamiento"
def ajuste_lineal (resultados): 
    calentamiento = resultados[resultados["fase"] == "calentamiento"]
    filas = []
    for nombre, datos in calentamiento.groupby("termopar", sort=False):
        recta = linregress(datos["V_control_V"], datos["T1_C"])
        filas.append({
            "termopar": nombre,
            "ordenada_C": recta.intercept, "error_ordenada_C": recta.intercept_stderr,
            "pendiente_C_V": recta.slope, "error_pendiente_C_V": recta.stderr,
            "R2": recta.rvalue**2,
        })
    return pd.DataFrame(filas)

"Nueva forma V0 = ko + k1Ti"
def ajuste_lineal_S2(resultados):
    datos = resultados[(resultados["fase"] == "calentamiento" ) & (resultados["termopar"] == "S2" )]
    recta = linregress ( datos["T1_C"], datos["V_control_V"] )
    filas =[]
    filas.append({
        "termopar":"S2",
        "ordenada_V": recta.intercept, "error_ordenada_V": recta.intercept_stderr, 
        "pendiente_V_C": recta.slope,  "error_pendiente_V_C": recta.stderr,
        "R2": recta.rvalue**2,

    } ) 
    return pd.DataFrame(filas)




#K0 = (Tp - a)/b para cada temperatura de consigna y cada termopar
def calcular_K0(rectas):
    filas = []
    for Tp in T_CONSIGNA:
        fila = {"T_p_C": Tp}
        for _, recta in rectas.iterrows():
            K0 = (Tp - recta["ordenada_C"]) / recta["pendiente_C_V"]
            fila[f"K0_{recta['termopar']}_V"] = K0
        filas.append(fila)
    return pd.DataFrame(filas)

"Nueva forma"
def calcular_KO_S2(rectas): 
    recta = rectas.iloc[0]
    filas =[]
    for Tp in T_CONSIGNA: 
        K0 = recta["ordenada_V"] + recta["pendiente_V_C"] * Tp
        filas.append({"T_p_C": Tp, "K0_S2_V": K0})
    return pd.DataFrame(filas)


def grafica_ajuste_lineal(resultados, rectas, ruta):
    fig, eje = plt.subplots(figsize=(6.4, 4))
    V = np.linspace(0, resultados["V_control_V"].max(), 50)

    calentamiento = resultados[resultados["fase"] == "calentamiento"]
    for _, recta in rectas.iterrows():
        nombre = recta["termopar"]
        datos = calentamiento[calentamiento["termopar"] == nombre]
        color = COLORES.get(nombre)

        eje.errorbar(datos["V_control_V"], datos["T1_C"], yerr=datos["error_T1_C"], fmt="o", capsize=3, color=color)
        eje.plot(V, recta["ordenada_C"] + recta["pendiente_C_V"] * V, "--", color=color,
                 label=f"{nombre}: T_i = {recta['ordenada_C']:.0f} + {recta['pendiente_C_V']:.0f}·V")

    eje.set_xlabel("V_control (V)")
    eje.set_ylabel("T_i (°C)")
    eje.set_title("Temperatura de equilibrio frente al voltaje")
    eje.grid(alpha=0.3)
    eje.legend(frameon=False, fontsize=8)
    guardar(fig, ruta)

"nueva forma"
def grafica_ajuste_lineal_S2(tabla, rectas, ruta):
    fig, eje = plt.subplots(figsize=(6.4, 4))
    recta = rectas.iloc[0]
    T = np.linspace(tabla["T1_C"].min(), tabla["T1_C"].max(), 50)
    eje.plot(tabla["T1_C"], tabla["V_control_V"], "o", color=COLORES["S2"],
             markeredgecolor="teal", label="Termopar S2")
    eje.plot(T, recta["ordenada_V"] + recta["pendiente_V_C"] * T, "--",
             color="teal", label="Ajuste lineal")
    eje.set_xlabel("Temperatura de equilibrio de S2 (°C)")
    eje.set_ylabel("Voltaje de control (V)")
    eje.grid(alpha=0.3)
    eje.legend(frameon=False)
    k0 = recta["ordenada_V"]
    k1 = recta["pendiente_V_C"]

    texto = f"$κ_0$ = {k0:.6f} V\n$κ_1$ = {k1:.8f} V/°C"

    eje.text(0.96, 0.08, texto.replace(".", ","),
            transform=eje.transAxes, ha="right", va="bottom",
            multialignment="left", linespacing=1.5,
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.9))
    guardar(fig, ruta)

""""DERIVADAS"""
# Calculo de las derivadas de cada tramo y termopar
def calcular_derivadas(datos, resultados):

    datos = datos.copy()

    # Numeramos el tramo de enfriamiento final
    ultimo = datos["numero_tramo"].max()
    datos["numero_tramo"] = datos["numero_tramo"].fillna(
        ultimo + 1
    )

    filas = []

    for (tramo, fase), datos_tramo in datos.groupby(
        ["numero_tramo", "fase"], sort=False
    ):

        t = datos_tramo["tiempo_tramo_s"].to_numpy()
        t_global = datos_tramo["tiempo_total_s"].to_numpy()

        V = datos_tramo["V_control_V"].iloc[0]

        for nombre, info in TERMOPARES.items():

            T = datos_tramo[
                info["columna_csv_temperatura"]
            ].to_numpy()

            # Derivada numerica
            dTdt = derivada(t, T)
            dTdt_media = derivada_media_movil(t, T)

            # Recuperamos el ajuste exponencial ya calculado
            ajuste = resultados[
                (resultados["i"] == tramo) &
                (resultados["fase"] == fase) &
                (resultados["termopar"] == nombre)
            ]

            # Derivada analitica
            if not ajuste.empty:
                r = ajuste.iloc[0]
                dTdt_ajuste = derivada_ajuste(t, r)
            else:
                dTdt_ajuste = np.full(len(t), np.nan)

            tabla = pd.DataFrame({
                "i": int(tramo),
                "fase": fase,
                "termopar": nombre,
                "V_control_V": V,
                "tiempo_total_s": t_global,
                "tiempo_tramo_s": t,
                "T_C": T,
                "derivada_numerica_C_min": dTdt,
                "derivada_ajuste_C_min": dTdt_ajuste,
                "derivada_media_movil_C_min": dTdt_media
            })

            filas.append(tabla)

    return pd.concat(filas, ignore_index=True)

# Calculo de las perdidas termicas durante el enfriamiento libre
def calcular_perdidas(derivadas):

    datos = derivadas[
        (derivadas["fase"] == "enfriamiento") &
        (derivadas["termopar"] == "S2") &
        (derivadas["V_control_V"] == 0)
    ].copy()

    # Perdidas termicas en °C/s
    datos["perdidas_C_s"] = -datos["derivada_media_movil_C_min"] / 60

    return datos

# Perdidas termicas para distintas temperaturas de consigna
def tabla_perdidas(perdidas):

    datos = perdidas.sort_values("T_C")

    temperaturas = list(T_CONSIGNA)

    valores = np.interp(
        temperaturas,
        datos["T_C"],
        datos["perdidas_C_s"],
        left=np.nan,
        right=np.nan
    )

    return pd.DataFrame({
        "T_C": temperaturas,
        "perdidas_C_s": valores
    }).dropna()

def main(): 
    ruta_csv = elegir_archivo()
    print(f"Analizando {ruta_csv.name}")

    carpeta = CARPETA_PROCESADOS / ruta_csv.stem / "tfg"
    carpeta.mkdir(parents=True, exist_ok=True)
    datos = pd.read_csv(ruta_csv)

   # Tabla de la memoria 2.1
    resultados = ajustar_tramos(datos)

    tabla = resultados[(resultados["fase"]=="calentamiento" ) & (resultados["termopar"] == "S2" )] 
    tabla = tabla[[
    "i",
    "V_control_V",
    "T1_C",
    "T0_C",
    "beta_1_s"
    ]]
    tabla.to_csv(carpeta / "tabla_2_1.csv", index=False)

    print(resultados[["i", "fase", "V_control_V", "termopar", "T1_C", "T0_C", "beta_1_s", "R2"]].to_string(index=False))
    #graficas global con y sin ajuste del modelo 
    grafica_global(datos, carpeta / "global.png")
    grafica_global(datos, carpeta / "global_ajustes.png", resultados)

   #grafica global ampliada tramo 
   # grafica_global_ampliada(datos, resultados, carpeta, voltaje=1.0) 
    print(f"\nResultados guardados en {carpeta}")

   #Ajuste lineal 
    rectas = ajuste_lineal(resultados)
    rectas.to_csv(carpeta / "respuesta_lineal.csv", index=False)
    print("\nRespuesta lineal Ti = a + b*v")
    print(rectas.to_string(index=False))
    grafica_ajuste_lineal(resultados, rectas, carpeta / "respuesta_lineal.png")

    # --- K0 ---
    K0 = calcular_K0(rectas)
    K0.to_csv(carpeta / "K0.csv", index=False)
    print(K0.to_string(index=False, float_format="%.2f"))

    "NUeva forma"
    rectas = ajuste_lineal_S2(resultados)
    rectas.to_csv(carpeta / "respuesta_lineal_S2.csv", index=False)
    print(rectas.to_string(index=False))
    grafica_ajuste_lineal_S2(tabla, rectas, carpeta / "respuesta_lineal_S2.png")

    K0 = calcular_KO_S2(rectas)
    K0.to_csv(carpeta / "K0_S2.csv", index=False)
    print(K0.to_string(index=False, float_format="%.3f"))


    print(f"\nResultados guardados en {carpeta}")
    # Calculo de las derivadas
    derivadas = calcular_derivadas(datos, resultados)

    derivadas.to_csv(
        carpeta / "derivadas.csv",
        index=False
    )


   
    # Comparacion de los tres metodos durante el enfriamiento
    grafica_comparacion_derivadas(derivadas,carpeta / "comparacion_derivadas.png",minutos=60)

    print("\nAnalisis de las derivadas completado")

    # Caracterizacion de las perdidas termicas
    if ruta_csv.stem == "registro_2026-11-13_19-37-52":

        perdidas = calcular_perdidas(derivadas)

        tabla = tabla_perdidas(perdidas)

        tabla.to_csv(
            carpeta / "perdidas_termicas.csv", index=False
        )

        grafica_perdidas(
            perdidas, tabla,
            carpeta / "perdidas_termicas.png"
        )

        print("\nPerdidas termicas:")
        print(tabla.to_string(index=False))
        print(f"Resultados guardados en {carpeta}")

if __name__ == "__main__":
    main()




