#!/usr/bin/env python3
from horno.comunicacion import * 
from horno.config import ALPHA_PID,GAMMA_PID,TRAMOS_3,CALENTAMIENTO_INICIAL,ENFRIAMIENTO_FINAL,TIME_INTERVALO_MEDIDAS,TMAX
from horno.control_proporcional import control,terminos_control,termino_rampa,termino_integral,control_pid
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

    if T_S2 <= 0 or T_S2 >= TMAX:  
        raise RuntimeError(f"lectura de S2 no válida: {T_S2}. Revisar el termopar")

    return T_K,T_S1,T_S2

def tramo (dtg,fichero_csv,fase,numero_tramo,T_inicial,T_final,tiempo, t0_global,integral):
    writer = csv.writer(fichero_csv)
    t0_tramo = time.monotonic()
    t = 0
    t_anterior = 0
    while t <= tiempo:
        
        T_K,T_S1,T_S2 = leer_comprobando(dtg)

        if T_final is None : #enfriamiento libre
            T_p = None
            k0 = p = d = i = 0.0
            Vc = 0.0
        else:
            T_p = control(T_inicial,T_final,tiempo,t)
            dTp_dt = (T_final-T_inicial)/tiempo   #pendiente programada (°C/s), en las mesetas es 0
            if T_inicial == T_final:   #la integral solo suma en las mesetas
                integral += (T_p-T_S2)*(t-t_anterior)
            k0,p = terminos_control(T_p,T_S2,ALPHA_PID)   
            d = termino_rampa(T_S2,GAMMA_PID,dTp_dt)
            i = termino_integral(ALPHA_PID,integral)
            Vc = control_pid(T_p,T_S2,ALPHA_PID,GAMMA_PID,dTp_dt,integral)
        establecer_voltaje(dtg,Vc)

        fecha_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        writer.writerow([fecha_hora,fase,numero_tramo,time.monotonic()-t0_global,t,T_p,Vc,k0,p,d,i,T_K,T_S1,T_S2])
        fichero_csv.flush()
        print(f"{fase} | tramo: {numero_tramo} | t: {t:.0f} s | Tp: {T_p} | S2: {T_S2:.2f} °C | Vc: {Vc} V | I: {i:.3f} V")

        time.sleep(TIME_INTERVALO_MEDIDAS)
        t_anterior = t
        t = time.monotonic() - t0_tramo

    return integral   #para que la integral siga en el siguiente tramo

def main():

    rm = None
    dtg = None

    try:
        print("EXPERIENCIA 1: CONTROL PID DEL HORNO")
        rm = crear_gestor_recursos()
        dtg = conectar_34970A(rm)
        print(f"Equipo conectado: {identificar_equipo(dtg)}")

        ruta_csv = Path("data/raw")/datetime.now().strftime("experiencia_PID_1_%Y-%m-%d_%H-%M-%S.csv")
        ruta_csv.parent.mkdir(parents=True,exist_ok=True)

        with open(ruta_csv,mode="w",newline="",encoding="utf-8") as fichero_csv:
            csv.writer(fichero_csv).writerow(["fecha_hora","fase","numero_tramo","tiempo_total_s","tiempo_tramo_s","T_p_C","V_control_V","K0_V","P_V","D_V","I_V","T_K_C","T_S1_C","T_S2_C"])
            t0_global = time.monotonic()
            print(f"alpha = {ALPHA_PID} | gamma = {GAMMA_PID}")
            integral = 0.0

            """PRIMER CALENTAMIENTO"""
            print("======== CALENTAMIENTO INICIAL ========")
            T_inicial = leer_comprobando(dtg)[2]   #la primera rampa sale de la temperatura que tenga S2
            for numero_tramo,(T_final,minutos) in enumerate(CALENTAMIENTO_INICIAL,start=1):
                integral = tramo(dtg,fichero_csv,"calentamiento",numero_tramo,T_inicial,T_final,minutos*60,t0_global,integral)
                T_inicial = T_final

            """CICLO DE MEDIDA"""
            print("======== CICLO ========")
            for numero_tramo,(T_final,minutos) in enumerate(TRAMOS_3,start=1):
                integral = tramo(dtg,fichero_csv,"medida",numero_tramo,T_inicial,T_final,minutos*60,t0_global,integral)
                T_inicial = T_final

            """ENFRIAMIENTO LIBRE"""
            print("======== ENFRIAMIENTO ========")
            tramo(dtg,fichero_csv,"enfriamiento",1,T_inicial,None,ENFRIAMIENTO_FINAL*60,t0_global,integral)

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