
# ==========================================
# SMART WASTE MANAGEMENT
# COMPONENTES VISUALES DEL DASHBOARD
# ==========================================

# Genera indicadores, graficas y componentes
# visuales reutilizables para el monitoreo.

import math

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px


# ==========================================
# COLORES DEL SISTEMA
# ==========================================

COLOR_VERDE = "#16A34A"
COLOR_AMARILLO = "#EAB308"
COLOR_ROJO = "#DC2626"
COLOR_AZUL = "#2563EB"
COLOR_NARANJA = "#EA580C"
COLOR_GRIS = "#64748B"


# ==========================================
# CLASE COMPONENTES VISUALES
# ==========================================

class Components:

    # ======================================
    # OBTENER COLOR SEGUN ESTADO
    # ======================================

    @staticmethod
    def obtener_color(estado):

        colores = {
            "DISPONIBLE": COLOR_VERDE,
            "CASI LLENO": COLOR_AMARILLO,
            "LLENO": COLOR_ROJO,
            "ERROR": COLOR_GRIS
        }

        return colores.get(estado, COLOR_GRIS)


    # ======================================
    # INDICADOR DE LLENADO
    # ======================================

    @staticmethod
    def indicador_llenado(llenado, estado):

        sin_datos = llenado is None or pd.isna(llenado)

        valor = 0 if sin_datos else float(llenado)

        color = Components.obtener_color(estado)

        figura = go.Figure(
            go.Indicator(
                mode="gauge" if sin_datos else "gauge+number",

                value=valor,

                number={
                    "suffix": "%",
                    "valueformat": ".2f",
                    "font": {"size": 42}
                },

                title={
                    "text": (
                        "SIN LECTURA" if sin_datos else estado
                    ),
                    "font": {
                        "size": 20,
                        "color": color
                    }
                },

                gauge={
                    "axis": {
                        "range": [0, 100],
                        "tickwidth": 1
                    },

                    "bar": {
                        "color": color,
                        "thickness": 0.35
                    },

                    "bgcolor": "white",

                    "borderwidth": 0,

                    "steps": [
                        {
                            "range": [0, 70],
                            "color": "#DCFCE7"
                        },
                        {
                            "range": [70, 90],
                            "color": "#FEF3C7"
                        },
                        {
                            "range": [90, 100],
                            "color": "#FEE2E2"
                        }
                    ],

                    "threshold": {
                        "line": {
                            "color": COLOR_ROJO,
                            "width": 3
                        },
                        "thickness": 0.8,
                        "value": 90
                    }
                }
            )
        )

        figura.update_layout(
            height=280,
            margin=dict(l=25, r=25, t=60, b=15),
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#334155")
        )

        return figura


    # ======================================
    # REPRESENTACION DEL CONTENEDOR
    # ======================================

    @staticmethod
    def contenedor_visual(
        llenado,
        estado,
        tapa_abierta
    ):

        sin_datos = llenado is None or pd.isna(llenado)

        valor = 0 if sin_datos else float(llenado)

        valor = max(0, min(100, valor))

        color = Components.obtener_color(estado)

        altura = valor * 0.92

        figura = go.Figure()

        # Cuerpo del contenedor.

        figura.add_shape(
            type="rect",
            x0=30,
            y0=10,
            x1=90,
            y1=110,
            fillcolor="#E2E8F0",
            line=dict(
                color="#475569",
                width=3
            )
        )

        # Nivel de residuos.

        figura.add_shape(
            type="rect",
            x0=34,
            y0=14,
            x1=86,
            y1=14 + altura,
            fillcolor=color,
            opacity=0.85,
            line=dict(width=0)
        )

        # Representacion de la tapa.

        if tapa_abierta:

            angulo = math.radians(35)

            x_final = 24 + 72 * math.cos(angulo)
            y_final = 112 + 72 * math.sin(angulo)

            figura.add_shape(
                type="line",
                x0=24,
                y0=112,
                x1=x_final,
                y1=y_final,
                line=dict(
                    color="#334155",
                    width=12
                )
            )

        else:

            figura.add_shape(
                type="rect",
                x0=24,
                y0=110,
                x1=96,
                y1=119,
                fillcolor="#334155",
                line=dict(width=0)
            )

        # Ruedas.

        for posicion in (40, 80):

            figura.add_shape(
                type="circle",
                x0=posicion - 5,
                y0=0,
                x1=posicion + 5,
                y1=10,
                fillcolor="#334155",
                line=dict(width=0)
            )

        # Porcentaje de llenado.

        figura.add_annotation(
            x=60,
            y=60,
            text=(
                "Sin lectura"
                if sin_datos
                else f"<b>{valor:.2f}%</b>"
            ),
            showarrow=False,
            font=dict(
                size=24,
                color="#1E293B"
            )
        )

        # Estado de la tapa.

        figura.add_annotation(
            x=60,
            y=-12,
            text=(
                "TAPA ABIERTA"
                if tapa_abierta
                else "TAPA CERRADA"
            ),
            showarrow=False,
            font=dict(
                size=14,
                color=COLOR_GRIS
            )
        )

        figura.update_xaxes(
            visible=False,
            range=[0, 120],
            fixedrange=True
        )

        figura.update_yaxes(
            visible=False,
            range=[-25, 165],
            fixedrange=True,
            scaleanchor="x",
            scaleratio=1
        )

        figura.update_layout(
            height=320,
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False
        )

        return figura


    # ======================================
    # GRAFICA HISTORICA DE LLENADO
    # ======================================

    @staticmethod
    def grafica_llenado(datos):

        figura = go.Figure()

        if not datos.empty:

            figura.add_trace(
                go.Scatter(
                    x=datos["timestamp"],
                    y=datos["llenado"],
                    mode="lines+markers",
                    name="Llenado",
                    line=dict(
                        color=COLOR_VERDE,
                        width=3
                    ),
                    marker=dict(size=4),
                    fill="tozeroy",
                    fillcolor="rgba(22,163,74,0.12)",
                    hovertemplate=(
                        "%{x}<br>"
                        "Llenado: %{y:.2f}%"
                        "<extra></extra>"
                    )
                )
            )

        # Umbral de advertencia.

        figura.add_hline(
            y=70,
            line_dash="dash",
            line_color=COLOR_AMARILLO,
            annotation_text="Casi lleno (70%)"
        )

        # Umbral critico.

        figura.add_hline(
            y=90,
            line_dash="dash",
            line_color=COLOR_ROJO,
            annotation_text="Lleno (90%)"
        )

        figura.update_layout(
            height=350,
            template="plotly_white",
            margin=dict(l=20, r=20, t=25, b=20),
            xaxis_title="Fecha y hora",
            yaxis_title="Llenado (%)",
            yaxis=dict(range=[0, 105]),
            hovermode="x unified"
        )

        return figura


    # ======================================
    # GRAFICA DE TEMPERATURA
    # ======================================

    @staticmethod
    def grafica_temperatura(datos):

        figura = go.Figure()

        if not datos.empty:

            figura.add_trace(
                go.Scatter(
                    x=datos["timestamp"],
                    y=datos["temperatura"],
                    mode="lines+markers",
                    name="Temperatura",
                    line=dict(
                        color=COLOR_NARANJA,
                        width=3
                    ),
                    marker=dict(size=4),
                    hovertemplate=(
                        "%{x}<br>"
                        "Temperatura: %{y:.2f} °C"
                        "<extra></extra>"
                    )
                )
            )

        figura.update_layout(
            height=300,
            template="plotly_white",
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis_title="Fecha y hora",
            yaxis_title="Temperatura (°C)"
        )

        return figura


    # ======================================
    # GRAFICA DE HUMEDAD
    # ======================================

    @staticmethod
    def grafica_humedad(datos):

        figura = go.Figure()

        if not datos.empty:

            figura.add_trace(
                go.Scatter(
                    x=datos["timestamp"],
                    y=datos["humedad"],
                    mode="lines+markers",
                    name="Humedad",
                    line=dict(
                        color=COLOR_AZUL,
                        width=3
                    ),
                    marker=dict(size=4),
                    fill="tozeroy",
                    fillcolor="rgba(37,99,235,0.12)",
                    hovertemplate=(
                        "%{x}<br>"
                        "Humedad: %{y:.2f}%"
                        "<extra></extra>"
                    )
                )
            )

        figura.update_layout(
            height=300,
            template="plotly_white",
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis_title="Fecha y hora",
            yaxis_title="Humedad (%)",
            yaxis=dict(range=[0, 100])
        )

        return figura


    # ======================================
    # DISTRIBUCION DE ESTADOS
    # ======================================

    @staticmethod
    def grafica_estados(datos):

        if datos.empty:

            return go.Figure()

        resumen = (
            datos["estado"]
            .value_counts()
            .rename_axis("estado")
            .reset_index(name="cantidad")
        )

        figura = px.pie(
            resumen,
            names="estado",
            values="cantidad",
            hole=0.65,
            color="estado",
            color_discrete_map={
                "DISPONIBLE": COLOR_VERDE,
                "CASI LLENO": COLOR_AMARILLO,
                "LLENO": COLOR_ROJO,
                "ERROR": COLOR_GRIS
            }
        )

        figura.update_traces(
            textposition="inside",
            textinfo="percent"
        )

        figura.update_layout(
            height=300,
            margin=dict(l=10, r=10, t=20, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            legend=dict(
                orientation="h",
                y=-0.15,
                x=0.5,
                xanchor="center"
            )
        )

        return figura
