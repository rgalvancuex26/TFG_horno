#----- DATOS DE CONFIGURACION DEL SITEMA------------- 

#Direccion GPIB del dataloguer 34970A
GPIB_ADDRESS = "GPIB0::01::INSTR"

#canales de temperatura  (Slot 1: 34901A)

CANAL_K = 102   #termopar k 
CANAL_S1 = 104  #termopares S
CANAL_S2 = 103

TIPO_TERMOPAR_K = "K"
TIPO_TERMOPAR_S1 = "S"
TIPO_TERMOPAR_S2 = "S"


#clase de tolerancia de cada termopar segun IEC 60584-1 : 2013 ( mirar manual)

CLASE_TERMOPAR_K = 2
CLASE_TERMOPAR_S1 = 2
CLASE_TERMOPAR_S2 = 2

#diccionrio termopares

TERMOPARES ={
    "K":{"canal": CANAL_K, "tipo": TIPO_TERMOPAR_K, "clase": CLASE_TERMOPAR_K, "columna_csv_temperatura": "T_K_C", "columna_csv_voltaje":"V_K_V"},
    "S1":{"canal": CANAL_S1, "tipo": TIPO_TERMOPAR_S1, "clase": CLASE_TERMOPAR_S1, "columna_csv_temperatura": "T_S1_C","columna_csv_voltaje":"V_S1_V"},
    "S2":{"canal": CANAL_S2, "tipo": TIPO_TERMOPAR_S2, "clase": CLASE_TERMOPAR_S2, "columna_csv_temperatura": "T_S2_C","columna_csv_voltaje":"V_S2_V"},
    

} 

# Exactitud del 34970A + 34901A midiendo termopares, en °C.
# Fuente: hoja de datos Keysight/Agilent 34970A, tabla "Accuracy Specifications".
# Incluye error de medida, de conmutación y de conversión; NO incluye el termopar.
# Formato: lista de (T_min, T_max, exactitud_C)
EXACTITUD_DATALOGGER_TC = {
    "K": [(-100.0, 1200.0, 1.0)],
    "S": [(-50.0, 400.0, 1.8), (400.0, 1760.0, 1.2)],
}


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
# Para el estudio del criterio de establilzacion para sacar el enfriamiento
V_CALIBRACION =[0.25,0,0.25,0,0.50,0.25,0.50,0.25,0.75,0.50,0.75,0.50,1.00,0.75,1.00,0.75,1.25,1.00,1.25,1.00,1.50,1.25,1.50,1.25,1.75,1.50,1.75,1.50,2.00,1.75,2.00,1.75]  




#tiempo de descanso entre toma de datos de temperatura del horno .Es el periodo de muestreo para la adquisicion de datos (SEGUNDOS)
#TIME_INTERVALO_MEDIDAS = 60   # tomar una medida por minuto 
TIME_INTERVALO_MEDIDAS = 2
#tiempo total de duracion de la toma de datos 
# TIME_TOTAL = 1800 #10 minutos lo cambiamos por :
#duracion del escalón de voltaje (SEGUNDOS)
# #DURACION_TRAMO_CALENTAMIENTO = 7*60*60  # TODO:  esto es una prueba, luego colocar mas de 4 horas para buena estabilizacion
#tiempo en el que registramos el enfriamiento  (SEGUNDOS)
#DURACION_ENFRIAMIENTO = 7*60 * 60
# #DURACION_TRAMO_CALENTAMIENTO = 10*60*60  # TODO:  esto es una prueba, luego colocar mas de 4 horas para buena estabilizacion
DURACION_TRAMO_CALENTAMIENTO = 30*60 
#tiempo en el que registramos el enfriamiento  (SEGUNDOS)
DURACION_ENFRIAMIENTO = 30 * 60

#----------PARA EL CALCULO DE LAS CONSTANTES DEL PI
# De momento probamos con las reglas SIMC (paper Skogestad)
PERIODO_CONTROL_PI = 60 #segundos. Cada cuanto actuará el PI

TAU_C_PI =[300,600,1200]  #rapidez pedid. Lo elegimos nosotros, el paper recomienda qeu sea igual a la ganancia pero que cuanto mayor sea más suave y rousto. De momento dejo esto y a ver que tal 


"CONTROL PROPORCIONAL"
#Sabemos que el voltaje inicial KO para el S2 vendrá dado por :  K0(Tp)=KAPPA_0 + KAPPA_1 * Tp y ya habíamos calculado los KAPPA
KAPPA_0 = -0.29641 #V 
KAPPA_1 = 0.0045448 #V/*C  ( Kp de la parte proporcional tmb es KAPPA_1) 
ALPHAS =[0.5,1,2,3] 


#LOS TRAMOS QUE HEMOS PUESTO EN LA PIZARRA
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

"CONTROL PROPORCIONAL EXPERIENCIA 2 "
ALPHAS_2 =[3,3.5,4,4.5,5] 
#Primer calentamiento : solo se hace una vez, lento, y con un alpha fijo
ALPHA_CALENTAMIENTO = 3
CALENTAMIENTO_INICIAL =[ (250,120),(250,60)]#rampa de Tamb a 250 en 2h y 1 hora de estabilizacion

#Este ciclo se repite con cada alpha, acabando en 250 y el siguiente sigue desde ahí
TRAMOS_2 = [
    (275,20),(275,60),
    (300,20),(300,60),
    (325,20),(325,60),
    (350,20),(350,60),
    (325,20),(325,60),
    (300,20),(300,60),
    (275,20),(275,60),
    (250,20),(250,60),
]
ENFRIAMIENTO_FINAL= 120


"PID_COMPLETO_EXPERIENCIA 1"
ALPHA_PID = 3 #alpha del proporcional , (es ir probando)
GAMMA_PID = 0.9 #factor de ajuste para las rampas ( multiplica a la derivada) 

#Kd(T) lo he sacado con la derivada movil de las curvas de calibracion 
KD_T = [100, 125, 150, 175, 200, 225, 250, 275, 300, 325, 350, 375, 400, 425, 450]   # °C
KD = [13.14, 13.04, 13.18, 13.27, 13.23, 13.34, 13.44, 13.29, 13.46, 13.18, 13.09, 12.65, 12.39, 11.72, 12.05]   # V·s/°C
B_MEDIA = 3.7e-4   # 1/s, b media de la tabla 2.2 entre 250 y 350 °C
TRAMOS_3 = TRAMOS_2

"PID_COMPLETO_EXPERIENCIA 2"
#Igual que la 1 pero anticipando el término de la rampa ( el voltaje tarda unos 100s en notarse en el S2) y con más integral (le añado un factor de ajuste beta = 2)
ALPHA_PID_2 = 3
GAMMA_PID_2 = 1 #pruebo a ver si así lo pueod quitar
BETA = 2 
ANTICIPACION = 100 #s los ultioms 100 s decada tramo ya se usa la pendiente del tramo siguiente
TRAMOS_PID_2 =  TRAMOS_2 

"PID COMPLETO EXPERIENCIA 3"

CALENTAMIENTO_PID_3 = [ (150,60),(150,60)]


TRAMOS_PID_3 = [
    (125,20),(125,60),
    (150,20),(150,60),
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







