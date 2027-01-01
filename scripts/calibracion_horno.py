#!/usr/bin/env python3
from horno.comunicacion import * 
from horno.registro_datos import registrar_datos,crear_csv
from horno.config import TIME_INTERVALO_MEDIDAS,DURACION_TRAMO_CALENTAMIENTO,DURACION_ENFRIAMIENTO,V_CALIBRACION
from horno.voltaje import poner_voltaje_cero,establecer_voltaje
import time


def main():
	
    rm= None
    dtg=None

    try: 
        print("CALIBRACION DEL HORNO ")
        rm = crear_gestor_recursos()
        dtg = conectar_34970A(rm)

        print(f"Equipo conectado{identificar_equipo(dtg)}")
        """CREAMOS CSV""" 
        ruta_csv = crear_csv()
        
        #instante en el que empieza toda la practica
        t0_global = time.monotonic()

        """"BARRIDO DE VOLTAJES"""
        for numero_tramo,voltaje in enumerate( V_CALIBRACION, start=1):
            print(
                f"TRAMO {numero_tramo} / "
                f"{len(V_CALIBRACION)}"
            )
            print(
                f"Aplicando {voltaje:.2f} V"
            )
            print("===================================")
            fase = "enfriamiento" if voltaje == 0 else "calentamiento"
             
            establecer_voltaje(dtg,voltaje) 
            temperatura_maxima = registrar_datos(dtg, TIME_INTERVALO_MEDIDAS,DURACION_TRAMO_CALENTAMIENTO,t0_global,ruta_csv,fase=fase,numero_tramo=numero_tramo) 

           #si se supera la TMAX que salga del for y se enfrie 
            if temperatura_maxima:
                 print("Detenemos por superar la TMax")
                 break
        
            #errores
            error = consultar_error(dtg)
            print(f"Estado del instrumento: {error}")


        """"ENFRIAMIENTO"""#fuera del for ya que se enfría una vez se termine de hacer todo el barrido  

        poner_voltaje_cero(dtg)
        print("Registrando enfriamiento")
        registrar_datos(dtg, TIME_INTERVALO_MEDIDAS,DURACION_ENFRIAMIENTO,t0_global,ruta_csv,fase="enfriamiento")
        
        
        
        print(f"datos guardados en el archivo :{ruta_csv} ")
        #errores
        error = consultar_error(dtg)
        print(f"Estado del instrumento: {error}")
            


    except KeyboardInterrupt:

            print()
            print(
                "Calibración interrumpida por el usuario."
            )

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