import numpy as np
from horno.config import KAPPA_0,KAPPA_1,VMIN,VMAX,KD,KD_T,B_MEDIA

#Temperatura de consigna Tp 
def control(T_inicial, T_final,tiempo,t): 
    return T_inicial + (T_final-T_inicial)/tiempo * t

#Control proporcional : Vc = K0(Tp) + Kp*(Tp-Ts2)
def control_proporcional(T_p, T_S2,alpha):
    k0 = KAPPA_0 + KAPPA_1*T_p
    kp = alpha*KAPPA_1
    Vc =  k0 + kp*(T_p-T_S2)

    return round(min(max(Vc,VMIN),VMAX),3) #si se sale del rango lo dejo en el limite, porque establecer_voltaje daria error


#EXPERIENCIA 2 : devuelve por separado los términos K0(Tp) y alpha*Kp*(Tp-Ts2) para guardarlos en el csv

def terminos_control (T_p, T_S2,alpha): 
    k0 = KAPPA_0 + KAPPA_1*T_p
    p = alpha*KAPPA_1*(T_p-T_S2)
    return k0,p


# CONTROL PID COMPLETO PRUEBA 1 

def termino_rampa(T_S2,gamma,dTp_dt):
    Kd = gamma * np.interp(T_S2,KD_T,KD)
    return float(Kd*dTp_dt)

def termino_integral(alpha,integral,beta = 1):

    ki = beta* alpha*KAPPA_1*B_MEDIA
    return ki*integral

def control_pid(T_p,T_S2,alpha,gamma,dTp_dt,integral,beta = 1):
    k0,p = terminos_control(T_p,T_S2,alpha)
    d = termino_rampa(T_S2,gamma,dTp_dt)
    i = termino_integral(alpha,integral,beta)
    return round(min(max(k0+p+d+i,VMIN),VMAX),3)
