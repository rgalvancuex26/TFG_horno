import numpy as np
import pandas as pd

from horno.analisis import CARPETA_PROCESADOS,CARPETA_RAW,derivada_media_movil
from horno.graficas import COLORES,guardar,plt

REGISTRO = "registro_2027-01-01_22-33-32"
EXCLUIR_S = 300 # quito los primero 5 minutos porque todavía no se ha calentado todo bien 

T_TABLA = range(100,501,50)

#velocidad de calentamiento del S2 en ( C/s) a cada temperatura
def calcular_calentamiento(datos):
    calentamiento = datos[datos["fase"] == "calentamiento"]
    t = calentamiento["tiempo_tramo_s"].to_numpy()
    T = calentamiento["T_S2_C"].to_numpy()

    puntos = pd.DataFrame({"T_C": T, "calentamiento_C_s": derivada_media_movil(t, T) / 60})
    return puntos[t > EXCLUIR_S].sort_values("T_C")

#valores interpolados para la tabla
def tabla_calentamiento(puntos):
    tabla = pd.DataFrame({"T_C": list(T_TABLA)})
    tabla["calentamiento_C_s"] = np.interp(tabla["T_C"], puntos["T_C"], puntos["calentamiento_C_s"])
    tabla["calentamiento_C_min"] = tabla["calentamiento_C_s"] * 60
    return tabla


def grafica_calentamiento(puntos, tabla, ruta):
    fig, eje = plt.subplots(figsize=(6.4, 4))
    eje.plot(puntos["T_C"], puntos["calentamiento_C_s"], ".", ms=3, color=COLORES["S2"], label="Calentamiento máximo S2")
    eje.plot(tabla["T_C"], tabla["calentamiento_C_s"], "ko", ms=4, label="Valores interpolados")
    eje.set_xlabel("Temperatura (°C)")
    eje.set_ylabel("Velocidad de calentamiento (°C/s)")
    eje.set_title("Calentamiento máximo con el horno a 2,5 V")
    eje.set_ylim(bottom=0)
    eje.grid(alpha=0.3)
    eje.legend(frameon=False, fontsize=8)
    guardar(fig, ruta)

def main():
    datos = pd.read_csv(CARPETA_RAW / f"{REGISTRO}.csv")
    carpeta = CARPETA_PROCESADOS / REGISTRO / "tfg"
    carpeta.mkdir(parents=True, exist_ok=True)

    puntos = calcular_calentamiento(datos)
    tabla = tabla_calentamiento(puntos)
    tabla.to_csv(carpeta / "calentamiento_maximo.csv", index=False)
    print("Calentamiento maximo:")
    print(tabla.round(4).to_string(index=False))

    grafica_calentamiento(puntos, tabla, carpeta / "calentamiento_maximo.png")
    print(f"\nResultados guardados en {carpeta}")


if __name__ == "__main__":
    main()