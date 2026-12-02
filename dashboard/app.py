
# ==========================================
# SMART WASTE MANAGEMENT
# DASHBOARD PRINCIPAL
# ==========================================

# Interfaz web para el monitoreo, analisis
# historico y control remoto del contenedor
# inteligente mediante Streamlit.

from pathlib import Path

import pandas as pd
import streamlit as st

from data_service import DataService
from mqtt_service import MQTTService
from components import Components
from export_service import ExportService


# ==========================================
# CONFIGURACION DE LA PAGINA
# ==========================================

st.set_page_config(
    page_title="Smart Waste Management",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# CARGAR ESTILOS CSS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

archivo_css = BASE_DIR / "styles.css"

if archivo_css.exists():

    with open(
        archivo_css,
        "r",
        encoding="utf-8"
    ) as archivo:

        st.markdown(
            f"<style>{archivo.read()}</style>",
            unsafe_allow_html=True
        )


# ==========================================
# CLASE DASHBOARD
# ==========================================

class Dashboard:

    def __init__(self):

        self.datos = DataService()
        self.mqtt = MQTTService()
        self.componentes = Components()
        self.exportador = ExportService()


    # ======================================
    # FORMATEAR VALORES
    # ======================================

    @staticmethod
    def formatear(valor, unidad="", decimales=2):

        if valor is None or pd.isna(valor):

            return "Sin datos"

        return f"{valor:.{decimales}f}{unidad}"


    # ======================================
    # ENCABEZADO PRINCIPAL
    # ======================================

    def encabezado(self):

        st.markdown(
            """
            <div class="swm-header">
                <h1>♻️ Smart Waste Management</h1>
                <p>
                    Sistema inteligente de monitoreo
                    y gestión de residuos mediante IoT
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )


    # ======================================
    # MENU LATERAL
    # ======================================

    def menu_lateral(self):

        with st.sidebar:

            st.title("♻️ SWM")

            st.caption("Smart Waste Management")

            st.divider()

            pagina = st.radio(
                "Navegación",
                [
                    "Monitoreo",
                    "Análisis histórico",
                    "Eventos y alertas",
                    "Control remoto"
                ]
            )

            st.divider()

            st.subheader("Configuración")

            actualizar = st.toggle(
                "Actualización automática",
                value=True
            )

            limite = st.selectbox(
                "Lecturas para gráficas",
                [25, 50, 100, 250, 500, 1000],
                index=2
            )

            if st.button(
                "🔄 Actualizar ahora",
                use_container_width=True
            ):

                st.rerun()

            st.divider()

            st.subheader("Contenedor")

            contenedor = self.datos.obtener_contenedor()

            if contenedor:

                st.write(contenedor["nombre"])

                st.caption(
                    contenedor["ubicacion"]
                )

                st.write(
                    f"Profundidad: "
                    f"{contenedor['profundidad']:.0f} cm"
                )

            st.divider()

            st.caption("Raspberry Pi Pico W")

            st.caption("MQTT · EMQX Cloud · SQLite")

            st.caption("Proyecto DS8 — 2026")

        return pagina, actualizar, limite


    # ======================================
    # ESTADO DE COMUNICACION
    # ======================================

    def mostrar_conectividad(self, lectura):

        # La comunicacion y la vigencia son indicadores independientes.
        activo = bool(self.datos.obtener_conectividad())
        ahora = pd.Timestamp.now(tz="America/Panama")

        if activo:
            st.success("🟢 Contenedor conectado — Recepción reciente de telemetría")
        else:
            st.error("🔴 Contenedor desconectado — Sin recepción normal reciente")

        segundos = self.datos.obtener_tiempo_sin_lecturas()
        if segundos is not None:
            st.caption(f"Tiempo desde la última recepción normal: {segundos:.1f} segundos")

        if lectura is None:
            st.info("No existen lecturas normales registradas.")
            return False, False

        fecha = lectura.get("timestamp")
        recepcion = lectura.get("timestamp_recepcion")
        sincronizada = bool(lectura.get("hora_sincronizada"))
        vigente = bool(activo and pd.notna(fecha) and
                       0 <= (ahora - fecha).total_seconds() <= 15)

        if pd.notna(fecha):
            origen = "dispositivo" if sincronizada else "recepción (sin hora original)"
            st.caption(f"Fecha de referencia: {fecha:%d/%m/%Y %H:%M:%S} — {origen} — Hora de Panamá")
            antiguedad = (ahora - fecha).total_seconds()
            st.caption(f"Antigüedad de la fecha de referencia: {antiguedad:.1f} segundos")

        if pd.notna(recepcion):
            st.caption(f"Recepción de la lectura mostrada: {recepcion:%d/%m/%Y %H:%M:%S}")

        if sincronizada and pd.notna(fecha) and pd.notna(recepcion):
            desfase = (recepcion - fecha).total_seconds()
            st.caption(f"Desfase entre medición y recepción: {desfase:.1f} segundos")

        if activo and not vigente:
            st.warning("🟡 Comunicación activa, pero la medición no es reciente. Verifique el desfase temporal.")
        elif not activo:
            st.caption("Se muestran los últimos datos normales almacenados.")
        elif not sincronizada:
            st.info("Recepción reciente; no se dispone de la hora original de la medición.")

        return activo, vigente


    def mostrar_resiliencia(self, estadisticas=None):

        if estadisticas is None:
            estadisticas = self.datos.obtener_estadisticas_recuperacion()

        st.subheader("Almacenamiento resiliente")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Lecturas normales", estadisticas["lecturas_normales"])
        c2.metric("Lecturas recuperadas", estadisticas["lecturas_recuperadas"])
        c3.metric("Proporción recuperada", f"{estadisticas['porcentaje_recuperadas']:.2f}%")
        c4.metric("Sin hora original", estadisticas["lecturas_sin_hora_original"])
        st.caption("Indicadores de toda la base de datos. La proporción recuperada no representa una tasa de éxito ni la cantidad pendiente en la Pico W.")


    # ======================================
    # MOSTRAR ESTADO DEL CONTENEDOR
    # ======================================

    def mostrar_estado(self, estado):

        clases = {
            "DISPONIBLE": "estado-disponible",
            "CASI LLENO": "estado-advertencia",
            "LLENO": "estado-lleno",
            "ERROR": "estado-error"
        }

        clase = clases.get(
            estado,
            "estado-error"
        )

        mensajes = {
            "DISPONIBLE": "🟢 Contenedor disponible",
            "CASI LLENO": "🟡 Contenedor casi lleno",
            "LLENO": "🔴 Contenedor lleno",
            "ERROR": "⚠️ Error de lectura"
        }

        mensaje = mensajes.get(
            estado,
            "Estado desconocido"
        )

        st.markdown(
            f'<div class="{clase}">'
            f'{mensaje}</div>',
            unsafe_allow_html=True
        )


    # ======================================
    # PAGINA DE MONITOREO
    # ======================================

    def monitoreo(self, limite):

        st.header("Monitoreo del contenedor")

        lectura = self.datos.obtener_ultima_lectura()

        activo, vigente = self.mostrar_conectividad(lectura)
        self.mostrar_resiliencia()

        if lectura is None:

            return

        estado = lectura["estado"]

        if not vigente:
            st.caption("Último estado registrado (no confirmado como actual)")
        self.mostrar_estado(estado)

        st.write("")

        # Indicadores principales.

        c1, c2, c3, c4 = st.columns(4)

        with c1:

            st.metric(
                "Nivel de llenado",
                self.formatear(
                    lectura["llenado"], "%"
                )
            )

        with c2:

            st.metric(
                "Temperatura",
                self.formatear(
                    lectura["temperatura"],
                    " °C",
                    1
                )
            )

        with c3:

            st.metric(
                "Humedad",
                self.formatear(
                    lectura["humedad"],
                    "%",
                    1
                )
            )

        with c4:

            st.metric(
                "Distancia",
                self.formatear(
                    lectura["distancia"],
                    " cm"
                )
            )

        st.write("")

        # Representaciones visuales.

        c1, c2 = st.columns(2)

        with c1:

            st.subheader("Nivel de ocupación")

            figura = self.componentes.indicador_llenado(
                lectura["llenado"],
                estado
            )

            st.plotly_chart(
                figura,
                use_container_width=True,
                key="monitor_indicador"
            )

        with c2:

            st.subheader("Contenedor inteligente")

            figura = self.componentes.contenedor_visual(
                lectura["llenado"],
                estado,
                bool(lectura["tapa_abierta"])
            )

            st.plotly_chart(
                figura,
                use_container_width=True,
                key="monitor_contenedor"
            )

        # Estado de sensores y actuadores.

        c1, c2, c3 = st.columns(3)

        with c1:

            st.metric(
                "Movimiento",
                "Detectado"
                if lectura["movimiento"]
                else "No detectado"
            )

        with c2:

            st.metric(
                "Estado de la tapa",
                "Abierta"
                if lectura["tapa_abierta"]
                else "Cerrada"
            )

        with c3:

            st.metric(
                "Estado del contenedor",
                estado
            )

        # Alertas solo con telemetria vigente.

        if not vigente:
            st.caption("Estado mostrado de carácter histórico; no se emiten alertas actuales.")

        elif estado == "LLENO":

            st.error(
                "El contenedor requiere recolección. "
                "La apertura está bloqueada por seguridad."
            )

        elif estado == "CASI LLENO":

            st.warning(
                "El contenedor se aproxima "
                "a su capacidad máxima."
            )

        elif estado == "ERROR":

            st.error(
                "Se detectó un error en la lectura "
                "del nivel de llenado."
            )

        # Historial reciente.

        st.divider()

        st.subheader("Comportamiento histórico del llenado")
        st.caption("Incluye lecturas normales y recuperadas.")

        historial = self.datos.obtener_lecturas(
            limite
        )

        st.plotly_chart(
            self.componentes.grafica_llenado(
                historial
            ),
            use_container_width=True,
            key="monitor_llenado"
        )

        c1, c2 = st.columns(2)

        with c1:

            st.subheader("Temperatura")

            st.plotly_chart(
                self.componentes.grafica_temperatura(
                    historial
                ),
                use_container_width=True,
                key="monitor_temperatura"
            )

        with c2:

            st.subheader("Humedad")

            st.plotly_chart(
                self.componentes.grafica_humedad(
                    historial
                ),
                use_container_width=True,
                key="monitor_humedad"
            )


    # ======================================
    # PAGINA DE ANALISIS HISTORICO
    # ======================================

    def analisis_historico(self, limite):

        st.header("Análisis histórico")

        estadisticas = (
            self.datos.obtener_estadisticas()
        )

        self.mostrar_resiliencia(estadisticas)

        filtro = st.selectbox(
            "Tipo de lectura",
            ["Todas", "Normales", "Recuperadas"],
            key="historico_tipo_lectura"
        )
        historial = self.datos.obtener_lecturas(limite, tipo=filtro.upper())
        st.caption(f"Gráficas y tabla: {len(historial)} lecturas ({filtro.lower()}). Los reportes mantienen todas las lecturas dentro del límite seleccionado.")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Total de lecturas",
            estadisticas["total_lecturas"]
        )

        c2.metric(
            "Total de eventos",
            estadisticas["total_eventos"]
        )

        c3.metric(
            "Llenado promedio",
            self.formatear(
                estadisticas["llenado_promedio"],
                "%"
            )
        )

        c4.metric(
            "Llenado máximo",
            self.formatear(
                estadisticas["llenado_maximo"],
                "%"
            )
        )

        st.caption(
            "Los indicadores generales consideran "
            "todos los registros de la base de datos."
        )

        if historial.empty:

            st.info(
                "No existen lecturas para el filtro seleccionado."
            )

            return

        st.divider()

        st.subheader("Estadísticas de sensores")

        tabla_estadisticas = pd.DataFrame([
            {
                "Variable": "Llenado (%)",
                "Mínimo": estadisticas["llenado_minimo"],
                "Promedio": estadisticas["llenado_promedio"],
                "Máximo": estadisticas["llenado_maximo"]
            },
            {
                "Variable": "Temperatura (°C)",
                "Mínimo": estadisticas["temperatura_minima"],
                "Promedio": estadisticas["temperatura_promedio"],
                "Máximo": estadisticas["temperatura_maxima"]
            },
            {
                "Variable": "Humedad (%)",
                "Mínimo": estadisticas["humedad_minima"],
                "Promedio": estadisticas["humedad_promedio"],
                "Máximo": estadisticas["humedad_maxima"]
            }
        ])

        st.dataframe(
            tabla_estadisticas.round(2),
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Historial de llenado")

        st.plotly_chart(
            self.componentes.grafica_llenado(
                historial
            ),
            use_container_width=True,
            key="historico_llenado"
        )

        c1, c2 = st.columns(2)

        with c1:

            st.subheader("Temperatura")

            st.plotly_chart(
                self.componentes.grafica_temperatura(
                    historial
                ),
                use_container_width=True,
                key="historico_temperatura"
            )

        with c2:

            st.subheader("Humedad")

            st.plotly_chart(
                self.componentes.grafica_humedad(
                    historial
                ),
                use_container_width=True,
                key="historico_humedad"
            )

        st.subheader("Distribución de estados")

        st.plotly_chart(
            self.componentes.grafica_estados(
                historial
            ),
            use_container_width=True,
            key="historico_estados"
        )

        st.caption(
            "Distribución basada en las lecturas "
            "seleccionadas, no en la duración de cada estado."
        )

        st.divider()

        st.subheader("Registro de lecturas")

        tabla = historial.sort_values(["timestamp", "id_lectura"], ascending=False).copy()
        tabla["timestamp_recepcion"] = tabla["timestamp_recepcion"].dt.strftime("%d/%m/%Y %H:%M:%S")

        tabla["timestamp"] = (
            tabla["timestamp"]
            .dt.strftime("%d/%m/%Y %H:%M:%S")
        )

        tabla["movimiento"] = (
            tabla["movimiento"].map({
                0: "No",
                1: "Sí"
            })
        )

        tabla["tapa_abierta"] = (
            tabla["tapa_abierta"].map({
                0: "Cerrada",
                1: "Abierta"
            })
        )

        tabla = tabla.rename(columns={
            "id_lectura": "ID",
            "distancia": "Distancia (cm)",
            "llenado": "Llenado (%)",
            "temperatura": "Temperatura (°C)",
            "humedad": "Humedad (%)",
            "movimiento": "Movimiento",
            "estado": "Estado",
            "tapa_abierta": "Tapa",
            "timestamp": "Fecha de referencia",
            "timestamp_recepcion": "Fecha de recepción",
            "tipo_lectura": "Tipo de lectura",
            "origen_timestamp": "Origen de fecha"
        })

        tabla = tabla.drop(
            columns=["id_contenedor"],
            errors="ignore"
        )

        tabla = tabla[[
            "ID", "Tipo de lectura", "Fecha de referencia",
            "Fecha de recepción", "Origen de fecha", "Estado",
            "Distancia (cm)", "Llenado (%)", "Temperatura (°C)",
            "Humedad (%)", "Movimiento", "Tapa"
        ]]
        st.caption("Hora de Panamá. Cuando no existe hora original, la fecha de referencia corresponde a la recepción.")

        st.dataframe(
            tabla,
            use_container_width=True,
            hide_index=True
        )

        self.mostrar_exportaciones(
            seccion="historico",
            limite=limite
        )


    # ======================================
    # PAGINA DE EVENTOS Y ALERTAS
    # ======================================

    def eventos_alertas(self, limite):

        st.header("Eventos y alertas")

        eventos = self.datos.obtener_eventos(
            1000
        )

        if eventos.empty:

            st.info(
                "No existen eventos registrados."
            )

            return

        alertas = eventos[
            eventos["tipo_evento"] == "ALERTA"
        ]

        movimientos = eventos[
            eventos["tipo_evento"] == "MOVIMIENTO"
        ]

        tapas = eventos[
            eventos["tipo_evento"] == "TAPA"
        ]

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Eventos consultados",
            len(eventos)
        )

        c2.metric(
            "Alertas",
            len(alertas)
        )

        c3.metric(
            "Movimientos",
            len(movimientos)
        )

        c4.metric(
            "Eventos de tapa",
            len(tapas)
        )

        st.divider()

        tipos = sorted(
            eventos["tipo_evento"]
            .dropna()
            .unique()
            .tolist()
        )

        filtro = st.selectbox(
            "Filtrar por tipo de evento",
            ["Todos"] + tipos
        )

        if filtro != "Todos":

            eventos = eventos[
                eventos["tipo_evento"] == filtro
            ]

        tabla = eventos.copy()

        tabla["timestamp"] = (
            tabla["timestamp"]
            .dt.strftime("%d/%m/%Y %H:%M:%S")
        )

        tabla = tabla.rename(columns={
            "id_evento": "ID",
            "tipo_evento": "Tipo",
            "descripcion": "Descripción",
            "comando": "Comando",
            "resultado": "Resultado",
            "timestamp": "Fecha y hora"
        })

        tabla = tabla.drop(
            columns=["id_contenedor"],
            errors="ignore"
        )

        st.dataframe(
            tabla,
            use_container_width=True,
            hide_index=True
        )

        self.mostrar_exportaciones(
            seccion="eventos",
            limite=limite
        )

        st.divider()

        st.subheader("Alertas recientes")

        if alertas.empty:

            st.success(
                "No existen alertas en los eventos consultados."
            )

        else:

            for _, alerta in alertas.head(5).iterrows():

                fecha = alerta["timestamp"].strftime(
                    "%d/%m/%Y %H:%M:%S"
                )

                mensaje = (
                    f"{fecha} — "
                    f"{alerta['descripcion']}"
                )

                if alerta["descripcion"].endswith(
                    "-> LLENO"
                ):

                    st.error(mensaje)

                else:

                    st.warning(mensaje)


    # ======================================
    # EJECUTAR COMANDO REMOTO
    # ======================================

    def ejecutar_comando(self, comando):

        with st.spinner(
            "Enviando comando mediante MQTT..."
        ):

            resultado = self.mqtt.enviar_comando(
                comando
            )

        st.session_state["resultado_comando"] = (
            resultado
        )


    # ======================================
    # PAGINA DE CONTROL REMOTO
    # ======================================

    def control_remoto(self):

        st.header("Control remoto")

        lectura = self.datos.obtener_ultima_lectura()

        activo, vigente = self.mostrar_conectividad(
            lectura
        )

        if lectura is None:

            return

        estado = lectura["estado"]

        if not vigente:
            st.caption("Último estado registrado (no confirmado como actual)")
        self.mostrar_estado(estado)

        st.write("")

        c1, c2 = st.columns(2)

        with c1:

            st.plotly_chart(
                self.componentes.contenedor_visual(
                    lectura["llenado"],
                    estado,
                    bool(lectura["tapa_abierta"])
                ),
                use_container_width=True,
                key="control_contenedor"
            )

        with c2:

            st.subheader("Acciones disponibles")

            if activo and not vigente:
                st.caption("Comunicación reciente con medición antigua. La Pico W aplica sus propias reglas de seguridad al ejecutar comandos.")

            st.metric(
                "Nivel de llenado",
                self.formatear(
                    lectura["llenado"],
                    "%"
                )
            )

            st.metric(
                "Estado de la tapa",
                "Abierta"
                if lectura["tapa_abierta"]
                else "Cerrada"
            )

            if st.button(
                "🔓 Abrir tapa",
                type="primary",
                use_container_width=True,
                disabled=not activo
            ):

                self.ejecutar_comando("abrir")

            if st.button(
                "🔒 Cerrar tapa",
                use_container_width=True,
                disabled=not activo
            ):

                self.ejecutar_comando("cerrar")

            if st.button(
                "🔄 Consultar estado",
                use_container_width=True
            ):

                self.ejecutar_comando("estado")

        if activo and estado in ("LLENO", "ERROR"):

            st.warning(
                "La lógica de seguridad de la Pico W "
                "puede rechazar los comandos de apertura."
            )

        resultado = st.session_state.get(
            "resultado_comando"
        )

        if resultado:

            if resultado.get("exito"):

                st.success(
                    resultado["mensaje"]
                )

                st.caption(
                    "Publicación completada. "
                    "Verifique la respuesta del contenedor "
                    "en el historial de comandos."
                )

            else:

                st.error(
                    resultado["mensaje"]
                )

        st.divider()

        st.subheader("Historial de comandos remotos")

        comandos = self.datos.obtener_comandos(
            50
        )

        if comandos.empty:

            st.info(
                "No existen respuestas registradas."
            )

        else:

            ultimo = comandos.iloc[0]

            st.caption(
                "Última respuesta registrada "
                "en la base de datos:"
            )

            respuesta = (
                f"Comando: {ultimo['comando']} | "
                f"Resultado: {ultimo['resultado']}"
            )

            if "RECHAZADO" in str(
                ultimo["resultado"]
            ).upper():

                st.error(respuesta)

            else:

                st.info(respuesta)

            tabla = comandos.copy()

            tabla["timestamp"] = (
                tabla["timestamp"]
                .dt.strftime("%d/%m/%Y %H:%M:%S")
            )

            tabla = tabla[
                [
                    "id_evento",
                    "timestamp",
                    "comando",
                    "resultado"
                ]
            ]

            tabla = tabla.rename(columns={
                "id_evento": "ID",
                "timestamp": "Fecha y hora",
                "comando": "Comando",
                "resultado": "Resultado"
            })

            st.dataframe(
                tabla,
                use_container_width=True,
                hide_index=True
            )


    # ======================================
    # EXPORTACION DE REPORTES
    # ======================================

    def mostrar_exportaciones(self, seccion, limite=100):

        st.divider()

        st.subheader("Exportar información")

        st.caption(
            "Genere reportes profesionales con los "
            "datos almacenados en el sistema."
        )

        clave_excel = f"{seccion}_archivo_excel"
        clave_pdf = f"{seccion}_archivo_pdf"

        c1, c2 = st.columns(2)

        # ==================================
        # REPORTE EXCEL
        # ==================================

        with c1:

            with st.container(border=True):

                st.markdown("### 📊 Reporte Excel")

                st.write(
                    "Archivo editable con información "
                    "del contenedor, estadísticas, "
                    "lecturas, eventos y comandos."
                )

                st.caption(
                    "Formato: .xlsx | 5 hojas de cálculo"
                )

                if st.button(
                    "Generar Excel",
                    key=f"{seccion}_generar_excel",
                    use_container_width=True,
                    type="primary"
                ):

                    try:

                        with st.spinner(
                            "Generando reporte Excel..."
                        ):

                            st.session_state[clave_excel] = (
                                self.exportador.generar_excel(
                                    limite_lecturas=limite,
                                    limite_eventos=1000
                                )
                            )

                        st.success(
                            "Reporte generado correctamente."
                        )

                    except Exception as error:

                        st.session_state.pop(
                            clave_excel, None
                        )

                        st.error(
                            f"Error al generar Excel: {error}"
                        )

                if clave_excel in st.session_state:

                    st.download_button(
                        label="📥 Descargar Excel",
                        data=st.session_state[clave_excel],
                        file_name=(
                            "SmartWasteManagement_Datos.xlsx"
                        ),
                        mime=(
                            "application/vnd.openxmlformats-"
                            "officedocument.spreadsheetml.sheet"
                        ),
                        key=f"{seccion}_descargar_excel",
                        use_container_width=True,
                        on_click="ignore"
                    )

        # ==================================
        # INFORME PDF
        # ==================================

        with c2:

            with st.container(border=True):

                st.markdown("### 📄 Informe PDF")

                st.write(
                    "Informe profesional con el estado "
                    "del contenedor, estadísticas, "
                    "gráficas y alertas recientes."
                )

                st.caption(
                    "Formato: .pdf | Informe de monitoreo"
                )

                if st.button(
                    "Generar PDF",
                    key=f"{seccion}_generar_pdf",
                    use_container_width=True,
                    type="primary"
                ):

                    try:

                        with st.spinner(
                            "Generando informe PDF..."
                        ):

                            st.session_state[clave_pdf] = (
                                self.exportador.generar_pdf(
                                    limite_lecturas=limite
                                )
                            )

                        st.success(
                            "Informe generado correctamente."
                        )

                    except Exception as error:

                        st.session_state.pop(
                            clave_pdf, None
                        )

                        st.error(
                            f"Error al generar PDF: {error}"
                        )

                if clave_pdf in st.session_state:

                    st.download_button(
                        label="📥 Descargar PDF",
                        data=st.session_state[clave_pdf],
                        file_name=(
                            "SmartWasteManagement_Reporte.pdf"
                        ),
                        mime="application/pdf",
                        key=f"{seccion}_descargar_pdf",
                        use_container_width=True,
                        on_click="ignore"
                    )

        st.caption(
            "Las estadísticas generales consideran toda "
            "la base de datos. El historial de lecturas "
            "utiliza el límite seleccionado. Los archivos "
            "contienen los datos disponibles al momento "
            "de su generación. Genere nuevamente el "
            "reporte para actualizar su contenido."
        )


    # ======================================
    # PIE DE PAGINA
    # ======================================

    def pie_pagina(self):

        st.markdown(
            """
            <div class="swm-footer">
                Smart Waste Management © 2026
                <br>
                Sistema IoT de gestión inteligente de residuos
                <br>
                Universidad Tecnológica de Panamá
            </div>
            """,
            unsafe_allow_html=True
        )


    # ======================================
    # EJECUTAR DASHBOARD
    # ======================================

    def ejecutar(self):

        self.encabezado()

        pagina, actualizar, limite = (
            self.menu_lateral()
        )

        intervalo = "3s" if actualizar else None

        @st.fragment(run_every=intervalo)
        def contenido():

            if pagina == "Monitoreo":

                self.monitoreo(limite)

            elif pagina == "Análisis histórico":

                self.analisis_historico(limite)

            elif pagina == "Eventos y alertas":

                self.eventos_alertas(limite)

            elif pagina == "Control remoto":

                self.control_remoto()

        contenido()

        self.pie_pagina()


# ==========================================
# EJECUCION DEL DASHBOARD
# ==========================================

if __name__ == "__main__":

    dashboard = Dashboard()

    dashboard.ejecutar()
