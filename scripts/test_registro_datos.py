#!/usr/bin/env python3
from horno.comunicacion import * 
from horno.registro_datos import registrar_datos
from horno.config import TIME_INTERVALO_MEDIDAS,TIME_TOTAL,VCONTROL
from horno.voltaje import poner_voltaje_cero,establecer_voltaje

def main():
	
    rm= None
    dtg=None

    try: 

        print("Prueba de lectura de datos") 

        rm = crear_gestor_recursos()
        dtg = conectar_34970A(rm)

        #comprobamos 
        print(f"Equipo conectado:{identificar_equipo(dtg)}")

       #Establecemos el voltaje en el canal 204 con el dato que haya de VCONTROL en config.py.  TODO: luego VCONTROL dejara de ser constante para hacer el barrido
        establecer_voltaje(dtg,VCONTROL) 

       #ejecutamos la funcion pasándole los datos, voy a meter los datos de tiempo total e intervalo en el config 

        ruta_csv = registrar_datos(dtg, TIME_INTERVALO_MEDIDAS,TIME_TOTAL) 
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
    