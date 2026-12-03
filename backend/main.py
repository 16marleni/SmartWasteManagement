
# ==========================================
# SMART WASTE MANAGEMENT
# PROGRAMA PRINCIPAL DEL BACKEND
# ==========================================

# Coordina la base de datos SQLite,
# la comunicacion MQTT con EMQX Cloud,
# la integracion con ThingSpeak y el
# servicio de respaldo y recuperacion.

from database import Database
from mqtt_client import ClienteMQTT
from thingspeak_service import ThingSpeakService
from backup_service import BackupService


# ==========================================
# FUNCION PRINCIPAL
# ==========================================

def main():

    print("\n========================================")
    print("        SMART WASTE MANAGEMENT")
    print("           BACKEND PYTHON")
    print("========================================")

    cliente_mqtt = None

    thingspeak = None

    servicio_backup = None

    try:

        # ==================================
        # VERIFICAR INTEGRIDAD DE SQLITE
        # ==================================

        servicio_backup = BackupService()

        # Verificar la base de datos antes
        # de inicializarla.
        #
        # Si esta corrupta, intentar recuperar
        # el ultimo respaldo valido.

        servicio_backup.verificar_inicio()

        # ==================================
        # INICIALIZAR BASE DE DATOS
        # ==================================

        base_datos = Database()

        base_datos.inicializar()

        # ==================================
        # INICIAR SERVICIO DE RESPALDO
        # ==================================

        # Crear respaldo inicial e iniciar
        # las copias periodicas en segundo plano.

        servicio_backup.iniciar()

        # ==================================
        # CREAR CLIENTE MQTT
        # ==================================

        cliente_mqtt = ClienteMQTT(
            base_datos
        )

        # ==================================
        # CREAR SERVICIO THINGSPEAK
        # ==================================

        thingspeak = ThingSpeakService(
            cliente_mqtt
        )

        # Vincular MQTT con ThingSpeak.

        cliente_mqtt.vincular_thingspeak(
            thingspeak
        )

        # ==================================
        # INICIAR SERVICIO EN LA NUBE
        # ==================================

        if thingspeak.iniciar():

            print(
                "[SISTEMA] Integracion ThingSpeak habilitada"
            )

        else:

            print(
                "[SISTEMA] Funcionamiento sin ThingSpeak"
            )

        # ==================================
        # INICIAR COMUNICACION MQTT
        # ==================================

        cliente_mqtt.iniciar()

    except KeyboardInterrupt:

        print(
            "\n[SISTEMA] Detencion solicitada"
        )

    except Exception as error:

        print(
            "[ERROR] Error en el backend:",
            type(error).__name__
        )

        print(
            "[ERROR] Detalle:",
            str(error)
        )

    finally:

        # Detener primero el servicio
        # encargado de enviar comandos.

        if thingspeak is not None:

            thingspeak.detener()

        # Cerrar conexion MQTT.

        if cliente_mqtt is not None:

            cliente_mqtt.detener()

        # Detener el servicio de respaldo.

        if servicio_backup is not None:

            servicio_backup.detener()

        print(
            "[SISTEMA] Backend finalizado"
        )


# ==========================================
# EJECUCION DEL PROGRAMA
# ==========================================

if __name__ == "__main__":

    main()
