#!/usr/bin/env python3

from horno.comunicacion import * 
from horno.temperatura import leer_temperaturas

def main():
	
	rm= None
	dtg=None
	
	try: 
	
		print("Prueba de lectura de temperaturas en frío")
		
		rm = crear_gestor_recursos()
		dtg = conectar_34970A(rm)
		
		#comprobamos 
		print(f"Equipo conectado:{identificar_equipo(dtg)}")
		
		#Empezamos con las lecturas
		
		T_K,T_S1,T_S2 = leer_temperaturas(dtg)
		
		print(f"Termopar K  - Canal 102: {T_K:.3f} °C")
		print(f"Termopar S1 - Canal 103: {T_S1:.3f} °C")
		print(f"Termopar S2 - Canal 104: {T_S2:.3f} °C")

        
        
        #errores
		error = consultar_error(dtg)
		print(f"Estado del instrumento: {error}")
		
	except Exception as error: 
			print(error) 
			
	finally: 
		
			if dtg is not None and rm is not None: 
				cerrar_conexion(dtg,rm)
			elif rm is not None: 
				rm.close()
			print("Conexión cerrada") 
			

if __name__ == "__main__":
	main()
	

