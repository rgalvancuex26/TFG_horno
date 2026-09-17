#----- DATOS DE CONFIGURACION DEL SITEMA------------- 

#Direccion GPIB del dataloguer 34970A
GPIB_ADDRESS = "GPIB0::01::INSTR"

#canales de temperatura  (Slot 1: 34901A)

CANAL_K = 102   #termopar k 
CANAL_S1 = 103  #termopares S
CANAL_S2 = 104 

#Canal de control  (SLot 2: 34907A) 

CANAL_CONTROL = 204   #Salida de control : canal 204


#Tiempo maximo de espera de respuesta de comunicacion (para tener un control) PyVISA usa milisegundos
TIMEOUT_MS = 15000  #uno muy corto hace que se corte la comunicacion antes de poder sacar los datos


#Limites de voltaje 
VMIN = 0.0
VMAX = 2.5

#Limites de temperatura
TMAX = 550.0


#Voltaje de prueba de control 
VCONTROL = 0.25

V_CALIBRACION =[0.25,0.50,0.75,1.00,1.25,1.50,1.75,2.00] 

#tiempo de descanso entre toma de datos de temperatura del horno .Es el periodo de muestreo para la adquisicion de datos
TIME_INTERVALO_MEDIDAS = 10

#tiempo total de duracion de la toma de datos 
# TIME_TOTAL = 1800 #10 minutos lo cambiamos por :
#duracion del escalón de voltaje
DURACION_TRAMO_CALENTAMIENTO = 2*60
#tiempo en el que registramos el enfriamiento 
DURACION_ENFRIAMIENTO = 2 * 60








