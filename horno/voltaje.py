from horno.config import * 
from horno.comunicacion import consultar_error


def establecer_voltaje(dtg,voltaje):

 #funcion para establecer la tension de salida del canal de control ; dtg=datalogger; voltaje(float) :el que queremos establecer
 #DEVUELVE EL VOLTAJE APLICADO

    if not isinstance(voltaje,(int,float)):
        raise TypeError("Voltaje debe ser numerico")

    if voltaje < VMIN or voltaje > VMAX: 
        raise ValueError (f"Valor del voltaje fuera del rango permitido : {VMIN} a{VMAX} ") 

   #comando SCPI para mandar el voltaje
    dtg.write(f"SOUR:VOLT {voltaje}, (@{CANAL_CONTROL})") 

    print(f"Voltaje establecido:{voltaje} ")
    print(f"Error al establecer voltaje:{consultar_error(dtg)}")
    return voltaje



def leer_voltaje(dtg,canal): #medir el voltaje (DC) de los canales de los termopares (CANALES DE MEDIDA)

    comando = f"MEAS:VOLT:DC?  (@{canal})"
    voltaje = float(dtg.query(comando))
    return voltaje


#se pone independeinte porque son dos comando distintos. ESto es para la salida del control
def leer_voltaje_control(dtg):
    comando = f"SOUR:VOLT? (@{CANAL_CONTROL})"
    voltaje = float(dtg.query(comando))
    return voltaje


def poner_voltaje_cero(dtg):
    establecer_voltaje(dtg,0.0)

