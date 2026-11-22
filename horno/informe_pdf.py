"""Piezas comunes de los informes PDF de los análisis del horno (reportlab, letra Helvetica)."""
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ESTILOS = getSampleStyleSheet()
TEXTO = ESTILOS["BodyText"]
CABECERA = ParagraphStyle("cabecera", fontName="Helvetica-Bold", fontSize=8, alignment=1)
R2 = "R<super>2</super>"


def titulo(texto):
    return Paragraph(texto, ESTILOS["Heading2"])


def parrafo(texto):
    return Paragraph(texto, TEXTO)


def tabla(columnas, filas):
    """Tabla con cabecera gris. Las cabeceras van como Paragraph para poder usar superíndices."""
    t = Table([[Paragraph(c, CABECERA) for c in columnas]] + filas, repeatRows=1)
    t.setStyle(TableStyle([
        ("FONT", (0, 1), (-1, -1), "Helvetica", 8),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e4e3df")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f6f4")]),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def imagen(ruta, ancho=17 * cm):
    """Imagen escalada al ancho indicado, manteniendo la proporción."""
    img = Image(str(ruta))
    img.drawHeight *= ancho / img.drawWidth
    img.drawWidth = ancho
    return img


def encabezado(titulo_informe, ruta_csv):
    """Título del informe, nombre del registro y fecha del análisis."""
    return [Paragraph(titulo_informe, ESTILOS["Title"]),
            parrafo(f"<b>Registro:</b> {ruta_csv.name} &nbsp;&nbsp; "
                    f"<b>Fecha del análisis:</b> {datetime.now():%Y-%m-%d %H:%M}")]


def descripcion_ajuste_exp():
    return parrafo("Modelo: T(t) = T1 + (T0 - T1)·exp(-beta·t), con tau = 1/beta. Ajuste por mínimos cuadrados "
                   "(scipy.optimize.curve_fit). Los errores son la raíz de la diagonal de la matriz de covarianza "
                   "del ajuste.")


def tabla_ajuste_exp(resultados, columna, nombre_columna):
    """Tabla de los ajustes exponenciales. columna: la que identifica cada curva («numero_tramo», «fase»)."""
    return tabla([nombre_columna, "V (V)", "TC", "T0 (°C)", "T1 (°C)",
                  "beta (10<super>-4</super> s<super>-1</super>)", "tau (s)", R2],
                 [[f[columna], f"{f['V_control_V']:.2f}", f["termopar"],
                   f"{f['T0_C']:.1f} ± {f['error_T0_C']:.1f}",
                   f"{f['T1_C']:.2f} ± {f['error_T1_C']:.2f}",
                   f"{f['beta_1_s'] * 1e4:.3f} ± {f['error_beta_1_s'] * 1e4:.3f}",
                   f"{f['tau_s']:.0f} ± {f['error_tau_s']:.0f}",
                   f"{f['R2']:.4f}"] for _, f in resultados.iterrows()])
def descripcion_pi(h, lista_tau_c):
    return parrafo(
        "Constantes del PI con las reglas SIMC (Skogestad, 2003, sec. 3.3). Modelo de primer orden con retardo: "
        "T(t) = T0 si t &lt; theta; T(t) = T1 + (T0 - T1)·exp(-(t - theta)/tau1) si t &gt;= theta, ajustado con T0 "
        "fija en la primera medida. Ganancia local k = dT_inf/dV entre curvas consecutivas (antes de la primera, "
        f"0 V y la temperatura inicial). Retardo efectivo theta_ef = theta + h/2, con h = {h} s. "
        "Kp = tau1/(k(tau_c + theta_ef)), Ti = min(tau1, 4(tau_c + theta_ef)), Ki = Kp/Ti. tau_c es una "
        f"elección de diseño: se calcula para tau_c = theta_ef (referencia del paper) y {', '.join(map(str, lista_tau_c))} s.")


def tabla_retardo(resultados, columna, nombre_columna):
    """Comparación de los ajustes sin y con retardo, y ganancia local de cada curva."""
    return tabla([nombre_columna, "TC", f"{R2} sin retardo", f"{R2} con retardo", "theta (s)", "tau1 (s)",
                  "dV (V)", "k (°C/V)"],
                 [[f[columna], f["termopar"], f"{f['R2']:.4f}", f"{f['R2_ret']:.4f}",
                   f"{f['theta_s']:.0f} ± {f['error_theta_s']:.0f}",
                   f"{f['tau1_s']:.0f} ± {f['error_tau1_s']:.0f}",
                   f"{f['dV_V']:.2f}", f"{f['k_C_V']:.1f} ± {f['error_k_C_V']:.1f}"]
                  for _, f in resultados.iterrows()])


def tabla_pi(pi, columna, nombre_columna):
    """Kp (V/°C) y Ti (s) de cada curva y termopar: una columna por cada tau_c (la primera, tau_c = theta_ef)."""
    filas, lista_tau_c = [], None
    for (valor, termopar), grupo in pi.groupby([columna, "termopar"], sort=False):
        filas.append([valor, termopar, f"{grupo['theta_ef_s'].iloc[0]:.0f}"] +
                     [f"{f['Kp_V/C']:.3f} / {f['Ti_s']:.0f}" for _, f in grupo.iterrows()])
        lista_tau_c = grupo["tau_c_s"].iloc[1:]                     # los tau_c fijos (el primero es theta_ef)
    cabeceras = ["tau_c = theta_ef"] + [f"tau_c = {tau_c:.0f} s" for tau_c in lista_tau_c]
    return tabla([nombre_columna, "TC", "theta_ef (s)"] + [f"Kp / Ti<br/>{c}" for c in cabeceras], filas)


def figuras(rutas):
    """Varias figuras seguidas, con un pequeño espacio entre ellas."""
    contenido = []
    for ruta in rutas:
        contenido += [imagen(ruta), Spacer(1, 8)]
    return contenido


def guardar_pdf(ruta_pdf, contenido):
    SimpleDocTemplate(str(ruta_pdf), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=1.8 * cm, bottomMargin=1.8 * cm).build(contenido)


__all__ = ["PageBreak", "Spacer", "cm", "R2", "titulo", "parrafo", "tabla", "imagen", "encabezado",
           "descripcion_ajuste_exp", "tabla_ajuste_exp", "figuras", "guardar_pdf"]
