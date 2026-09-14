#esto es una primera version, luego habra que modificar cosas fijo xd
import time
import csv
from horno.temperatura import leer_temperaturas
from horno.voltaje import leer_voltaje, leer_voltaje_control,poner_voltaje_cero
from horno.config import *
from horno.comunicacion import consultar_error
from pathlib import Path
from datetime import datetime
#separo el crear_csv del registra datos


def crear_csv(ruta_csv=None):
    #Para hacer las medidas de forma periodica y la guarda en CSV

    if ruta_csv is None: # si no le pasa una ruta la crea
        carpeta_datos = Path("data/raw")
        carpeta_datos.mkdir(parents=True,exist_ok=True)

        nombre_csv= datetime.now().strftime("registro_%Y-%m-%d_%H-%M-%S.csv")
        ruta_csv = carpeta_datos/nombre_csv

    else: #si se le pasa otra se usa la que se le pase 
        ruta_csv = Path(ruta_csv)
        ruta_csv.parent.mkdir(parents=True,exist_ok=True)

    with open(ruta_csv,mode="w",newline="",encoding="utf-8") as fichero_csv:
    
        writer = csv.writer(fichero_csv)
    
        #Cabecera del CSV (conforme añadamos cosas cambiarla)
        writer.writerow(["fecha_hora","fase","tiempo_total_s","tiempo_tramo_s","V_control_V","T_K_C","T_S1_C","T_S2_C","V_K_V","V_S1_V","V_S2_V"])
    
    return ruta_csv


def registrar_datos(dtg,t_intervalo,duracion,t0_global,ruta_csv,fase):  


    t0_tramo = time.monotonic() #instante en el que comienza una fase (calentamiento/enfriamiento) concreta

    with open(
        ruta_csv,
        mode="a",
        newline="",
        encoding="utf-8"
    ) as fichero_csv:

        writer = csv.writer(fichero_csv)

   
        while time.monotonic()-t0_tramo < duracion: 
           #temperaturas 
            T_K, T_S1, T_S2 = leer_temperaturas(dtg)
           # print("error Temperaturas:",consultar_error(dtg))

           #tiempo 
            tiempo_total = time.monotonic()-t0_global #tiempo total transcurrido 
            tiempo_tramo = time.monotonic()- t0_tramo  #tiempo transcurrido desde que empezó esta fase 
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
            writer.writerow([fecha_hora,fase, tiempo_total,tiempo_tramo,voltaje_control, T_K, T_S1, T_S2,V_K,V_S1,V_S2])

           #forzamos escritura por seguridad
            fichero_csv.flush() 
            print(
                        f"Tiempo: {tiempo_total:.2f} s | "
                        f"Vcontrol: {voltaje_control:.3f} V | "
                        f"K: {T_K:.2f} °C | "
                        f"S1: {T_S1:.2f} °C | "
                        f"S2: {T_S2:.2f} °C"
                        f"VK: {V_K:.6f} V | "
                        f"VS1: {V_S1:.6f} V | "
                        f"VS2: {V_S2:.6f} V"
                    )

           #esto lo tenia isidro no sé muy bien donde ponerlo asi que de momento lo dejo aqui  
            if T_K >= TMAX:

                print(
                    f"ATENCIÓN: temperatura máxima "
                    f"superada ({T_K:.2f} °C)"
                )

                poner_voltaje_cero(dtg)

                return True
            time.sleep(t_intervalo)

    return False
            
            
            


        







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