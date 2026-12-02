
# ==========================================
# SMART WASTE MANAGEMENT
# CONSULTAS DE BASE DE DATOS
# ==========================================

# Permite consultar lecturas, eventos,
# estadisticas y comandos almacenados
# en la base de datos SQLite.

from datetime import datetime, timezone, timedelta

from database import Database


# ==========================================
# CLASE CONSULTAS
# ==========================================

class Consultas:

    def __init__(self):

        self.bd = Database()


    # ======================================
    # CONVERTIR FECHA A HORA DE PANAMA
    # ======================================

    def hora_panama(self, timestamp):

        fecha = datetime.strptime(
            timestamp,
            "%Y-%m-%d %H:%M:%S"
        )

        fecha = fecha.replace(tzinfo=timezone.utc)

        zona_panama = timezone(timedelta(hours=-5))

        return fecha.astimezone(
            zona_panama
        ).strftime("%d/%m/%Y %H:%M:%S")


    # ======================================
    # FORMATEAR VALORES
    # ======================================

    def formatear(self, valor, unidad=""):

        if valor is None:

            return "Sin lectura"

        return f"{valor:.2f}{unidad}"


    # ======================================
    # CONSULTAR LECTURAS
    # ======================================

    def mostrar_lecturas(self, limite=10):

        lecturas = self.bd.consultar_lecturas(limite)

        print("\n========================================")
        print("         HISTORIAL DE LECTURAS")
        print("========================================")

        if not lecturas:

            print("No existen lecturas registradas.")
            return

        for lectura in lecturas:

            print("\nLectura #", lectura["id_lectura"])
            print("Fecha:", self.hora_panama(lectura["timestamp"]))

            print("Distancia:", self.formatear(
                lectura["distancia"], " cm"
            ))

            print("Llenado:", self.formatear(
                lectura["llenado"], "%"
            ))

            print("Temperatura:", self.formatear(
                lectura["temperatura"], " C"
            ))

            print("Humedad:", self.formatear(
                lectura["humedad"], "%"
            ))

            print("Estado:", lectura["estado"])

            print("Movimiento:",
                  "SI" if lectura["movimiento"] else "NO")

            print("Tapa:",
                  "ABIERTA" if lectura["tapa_abierta"] else "CERRADA")

            print("----------------------------------------")


    # ======================================
    # CONSULTAR EVENTOS
    # ======================================

    def mostrar_eventos(self, limite=10):

        eventos = self.bd.consultar_eventos(limite)

        print("\n========================================")
        print("          HISTORIAL DE EVENTOS")
        print("========================================")

        if not eventos:

            print("No existen eventos registrados.")
            return

        for evento in eventos:

            print("\nEvento #", evento["id_evento"])
            print("Fecha:", self.hora_panama(evento["timestamp"]))
            print("Tipo:", evento["tipo_evento"])
            print("Descripcion:", evento["descripcion"])

            if evento["comando"] is not None:

                print("Comando:", evento["comando"])

            if evento["resultado"] is not None:

                print("Resultado:", evento["resultado"])

            print("----------------------------------------")


    # ======================================
    # CONSULTAR ULTIMO ESTADO REGISTRADO
    # ======================================

    def mostrar_estado(self):

        print("\nULTIMO ESTADO REGISTRADO")

        self.mostrar_lecturas(1)


    # ======================================
    # CONSULTAR ESTADISTICAS
    # ======================================

    def mostrar_estadisticas(self):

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
                MAX(humedad) AS humedad_maxima

            FROM lecturas
        """

        with self.bd.conectar() as conexion:

            datos = conexion.execute(consulta).fetchone()

            total_eventos = conexion.execute(
                "SELECT COUNT(*) FROM eventos"
            ).fetchone()[0]

        print("\n========================================")
        print("          ESTADISTICAS GENERALES")
        print("========================================")

        print("Total de lecturas:", datos["total_lecturas"])
        print("Total de eventos:", total_eventos)

        print("\n[LLENADO]")

        print("Promedio:", self.formatear(
            datos["llenado_promedio"], "%"
        ))

        print("Minimo:", self.formatear(
            datos["llenado_minimo"], "%"
        ))

        print("Maximo:", self.formatear(
            datos["llenado_maximo"], "%"
        ))

        print("\n[TEMPERATURA]")

        print("Promedio:", self.formatear(
            datos["temperatura_promedio"], " C"
        ))

        print("Minima:", self.formatear(
            datos["temperatura_minima"], " C"
        ))

        print("Maxima:", self.formatear(
            datos["temperatura_maxima"], " C"
        ))

        print("\n[HUMEDAD]")

        print("Promedio:", self.formatear(
            datos["humedad_promedio"], "%"
        ))

        print("Minima:", self.formatear(
            datos["humedad_minima"], "%"
        ))

        print("Maxima:", self.formatear(
            datos["humedad_maxima"], "%"
        ))


    # ======================================
    # CONSULTAR COMANDOS REMOTOS
    # ======================================

    def mostrar_comandos(self):

        consulta = """
            SELECT *
            FROM eventos
            WHERE tipo_evento IN (
                'COMANDO_REMOTO',
                'CONSULTA'
            )
            ORDER BY id_evento DESC
            LIMIT 20
        """

        with self.bd.conectar() as conexion:

            comandos = conexion.execute(
                consulta
            ).fetchall()

        print("\n========================================")
        print("          HISTORIAL DE COMANDOS")
        print("========================================")

        if not comandos:

            print("No existen comandos registrados.")
            return

        for comando in comandos:

            print("\nFecha:", self.hora_panama(
                comando["timestamp"]
            ))

            print("Comando:", comando["comando"])
            print("Resultado:", comando["resultado"])
            print("----------------------------------------")


    # ======================================
    # CONSULTAR CONTENEDORES
    # ======================================

    def mostrar_contenedores(self):

        with self.bd.conectar() as conexion:

            contenedores = conexion.execute(
                "SELECT * FROM contenedores"
            ).fetchall()

        print("\n========================================")
        print("        CONTENEDORES REGISTRADOS")
        print("========================================")

        for contenedor in contenedores:

            print("\nID:", contenedor["id_contenedor"])
            print("Nombre:", contenedor["nombre"])
            print("Ubicacion:", contenedor["ubicacion"])
            print("Profundidad:", contenedor["profundidad"], "cm")

            print("Fecha de registro:", self.hora_panama(
                contenedor["fecha_registro"]
            ))

            print("----------------------------------------")


# ==========================================
# MENU PRINCIPAL
# ==========================================

def main():

    consultas = Consultas()

    consultas.bd.inicializar()

    while True:

        print("\n========================================")
        print("        SMART WASTE MANAGEMENT")
        print("         CONSULTAS DEL SISTEMA")
        print("========================================")

        print("1. Consultar últimas lecturas")
        print("2. Consultar historial de eventos")
        print("3. Consultar último estado registrado")
        print("4. Consultar estadísticas")
        print("5. Consultar comandos remotos")
        print("6. Consultar contenedores")
        print("0. Salir")

        opcion = input("\nSeleccione una opción: ").strip()

        try:

            if opcion == "1":

                consultas.mostrar_lecturas()

            elif opcion == "2":

                consultas.mostrar_eventos()

            elif opcion == "3":

                consultas.mostrar_estado()

            elif opcion == "4":

                consultas.mostrar_estadisticas()

            elif opcion == "5":

                consultas.mostrar_comandos()

            elif opcion == "6":

                consultas.mostrar_contenedores()

            elif opcion == "0":

                print("\n[SISTEMA] Consulta finalizada")
                break

            else:

                print("\nOpcion invalida.")

        except Exception as error:

            print("[ERROR]", error)

        input("\nPresione ENTER para continuar...")


# ==========================================
# EJECUCION DEL PROGRAMA
# ==========================================

if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print("\n[SISTEMA] Consulta finalizada")
