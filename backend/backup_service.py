
# ==========================================
# SMART WASTE MANAGEMENT
# SERVICIO DE RESPALDO Y RECUPERACION
# ==========================================

import sqlite3
import shutil
import threading

from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone

from config import (
    DATABASE_PATH,
    BACKUP_DIR,
    QUARANTINE_DIR,
    BACKUP_INTERVAL,
    BACKUP_MAX_FILES
)


# ==========================================
# CLASE BACKUP SERVICE
# ==========================================

class BackupService:

    def __init__(
        self,
        ruta=DATABASE_PATH,
        directorio=BACKUP_DIR,
        cuarentena=QUARANTINE_DIR,
        intervalo=BACKUP_INTERVAL,
        max_respaldos=BACKUP_MAX_FILES
    ):

        self.ruta = Path(ruta)
        self.directorio = Path(directorio)
        self.cuarentena = Path(cuarentena)

        self.intervalo = max(1, intervalo)
        self.max_respaldos = max(1, max_respaldos)

        self.evento_detencion = threading.Event()
        self.bloqueo = threading.Lock()

        self.hilo = None

        self.directorio.mkdir(
            parents=True,
            exist_ok=True
        )

        self.cuarentena.mkdir(
            parents=True,
            exist_ok=True
        )


    # ======================================
    # GENERAR IDENTIFICADOR TEMPORAL
    # ======================================

    def generar_fecha(self):

        return datetime.now(
            timezone.utc
        ).strftime("%Y%m%d_%H%M%S_%f")


    # ======================================
    # VERIFICAR INTEGRIDAD
    # ======================================

    def verificar_integridad(self, ruta=None):

        ruta = Path(
            ruta if ruta is not None else self.ruta
        )

        if not ruta.is_file():

            return False

        if ruta.stat().st_size == 0:

            return False

        try:

            with closing(
                sqlite3.connect(
                    ruta.resolve().as_uri() + "?mode=ro",
                    uri=True,
                    timeout=10
                )
            ) as conexion:

                resultado = conexion.execute(
                    "PRAGMA integrity_check"
                ).fetchall()

                if resultado != [("ok",)]:

                    return False

                # Verificar que pertenece al proyecto.

                tablas = {
                    fila[0]
                    for fila in conexion.execute("""
                        SELECT name
                        FROM sqlite_master
                        WHERE type = 'table'
                    """)
                }

                tablas_requeridas = {
                    "contenedores",
                    "lecturas",
                    "eventos"
                }

                return tablas_requeridas.issubset(
                    tablas
                )

        except sqlite3.DatabaseError as error:

            codigo = getattr(
                error,
                "sqlite_errorcode",
                0
            )

            codigo_principal = codigo & 255

            # Distinguir corrupcion de otros errores,
            # como bloqueos o permisos insuficientes.

            if codigo_principal in (
                sqlite3.SQLITE_CORRUPT,
                sqlite3.SQLITE_NOTADB
            ):

                return False

            raise


    # ======================================
    # LISTAR RESPALDOS
    # ======================================

    def listar_respaldos(self):

        return sorted(
            self.directorio.glob("respaldo_*.db"),
            reverse=True
        )


    # ======================================
    # CREAR RESPALDO CONSISTENTE
    # ======================================

    def crear_respaldo(self):

        with self.bloqueo:

            if not self.verificar_integridad():

                raise RuntimeError(
                    "La base de datos no es valida"
                )

            nombre = (
                f"respaldo_{self.generar_fecha()}.db"
            )

            destino = self.directorio / nombre

            temporal = destino.with_suffix(".tmp")

            try:

                with closing(
                    sqlite3.connect(
                        self.ruta.resolve().as_uri()
                        + "?mode=ro",
                        uri=True,
                        timeout=10
                    )
                ) as origen:

                    with closing(
                        sqlite3.connect(
                            str(temporal),
                            timeout=10
                        )
                    ) as copia:

                        origen.backup(copia)

                if not self.verificar_integridad(
                    temporal
                ):

                    raise RuntimeError(
                        "El respaldo generado no es valido"
                    )

                # Publicar el respaldo solamente
                # despues de validar su integridad.

                temporal.replace(destino)

                print(
                    "[BACKUP] Respaldo creado:",
                    destino.name
                )

                self.limpiar_respaldos()

                return destino

            finally:

                if temporal.exists():

                    temporal.unlink()


    # ======================================
    # ROTACION DE RESPALDOS
    # ======================================

    def limpiar_respaldos(self):

        validos = []

        for respaldo in self.listar_respaldos():

            if self.verificar_integridad(respaldo):

                validos.append(respaldo)

        for respaldo in validos[self.max_respaldos:]:

            respaldo.unlink()

            print(
                "[BACKUP] Respaldo antiguo eliminado:",
                respaldo.name
            )


    # ======================================
    # BUSCAR ULTIMO RESPALDO VALIDO
    # ======================================

    def obtener_ultimo_respaldo_valido(self):

        for respaldo in self.listar_respaldos():

            if self.verificar_integridad(respaldo):

                return respaldo

            print(
                "[BACKUP] Respaldo invalido ignorado:",
                respaldo.name
            )

        return None


    # ======================================
    # RESTAURAR BASE DE DATOS
    # ======================================

    def restaurar_base_datos(self):

        respaldo = (
            self.obtener_ultimo_respaldo_valido()
        )

        if respaldo is None:

            raise RuntimeError(
                "No existen respaldos validos "
                "para recuperar la base de datos"
            )

        fecha = self.generar_fecha()

        temporal = self.ruta.with_name(
            f"restauracion_{fecha}.tmp"
        )

        carpeta_danada = (
            self.cuarentena / fecha
        )

        carpeta_danada.mkdir(
            parents=True,
            exist_ok=True
        )

        archivos_movidos = []

        try:

            shutil.copy2(respaldo, temporal)

            if not self.verificar_integridad(
                temporal
            ):

                raise RuntimeError(
                    "La copia de restauracion no es valida"
                )

            # Preservar la base danada y sus posibles
            # archivos auxiliares de SQLite.

            for sufijo in (
                "",
                "-wal",
                "-shm",
                "-journal"
            ):

                original = Path(
                    str(self.ruta) + sufijo
                )

                if original.exists():

                    destino = (
                        carpeta_danada / original.name
                    )

                    original.replace(destino)

                    archivos_movidos.append(
                        (original, destino)
                    )

            temporal.replace(self.ruta)

        except Exception:

            # Intentar devolver los archivos originales
            # si falla el proceso de restauracion.

            for original, destino in reversed(
                archivos_movidos
            ):

                if destino.exists():

                    destino.replace(original)

            raise

        finally:

            if temporal.exists():

                temporal.unlink()

        print(
            "[RECUPERACION] Archivo original "
            "preservado en:",
            carpeta_danada
        )

        print(
            "[RECUPERACION] Base de datos restaurada:",
            respaldo.name
        )

        return True


    # ======================================
    # VERIFICACION AL INICIAR
    # ======================================

    def verificar_inicio(self):

        if not self.ruta.exists():

            if self.listar_respaldos():

                print(
                    "[RECUPERACION] Base de datos ausente"
                )

                return self.restaurar_base_datos()

            print(
                "[BACKUP] Primera inicializacion "
                "de la base de datos"
            )

            return True

        print(
            "[BACKUP] Verificando integridad de SQLite"
        )

        if self.verificar_integridad():

            print(
                "[BACKUP] Integridad correcta"
            )

            return True

        print(
            "[ALERTA] Base de datos invalida o corrupta"
        )

        print(
            "[RECUPERACION] Buscando respaldo valido"
        )

        return self.restaurar_base_datos()


    # ======================================
    # EJECUCION PERIODICA
    # ======================================

    def ejecutar(self):

        while not self.evento_detencion.wait(
            self.intervalo
        ):

            try:

                self.crear_respaldo()

            except Exception as error:

                print(
                    "[BACKUP] Error durante el respaldo:",
                    str(error)
                )


    # ======================================
    # INICIAR SERVICIO
    # ======================================

    def iniciar(self):

        if (
            self.hilo is not None
            and self.hilo.is_alive()
        ):

            return

        self.evento_detencion.clear()

        # Crear un respaldo inicial.

        self.crear_respaldo()

        self.hilo = threading.Thread(
            target=self.ejecutar,
            name="ServicioBackup",
            daemon=True
        )

        self.hilo.start()

        print(
            "[BACKUP] Servicio automatico iniciado"
        )

        print(
            "[BACKUP] Intervalo:",
            self.intervalo,
            "segundos"
        )


    # ======================================
    # DETENER SERVICIO
    # ======================================

    def detener(self):

        self.evento_detencion.set()

        if self.hilo is not None:

            self.hilo.join()

            self.hilo = None

        print(
            "[BACKUP] Servicio detenido"
        )


# ==========================================
# PRUEBA INDEPENDIENTE DEL MODULO
# ==========================================

if __name__ == "__main__":

    servicio = BackupService()

    if servicio.verificar_integridad():

        print("[PRUEBA] Integridad correcta")

        respaldo = servicio.crear_respaldo()

        print("[PRUEBA] Respaldo:", respaldo)

        print(
            "[PRUEBA] Respaldos disponibles:",
            len(servicio.listar_respaldos())
        )

    else:

        print(
            "[PRUEBA] Base de datos invalida. "
            "No se realizara ninguna modificacion."
        )
