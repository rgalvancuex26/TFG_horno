from horno.config import KAPPA_0,KAPPA_1,VMIN,VMAX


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
