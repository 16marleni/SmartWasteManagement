
# ==========================================
# SMART WASTE MANAGEMENT
# SERVICIO DE DATOS DEL DASHBOARD
# ==========================================

# Gestiona las consultas a la base de datos
# y prepara la informacion para el dashboard.
#
# Incluye soporte para telemetria resiliente,
# lecturas recuperadas, timestamps originales,
# conectividad y desfase temporal.

import sys
from pathlib import Path

import pandas as pd


# ==========================================
# ACCESO AL BACKEND
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

BACKEND_DIR = BASE_DIR / "backend"

sys.path.insert(0, str(BACKEND_DIR))

from database import Database


# ==========================================
# CLASE SERVICIO DE DATOS
# ==========================================

class DataService:

    def __init__(self):

        self.bd = Database()


    # ======================================
    # CONVERTIR FECHAS A HORA DE PANAMA
    # ======================================

    def convertir_fechas(self, datos):

        columnas_fechas = (
            "timestamp",
            "timestamp_recepcion"
        )

        if not datos.empty:

            for columna in columnas_fechas:

                if columna in datos.columns:

                    datos[columna] = (
                        pd.to_datetime(
                            datos[columna],
                            utc=True,
                            errors="coerce"
                        )
                        .dt.tz_convert("America/Panama")
                    )

        return datos


    # ======================================
    # CONVERTIR FECHAS DE UNA LECTURA
    # ======================================

    def convertir_fecha_lectura(self, lectura):

        columnas_fechas = (
            "timestamp",
            "timestamp_recepcion"
        )

        for columna in columnas_fechas:

            if columna in lectura:

                lectura[columna] = (
                    pd.to_datetime(
                        lectura[columna],
                        utc=True,
                        errors="coerce"
                    )
                )

                if pd.notna(lectura[columna]):

                    lectura[columna] = (
                        lectura[columna]
                        .tz_convert("America/Panama")
                    )

        return lectura


    # ======================================
    # OBTENER ULTIMA LECTURA ACTUAL
    # ======================================

    def obtener_ultima_lectura(self):

        # Las lecturas recuperadas pertenecen
        # al historial y no deben reemplazar
        # el estado actual del contenedor.

        consulta = """
            SELECT *
            FROM lecturas
            WHERE recuperada = 0

            ORDER BY timestamp DESC,
                     id_lectura DESC

            LIMIT 1
        """

        with self.bd.conectar() as conexion:

            resultado = conexion.execute(
                consulta
            ).fetchone()

        if resultado is None:

            return None

        lectura = dict(resultado)

        return self.convertir_fecha_lectura(
            lectura
        )


    # ======================================
    # OBTENER ULTIMA RECEPCION NORMAL
    # ======================================

    def obtener_ultima_recepcion(self):

        # Obtener la ultima recepcion de
        # telemetria no marcada como recuperada.

        consulta = """
            SELECT *
            FROM lecturas

            WHERE recuperada = 0
            AND timestamp_recepcion IS NOT NULL

            ORDER BY timestamp_recepcion DESC,
                     id_lectura DESC

            LIMIT 1
        """

        with self.bd.conectar() as conexion:

            resultado = conexion.execute(
                consulta
            ).fetchone()

        if resultado is None:

            return None

        lectura = dict(resultado)

        return self.convertir_fecha_lectura(
            lectura
        )


    # ======================================
    # OBTENER HISTORIAL DE LECTURAS
    # ======================================

    def obtener_lecturas(
        self,
        limite=100,
        tipo="TODAS"
    ):

        # Permite consultar:
        #
        # TODAS
        # NORMALES
        # RECUPERADAS

        tipo = tipo.upper()

        if tipo not in (
            "TODAS",
            "NORMALES",
            "RECUPERADAS"
        ):

            raise ValueError(
                "Tipo de lectura invalido"
            )

        consulta = """
            SELECT *
            FROM lecturas
        """

        if tipo == "NORMALES":

            consulta += """
                WHERE recuperada = 0
            """

        elif tipo == "RECUPERADAS":

            consulta += """
                WHERE recuperada = 1
            """

        consulta += """
            ORDER BY timestamp DESC,
                     id_lectura DESC
            LIMIT ?
        """

        with self.bd.conectar() as conexion:

            resultados = conexion.execute(
                consulta,
                (limite,)
            ).fetchall()

            datos = pd.DataFrame(
                [dict(fila) for fila in resultados]
            )

        datos = self.convertir_fechas(datos)

        if not datos.empty:

            datos = datos.sort_values(
                ["timestamp", "id_lectura"]
            )

            datos["tipo_lectura"] = (
                datos["recuperada"].map({
                    0: "NORMAL",
                    1: "RECUPERADA"
                })
            )

            datos["origen_timestamp"] = (
                datos["hora_sincronizada"].map({
                    0: "RECEPCION",
                    1: "DISPOSITIVO"
                })
            )

        return datos


    # ======================================
    # OBTENER LECTURAS RECUPERADAS
    # ======================================

    def obtener_lecturas_recuperadas(
        self,
        limite=100
    ):

        return self.obtener_lecturas(
            limite=limite,
            tipo="RECUPERADAS"
        )


    # ======================================
    # OBTENER HISTORIAL DE EVENTOS
    # ======================================

    def obtener_eventos(self, limite=20):

        eventos = self.bd.consultar_eventos(
            limite
        )

        datos = pd.DataFrame(eventos)

        return self.convertir_fechas(datos)


    # ======================================
    # OBTENER ESTADISTICAS GENERALES
    # ======================================

    def obtener_estadisticas(self):

        consulta = """
            SELECT

                COUNT(*) AS total_lecturas,

                AVG(llenado) AS llenado_promedio,
                MIN(llenado) AS llenado_minimo,
                MAX(llenado) AS llenado_maximo,

                AVG(temperatura) AS temperatura_promedio,
                MIN(temperatura) AS temperatura_minima,
                MAX(temperatura) AS temperatura_maxima,

                AVG(humedad) AS humedad_promedio,
                MIN(humedad) AS humedad_minima,
                MAX(humedad) AS humedad_maxima,

                COALESCE(
                    SUM(
                        CASE
                            WHEN recuperada = 1
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS lecturas_recuperadas,

                COALESCE(
                    SUM(
                        CASE
                            WHEN recuperada = 0
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS lecturas_normales,

                COALESCE(
                    SUM(
                        CASE
                            WHEN hora_sincronizada = 0
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS lecturas_sin_hora_original,

                COALESCE(
                    SUM(
                        CASE
                            WHEN hora_sincronizada = 1
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS lecturas_con_hora_original

            FROM lecturas
        """

        with self.bd.conectar() as conexion:

            resultado = conexion.execute(
                consulta
            ).fetchone()

            estadisticas = dict(resultado)

            estadisticas["total_eventos"] = (
                conexion.execute(
                    "SELECT COUNT(*) FROM eventos"
                ).fetchone()[0]
            )

        total = estadisticas["total_lecturas"]

        recuperadas = (
            estadisticas["lecturas_recuperadas"]
        )

        estadisticas["porcentaje_recuperadas"] = (
            round(
                recuperadas / total * 100,
                2
            )
            if total > 0
            else 0.0
        )

        return estadisticas


    # ======================================
    # ESTADISTICAS DE RECUPERACION
    # ======================================

    def obtener_estadisticas_recuperacion(self):

        estadisticas = (
            self.bd.obtener_estadisticas_recuperacion()
        )

        total = estadisticas["total_lecturas"]

        recuperadas = (
            estadisticas["lecturas_recuperadas"]
        )

        estadisticas["porcentaje_recuperadas"] = (
            round(
                recuperadas / total * 100,
                2
            )
            if total > 0
            else 0.0
        )

        return estadisticas


    # ======================================
    # OBTENER INFORMACION DEL CONTENEDOR
    # ======================================

    def obtener_contenedor(
        self,
        id_contenedor=1
    ):

        consulta = """
            SELECT *
            FROM contenedores
            WHERE id_contenedor = ?
        """

        with self.bd.conectar() as conexion:

            resultado = conexion.execute(
                consulta,
                (id_contenedor,)
            ).fetchone()

        if resultado is None:

            return None

        return dict(resultado)


    # ======================================
    # OBTENER HISTORIAL DE COMANDOS
    # ======================================

    def obtener_comandos(self, limite=20):

        consulta = """
            SELECT *
            FROM eventos

            WHERE tipo_evento IN (
                'COMANDO_REMOTO',
                'CONSULTA'
            )

            ORDER BY id_evento DESC

            LIMIT ?
        """

        with self.bd.conectar() as conexion:

            resultados = conexion.execute(
                consulta,
                (limite,)
            ).fetchall()

            datos = pd.DataFrame(
                [dict(fila) for fila in resultados]
            )

        return self.convertir_fechas(datos)


    # ======================================
    # OBTENER TIEMPO DESDE ULTIMA RECEPCION
    # ======================================

    def obtener_tiempo_sin_lecturas(self):

        lectura = self.obtener_ultima_recepcion()

        if lectura is None:

            return None

        timestamp_recepcion = lectura.get(
            "timestamp_recepcion"
        )

        if pd.isna(timestamp_recepcion):

            return None

        ahora = pd.Timestamp.now(
            tz="America/Panama"
        )

        diferencia = (
            ahora - timestamp_recepcion
        ).total_seconds()

        return diferencia


    # ======================================
    # VERIFICAR ACTIVIDAD DEL CONTENEDOR
    # ======================================

    def obtener_conectividad(self):

        # La conectividad se determina mediante
        # la recepcion reciente de lecturas normales.
        #
        # Las lecturas recuperadas no se consideran
        # evidencia de actividad actual.
        #
        # El desfase temporal se verifica por
        # separado para evitar falsas desconexiones.

        segundos = self.obtener_tiempo_sin_lecturas()

        if segundos is None:

            return False

        return 0 <= segundos <= 15


    # ======================================
    # OBTENER DESFASE TEMPORAL
    # ======================================

    def obtener_desfase_temporal(self, lectura=None):

        # Diferencia entre la hora original
        # del dispositivo y la recepcion
        # de la lectura en el backend.
        #
        # Solo se calcula cuando existe
        # un timestamp original sincronizado.

        if lectura is None:

            lectura = self.obtener_ultima_recepcion()

        if lectura is None:

            return None

        if lectura.get("hora_sincronizada") != 1:

            return None

        timestamp = lectura.get("timestamp")

        recepcion = lectura.get(
            "timestamp_recepcion"
        )

        if pd.isna(timestamp) or pd.isna(recepcion):

            return None

        diferencia = (
            recepcion - timestamp
        ).total_seconds()

        return diferencia


    # ======================================
    # OBTENER ANTIGUEDAD DE LA MEDICION
    # ======================================

    def obtener_antiguedad_medicion(self, lectura=None):

        # Determina el tiempo transcurrido
        # desde la fecha de referencia
        # de la medicion almacenada.

        if lectura is None:

            lectura = self.obtener_ultima_lectura()

        if lectura is None:

            return None

        timestamp = lectura.get("timestamp")

        if pd.isna(timestamp):

            return None

        ahora = pd.Timestamp.now(
            tz="America/Panama"
        )

        diferencia = (
            ahora - timestamp
        ).total_seconds()

        return diferencia


    # ======================================
    # VERIFICAR VIGENCIA DE LA MEDICION
    # ======================================

    def obtener_vigencia_medicion(self, lectura=None):

        # La vigencia de una medicion se verifica
        # independientemente de la conectividad.
        #
        # Una lectura recuperada no debe
        # interpretarse como una medicion actual.

        if lectura is None:

            lectura = self.obtener_ultima_lectura()

        if lectura is None:

            return False

        if lectura.get("recuperada") == 1:

            return False

        antiguedad = (
            self.obtener_antiguedad_medicion(lectura)
        )

        if antiguedad is None:

            return False

        return 0 <= antiguedad <= 15


