
# ==========================================
# SMART WASTE MANAGEMENT
# GESTION DE BASE DE DATOS
# ==========================================

# Modulo encargado de inicializar y migrar
# la base de datos, almacenar lecturas,
# prevenir duplicados, registrar eventos
# y consultar informacion historica.

import sqlite3

from contextlib import contextmanager
from datetime import datetime, timezone

from config import DATABASE_PATH, SCHEMA_PATH


# ==========================================
# CLASE DATABASE
# ==========================================

class Database:

    def __init__(self):

        self.ruta = DATABASE_PATH
        self.schema = SCHEMA_PATH


    # ======================================
    # CONEXION A LA BASE DE DATOS
    # ======================================

    @contextmanager
    def conectar(self):

        conexion = sqlite3.connect(
            str(self.ruta),
            timeout=10
        )

        conexion.row_factory = sqlite3.Row

        try:

            conexion.execute(
                "PRAGMA foreign_keys = ON"
            )

            yield conexion

            conexion.commit()

        except Exception:

            conexion.rollback()

            raise

        finally:

            conexion.close()


    # ======================================
    # INICIALIZAR BASE DE DATOS
    # ======================================

    def inicializar(self):

        with open(
            self.schema,
            "r",
            encoding="utf-8"
        ) as archivo:

            estructura = archivo.read()

        with self.conectar() as conexion:

            conexion.executescript(estructura)

        # Actualizar bases de datos existentes
        # sin eliminar registros anteriores.

        self.migrar_base_datos()

        print("[BD] Base de datos inicializada")
        print("[BD] Archivo:", self.ruta.name)


    # ======================================
    # MIGRAR BASE DE DATOS
    # ======================================

    def migrar_base_datos(self):

        print("[BD] Verificando estructura de lecturas")

        with self.conectar() as conexion:

            # Ejecutar la migracion dentro de
            # una transaccion.

            conexion.execute("BEGIN IMMEDIATE")

            columnas = conexion.execute(
                "PRAGMA table_info(lecturas)"
            ).fetchall()

            columnas_existentes = {
                columna["name"]
                for columna in columnas
            }

            nuevas_columnas = {

                "id_lectura_origen":
                    "TEXT",

                "id_dispositivo":
                    "TEXT",

                "recuperada":
                    "INTEGER NOT NULL DEFAULT 0 "
                    "CHECK (recuperada IN (0, 1))",

                "timestamp_recepcion":
                    "TEXT",

                "hora_sincronizada":
                    "INTEGER NOT NULL DEFAULT 0 "
                    "CHECK (hora_sincronizada IN (0, 1))"

            }

            columnas_agregadas = 0

            # Agregar solamente las columnas
            # que todavia no existen.

            for nombre, definicion in nuevas_columnas.items():

                if nombre not in columnas_existentes:

                    consulta = (
                        f"ALTER TABLE lecturas "
                        f"ADD COLUMN {nombre} {definicion}"
                    )

                    conexion.execute(consulta)

                    columnas_agregadas += 1

                    print(
                        "[BD] Columna agregada:",
                        nombre
                    )

            # Los registros anteriores utilizaban
            # la fecha de recepcion como timestamp.

            conexion.execute("""
                UPDATE lecturas
                SET timestamp_recepcion = timestamp
                WHERE timestamp_recepcion IS NULL
            """)

            # Crear indice unico para impedir
            # registros duplicados de telemetria.
            #
            # SQLite permite multiples valores NULL,
            # conservando las lecturas antiguas.

            conexion.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS
                idx_lecturas_origen_unico
                ON lecturas(id_lectura_origen)
            """)

            # Indice para consultas por dispositivo.

            conexion.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_lecturas_dispositivo
                ON lecturas(id_dispositivo)
            """)

            # Indice para consultas de recuperacion.

            conexion.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_lecturas_recuperadas
                ON lecturas(recuperada)
            """)

            # Indice para verificar la recepcion
            # reciente de informacion.

            conexion.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_lecturas_recepcion
                ON lecturas(timestamp_recepcion)
            """)

            if columnas_agregadas > 0:

                print(
                    "[BD] Columnas agregadas:",
                    columnas_agregadas
                )

                print(
                    "[BD] Migracion completada correctamente"
                )

            else:

                print(
                    "[BD] Estructura actualizada"
                )

            print(
                "[BD] Indice unico de lecturas habilitado"
            )

            print(
                "[BD] Registros anteriores conservados"
            )


    # ======================================
    # GENERAR TIMESTAMP UTC
    # ======================================

    def obtener_timestamp(self):

        return datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S")


    # ======================================
    # GUARDAR LECTURA
    # ======================================

    def guardar_lectura(self, datos, id_contenedor=1):

        # Fecha en la que el backend recibe
        # la informacion.

        timestamp_recepcion = (
            self.obtener_timestamp()
        )

        # Fecha original generada por la Pico W.

        timestamp_original = datos.get(
            "timestamp"
        )

        # Identificar si la lectura dispone
        # de una fecha original.

        hora_sincronizada = (
            timestamp_original is not None
        )

        # Si no existe una fecha original,
        # utilizar la fecha de recepcion.

        timestamp_lectura = (
            timestamp_original
            if hora_sincronizada
            else timestamp_recepcion
        )

        # Identificador unico de telemetria.

        id_lectura_origen = datos.get(
            "id_lectura_origen"
        )

        # Indicador de lectura recuperada.

        recuperada = datos.get(
            "recuperada",
            False
        )

        consulta = """
            INSERT INTO lecturas (
                id_contenedor,
                id_lectura_origen,
                id_dispositivo,
                distancia,
                llenado,
                temperatura,
                humedad,
                movimiento,
                estado,
                tapa_abierta,
                recuperada,
                timestamp,
                timestamp_recepcion,
                hora_sincronizada
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?
            )
            ON CONFLICT(id_lectura_origen)
            DO NOTHING
        """

        valores = (

            id_contenedor,

            id_lectura_origen,

            datos.get("id_dispositivo"),

            datos.get("distancia"),

            datos.get("llenado"),

            datos.get("temperatura"),

            datos.get("humedad"),

            int(datos["movimiento"]),

            datos["estado"],

            int(datos["tapa_abierta"]),

            int(recuperada),

            timestamp_lectura,

            timestamp_recepcion,

            int(hora_sincronizada)

        )

        with self.conectar() as conexion:

            cursor = conexion.execute(
                consulta,
                valores
            )

            # Si el identificador ya existe,
            # SQLite no inserta nuevamente
            # la lectura.

            if cursor.rowcount == 0:

                print(
                    "[BD] Lectura duplicada ignorada:",
                    id_lectura_origen
                )

                return None

            id_lectura = cursor.lastrowid

        if recuperada:

            print(
                "[BD] Lectura recuperada almacenada:",
                id_lectura
            )

        return id_lectura


    # ======================================
    # VERIFICAR EXISTENCIA DE UNA LECTURA
    # ======================================

    def existe_lectura(self, id_lectura_origen):

        if id_lectura_origen is None:

            return False

        consulta = """
            SELECT 1
            FROM lecturas
            WHERE id_lectura_origen = ?
            LIMIT 1
        """

        with self.conectar() as conexion:

            resultado = conexion.execute(
                consulta,
                (id_lectura_origen,)
            ).fetchone()

            return resultado is not None


    # ======================================
    # REGISTRAR EVENTO
    # ======================================

    def registrar_evento(
        self,
        tipo_evento,
        descripcion,
        comando=None,
        resultado=None,
        id_contenedor=1
    ):

        consulta = """
            INSERT INTO eventos (
                id_contenedor,
                tipo_evento,
                descripcion,
                comando,
                resultado,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """

        valores = (

            id_contenedor,

            tipo_evento,

            descripcion,

            comando,

            str(resultado)
            if resultado is not None
            else None,

            self.obtener_timestamp()

        )

        with self.conectar() as conexion:

            cursor = conexion.execute(
                consulta,
                valores
            )

            id_evento = cursor.lastrowid

        return id_evento


    # ======================================
    # CONSULTAR ULTIMAS LECTURAS
    # ======================================

    def consultar_lecturas(self, limite=10):

        consulta = """
            SELECT *
            FROM lecturas
            ORDER BY timestamp DESC,
                     id_lectura DESC
            LIMIT ?
        """

        with self.conectar() as conexion:

            cursor = conexion.execute(
                consulta,
                (limite,)
            )

            return [
                dict(fila)
                for fila in cursor.fetchall()
            ]


    # ======================================
    # CONSULTAR ULTIMOS EVENTOS
    # ======================================

    def consultar_eventos(self, limite=10):

        consulta = """
            SELECT *
            FROM eventos
            ORDER BY id_evento DESC
            LIMIT ?
        """

        with self.conectar() as conexion:

            cursor = conexion.execute(
                consulta,
                (limite,)
            )

            return [
                dict(fila)
                for fila in cursor.fetchall()
            ]


    # ======================================
    # CONSULTAR LECTURAS RECUPERADAS
    # ======================================

    def consultar_lecturas_recuperadas(
        self,
        limite=100
    ):

        consulta = """
            SELECT *
            FROM lecturas
            WHERE recuperada = 1
            ORDER BY timestamp DESC,
                     id_lectura DESC
            LIMIT ?
        """

        with self.conectar() as conexion:

            cursor = conexion.execute(
                consulta,
                (limite,)
            )

            return [
                dict(fila)
                for fila in cursor.fetchall()
            ]


    # ======================================
    # OBTENER ESTADISTICAS DE RECUPERACION
    # ======================================

    def obtener_estadisticas_recuperacion(self):

        consulta = """
            SELECT

                COUNT(*) AS total_lecturas,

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
                ) AS lecturas_sin_hora_original

            FROM lecturas
        """

        with self.conectar() as conexion:

            resultado = conexion.execute(
                consulta
            ).fetchone()

            return dict(resultado)


