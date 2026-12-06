"""Analisis para sacar la constante KO ( apartado 2.2)
Como lo otro es un jaleo, voy a empezar de nuevo. Voy a sacar: 
- Grafica global con las temperaturas y voltajes en funcion del tiempo
- LO mismo pero aplicandole el ajuste con el modelo exponencial T(t) = Ti + (Ti-1 - Ti)exp(-bi*t) ( ESO sn la s letras que le ha puesto ISidro )
- Respuesta lineal Ti = a+ b*v y K0 = ( Tp-a)/b ( Tablas y gráficas)
- lo guargo en data/ processed/<registro>/tfg"""
import numpy as np
import pandas as pd
from scipy.stats import linregress

from horno.analisis import CARPETA_PROCESADOS,ajuste_exp,elegir_archivo,modelo
from horno.config import TERMOPARES
from horno.graficas import COLORES,guardar,plt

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
    print(f"\nResultados guardados en {carpeta}")

if __name__ == "__main__":
    main()




