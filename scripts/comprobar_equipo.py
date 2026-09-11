#!/usr/bin/env python3
from horno.comunicacion import * 

def main(): 

#reestablecemos variables a nulo

	rm = None
	dtg = None
	
	try: 
	
		print("Comprobación de una correcta comunicación con el 34970A")
		
		#gestor VISA
		
		rm = crear_gestor_recursos()
		
		recursos = listar_recursos(rm)
		
		print(f"Dispositivos:\n{recursos}")
		
		#conectar con el dataloger
		
		dtg = conectar_34970A(rm)
		print(f"Equipo conectado: {identificar_equipo(dtg)}")
		
		#modulos conectados
		consultar_modulos(dtg)
		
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
	
