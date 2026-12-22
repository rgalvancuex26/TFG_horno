"Determinar Kd(T) para las rampas"
"De las curvas de calentamiento/enfriamiento a V cte sacamos dT/dt = a(T)*v_c -l(T)= f(T,v_c)"
"Kd = 1/a(T) "

import numpy as np
import pandas as pd
from scipy.stats import linregress
from horno.analisis import CARPETA_PROCESADOS,CARPETA_RAW,derivada_media_movil
from horno.graficas import guardar,plt

#registros de calibracion con V cte
REGISTROS = ["registro_2026-11-13_19-37-52","registro_2026-11-22_22-23-51","registro_2026-11-25_13-11-34"]
T_KD = range(100,451,25) #TEMPERATURAS A LAS QUE SACO Kd
EXCLUIR_S = 300 #quito los primeros 5 minutos

#derivada movil de S2 en cada tramo de voltaje constante (en °C/s)
def puntos_derivada():
    filas = []
    for nombre in REGISTROS:
        datos = pd.read_csv(CARPETA_RAW / f"{nombre}.csv")
        datos["numero_tramo"] = datos["numero_tramo"].fillna(datos["numero_tramo"].max() + 1)  #el enfriamiento final
        for _, tramo in datos.groupby(["numero_tramo","fase"], sort=False):
            t = tramo["tiempo_tramo_s"].to_numpy()
            T = tramo["T_S2_C"].to_numpy()
            dTdt = derivada_media_movil(t, T) / 60
            dentro = t > EXCLUIR_S
            filas.append(pd.DataFrame({"V": tramo["V_control_V"].iloc[0], "T": T[dentro], "dTdt": dTdt[dentro],
                                       "tramo": f"{nombre}_{tramo['numero_tramo'].iloc[0]}"}))
    return pd.concat(filas)


#para cada T cojo los puntos a +-5 °C, uno por voltaje (la mediana), y ajusto dT/dt = a*V - l
def calcular_kd(puntos):
    filas = []
    for Tc in T_KD:
        cerca = puntos[(puntos["T"] - Tc).abs() <= 5]
        por_voltaje = cerca.groupby("V")["dTdt"].median()
        recta = linregress(por_voltaje.index, por_voltaje.values)
        filas.append({"T_C": Tc, "n_voltajes": len(por_voltaje),
                      "a_C_sV": recta.slope, "perdidas_C_s": -recta.intercept, "R2": recta.rvalue**2,
                      "kd_Vs_C": 1/recta.slope})
    return pd.DataFrame(filas)




def grafica_kd(puntos, tabla, ruta):
    fig, (eje1, eje2) = plt.subplots(1, 2, figsize=(11, 4.2))
    V = np.linspace(0, 2, 20)
    for Tc, color in zip([150, 250, 350, 450], ["#aedaca", "#6fb7a1", "#eb80c9", "#9c3d7f"]):
        cerca = puntos[(puntos["T"] - Tc).abs() <= 5].groupby("V")["dTdt"].median()
        fila = tabla[tabla["T_C"] == Tc].iloc[0]
        eje1.plot(cerca.index, cerca.values*60, "o", color=color, label=f"T = {Tc} °C")
        eje1.plot(V, (fila["a_C_sV"]*V - fila["perdidas_C_s"])*60, "--", color=color)
    eje1.axhline(0, color="k", lw=0.6)
    eje1.set_xlabel("Voltaje de control (V)")
    eje1.set_ylabel("dT/dt de S2 (°C/min)")
    eje1.legend(frameon=False, fontsize=8)

    eje2.plot(tabla["T_C"], tabla["kd_Vs_C"], "o-", color="teal")
    eje2.set_xlabel("Temperatura de S2 (°C)")
    eje2.set_ylabel("$k_d$ (V·s/°C)")
    eje2.set_ylim(0, 20)
    for eje in (eje1, eje2):
        eje.grid(alpha=0.3)
    guardar(fig, ruta)


def main():
    carpeta = CARPETA_PROCESADOS / "kd"
    carpeta.mkdir(parents=True, exist_ok=True)
    puntos = puntos_derivada()
    tabla = calcular_kd(puntos)
    tabla.to_csv(carpeta / "kd.csv", index=False)
    print(tabla.round(4).to_string(index=False))
    grafica_kd(puntos, tabla, carpeta / "kd.png")
    print(f"\nResultados guardados en {carpeta}")


if __name__ == "__main__":
    main()


