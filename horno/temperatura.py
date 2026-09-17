from horno.config import CANAL_K, CANAL_S1,CANAL_S2,TIPO_TERMOPAR_K,TIPO_TERMOPAR_S1,TIPO_TERMOPAR_S2

# Recordar que los datos de los canales y demás están en el config, modificar desde ahí si hiciera falta

def leer_temperatura(dtg,tipo,canal):

#leer la temperatura de un termopar en concreto conectado al datalogger (dtg); tipo:(K,S); canal del 34970A
	
	comando = f"MEAS:TEMP? TC,{tipo}, (@{canal})"  #comando SCPI para medir T
	temperatura = float(dtg.query(comando))
	return temperatura
	
	


def leer_temperaturas(dtg):

#lee los tres termopares 
	
	T_K = leer_temperatura(dtg,TIPO_TERMOPAR_K,CANAL_K)
	T_S1 = leer_temperatura(dtg,TIPO_TERMOPAR_S1,CANAL_S1)
	T_S2 = leer_temperatura(dtg,TIPO_TERMOPAR_S2,CANAL_S2)
	
	return T_K, T_S1, T_S2
