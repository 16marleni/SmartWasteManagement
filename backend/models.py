
# ==========================================
# SMART WASTE MANAGEMENT
# MODELOS DEL SISTEMA
# ==========================================

# Define las clases que representan las
# entidades principales del sistema mediante
# programacion orientada a objetos.

from dataclasses import dataclass, asdict
from typing import Optional
from datetime import datetime, timezone


# ==========================================
# CLASE CONTENEDOR
# ==========================================

@dataclass
class Contenedor:

    id_contenedor: int = 1
    nombre: str = "Contenedor Inteligente 01"
    ubicacion: str = "Simulacion Wokwi"
    profundidad: float = 100.0

    def convertir_diccionario(self):

        return asdict(self)


# ==========================================
# CLASE LECTURA
# ==========================================

@dataclass
class Lectura:

    distancia: Optional[float]
    llenado: Optional[float]
    temperatura: Optional[float]
    humedad: Optional[float]

    movimiento: bool
    estado: str
    tapa_abierta: bool

    id_contenedor: int = 1

    # ======================================
    # ATRIBUTOS DE TELEMETRIA RESILIENTE
    # ======================================

    id_lectura_origen: Optional[str] = None

    id_dispositivo: Optional[str] = None

    timestamp: Optional[str] = None

    recuperada: bool = False

    hora_sincronizada: bool = False


    # ======================================
    # NORMALIZAR TIMESTAMP ORIGINAL
    # ======================================

    @staticmethod
    def normalizar_timestamp(timestamp):

        # Las lecturas generadas antes de
        # sincronizar NTP pueden no tener fecha.

        if timestamp is None:

            return None

        if not isinstance(timestamp, str):

            raise ValueError("Timestamp invalido")

        try:

            fecha = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )

            # Verificar que exista informacion
            # de zona horaria.

            if fecha.tzinfo is None:

                raise ValueError(
                    "Timestamp sin zona horaria"
                )

            # Convertir a UTC y utilizar el
            # formato empleado por SQLite.

            fecha_utc = fecha.astimezone(
                timezone.utc
            )

            return fecha_utc.strftime(
                "%Y-%m-%d %H:%M:%S"
            )

        except (ValueError, OverflowError) as error:

            raise ValueError(
                "Timestamp original invalido"
            ) from error


    # ======================================
    # CREAR OBJETO DESDE MENSAJE MQTT
    # ======================================

    @classmethod
    def desde_mqtt(cls, datos):

        timestamp_original = cls.normalizar_timestamp(
            datos.get("timestamp")
        )

        return cls(

            distancia=datos.get("distancia"),

            llenado=datos.get("llenado"),

            temperatura=datos.get("temperatura"),

            humedad=datos.get("humedad"),

            movimiento=datos["movimiento"],

            estado=datos["estado"],

            tapa_abierta=datos["tapa_abierta"],

            id_contenedor=datos.get(
                "id_contenedor", 1
            ),

            # El identificador generado por la
            # Pico W se conserva por separado
            # de la clave primaria de SQLite.

            id_lectura_origen=datos.get(
                "id_lectura"
            ),

            id_dispositivo=datos.get(
                "id_dispositivo"
            ),

            timestamp=timestamp_original,

            recuperada=datos.get(
                "recuperada", False
            ),

            hora_sincronizada=(
                timestamp_original is not None
            )

        )


    # ======================================
    # VALIDAR DATOS
    # ======================================

    def validar(self):

        if self.distancia is not None:

            if self.distancia < 0:

                raise ValueError(
                    "Distancia invalida"
                )

        if self.llenado is not None:

            if not 0 <= self.llenado <= 100:

                raise ValueError(
                    "Porcentaje de llenado invalido"
                )

        if self.humedad is not None:

            if not 0 <= self.humedad <= 100:

                raise ValueError(
                    "Humedad invalida"
                )

        estados_validos = (

            "DISPONIBLE",
            "CASI LLENO",
            "LLENO",
            "ERROR"

        )

        if self.estado not in estados_validos:

            raise ValueError(
                "Estado del contenedor invalido"
            )

        if not isinstance(self.movimiento, bool):

            raise ValueError(
                "Movimiento invalido"
            )

        if not isinstance(self.tapa_abierta, bool):

            raise ValueError(
                "Estado de tapa invalido"
            )

        # ==================================
        # VALIDAR IDENTIFICADOR DE LECTURA
        # ==================================

        if self.id_lectura_origen is not None:

            if not isinstance(
                self.id_lectura_origen, str
            ):

                raise ValueError(
                    "Identificador de lectura invalido"
                )

            if not self.id_lectura_origen.strip():

                raise ValueError(
                    "Identificador de lectura vacio"
                )

        # ==================================
        # VALIDAR IDENTIFICADOR DEL DISPOSITIVO
        # ==================================

        if self.id_dispositivo is not None:

            if not isinstance(
                self.id_dispositivo, str
            ):

                raise ValueError(
                    "Identificador de dispositivo invalido"
                )

            if not self.id_dispositivo.strip():

                raise ValueError(
                    "Identificador de dispositivo vacio"
                )

        # ==================================
        # VALIDAR ESTADO DE RECUPERACION
        # ==================================

        if not isinstance(self.recuperada, bool):

            raise ValueError(
                "Indicador de recuperacion invalido"
            )

        # Una lectura recuperada debe conservar
        # su identificador original.

        if self.recuperada:

            if self.id_lectura_origen is None:

                raise ValueError(
                    "Lectura recuperada sin identificador"
                )

        # ==================================
        # VALIDAR SINCRONIZACION HORARIA
        # ==================================

        if not isinstance(
            self.hora_sincronizada, bool
        ):

            raise ValueError(
                "Indicador de sincronizacion invalido"
            )

        if self.hora_sincronizada != (
            self.timestamp is not None
        ):

            raise ValueError(
                "Estado de sincronizacion inconsistente"
            )

        return True


    # ======================================
    # CONVERTIR OBJETO A DICCIONARIO
    # ======================================

    def convertir_diccionario(self):

        return asdict(self)


    # ======================================
    # IDENTIFICAR CONTENEDOR LLENO
    # ======================================

    def esta_lleno(self):

        return self.estado == "LLENO"


    # ======================================
    # IDENTIFICAR ALERTA DE LLENADO
    # ======================================

    def requiere_atencion(self):

        return self.estado in (

            "CASI LLENO",
            "LLENO",
            "ERROR"

        )


    # ======================================
    # IDENTIFICAR LECTURA RECUPERADA
    # ======================================

    def es_recuperada(self):

        return self.recuperada


    # ======================================
    # VERIFICAR TIMESTAMP ORIGINAL
    # ======================================

    def tiene_hora_original(self):

        return self.hora_sincronizada


