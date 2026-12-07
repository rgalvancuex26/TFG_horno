#FUnciones comunes al analisis de las curvas del horno 
import sys 
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.optimize import curve_fit
from scipy.signal import savgol_filter
from sklearn.metrics import r2_score
from horno.config import PERIODO_CONTROL_PI,TAU_C_PI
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

#MOdelo con retardo (mirar apuntes, es el mismo pero desplazado temporalmente)
# theta = retardo

def modelo_retardo(t,T0,T1,beta,theta):
    return np.where(t< theta,T0,modelo(t-theta,T0,T1,beta) )
    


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

def ajuste_exp_retardo(t,T): 
    T0 = T[0]
   #hacemos ajuste sin retardo primeor para trabajar con la T1 y beta obtenidas antes y así iterar cerca
    r = ajuste_exp(t,T)
    parametros,covarianza = curve_fit(
        lambda t,T1,beta,theta:modelo_retardo(t,T0,T1,beta,theta),t,T,
        p0=[r["T1_C"], r["beta_1_s"], 60],#le metemos un theta 60s
        bounds=([-np.inf, 0, 0], [np.inf, np.inf, t[-1] / 10]),#CONDICIONES DEL THETA, positivo y menor al 10 % de la duracion de la curva
           
    )
    T1,beta,theta = parametros
    error_T1, error_beta, error_theta = np.sqrt(np.diag(covarianza))
    r2 = r2_score(T,modelo_retardo(t,T0,T1,beta,theta))
    return {
        "T_inicio_C": T0,
        "T1_ret_C": T1, "error_T1_ret_C": error_T1,
        "tau1_s": 1 / beta, "error_tau1_s": error_beta / beta**2,
        "theta_s": theta, "error_theta_s": error_theta,
        "R2_ret": r2,
    }
#declaro un diccionario con los dos ajustes
def ajustes(t,T):
    return  {**ajuste_exp(t, T), **ajuste_exp_retardo(t, T)}


 


#Derviadas ( en °C/min)

def derivada(t, T):
   # dT/dt de los datos en °C/min (numpy.gradient: diferencias centradas)
    return np.gradient(T, t) * 60


def derivada_ajuste(t, r):
   # dT/dt del ajuste en °C/min. Derivando el modelo: d/dt [T1 + (T0 - T1)·exp(-beta·t)] = beta·(T1 - T(t)).
    return r["beta_1_s"] * (r["T1_C"] - modelo(t, r["T0_C"], r["T1_C"], r["beta_1_s"])) * 60


# Derivada suavizada mediante Savitzky-Golay
def derivada_savgol(t, T, ventana_s=600, orden=2):
    # savgol necesita los puntos equiespaciados, asi que interpolo a un paso constante
    dt = np.mean(np.diff(t))
    t_uniforme = np.linspace(t[0], t[-1], len(t))
    T_uniforme = np.interp(t_uniforme, t, T)

    # numero de puntos de la ventana: tiene que ser impar y no mas largo que el tramo
    puntos = int(ventana_s / dt)
    if puntos % 2 == 0:
        puntos += 1
    if puntos > len(T):
        puntos = len(T) if len(T) % 2 == 1 else len(T) - 1
    puntos = max(puntos, orden + 2)

    dTdt = savgol_filter(T_uniforme, puntos, orden, deriv=1, delta=dt)
    return np.interp(t, t_uniforme, dTdt) * 60

def velocidad_maxima(t, T):
   # Mayor |dT/dt| de los datos (°C/min) y el instante en que ocurre (min).
    dTdt = derivada(t, T)
    i = np.argmax(np.abs(dTdt))
    return {"dTdt_max_C_min": dTdt[i], "t_dTdt_max_min": t[i] / 60}


#GANANCIA LOCAL K = (Tn-Tn-1)/(Vn-Vn-1) (las temperaturas son las de equilibrio)
#tener en cuenta que para la primera curva el horno comienza apagado y a temperatura ambienre

def ganancias(resultados): 
   resultados = resultados.copy()
   for nombre, filas in resultados.groupby("termopar",sort=False) :
        V_antes = np.concatenate([[0.0], filas["V_control_V"].to_numpy()[:-1]])
        T_antes = np.concatenate([[filas["T_inicio_C"].iloc[0]], filas["T1_C"].to_numpy()[:-1]])
        error_T_antes = np.concatenate([[0.0], filas["error_T1_C"].to_numpy()[:-1]])
        dV = filas["V_control_V"].to_numpy() - V_antes
        dT = filas["T1_C"].to_numpy() - T_antes
        resultados.loc[filas.index, "dV_V"] = dV
        resultados.loc[filas.index, "dT_inf_C"] = dT
        resultados.loc[filas.index, "k_C_V"] = dT / dV
        resultados.loc[filas.index, "error_k_C_V"] = np.sqrt(filas["error_T1_C"]**2 + error_T_antes**2) / np.abs(dV)#calculo del error por cuadratura 
   return resultados

#constantes del PI con las reglas SIMC (mirar las formulas, estan en la libreta)
def simc(k,tau1,theta,tau_c):

    Kp = tau1 / ( k*(tau_c + theta))
    Ti = min(tau1, 4*(tau_c + theta))
    Ki = Kp/Ti
    return{"tau_c_s":tau_c,"Kp_V/C":Kp,"Ti_s":Ti,"Ki_V/(C*s)":Ki} 

def constantes_pi ( resultados,columna,h=PERIODO_CONTROL_PI,lista_tau_c = TAU_C_PI):
   #theta efectivo = theta + h/2 ( apuntes) 
   filas =[]
   for _, f in resultados.iterrows():
       theta_ef =  f["theta_s"] + h / 2
       for tau_c in [theta_ef] + list(lista_tau_c):
            filas.append({columna: f[columna], "termopar": f["termopar"], "k_C_V": f["k_C_V"], "tau1_s": f["tau1_s"], "theta_ef_s": theta_ef, **simc(f["k_C_V"], f["tau1_s"], theta_ef, tau_c)})
   return pd.DataFrame(filas)


