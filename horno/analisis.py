#FUnciones comunes al analisis de las curvas del horno 
import sys 
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.optimize import curve_fit
from sklearn.metrics import r2_score

CARPETA_PROYECTO = Path(__file__).resolve().parents[1]
CARPETA_RAW = CARPETA_PROYECTO / "data" / "raw"
CARPETA_PROCESADOS = CARPETA_PROYECTO / "data" / "processed"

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

#Ajuste exponencial de cada curva para sacar T1, beta

def modelo(t,T0,T1,beta): 
    return T1 + (T0-T1) * np.exp(-beta * t)

   

def ajuste_exp(t,T): 

   #valores iniciales
   T0_ini = T[0]
   T1_ini = T[-20:].mean()
   t_63 = t[np.argmax(np.abs(T - T0_ini) >= 0.632 * np.abs(T1_ini - T0_ini))] 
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





#Derviadas ( en °C/min)

def derivada(t, T):
   # dT/dt de los datos en °C/min (numpy.gradient: diferencias centradas)
    return np.gradient(T, t) * 60


def derivada_ajuste(t, r):
   # dT/dt del ajuste en °C/min. Derivando el modelo: d/dt [T1 + (T0 - T1)·exp(-beta·t)] = beta·(T1 - T(t)).
    return r["beta_1_s"] * (r["T1_C"] - modelo(t, r["T0_C"], r["T1_C"], r["beta_1_s"])) * 60




def derivada_media_movil(t, T, ventana_s=600):

    dTdt = derivada(t, T)

    serie = pd.Series(dTdt, index=pd.to_timedelta(t, unit="s"))

    return serie.rolling(
        f"{ventana_s}s", center=True, min_periods=1
    ).mean().to_numpy()