# ==========================================
# PRUEBA INDEPENDIENTE DEL MODULO
# ==========================================

if __name__ == "__main__":

    print("====================================")
    print("       PRUEBA DE BASE DE DATOS")
    print("====================================")

    base_datos = Database()

    base_datos.inicializar()

    # ======================================
    # VERIFICAR ESTRUCTURA ACTUALIZADA
    # ======================================

    print("\n[ESTRUCTURA DE LECTURAS]")

    with base_datos.conectar() as conexion:

        columnas = conexion.execute(
            "PRAGMA table_info(lecturas)"
        ).fetchall()

        for columna in columnas:

            print(
                columna["name"],
                "-",
                columna["type"]
            )

    # ======================================
    # VERIFICAR INDICES
    # ======================================

    print("\n[INDICES DE LECTURAS]")

    with base_datos.conectar() as conexion:

        indices = conexion.execute(
            "PRAGMA index_list(lecturas)"
        ).fetchall()

        for indice in indices:

            print(
                indice["name"],
                "- Unico:",
                bool(indice["unique"])
            )

    # ======================================
    # CONSULTAR ESTADISTICAS
    # ======================================

    print("\n[ESTADISTICAS DE RECUPERACION]")

    estadisticas = (
        base_datos.obtener_estadisticas_recuperacion()
    )

    for nombre, valor in estadisticas.items():

        print(nombre, ":", valor)

    print(
        "\n[BD] Prueba de estructura completada correctamente"
    )
