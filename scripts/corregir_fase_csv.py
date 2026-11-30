#!/usr/bin/env python3
import pandas as pd
from horno.analisis import elegir_archivo

ruta_csv = elegir_archivo()
datos = pd.read_csv(ruta_csv, dtype={"numero_tramo": "Int64"}, float_precision="round_trip")

datos.loc[datos["V_control_V"] == 0, "fase"] = "enfriamiento"

datos.to_csv(ruta_csv, index=False, lineterminator="\r\n")
print(f"CSV corregido: {ruta_csv}")