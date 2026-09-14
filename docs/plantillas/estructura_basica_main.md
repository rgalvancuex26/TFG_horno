
def main(): 
    rm=None
    dtg=None

    try: 
        print("Prueba de control de voltaje ")

        rm = crear_gestor_recursos()
        dtg = conectar_34970A(rm)

        print(f"Equipo conectado{identificar_equipo(dtg)}")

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