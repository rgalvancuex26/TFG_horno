#----- DATOS DE CONFIGURACION DEL SITEMA------------- 

#--EQUIPO: datalogger 34970A

#Direccion GPIB del datalogger 34970A
GPIB_ADDRESS = "GPIB0::01::INSTR"

#Tiempo maximo de espera de respuesta de comunicacion (para tener un control) PyVISA usa milisegundos
TIMEOUT_MS = 15000  #uno muy corto hace que se corte la comunicacion antes de poder sacar los datos


#canales de temperatura  (Slot 1: 34901A)

CANAL_K = 102   #termopar k 
CANAL_S1 = 104  #termopares S
CANAL_S2 = 103

TIPO_TERMOPAR_K = "K"
TIPO_TERMOPAR_S1 = "S"
TIPO_TERMOPAR_S2 = "S"

#diccionrio termopares

TERMOPARES ={
    "K":{"canal": CANAL_K, "tipo": TIPO_TERMOPAR_K, "columna_csv_temperatura": "T_K_C", "columna_csv_voltaje":"V_K_V"},
    "S1":{"canal": CANAL_S1, "tipo": TIPO_TERMOPAR_S1, "columna_csv_temperatura": "T_S1_C","columna_csv_voltaje":"V_S1_V"},
    "S2":{"canal": CANAL_S2, "tipo": TIPO_TERMOPAR_S2, "columna_csv_temperatura": "T_S2_C","columna_csv_voltaje":"V_S2_V"},
    

} 

#Canal de control  (SLot 2: 34907A) 

CANAL_CONTROL = 204   #Salida de control : canal 204

#-- LIMITES DE SEGURIDAD

#Limites de voltaje (voltios)
VMIN = 0.0
VMAX = 2.5

#Limites de temperatura (grados centigrados)
TMAX = 550.0

#tiempo de descanso entre toma de datos de temperatura del horno .Es el periodo de muestreo para la adquisicion de datos (SEGUNDOS)
TIME_INTERVALO_MEDIDAS = 2

#--CALIBRACION HORNO


#Se aplica cada voltaje de la lista durante DURACION_TRAMO_CALENTAMIENTO y al final se registra el enfriamiento a 0V (SEGUNDOS)
#Dejar descomentada SOLO la calibracion que se quiera hacer

#Calentamiento maximo: 2.5 V (apartado 2.2)
V_CALIBRACION =[2.50]
DURACION_TRAMO_CALENTAMIENTO = 2*60*60
DURACION_ENFRIAMIENTO = 2*60*60

#Calentamiento a 2 V y enfriamiento libre, para las perdidas termicas (apartado 2.2)
#V_CALIBRACION =[2.00]
#DURACION_TRAMO_CALENTAMIENTO = 10*60*60
#DURACION_ENFRIAMIENTO = 15*60*60

#Escalones de 0.25 V, para sacar K0 (apartado 2.3)
#V_CALIBRACION =[0.25,0.50,0.75,1.00,1.25,1.50,1.75,2.00]
#DURACION_TRAMO_CALENTAMIENTO = 7*60*60
#DURACION_ENFRIAMIENTO = 2*60*60

#Subidas y bajadas de voltaje, para sacar Kd (apartado 2.5)
#V_CALIBRACION =[0.25,0,0.25,0,0.50,0.25,0.50,0.25,0.75,0.50,0.75,0.50,1.00,0.75,1.00,0.75,1.25,1.00,1.25,1.00,1.50,1.25,1.50,1.25,1.75,1.50,1.75,1.50,2.00,1.75,2.00,1.75]
#DURACION_TRAMO_CALENTAMIENTO = 30*60
#DURACION_ENFRIAMIENTO = 30*60

#-- CONSTANTES DEL CONTROL 

#K0(Tp) = KAPPA_0 + KAPPA_1*Tp para el S2 (analisis_2.py)
KAPPA_0 = -0.29641 #V
KAPPA_1 = 0.0045448 #V/°C  (la constante proporcional es Kp = alpha*KAPPA_1)

#Kd(T), sacada con la derivada movil de las curvas de calibracion (analisis_Kd.py)
KD_T = [100, 125, 150, 175, 200, 225, 250, 275, 300, 325, 350, 375, 400, 425, 450]   # °C
KD = [13.14, 13.04, 13.18, 13.27, 13.23, 13.34, 13.44, 13.29, 13.46, 13.18, 13.09, 12.65, 12.39, 11.72, 12.05]   # V·s/°C

#Ki = beta*alpha*KAPPA_1*B_MEDIA
B_MEDIA = 3.7e-4   # 1/s, b representativa de la tabla 2.2 entre 250 y 350 °C


#----CONTROL PROPORCIONAL (scripts/control_proporcional_horno.py)
#Sirve para elegir alpha: se repite el mismo ciclo con cada valor de la lista
#En los tramos: (temperatura final en °C, minutos). Primero la rampa y luego la meseta a esa temperatura

ALPHAS =[0.5,1,2,3]

TRAMOS_CONTROL =[
    (250,60),(250,30), #va de Tamb a 250 en una rampa de 60 minutos y luego se queda en estabilizacion  en 250 en una rampa de 30 minutos
    (275,10),(275,30),
    (300,10),(300,30),
    (325,10),(325,30),
    (350,10),(350,30),#Tmax del tramo
    (325,10),(325,30),
    (300,10),(300,30),
    (275,10),(275,30),
    (250,10),(250,30),
    (None,260), # enfriamiento libre (0V) para que el siguiente alpha empiece en Tamb
]


#----CONTROL PI FINAL (scripts/control_pi_horno.py)

ALPHA = 3   #factor del proporcional
BETA = 2    #factor de la integral
ANTICIPACION = 100 #s. En los ultimos 100 s de cada tramo ya se usa la pendiente del tramo siguiente, porque el voltaje tarda en notarse en el S2

#Primero se lleva el horno a la temperatura en la que empieza el ciclo
CALENTAMIENTO_PI = [(150,60),(150,60)]

TRAMOS_PI = [
    (175,20),(175,60),
    (200,20),(200,60),
    (225,20),(225,60),
    (250,20),(250,60),
    (275,20),(275,60),
    (300,20),(300,60),
    (325,20),(325,60),
    (350,20),(350,60),
    (375,20),(375,60),
    (400,20),(400,60),
    (425,20),(425,60),
    (450,20),(450,60),
    (475,20),(475,60),
    (500,20),(500,60),   #Tmax ( el termopar K estara a unos 520-525 °C, por debajo de TMAX = 550 )
    (475,20),(475,60),
    (450,20),(450,60),
    (425,20),(425,60),
    (400,20),(400,60),
    (375,20),(375,60),
    (350,20),(350,60),
    (325,20),(325,60),
    (300,20),(300,60),
    (275,20),(275,60),
    (250,20),(250,60),
    (225,20),(225,60),
    (200,20),(200,60),
    (175,20),(175,60),
    (150,20),(150,60),
]

#Enfriamiento libre (0V) al terminar (MINUTOS)
ENFRIAMIENTO_FINAL = 120
