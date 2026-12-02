
# ==========================================
# SMART WASTE MANAGEMENT
# PROGRAMA PRINCIPAL DEL BACKEND
# ==========================================

# Coordina la base de datos SQLite,
# la comunicacion MQTT con EMQX Cloud
# y la integracion con ThingSpeak.


from database import Database
from mqtt_client import ClienteMQTT
from thingspeak_service import ThingSpeakService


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

    try:

        # ==================================
        # INICIALIZAR BASE DE DATOS
        # ==================================

        base_datos = Database()

        base_datos.inicializar()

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

    finally:

        # Detener primero el servicio
        # encargado de enviar comandos.

        if thingspeak is not None:

            thingspeak.detener()

        # Cerrar conexion MQTT.

        if cliente_mqtt is not None:

            cliente_mqtt.detener()

        print(
            "[SISTEMA] Backend finalizado"
        )


# ==========================================
# EJECUCION DEL PROGRAMA
# ==========================================

if __name__ == "__main__":

    main()
