#!/usr/bin/env python3
from horno.comunicacion import * 
from horno.config import ALPHAS_2,TRAMOS_2,ALPHA_CALENTAMIENTO,CALENTAMIENTO_INICIAL,ENFRIAMIENTO_FINAL,TIME_INTERVALO_MEDIDAS,TMAX
from horno.control_proporcional import control,control_proporcional,terminos_control
from horno.temperatura import leer_temperaturas
from horno.voltaje import establecer_voltaje,poner_voltaje_cero
from datetime import datetime
from pathlib import Path
import csv
import time

#lee los termopares y, si K se pasa de la máxima o S2 da un valor imposible, para el programa
def leer_comprobando(dtg):
    T_K,T_S1,T_S2 = leer_temperaturas(dtg)

    if T_K >= TMAX:
        raise RuntimeError(f"temperatura máxima superada :{T_K:.2f}")

    if T_S2 <= 0 or T_S2 >= TMAX:  
        raise RuntimeError(f"lectura de S2 no válida: {T_S2}. Revisar el termopar")

    return T_K,T_S1,T_S2


def tramo (dtg,fichero_csv,fase,alpha,numero_tramo,T_inicial,T_final,tiempo, t0_global):
    writer = csv.writer(fichero_csv)
    t0_tramo = time.monotonic()
    t = 0
    while t <= tiempo:
        
        T_K,T_S1,T_S2 = leer_comprobando(dtg)

        if T_final is None : #enfriamiento libre
            T_p = None
            k0 = p = 0.0
            Vc = 0.0
        else:
            T_p = control(T_inicial,T_final,tiempo,t)
            k0,p = terminos_control(T_p,T_S2,alpha)   #para guardarlos en el csv
            Vc = control_proporcional(T_p,T_S2,alpha)
        establecer_voltaje(dtg,Vc)

        fecha_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        writer.writerow([fecha_hora,fase,alpha,numero_tramo,time.monotonic()-t0_global,t,T_p,Vc,k0,p,T_K,T_S1,T_S2])
        fichero_csv.flush()
        print(f"{fase} | alpha: {alpha} | tramo: {numero_tramo} | t: {t:.0f} s | Tp: {T_p} | S2: {T_S2:.2f} °C | Vc: {Vc} V")

        time.sleep(TIME_INTERVALO_MEDIDAS)
        t = time.monotonic() - t0_tramo

def main():

    rm = None
    dtg = None

    try:
        print("EXPERIENCIA 2: CONTROL PROPORCIONAL DEL HORNO")
        rm = crear_gestor_recursos()
        dtg = conectar_34970A(rm)
        print(f"Equipo conectado: {identificar_equipo(dtg)}")

        ruta_csv = Path("data/raw")/datetime.now().strftime("experiencia_2_%Y-%m-%d_%H-%M-%S.csv")
        ruta_csv.parent.mkdir(parents=True,exist_ok=True)

        with open(ruta_csv,mode="w",newline="",encoding="utf-8") as fichero_csv:
            csv.writer(fichero_csv).writerow(["fecha_hora","fase","alpha","numero_tramo","tiempo_total_s","tiempo_tramo_s","T_p_C","V_control_V","K0_V","P_V","T_K_C","T_S1_C","T_S2_C"])
            t0_global = time.monotonic()

            """PRIMER CALENTAMIENTO"""
            print(f"======== CALENTAMIENTO INICIAL (alpha = {ALPHA_CALENTAMIENTO}) ========")
            T_inicial = leer_comprobando(dtg)[2]   #la primera rampa sale de la temperatura que tenga S2
            for numero_tramo,(T_final,minutos) in enumerate(CALENTAMIENTO_INICIAL,start=1):
                tramo(dtg,fichero_csv,"calentamiento",ALPHA_CALENTAMIENTO,numero_tramo,T_inicial,T_final,minutos*60,t0_global)
                T_inicial = T_final

            """CICLO PARA CADA ALPHA (sin enfriar entre medias)"""
            for alpha in ALPHAS_2:
                print(f"======== ALPHA = {alpha} ========")
                for numero_tramo,(T_final,minutos) in enumerate(TRAMOS_2,start=1):
                    tramo(dtg,fichero_csv,"medida",alpha,numero_tramo,T_inicial,T_final,minutos*60,t0_global)
                    T_inicial = T_final

            """ENFRIAMIENTO LIBRE"""
            print("======== ENFRIAMIENTO ========")
            tramo(dtg,fichero_csv,"enfriamiento",None,1,T_inicial,None,ENFRIAMIENTO_FINAL*60,t0_global)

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