# ==========================================
# PRUEBA INDEPENDIENTE DEL MODULO
# ==========================================

if __name__ == "__main__":

    servicio = DataService()

    print("\n========================================")
    print("        SMART WASTE MANAGEMENT")
    print("         SERVICIO DE DATOS")
    print("========================================")


    # ======================================
    # INFORMACION DEL CONTENEDOR
    # ======================================

    print("\n[CONTENEDOR]")

    print(servicio.obtener_contenedor())


    # ======================================
    # ULTIMA LECTURA ACTUAL
    # ======================================

    print("\n[ULTIMA LECTURA ACTUAL]")

    lectura = servicio.obtener_ultima_lectura()

    print(lectura)

    if lectura is not None:

        assert lectura["recuperada"] == 0

        print(
            "[OK] Lectura actual no recuperada"
        )


    # ======================================
    # ULTIMA RECEPCION NORMAL
    # ======================================

    print("\n[ULTIMA RECEPCION NORMAL]")

    print(servicio.obtener_ultima_recepcion())


    # ======================================
    # ESTADISTICAS GENERALES
    # ======================================

    print("\n[ESTADISTICAS GENERALES]")

    estadisticas = (
        servicio.obtener_estadisticas()
    )

    for nombre, valor in estadisticas.items():

        print(nombre, ":", valor)


    # ======================================
    # HISTORIAL DE LECTURAS
    # ======================================

    print("\n[HISTORIAL DE LECTURAS]")

    historial = servicio.obtener_lecturas(5)

    columnas = [
        "id_lectura",
        "tipo_lectura",
        "estado",
        "timestamp",
        "timestamp_recepcion",
        "origen_timestamp"
    ]

    if not historial.empty:

        print(
            historial[columnas].to_string(
                index=False
            )
        )

    else:

        print("No existen lecturas")


    # ======================================
    # LECTURAS RECUPERADAS
    # ======================================

    print("\n[LECTURAS RECUPERADAS]")

    recuperadas = (
        servicio.obtener_lecturas_recuperadas(5)
    )

    if not recuperadas.empty:

        assert recuperadas["recuperada"].eq(1).all()

        print(
            recuperadas[columnas].to_string(
                index=False
            )
        )

        print(
            "[OK] Filtro de recuperacion correcto"
        )

    else:

        print("No existen lecturas recuperadas")


    # ======================================
    # ESTADISTICAS DE RECUPERACION
    # ======================================

    print("\n[ESTADISTICAS DE RECUPERACION]")

    estadisticas_recuperacion = (
        servicio.obtener_estadisticas_recuperacion()
    )

    for nombre, valor in estadisticas_recuperacion.items():

        print(nombre, ":", valor)


    # ======================================
    # EVENTOS
    # ======================================

    print("\n[EVENTOS]")

    print(servicio.obtener_eventos(5))


    # ======================================
    # COMANDOS
    # ======================================

    print("\n[COMANDOS]")

    print(servicio.obtener_comandos(5))


    # ======================================
    # TIEMPO SIN LECTURAS
    # ======================================

    print("\n[TIEMPO SIN LECTURAS]")

    segundos = (
        servicio.obtener_tiempo_sin_lecturas()
    )

    if segundos is not None:

        print(
            round(segundos, 2),
            "segundos"
        )

    else:

        print("Sin informacion disponible")


    # ======================================
    # ACTIVIDAD RECIENTE
    # ======================================

    print("\n[ACTIVIDAD RECIENTE]")

    conectado = servicio.obtener_conectividad()

    print(
        "CONECTADO"
        if conectado
        else "SIN CONEXION"
    )


    # ======================================
    # DESFASE TEMPORAL
    # ======================================

    print("\n[DESFASE TEMPORAL]")

    desfase = servicio.obtener_desfase_temporal()

    if desfase is not None:

        print(
            round(desfase, 2),
            "segundos"
        )

    else:

        print("Sin timestamp original disponible")


    # ======================================
    # ANTIGUEDAD DE LA MEDICION
    # ======================================

    print("\n[ANTIGUEDAD DE LA MEDICION]")

    antiguedad = (
        servicio.obtener_antiguedad_medicion()
    )

    if antiguedad is not None:

        print(
            round(antiguedad, 2),
            "segundos"
        )

    else:

        print("Sin informacion disponible")


    # ======================================
    # VIGENCIA DE LA MEDICION
    # ======================================

    print("\n[VIGENCIA DE LA MEDICION]")

    vigente = servicio.obtener_vigencia_medicion()

    print(
        "MEDICION ACTUAL"
        if vigente
        else "MEDICION NO RECIENTE"
    )


    # ======================================
    # FINALIZACION DE LA PRUEBA
    # ======================================

    print("\n[SERVICIO] Prueba completada")