# ==========================================
# CLASE EVENTO
# ==========================================

@dataclass
class Evento:

    tipo_evento: str
    descripcion: str

    comando: Optional[str] = None
    resultado: Optional[str] = None

    id_contenedor: int = 1


    # ======================================
    # CONVERTIR OBJETO A DICCIONARIO
    # ======================================

    def convertir_diccionario(self):

        return asdict(self)


# ==========================================
# PRUEBA INDEPENDIENTE DEL MODULO
# ==========================================

if __name__ == "__main__":

    print("====================================")
    print("       PRUEBA DE MODELOS POO")
    print("====================================")

    # ======================================
    # PRUEBA 1: LECTURA NORMAL
    # ======================================

    datos_prueba = {

        "tipo": "lectura",

        "id_lectura": "pico01_sesion01_1",

        "id_dispositivo": "pico01",

        "timestamp": "2026-12-02T15:00:00Z",

        "recuperada": False,

        "distancia": 25.0,

        "llenado": 75.0,

        "temperatura": 28.5,

        "humedad": 65.0,

        "movimiento": False,

        "estado": "CASI LLENO",

        "tapa_abierta": False

    }

    contenedor = Contenedor()

    lectura = Lectura.desde_mqtt(
        datos_prueba
    )

    lectura.validar()

    evento = Evento(

        tipo_evento="ALERTA",

        descripcion="Contenedor casi lleno"

    )

    print("\n[CONTENEDOR]")

    print(
        contenedor.convertir_diccionario()
    )

    print("\n[LECTURA NORMAL]")

    print(
        lectura.convertir_diccionario()
    )

    print("\n[EVENTO]")

    print(
        evento.convertir_diccionario()
    )

    print(
        "\nContenedor lleno:",
        lectura.esta_lleno()
    )

    print(
        "Requiere atencion:",
        lectura.requiere_atencion()
    )

    print(
        "Lectura recuperada:",
        lectura.es_recuperada()
    )

    print(
        "Hora original disponible:",
        lectura.tiene_hora_original()
    )

    # ======================================
    # PRUEBA 2: LECTURA RECUPERADA
    # ======================================

    datos_recuperados = datos_prueba.copy()

    datos_recuperados["id_lectura"] = (
        "pico01_sesion01_2"
    )

    datos_recuperados["recuperada"] = True

    lectura_recuperada = Lectura.desde_mqtt(
        datos_recuperados
    )

    lectura_recuperada.validar()

    print("\n[LECTURA RECUPERADA]")

    print(
        lectura_recuperada.convertir_diccionario()
    )

    print(
        "Lectura recuperada:",
        lectura_recuperada.es_recuperada()
    )

    # ======================================
    # PRUEBA 3: LECTURA SIN HORA NTP
    # ======================================

    datos_sin_hora = datos_prueba.copy()

    datos_sin_hora["id_lectura"] = (
        "pico01_sesion01_3"
    )

    datos_sin_hora["timestamp"] = None

    datos_sin_hora["recuperada"] = True

    lectura_sin_hora = Lectura.desde_mqtt(
        datos_sin_hora
    )

    lectura_sin_hora.validar()

    print("\n[LECTURA SIN SINCRONIZACION NTP]")

    print(
        lectura_sin_hora.convertir_diccionario()
    )

    print(
        "Hora original disponible:",
        lectura_sin_hora.tiene_hora_original()
    )

    print(
        "\n[MODELOS] Pruebas completadas correctamente"
    )
