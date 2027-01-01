#!/usr/bin/env python3
from horno.comunicacion import * 
from horno.config import ALPHAS,TRAMOS_CONTROL,TIME_INTERVALO_MEDIDAS,TMAX
from horno.control_proporcional import control,control_proporcional
from horno.temperatura import leer_temperaturas
from horno.voltaje import establecer_voltaje,poner_voltaje_cero
from datetime import datetime
from pathlib import Path
import csv
import time

def leer_comprobando(dtg):
    T_K,T_S1,T_S2 = leer_temperaturas(dtg)

    if T_K >= TMAX:
        raise RuntimeError(f"temperatura máxima superada :{T_K:.2f}")

    if T_K <= 0 or T_S2 <= 0 or T_S2 >= TMAX:  
        raise RuntimeError(f"lectura no válida (K: {T_K}, S2: {T_S2}). Revisar los termopares")

    return T_K,T_S1,T_S2

#lee temperaturas, calcula la consigna, calcula el voltaje, lo manda y lo guarda

def tramo (dtg,fichero_csv,alpha,numero_tramo,T_inicial,T_final,tiempo, t0_alpha):
    writer = csv.writer(fichero_csv)
    t0_tramo = time.monotonic()
    t = 0
    while t <= tiempo:
        
        T_K,T_S1,T_S2 = leer_comprobando(dtg)

        if T_final is None : #enfriamiento libre
            T_p = None
            Vc = 0.0
        else:
            T_p = control(T_inicial,T_final,tiempo,t)
            Vc = control_proporcional(T_p,T_S2,alpha) 
        establecer_voltaje(dtg,Vc)

        fecha_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        writer.writerow([fecha_hora,alpha,numero_tramo,time.monotonic()-t0_alpha,t,T_p,Vc,T_K,T_S1,T_S2])
        fichero_csv.flush()
        print(f"alpha: {alpha} | tramo: {numero_tramo} | t: {t:.0f} s | Tp: {T_p} | S2: {T_S2:.2f} °C | Vc: {Vc} V")

        time.sleep(TIME_INTERVALO_MEDIDAS)
        t = time.monotonic() - t0_tramo


def main():

    rm = None
    dtg = None

    try:
        print("CONTROL PROPORCIONAL DEL HORNO")
        rm = crear_gestor_recursos()
        dtg = conectar_34970A(rm)
        print(f"Equipo conectado: {identificar_equipo(dtg)}")

        ruta_csv = Path("data/raw")/datetime.now().strftime("control_P_%Y-%m-%d_%H-%M-%S.csv")
        ruta_csv.parent.mkdir(parents=True,exist_ok=True)

        with open(ruta_csv,mode="w",newline="",encoding="utf-8") as fichero_csv:
            csv.writer(fichero_csv).writerow(["fecha_hora","alpha","numero_tramo","tiempo_total_s","tiempo_tramo_s","T_p_C","V_control_V","T_K_C","T_S1_C","T_S2_C"])

            for alpha in ALPHAS:
                print(f"======== ALPHA = {alpha} ========")
                t0_alpha = time.monotonic()
                T_inicial = leer_temperaturas(dtg)[2]   #la primera rampa sale de la temperatura que tenga S2

                for numero_tramo,(T_final,minutos) in enumerate(TRAMOS_CONTROL,start=1):
                    tramo(dtg,fichero_csv,alpha,numero_tramo,T_inicial,T_final,minutos*60,t0_alpha)
                    T_inicial = T_final

        print(f"Datos guardados en el archivo: {ruta_csv}")

    except KeyboardInterrupt:
        print("Control interrumpido por el usuario.")

    except Exception as error:
        print(error)

    finally:
        if dtg is not None:
            try:
                poner_voltaje_cero(dtg)
            except Exception as error:
                print(f"Error al establecer el voltaje a 0V: {error}")

        if dtg is not None and rm is not None:
            cerrar_conexion(dtg,rm)
        elif rm is not None:
            rm.close()
        print("Conexión cerrada")


if __name__ == "__main__":
    main()
