#esto es una primera version, luego habra que modificar cosas fijo xd
import time
import csv
from horno.temperatura import leer_temperaturas
from horno.voltaje import leer_voltaje, leer_voltaje_control
from horno.config import *
from horno.comunicacion import consultar_error
from pathlib import Path
from datetime import datetime


def registrar_datos(dtg,t_intervalo,t_total,ruta_csv=None):  


#Para hacer las medidas de forma periodica y la guarda en CSV

    if ruta_csv is None: # si no le pasa una ruta la crea
        carpeta_datos = Path("data/raw")
        carpeta_datos.mkdir(parents=True,exist_ok=True)

        nombre_csv= datetime.now().strftime("registro_%Y-%m-%d_%H-%M-%S.csv")
        ruta_csv = carpeta_datos/nombre_csv

    else: #si se le pasa otra se usa la que se le pase 
        ruta_csv = Path(ruta_csv)
        ruta_csv.parent.mkdir(parents=True,exist_ok=True)

    t0 = time.monotonic() #tiempo inicial

    with open(ruta_csv,mode="w",newline="",encoding="utf-8") as fichero_csv:

        writer = csv.writer(fichero_csv)

       #Cabecera del CSV (conforme añadamos cosas cambiarla)
        writer.writerow(["fecha_hora","tiempo_s","V_control_V","T_K_C","T_S1_C","T_S2_C","V_K_V","V_S1_V","V_S2_V"])

        while time.monotonic()-t0 < t_total: 
           #temperaturas 
            T_K, T_S1, T_S2 = leer_temperaturas(dtg)
           # print("error Temperaturas:",consultar_error(dtg))

           #tiempo 
            tiempo = time.monotonic()-t0
            fecha_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
          
           #Voltaje de los termopares           
            V_K = leer_voltaje(dtg, CANAL_K)
           # print("error V_K:",consultar_error(dtg))
            V_S1 = leer_voltaje(dtg, CANAL_S1)
          #  print("error V_S1:",consultar_error(dtg))
            V_S2 = leer_voltaje(dtg, CANAL_S2)
          #  print("error V_S2:",consultar_error(dtg))
           
            voltaje_control = leer_voltaje_control(dtg)

            #guadamos 
            writer.writerow([fecha_hora, tiempo,voltaje_control, T_K, T_S1, T_S2,V_K,V_S1,V_S2])

            print(
                        f"Tiempo: {tiempo:.2f} s | "
                        f"Vcontrol: {voltaje_control:.3f} V | "
                        f"K: {T_K:.2f} °C | "
                        f"S1: {T_S1:.2f} °C | "
                        f"S2: {T_S2:.2f} °C"
                        f"VK: {V_K:.6f} V | "
                        f"VS1: {V_S1:.6f} V | "
                        f"VS2: {V_S2:.6f} V"
                    )

            
            time.sleep(t_intervalo)

    return ruta_csv
            
            
            


        







#Para hacer las medidas de forma periodica. dtg(dataloger); t_intervalo(cada cuanto se toma medida); t_total = duracion total de la toma de datos

""" t0 = time.monotonic() #tiempo inicial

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

"""
 TODO: vale, leer_temperaturas(dtg) tarda 0.44 s aprox en ejecutarse, lo que hace que tiempo de las
   medidas que saca no es tal cual como el que le he puesto en el intervalo. 
   Por ejemplo: la primera medida debería ser a t=0 y es a t=0.44
   Ver luego si lo modificamos para que coincida o qué hacemos
"""