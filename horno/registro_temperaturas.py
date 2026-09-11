#esto es una primera version, luego habra que modificar cosas fijo xd
import time
from horno.temperatura import leer_temperaturas

def registrar_temperaturas(dtg,t_intervalo,t_total):  

#Para hacer las medidas de forma periondica. dtg(dataloger); t_intervalo(cada cuanto se toma medida); t_total = duracion total de la toma de datos

    t0 = time.monotonic() #tiempo inicial

    while time.monotonic()-t0 < t_total: 

        T_K,T_S1,T_S2 = leer_temperaturas(dtg)
        print(
            f"Tiempo: {time.monotonic()-t0:.2f} s | "
            f"K: {T_K:.2f} °C | "
            f"S1: {T_S1:.2f} °C | "
            f"S2: {T_S2:.2f} °C"
        )


        time.sleep(t_intervalo) 

"""
 TODO: vale, leer_temperaturas(dtg) tarda 0.44 s aprox en ejecutarse, lo que hace que tiempo de las
   medidas que saca no es tal cual como el que le he puesto en el intervalo. 
   Por ejemplo: la primera medida debería ser a t=0 y es a t=0.44
   Ver luego si lo modificamos para que coincida o qué hacemos
""""