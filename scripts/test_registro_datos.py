#!/usr/bin/env python3
from horno.comunicacion import * 
from horno.registro_datos import registrar_datos
from horno.config import TIME_INTERVALO_MEDIDAS,TIME_TOTAL,VCONTROL
from horno.voltaje import poner_voltaje_cero

def main():
	
    rm= None
    dtg=None

    try: 

        print("Prueba de lectura de temperaturas en frío") #  TODO : todo esto que copio mil veces luego lo meto en una funcion o algo

        rm = crear_gestor_recursos()
        dtg = conectar_34970A(rm)

        #comprobamos 
        print(f"Equipo conectado:{identificar_equipo(dtg)}")

       #ejecutamos la funcion pasándole los datos, voy a meter los datos de tiempo total e intervalo en el config 

        ruta_csv = registrar_datos(dtg, TIME_INTERVALO_MEDIDAS,TIME_TOTAL,VCONTROL) 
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

    """        
    finally: 
        
            if dtg is not None and rm is not None: 
                cerrar_conexion(dtg,rm)
            elif rm is not None: 
                rm.close()
            print("Conexión cerrada") """

                    

if __name__ == "__main__":
    main()
    