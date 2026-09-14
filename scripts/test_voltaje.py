#!/usr/bin/env python3

import time
from horno.comunicacion import *
from horno.voltaje import *
from horno.config import VCONTROL


def main(): 
    rm=None
    dtg=None

    try: 
        print("Prueba de control de voltaje ")

        rm = crear_gestor_recursos()
        dtg = conectar_34970A(rm)

        print(f"Equipo conectado{identificar_equipo(dtg)}")

        # Establecemos voltaje a 0 por ahora
        establecer_voltaje(dtg,VCONTROL)

        time.sleep(5)
        print(f"Estado actual de errores {consultar_error(dtg)}:")
    


    except Exception as error: 
        print(error)

    finally: 
       #COMO ESTAMOS TRABAJANDO YA CON EL VOLTAJE TMB VAMOS A METERLE EL PONERLO A 0V AL FINAL

        if dtg is not None:
            try:
                poner_voltaje_cero(dtg)

            except Exception as error:
                print(f"Estado al establecer el voltaje a 0V: {error}")


        if dtg is not None and rm is not None: 
                cerrar_conexion(dtg,rm)
        elif rm is not None:
             rm.close()
        print("Conexión cerrada") 

if __name__ == "__main__": 
     main()
                           
