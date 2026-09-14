#!/usr/bin/env python3
from horno.comunicacion import * 
from horno.registro_datos import registrar_datos,crear_csv
from horno.config import TIME_INTERVALO_MEDIDAS,DURACION_TRAMO_CALENTAMIENTO,DURACION_ENFRIAMIENTO,VCONTROL
from horno.voltaje import poner_voltaje_cero,establecer_voltaje
import time


def main():
	
    rm= None
    dtg=None

    try: 

        print("Prueba de lectura de datos") 

        rm = crear_gestor_recursos()
        dtg = conectar_34970A(rm)

        #comprobamos 
        print(f"Equipo conectado:{identificar_equipo(dtg)}")

        """CREAMOS CSV""" 
        ruta_csv = crear_csv()

       #instante en el que empieza toda la practica
        t0_global = time.monotonic()

        """Ahora vamos a tener toma de datos tanto calentando como el proceso de enfriamiento del horno"""

        """CALENTAMOS"""
        print(f"Aplicando{VCONTROL}V ")
       #Establecemos el voltaje en el canal 204 con el dato que haya de VCONTROL en config.py.  TODO: luego VCONTROL dejara de ser constante para hacer el barrido
        establecer_voltaje(dtg,VCONTROL) 

       #ejecutamos la funcion pasándole los datos, voy a meter los datos de tiempo total e intervalo en el config 

        registrar_datos(dtg, TIME_INTERVALO_MEDIDAS,DURACION_TRAMO_CALENTAMIENTO,t0_global,ruta_csv,fase="calentamiento") 

        """"ENFRIAMIENTO"""
        poner_voltaje_cero(dtg)
        print("Registrando enfriamiento")
        registrar_datos(dtg, TIME_INTERVALO_MEDIDAS,DURACION_ENFRIAMIENTO,t0_global,ruta_csv,fase="enfriamiento")



        print(f"datos guardados en el archivo :{ruta_csv} ")
        #errores
        error = consultar_error(dtg)
        print(f"Estado del instrumento: {error}")
        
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
    