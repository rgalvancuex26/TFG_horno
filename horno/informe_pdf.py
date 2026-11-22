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
