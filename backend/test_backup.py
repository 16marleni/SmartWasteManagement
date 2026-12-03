
# ==========================================
# SMART WASTE MANAGEMENT
# PRUEBA DE RESPALDO Y RECUPERACION
# ==========================================

import sqlite3

from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing

from config import DATABASE_PATH
from backup_service import BackupService


def contar_registros(ruta):

    with closing(
        sqlite3.connect(
            ruta.resolve().as_uri() + "?mode=ro",
            uri=True
        )
    ) as conexion:

        return {
            tabla: conexion.execute(
                f"SELECT COUNT(*) FROM {tabla}"
            ).fetchone()[0]

            for tabla in (
                "contenedores",
                "lecturas",
                "eventos"
            )
        }


def main():

    print("\n========================================")
    print("    PRUEBA DE RESILIENCIA DE SQLITE")
    print("========================================")

    # Crear un entorno temporal independiente.
    # La base de datos original no se modifica.

    with TemporaryDirectory() as carpeta:

        directorio = Path(carpeta)

        ruta_prueba = (
            directorio / "smart_waste_prueba.db"
        )

        # ==================================
        # 1. COPIAR BASE DE DATOS ORIGINAL
        # ==================================

        with closing(
            sqlite3.connect(
                DATABASE_PATH.resolve().as_uri()
                + "?mode=ro",
                uri=True
            )
        ) as origen:

            with closing(
                sqlite3.connect(str(ruta_prueba))
            ) as destino:

                origen.backup(destino)

        print("\n[PRUEBA 1] Base de prueba creada")

        servicio = BackupService(
            ruta=ruta_prueba,
            directorio=directorio / "backups",
            cuarentena=directorio / "cuarentena",
            intervalo=15,
            max_respaldos=5
        )

        # ==================================
        # 2. VERIFICAR INTEGRIDAD ORIGINAL
        # ==================================

        assert servicio.verificar_integridad(), (
            "La base de prueba no es valida"
        )

        registros_antes = contar_registros(
            ruta_prueba
        )

        print("\n[PRUEBA 2] Integridad correcta")

        print(
            "Registros originales:",
            registros_antes
        )

        # ==================================
        # 3. CREAR RESPALDO
        # ==================================

        respaldo = servicio.crear_respaldo()

        assert respaldo.exists()

        assert servicio.verificar_integridad(
            respaldo
        )

        print("\n[PRUEBA 3] Respaldo valido creado")

        # ==================================
        # 4. SIMULAR CORRUPCION
        # ==================================

        # Sobrescribir la cabecera SQLite.
        # SOLAMENTE en la base de prueba.

        with open(ruta_prueba, "r+b") as archivo:

            archivo.write(b"\x00" * 100)

        print("\n[PRUEBA 4] Corrupcion simulada")

        assert not servicio.verificar_integridad(), (
            "No se detecto la corrupcion"
        )

        print("[OK] Corrupcion detectada")

        # ==================================
        # 5. EJECUTAR RECUPERACION AUTOMATICA
        # ==================================

        print("\n[PRUEBA 5] Iniciando recuperacion")

        servicio.verificar_inicio()

        assert servicio.verificar_integridad(), (
            "La base restaurada no es valida"
        )

        print("[OK] Integridad restaurada")

        # ==================================
        # 6. VERIFICAR REGISTROS RECUPERADOS
        # ==================================

        registros_despues = contar_registros(
            ruta_prueba
        )

        print("\n[PRUEBA 6] Registros recuperados:")

        for tabla, cantidad in registros_despues.items():

            print(tabla, ":", cantidad)

        assert registros_antes == registros_despues, (
            "Las cantidades de registros no coinciden"
        )

        print("[OK] Cantidades de registros conservadas")

        # ==================================
        # 7. VERIFICAR CUARENTENA
        # ==================================

        archivos_danados = list(
            servicio.cuarentena.rglob("*.db")
        )

        assert len(archivos_danados) > 0, (
            "No se preservo el archivo corrupto"
        )

        print("\n[PRUEBA 7] Archivo corrupto preservado")

        assert not servicio.verificar_integridad(
            archivos_danados[0]
        )

        # ==================================
        # RESULTADO FINAL
        # ==================================

        print("\n========================================")
        print("       TODAS LAS PRUEBAS EXITOSAS")
        print("========================================")

        print("[OK] Deteccion de corrupcion")
        print("[OK] Recuperacion automatica")
        print("[OK] Integridad restaurada")
        print("[OK] Cantidades de registros conservadas")
        print("[OK] Archivo corrupto en cuarentena")
        print("[OK] Base de datos original no modificada")


if __name__ == "__main__":

    main()
