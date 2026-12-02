
# ==========================================
# SMART WASTE MANAGEMENT
# SERVICIO DE EXPORTACION
# ==========================================

# Genera reportes profesionales en Excel y PDF
# utilizando los datos almacenados en SQLite.

from io import BytesIO
from xml.sax.saxutils import escape

import pandas as pd

from openpyxl import Workbook
from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment,
    Border,
    Side
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, Reference
from openpyxl.worksheet.table import Table, TableStyleInfo

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table as PDFTable,
    TableStyle,
    KeepTogether
)
from reportlab.graphics.shapes import Drawing, Line, String

from data_service import DataService


# ==========================================
# COLORES INSTITUCIONALES DEL PROYECTO
# ==========================================

VERDE_OSCURO = "14532D"
VERDE = "15803D"
VERDE_CLARO = "DCFCE7"
AMARILLO = "FEF3C7"
ROJO = "FEE2E2"
GRIS = "F1F5F9"
BLANCO = "FFFFFF"
TEXTO = "1E293B"


# ==========================================
# CLASE SERVICIO DE EXPORTACION
# ==========================================

class ExportService:

    def __init__(self):

        self.datos = DataService()


    # ======================================
    # FECHA DE GENERACION
    # ======================================

    @staticmethod
    def fecha_actual():

        return pd.Timestamp.now(
            tz="America/Panama"
        ).strftime("%d/%m/%Y %H:%M:%S")


    # ======================================
    # FORMATEAR VALORES
    # ======================================

    @staticmethod
    def formatear(valor, unidad=""):

        if valor is None or pd.isna(valor):

            return "Sin datos"

        return f"{valor:.2f}{unidad}"


    @staticmethod
    def formatear_fecha(valor):
        return "Sin datos" if pd.isna(valor) else valor.strftime("%d/%m/%Y %H:%M:%S")

    # ======================================
    # CONVERTIR VALORES PARA EXCEL
    # ======================================

    @staticmethod
    def valor_excel(valor):

        if valor is None or pd.isna(valor):

            return None

        if isinstance(valor, pd.Timestamp):

            # Excel no admite fechas con zona horaria.

            if valor.tzinfo is not None:

                valor = valor.tz_convert(
                    "America/Panama"
                ).tz_localize(None)

            return valor.to_pydatetime()

        if hasattr(valor, "item"):

            return valor.item()

        return valor


    # ======================================
    # PREPARAR HISTORIAL DE LECTURAS
    # ======================================

    def preparar_lecturas(self, limite):

        columnas = {
            "id_lectura": "ID",
            "timestamp": "Fecha y hora",
            "distancia": "Distancia (cm)",
            "llenado": "Llenado (%)",
            "temperatura": "Temperatura (°C)",
            "humedad": "Humedad (%)",
            "movimiento": "Movimiento",
            "estado": "Estado",
            "tapa_abierta": "Tapa",
            "timestamp_recepcion": "Fecha de recepción",
            "tipo_lectura": "Tipo de lectura",
            "origen_timestamp": "Origen de fecha",
            "id_lectura_origen": "ID original",
            "id_dispositivo": "ID dispositivo"
        }
        datos = self.datos.obtener_lecturas(limite).copy()
        if datos.empty:
            return pd.DataFrame(columns=list(columnas.values()))
        datos["movimiento"] = datos["movimiento"].map({0: "No", 1: "Sí"})
        datos["tapa_abierta"] = datos["tapa_abierta"].map({0: "Cerrada", 1: "Abierta"})
        return datos.rename(columns=columnas)[list(columnas.values())]


    # ======================================
    # PREPARAR EVENTOS Y COMANDOS
    # ======================================

    def preparar_eventos(self, datos):

        if datos.empty:

            return pd.DataFrame(columns=[
                "ID",
                "Fecha y hora",
                "Tipo",
                "Descripción",
                "Comando",
                "Resultado"
            ])

        datos = datos.copy()

        datos = datos.rename(columns={
            "id_evento": "ID",
            "timestamp": "Fecha y hora",
            "tipo_evento": "Tipo",
            "descripcion": "Descripción",
            "comando": "Comando",
            "resultado": "Resultado"
        })

        return datos[[
            "ID",
            "Fecha y hora",
            "Tipo",
            "Descripción",
            "Comando",
            "Resultado"
        ]]


    # ======================================
    # ESTILOS DE EXCEL
    # ======================================

    def aplicar_estilos_excel(self, hoja):

        borde = Side(
            style="thin",
            color="E2E8F0"
        )

        hoja.sheet_view.showGridLines = False

        hoja.freeze_panes = "A2"

        for celda in hoja[1]:

            celda.fill = PatternFill(
                "solid",
                fgColor=VERDE_OSCURO
            )

            celda.font = Font(
                name="Calibri",
                color=BLANCO,
                bold=True,
                size=11
            )

            celda.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True
            )

        hoja.row_dimensions[1].height = 32

        for fila in hoja.iter_rows(min_row=2):

            for celda in fila:

                celda.font = Font(
                    name="Calibri",
                    color=TEXTO,
                    size=11
                )

                celda.alignment = Alignment(
                    vertical="center",
                    wrap_text=True
                )

                celda.border = Border(
                    bottom=borde
                )

                if celda.row % 2 == 0:

                    celda.fill = PatternFill(
                        "solid",
                        fgColor=GRIS
                    )

                if isinstance(celda.value, float):

                    celda.number_format = "0.00"

                if celda.value == "RECUPERADA":
                    celda.fill = PatternFill("solid", fgColor=AMARILLO)

                elif celda.value == "DISPONIBLE":

                    celda.fill = PatternFill(
                        "solid",
                        fgColor=VERDE_CLARO
                    )

                elif celda.value == "CASI LLENO":

                    celda.fill = PatternFill(
                        "solid",
                        fgColor=AMARILLO
                    )

                elif celda.value == "LLENO":

                    celda.fill = PatternFill(
                        "solid",
                        fgColor=ROJO
                    )

                elif (
                    isinstance(celda.value, str)
                    and "RECHAZADO" in celda.value.upper()
                ):

                    celda.fill = PatternFill(
                        "solid",
                        fgColor=ROJO
                    )

            hoja.row_dimensions[fila[0].row].height = 30

        # Ajustar ancho de columnas.

        for columna in hoja.columns:

            longitud = max(
                len(str(celda.value or ""))
                for celda in columna
            )

            letra = get_column_letter(
                columna[0].column
            )

            hoja.column_dimensions[letra].width = min(
                max(longitud + 4, 16),
                55
            )


    # ======================================
    # ESCRIBIR DATAFRAME EN EXCEL
    # ======================================

    def escribir_dataframe(
        self,
        hoja,
        datos,
        nombre_tabla
    ):

        hoja.append(list(datos.columns))

        for fila in datos.itertuples(
            index=False,
            name=None
        ):

            hoja.append([
                self.valor_excel(valor)
                for valor in fila
            ])

        # Formato de fecha y hora.

        for columna in ("Fecha y hora", "Fecha de recepción"):

            if columna not in datos.columns:
                continue

            indice = list(datos.columns).index(columna) + 1

            for fila in range(2, hoja.max_row + 1):

                hoja.cell(
                    row=fila,
                    column=indice
                ).number_format = "dd/mm/yyyy hh:mm:ss"

        self.aplicar_estilos_excel(hoja)

        # Crear tabla con filtros.

        if not datos.empty:

            referencia = (
                f"A1:"
                f"{get_column_letter(hoja.max_column)}"
                f"{hoja.max_row}"
            )

            tabla = Table(
                displayName=nombre_tabla,
                ref=referencia
            )

            tabla.tableStyleInfo = TableStyleInfo(
                name="TableStyleMedium4",
                showFirstColumn=False,
                showLastColumn=False,
                showRowStripes=True,
                showColumnStripes=False
            )

            hoja.add_table(tabla)


    # ======================================
    # GENERAR REPORTE EXCEL
    # ======================================

    def generar_excel(
        self,
        limite_lecturas=1000,
        limite_eventos=1000
    ):

        archivo = BytesIO()

        libro = Workbook()

        estadisticas = (
            self.datos.obtener_estadisticas()
        )

        contenedor = (
            self.datos.obtener_contenedor()
        )

        ultima = (
            self.datos.obtener_ultima_lectura()
        )

        # ----------------------------------
        # HOJA 1: RESUMEN
        # ----------------------------------

        resumen = libro.active

        resumen.title = "Resumen"

        resumen.append([
            "SMART WASTE MANAGEMENT",
            "Reporte general"
        ])

        resumen.append([
            "Fecha de generación",
            self.fecha_actual()
        ])

        resumen.append([
            "Zona horaria",
            "America/Panama (UTC-5)"
        ])

        resumen.append([
            "Total de lecturas",
            estadisticas["total_lecturas"]
        ])

        resumen.append([
            "Total de eventos",
            estadisticas["total_eventos"]
        ])

        resumen.append([
            "Llenado promedio (%)",
            estadisticas["llenado_promedio"]
        ])

        resumen.append([
            "Llenado mínimo (%)",
            estadisticas["llenado_minimo"]
        ])

        resumen.append([
            "Llenado máximo (%)",
            estadisticas["llenado_maximo"]
        ])

        resumen.append([
            "Temperatura promedio (°C)",
            estadisticas["temperatura_promedio"]
        ])

        resumen.append([
            "Temperatura mínima (°C)",
            estadisticas["temperatura_minima"]
        ])

        resumen.append([
            "Temperatura máxima (°C)",
            estadisticas["temperatura_maxima"]
        ])

        resumen.append([
            "Humedad promedio (%)",
            estadisticas["humedad_promedio"]
        ])

        resumen.append([
            "Humedad mínima (%)",
            estadisticas["humedad_minima"]
        ])

        resumen.append([
            "Humedad máxima (%)",
            estadisticas["humedad_maxima"]
        ])

        for etiqueta, clave in (
            ("Lecturas normales", "lecturas_normales"),
            ("Lecturas recuperadas", "lecturas_recuperadas"),
            ("Lecturas con hora original", "lecturas_con_hora_original"),
            ("Lecturas sin hora original", "lecturas_sin_hora_original"),
            ("Proporción recuperada (%)", "porcentaje_recuperadas")
        ):
            resumen.append([etiqueta, estadisticas[clave]])
        resumen.append(["Origen de fecha", "DISPOSITIVO: medición; RECEPCION: hora de recepción (sin hora original)"])
        resumen.append(["Alcance", "Estadísticas de toda la base; historial limitado, incluye ambos tipos"])

        self.aplicar_estilos_excel(resumen)

        resumen.sheet_properties.tabColor = VERDE_OSCURO

        # ----------------------------------
        # HOJA 2: CONTENEDOR
        # ----------------------------------

        hoja = libro.create_sheet("Contenedor")

        hoja.append(["Información", "Valor"])

        if contenedor:

            hoja.append([
                "ID",
                contenedor["id_contenedor"]
            ])

            hoja.append([
                "Nombre",
                contenedor["nombre"]
            ])

            hoja.append([
                "Ubicación",
                contenedor["ubicacion"]
            ])

            hoja.append([
                "Profundidad (cm)",
                contenedor["profundidad"]
            ])

            fecha_registro = pd.to_datetime(
                contenedor["fecha_registro"],
                utc=True
            ).tz_convert("America/Panama")

            hoja.append([
                "Fecha de registro",
                fecha_registro.strftime(
                    "%d/%m/%Y %H:%M:%S"
                )
            ])

        if ultima:

            hoja.append([
                "Último estado normal registrado",
                ultima["estado"]
            ])

            hoja.append([
                "Llenado (%)",
                ultima["llenado"]
            ])

            hoja.append([
                "Temperatura (°C)",
                ultima["temperatura"]
            ])

            hoja.append([
                "Humedad (%)",
                ultima["humedad"]
            ])

            hoja.append([
                "Distancia (cm)",
                ultima["distancia"]
            ])

            hoja.append([
                "Movimiento",
                "Sí" if ultima["movimiento"] else "No"
            ])

            hoja.append([
                "Tapa",
                "Abierta"
                if ultima["tapa_abierta"]
                else "Cerrada"
            ])

            hoja.append([
                "Fecha de última lectura normal",
                self.valor_excel(ultima["timestamp"])
            ])

            hoja.cell(hoja.max_row, 2).number_format = "dd/mm/yyyy hh:mm:ss"
            hoja.append(["Recepción de última lectura normal", self.valor_excel(ultima.get("timestamp_recepcion"))])
            hoja.cell(hoja.max_row, 2).number_format = "dd/mm/yyyy hh:mm:ss"
            hoja.append(["Origen de fecha", "DISPOSITIVO" if ultima.get("hora_sincronizada") else "RECEPCION"])

        hoja.append(["Actividad reciente", "CONECTADO" if self.datos.obtener_conectividad() else "SIN COMUNICACIÓN RECIENTE"])
        self.aplicar_estilos_excel(hoja)

        hoja.sheet_properties.tabColor = VERDE

        # ----------------------------------
        # HOJA 3: LECTURAS
        # ----------------------------------

        lecturas = self.preparar_lecturas(
            limite_lecturas
        )

        hoja = libro.create_sheet("Lecturas")

        self.escribir_dataframe(
            hoja,
            lecturas,
            "TablaLecturas"
        )

        hoja.sheet_properties.tabColor = "2563EB"

        # Grafica historica de llenado.

        if not lecturas.empty:

            grafica = LineChart()

            grafica.title = "Historial de llenado"

            grafica.y_axis.title = "Llenado (%)"

            grafica.x_axis.title = "Lecturas"

            grafica.y_axis.scaling.min = 0

            grafica.y_axis.scaling.max = 100

            grafica.width = 24

            grafica.height = 12

            valores = Reference(
                hoja,
                min_col=4,
                min_row=1,
                max_row=hoja.max_row
            )

            categorias = Reference(
                hoja,
                min_col=1,
                min_row=2,
                max_row=hoja.max_row
            )

            grafica.add_data(
                valores,
                titles_from_data=True
            )

            grafica.set_categories(categorias)

            grafica.series[0].graphicalProperties.line.solidFill = VERDE

            hoja.add_chart(grafica, f"{get_column_letter(hoja.max_column + 2)}2")

        # ----------------------------------
        # HOJA 4: EVENTOS
        # ----------------------------------

        eventos = self.preparar_eventos(
            self.datos.obtener_eventos(
                limite_eventos
            )
        )

        hoja = libro.create_sheet("Eventos")

        self.escribir_dataframe(
            hoja,
            eventos,
            "TablaEventos"
        )

        hoja.sheet_properties.tabColor = "EAB308"

        # ----------------------------------
        # HOJA 5: COMANDOS
        # ----------------------------------

        comandos = self.preparar_eventos(
            self.datos.obtener_comandos(
                limite_eventos
            )
        )

        hoja = libro.create_sheet("Comandos")

        self.escribir_dataframe(
            hoja,
            comandos,
            "TablaComandos"
        )

        hoja.sheet_properties.tabColor = "DC2626"

        # Guardar en memoria.

        libro.save(archivo)

        archivo.seek(0)

        return archivo.getvalue()


    # ======================================
    # CREAR TABLA PARA PDF
    # ======================================

    def tabla_pdf(self, datos, anchos=None):

        estilos = getSampleStyleSheet()

        estilo_celda = ParagraphStyle(
            "CeldaSWM",
            parent=estilos["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#1E293B")
        )

        estilo_encabezado = ParagraphStyle(
            "EncabezadoSWM",
            parent=estilo_celda,
            textColor=colors.white,
            fontName="Helvetica-Bold"
        )

        filas = []

        for indice, fila in enumerate(datos):

            estilo = (
                estilo_encabezado
                if indice == 0
                else estilo_celda
            )

            filas.append([
                Paragraph(
                    escape(
                        str(valor)
                        if valor is not None
                        else "Sin datos"
                    ),
                    estilo
                )
                for valor in fila
            ])

        tabla = PDFTable(
            filas,
            colWidths=anchos,
            repeatRows=1
        )

        tabla.setStyle(TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#14532D")
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#F1F5F9")
                ]
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#E2E8F0")
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                8
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                8
            )
        ]))

        return tabla


    # ======================================
    # GRAFICA HISTORICA PARA PDF
    # ======================================

    def grafica_pdf(self, lecturas):

        if lecturas.empty:

            return None

        datos = lecturas.dropna(
            subset=["llenado", "timestamp"]
        ).sort_values("timestamp")

        if len(datos) < 2:

            return None

        dibujo = Drawing(490, 205)

        izquierda = 45
        derecha = 470
        inferior = 35
        superior = 180

        ancho = derecha - izquierda

        alto = superior - inferior

        # Ejes y lineas de referencia.

        for nivel in (0, 25, 50, 75, 100):

            y = inferior + alto * nivel / 100

            dibujo.add(Line(
                izquierda,
                y,
                derecha,
                y,
                strokeColor=colors.HexColor("#E2E8F0")
            ))

            dibujo.add(String(
                izquierda - 8,
                y - 3,
                f"{nivel}%",
                fontSize=8,
                textAnchor="end"
            ))

        # Umbrales de llenado.

        for nivel, color in [
            (70, "#EAB308"),
            (90, "#DC2626")
        ]:

            y = inferior + alto * nivel / 100

            dibujo.add(Line(
                izquierda,
                y,
                derecha,
                y,
                strokeColor=colors.HexColor(color),
                strokeDashArray=[4, 3]
            ))

        # Graficar segun el tiempo transcurrido.

        inicio = datos["timestamp"].iloc[0]

        fin = datos["timestamp"].iloc[-1]

        duracion = max(
            (fin - inicio).total_seconds(),
            1
        )

        puntos = []

        for _, fila in datos.iterrows():

            segundos = (
                fila["timestamp"] - inicio
            ).total_seconds()

            x = izquierda + ancho * segundos / duracion

            y = inferior + alto * float(
                fila["llenado"]
            ) / 100

            puntos.append((x, y))

        for i in range(len(puntos) - 1):

            x1, y1 = puntos[i]

            x2, y2 = puntos[i + 1]

            dibujo.add(Line(
                x1,
                y1,
                x2,
                y2,
                strokeColor=colors.HexColor("#15803D"),
                strokeWidth=2
            ))

        dibujo.add(String(
            izquierda,
            15,
            inicio.strftime("%d/%m %H:%M:%S"),
            fontSize=8
        ))

        dibujo.add(String(
            derecha,
            15,
            fin.strftime("%d/%m %H:%M:%S"),
            fontSize=8,
            textAnchor="end"
        ))

        return dibujo


    # ======================================
    # PIE DE PAGINA PDF
    # ======================================

    @staticmethod
    def pie_pdf(canvas, documento):

        ancho, alto = A4

        canvas.setStrokeColor(
            colors.HexColor("#E2E8F0")
        )

        canvas.line(
            40,
            45,
            ancho - 40,
            45
        )

        canvas.setFont("Helvetica", 8)

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            40,
            30,
            "Smart Waste Management | Proyecto DS8"
        )

        canvas.drawRightString(
            ancho - 40,
            30,
            f"Página {documento.page}"
        )


    # ======================================
    # GENERAR INFORME PDF
    # ======================================

    def generar_pdf(self, limite_lecturas=100):

        archivo = BytesIO()

        documento = SimpleDocTemplate(
            archivo,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=35,
            bottomMargin=60,
            title="Smart Waste Management - Informe",
            author="Smart Waste Management"
        )

        estilos = getSampleStyleSheet()

        estilos.add(ParagraphStyle(
            name="TituloSWM",
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=28,
            textColor=colors.HexColor("#14532D"),
            spaceAfter=8
        ))

        estilos.add(ParagraphStyle(
            name="SeccionSWM",
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#14532D"),
            spaceBefore=14,
            spaceAfter=8
        ))

        estilos.add(ParagraphStyle(
            name="NotaSWM",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#64748B")
        ))

        contenido = []

        estadisticas = (
            self.datos.obtener_estadisticas()
        )

        contenedor = (
            self.datos.obtener_contenedor()
        )

        ultima = (
            self.datos.obtener_ultima_lectura()
        )

        # ----------------------------------
        # ENCABEZADO
        # ----------------------------------

        contenido.append(Paragraph(
            "SMART WASTE MANAGEMENT",
            estilos["TituloSWM"]
        ))

        contenido.append(Paragraph(
            "Informe de monitoreo y gestión de residuos",
            estilos["Heading2"]
        ))

        contenido.append(Paragraph(
            "Universidad Tecnológica de Panamá",
            estilos["Normal"]
        ))

        contenido.append(Paragraph(
            "Proyecto DS8 - 2026",
            estilos["Normal"]
        ))

        contenido.append(Spacer(1, 8))

        contenido.append(Paragraph(
            "Fecha de generación: " + self.fecha_actual()
            + " (Hora de Panamá)",
            estilos["NotaSWM"]
        ))

        # ----------------------------------
        # INFORMACION DEL CONTENEDOR
        # ----------------------------------

        contenido.append(Paragraph(
            "1. Información del contenedor",
            estilos["SeccionSWM"]
        ))

        if contenedor:

            contenido.append(self.tabla_pdf([
                ["Información", "Detalle"],
                ["Nombre", contenedor["nombre"]],
                ["Ubicación", contenedor["ubicacion"]],
                [
                    "Profundidad",
                    f"{contenedor['profundidad']:.0f} cm"
                ]
            ], [170, 330]))

        else:

            contenido.append(Paragraph(
                "No existe un contenedor registrado.",
                estilos["Normal"]
            ))

        # ----------------------------------
        # ULTIMO ESTADO REGISTRADO
        # ----------------------------------

        contenido.append(Paragraph(
            "2. Último estado normal registrado",
            estilos["SeccionSWM"]
        ))

        if ultima:

            contenido.append(self.tabla_pdf([
                ["Indicador", "Valor"],
                ["Estado", ultima["estado"]],
                [
                    "Llenado",
                    self.formatear(
                        ultima["llenado"], "%"
                    )
                ],
                [
                    "Temperatura",
                    self.formatear(
                        ultima["temperatura"], " °C"
                    )
                ],
                [
                    "Humedad",
                    self.formatear(
                        ultima["humedad"], "%"
                    )
                ],
                [
                    "Distancia",
                    self.formatear(
                        ultima["distancia"], " cm"
                    )
                ],
                [
                    "Movimiento",
                    "Detectado"
                    if ultima["movimiento"]
                    else "No detectado"
                ],
                [
                    "Tapa",
                    "Abierta"
                    if ultima["tapa_abierta"]
                    else "Cerrada"
                ],
                [
                    "Fecha de última lectura normal",
                    self.formatear_fecha(ultima["timestamp"])
                ],
                ["Fecha de recepción", self.formatear_fecha(ultima.get("timestamp_recepcion"))],
                ["Origen de fecha", "DISPOSITIVO" if ultima.get("hora_sincronizada") else "RECEPCION"],
                ["Actividad reciente", "CONECTADO" if self.datos.obtener_conectividad() else "SIN COMUNICACIÓN RECIENTE"]
            ], [170, 330]))

            contenido.append(Spacer(1, 8))

            if ultima["estado"] == "LLENO":

                mensaje = (
                    "El último estado registrado indica "
                    "que el contenedor requiere recolección."
                )

            elif ultima["estado"] == "CASI LLENO":

                mensaje = (
                    "El último estado registrado indica que el contenedor se aproxima "
                    "a su capacidad máxima."
                )

            elif ultima["estado"] == "ERROR":

                mensaje = (
                    "El último estado registrado indica que se requiere revisar la lectura "
                    "del sensor ultrasónico."
                )

            else:

                mensaje = (
                    "El último estado registrado indica "
                    "que el contenedor está disponible."
                )

            contenido.append(Paragraph(
                mensaje,
                estilos["Normal"]
            ))

        else:

            contenido.append(Paragraph(
                "No existen lecturas registradas.",
                estilos["Normal"]
            ))

        # ----------------------------------
        # ESTADISTICAS GENERALES
        # ----------------------------------

        contenido.append(Paragraph(
            "3. Estadísticas generales",
            estilos["SeccionSWM"]
        ))

        contenido.append(Paragraph(
            f"Total de lecturas: "
            f"{estadisticas['total_lecturas']} | "
            f"Total de eventos: "
            f"{estadisticas['total_eventos']}",
            estilos["Normal"]
        ))

        contenido.append(Spacer(1, 8))

        contenido.append(self.tabla_pdf([
            ["Variable", "Mínimo", "Promedio", "Máximo"],
            [
                "Llenado (%)",
                self.formatear(
                    estadisticas["llenado_minimo"]
                ),
                self.formatear(
                    estadisticas["llenado_promedio"]
                ),
                self.formatear(
                    estadisticas["llenado_maximo"]
                )
            ],
            [
                "Temperatura (°C)",
                self.formatear(
                    estadisticas["temperatura_minima"]
                ),
                self.formatear(
                    estadisticas["temperatura_promedio"]
                ),
                self.formatear(
                    estadisticas["temperatura_maxima"]
                )
            ],
            [
                "Humedad (%)",
                self.formatear(
                    estadisticas["humedad_minima"]
                ),
                self.formatear(
                    estadisticas["humedad_promedio"]
                ),
                self.formatear(
                    estadisticas["humedad_maxima"]
                )
            ]
        ], [170, 110, 110, 110]))

        contenido.append(Spacer(1, 6))

        contenido.append(Paragraph(
            "Las estadísticas consideran todos los "
            "registros almacenados en la base de datos.",
            estilos["NotaSWM"]
        ))

        contenido.append(Paragraph(
            "4. Almacenamiento resiliente", estilos["SeccionSWM"]
        ))
        contenido.append(self.tabla_pdf([
            ["Indicador", "Valor"],
            ["Lecturas normales", estadisticas["lecturas_normales"]],
            ["Lecturas recuperadas", estadisticas["lecturas_recuperadas"]],
            ["Proporción recuperada", self.formatear(estadisticas["porcentaje_recuperadas"], "%")],
            ["Con hora original", estadisticas["lecturas_con_hora_original"]],
            ["Sin hora original", estadisticas["lecturas_sin_hora_original"]]
        ], [330, 170]))
        contenido.append(Paragraph(
            "La proporción recuperada se calcula sobre todos los registros; no es una tasa de éxito. "
            "Si no existe hora original, se utiliza la fecha de recepción.", estilos["NotaSWM"]
        ))
        recuperadas = self.datos.obtener_lecturas_recuperadas(5)
        if not recuperadas.empty:
            filas = [["ID", "Fecha registrada", "Recepción", "Origen"]]
            for _, fila in recuperadas.iloc[::-1].iterrows():
                filas.append([fila["id_lectura"], self.formatear_fecha(fila["timestamp"]),
                              self.formatear_fecha(fila["timestamp_recepcion"]), fila["origen_timestamp"]])
            contenido.append(Spacer(1, 8))
            contenido.append(Paragraph("Últimas cinco lecturas recuperadas disponibles", estilos["Normal"]))
            contenido.append(self.tabla_pdf(filas, [50, 175, 175, 100]))

        # ----------------------------------
        # GRAFICA HISTORICA
        # ----------------------------------

        lecturas = self.datos.obtener_lecturas(
            limite_lecturas
        )

        grafica = self.grafica_pdf(lecturas)

        bloque_grafica = [
            Paragraph(
                "5. Comportamiento histórico del llenado",
                estilos["SeccionSWM"]
            )
        ]

        if grafica is not None:

            bloque_grafica.append(grafica)

            bloque_grafica.append(Paragraph(
                f"Gráfica basada en las últimas "
                f"{len(lecturas)} lecturas consultadas (normales y recuperadas). "
                "Umbral de advertencia: 70%. "
                "Umbral crítico: 90%.",
                estilos["NotaSWM"]
            ))

        else:

            bloque_grafica.append(Paragraph(
                "No hay suficientes datos para generar "
                "la gráfica histórica.",
                estilos["Normal"]
            ))

        contenido.append(
            KeepTogether(bloque_grafica)
        )

        # ----------------------------------
        # ALERTAS RECIENTES
        # ----------------------------------

        contenido.append(Paragraph(
            "6. Alertas recientes",
            estilos["SeccionSWM"]
        ))

        eventos = self.datos.obtener_eventos(1000)

        if not eventos.empty:

            alertas = eventos[
                eventos["tipo_evento"] == "ALERTA"
            ].head(10)

        else:

            alertas = pd.DataFrame()

        if alertas.empty:

            contenido.append(Paragraph(
                "No se encontraron alertas en los "
                "eventos consultados.",
                estilos["Normal"]
            ))

        else:

            filas = [
                ["Fecha y hora", "Descripción"]
            ]

            for _, alerta in alertas.iterrows():

                filas.append([
                    alerta["timestamp"].strftime(
                        "%d/%m/%Y %H:%M:%S"
                    ),
                    alerta["descripcion"]
                ])

            contenido.append(
                self.tabla_pdf(
                    filas,
                    [170, 330]
                )
            )

        # ----------------------------------
        # COMANDOS REMOTOS
        # ----------------------------------

        contenido.append(Paragraph(
            "7. Últimos comandos remotos",
            estilos["SeccionSWM"]
        ))

        comandos = self.datos.obtener_comandos(10)

        if comandos.empty:

            contenido.append(Paragraph(
                "No existen comandos registrados.",
                estilos["Normal"]
            ))

        else:

            filas = [
                ["Fecha y hora", "Comando", "Resultado"]
            ]

            for _, comando in comandos.iterrows():

                filas.append([
                    comando["timestamp"].strftime(
                        "%d/%m/%Y %H:%M:%S"
                    ),
                    comando["comando"],
                    comando["resultado"]
                ])

            contenido.append(
                self.tabla_pdf(
                    filas,
                    [150, 90, 260]
                )
            )

        contenido.append(Spacer(1, 15))

        contenido.append(Paragraph(
            "Informe generado automáticamente a partir "
            "de los registros almacenados en SQLite. "
            "Los valores corresponden a datos registrados "
            "por el sistema y no garantizan una conexión "
            "activa al momento de generar el informe.",
            estilos["NotaSWM"]
        ))

        # Construir documento.

        documento.build(
            contenido,
            onFirstPage=self.pie_pdf,
            onLaterPages=self.pie_pdf
        )

        archivo.seek(0)

        return archivo.getvalue()


# ==========================================
# PRUEBA INDEPENDIENTE DEL MODULO
# ==========================================

if __name__ == "__main__":

    servicio = ExportService()

    print("\n========================================")
    print("        SMART WASTE MANAGEMENT")
    print("        SERVICIO DE EXPORTACION")
    print("========================================")

    excel = servicio.generar_excel()

    with open(
        "SmartWasteManagement_Datos.xlsx",
        "wb"
    ) as archivo:

        archivo.write(excel)

    print("\n[EXCEL] Archivo generado correctamente")

    pdf = servicio.generar_pdf()

    with open(
        "SmartWasteManagement_Reporte.pdf",
        "wb"
    ) as archivo:

        archivo.write(pdf)

    print("[PDF] Archivo generado correctamente")

    print("\n[SERVICIO] Prueba completada")
