#----- DATOS DE CONFIGURACION DEL SITEMA------------- 

#Direccion GPIB del dataloguer 34970A
GPIB_ADDRESS = "GPIB0::01::INSTR"

#canales de temperatura  (Slot 1: 34901A)

CANAL_K = 102   #termopar k 
CANAL_S1 = 103  #termopares S
CANAL_S2 = 104 

TIPO_TERMOPAR_K = "K"
TIPO_TERMOPAR_S1 = "S"
TIPO_TERMOPAR_S2 = "S"

#Canal de control  (SLot 2: 34907A) 

CANAL_CONTROL = 204   #Salida de control : canal 204


#Tiempo maximo de espera de respuesta de comunicacion (para tener un control) PyVISA usa milisegundos
TIMEOUT_MS = 15000  #uno muy corto hace que se corte la comunicacion antes de poder sacar los datos


#Limites de voltaje (voltios)
VMIN = 0.0
VMAX = 2.5

#Limites de temperatura (grados centigrados)
TMAX = 550.0


#Voltaje de prueba de control 
VCONTROL = 0.25
#V_CALIBRACION =[0.25,0.50,0.75,1.00,1.25,1.50,1.75,2.00] 

V_CALIBRACION =[0.25,0.50,0.75] 

#tiempo de descanso entre toma de datos de temperatura del horno .Es el periodo de muestreo para la adquisicion de datos (SEGUNDOS)
TIME_INTERVALO_MEDIDAS = 60   # tomar una medida por minuto 

#tiempo total de duracion de la toma de datos 
# TIME_TOTAL = 1800 #10 minutos lo cambiamos por :
#duracion del escalón de voltaje (SEGUNDOS)
DURACION_TRAMO_CALENTAMIENTO = 2*60  # TODO:  esto es una prueba, luego colocar mas de 4 horas para buena estabilizacion
#tiempo en el que registramos el enfriamiento  (SEGUNDOS)
DURACION_ENFRIAMIENTO = 2 * 60








