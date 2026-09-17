import pyvisa

from horno.config import GPIB_ADDRESS, TIMEOUT_MS


#----------------------------------------------------------

def crear_gestor_recursos():     #gestor de recursos VISA. Tratamos rm como un objeto que administra los instrumentos accesibles

	rm=pyvisa.ResourceManager('@py')
	return rm 

#---------------------------------------------------------------

def listar_recursos(rm):   	 #devuelve los instrumentos detectados por PyVISA

	return rm.list_resources()

#-------------------------------------------

def conectar_34970A(rm):   # Abrimos comunicacion con el 34970A. dtg = objeto que representa al datalogger

	dtg = rm.open_resource(GPIB_ADDRESS)
	dtg.timeout = TIMEOUT_MS
	
	return dtg

#---------------------------------------------

def identificar_equipo(dtg):  #identificamos con comando SCPI

	return dtg.query("*IDN?").strip()

#--------------------------------------

def consultar_modulos(dtg): 

	print("Slot1 :", dtg.query("SYST:CTYP? 100").strip())
	print("Slot2 :", dtg.query("SYST:CTYP? 200").strip())
	print("Slot3 :", dtg.query("SYST:CTYP? 300").strip())  #en este dijo que no habia nada

#---------------------------
	
def consultar_error(dtg):   			#consultar cola de errores del 34970A
	
	return dtg.query("SYST:ERR?").strip()

#---------------------------------------

	
def cerrar_conexion(dtg,rm):
	dtg.close()
	rm.close()
