
# ==========================================
# SMART WASTE MANAGEMENT
# BIBLIOTECA MQTT
# ==========================================

# Implementacion del protocolo MQTT para
# MicroPython con soporte TLS, QoS 0,
# QoS 1 y control de tiempos de espera.

import socket
import struct
import time


class MQTTException(Exception):
    pass


def _encode_len(pkt, sz):

    i = 1

    while sz > 0x7F:

        pkt[i] = (sz & 0x7F) | 0x80
        sz >>= 7
        i += 1

    pkt[i] = sz

    return i


class MQTTClient:

    def __init__(
        self,
        client_id,
        server,
        port=0,
        user=None,
        password=None,
        keepalive=0,
        ssl=None,
        ssl_params={}
    ):

        if port == 0:
            port = 8883 if ssl else 1883

        self.client_id = client_id
        self.sock = None
        self.tcp_sock = None
        self.server = server
        self.port = port
        self.ssl = ssl
        self.ssl_params = ssl_params
        self.pid = 0
        self.timeout = 5
        self.cb = None
        self.user = user
        self.pswd = password
        self.keepalive = keepalive
        self.lw_topic = None
        self.lw_msg = None
        self.lw_qos = 0
        self.lw_retain = False

    # ==========================================
    # CONFIGURAR TIEMPO DE ESPERA
    # ==========================================

    def _restaurar_timeout(self):

        self.sock.setblocking(True)

        # El timeout se configura sobre TCP,
        # no directamente sobre SSLSocket.

        self.tcp_sock.settimeout(self.timeout)

    # ==========================================
    # ENVIAR CADENAS
    # ==========================================

    def _send_str(self, s):

        self.sock.write(
            struct.pack("!H", len(s))
        )

        self.sock.write(s)

    # ==========================================
    # RECIBIR CANTIDAD EXACTA DE BYTES
    # ==========================================

    def _read_exact(self, cantidad):

        datos = bytearray()

        while len(datos) < cantidad:

            fragmento = self.sock.read(
                cantidad - len(datos)
            )

            if not fragmento:

                raise OSError(
                    "Lectura MQTT incompleta"
                )

            datos.extend(fragmento)

        return datos

    # ==========================================
    # RECIBIR LONGITUD DEL MENSAJE
    # ==========================================

    def _recv_len(self):

        n = 0
        sh = 0

        for _ in range(4):

            b = self._read_exact(1)[0]

            n |= (b & 0x7F) << sh

            if not b & 0x80:
                return n

            sh += 7

        raise MQTTException(
            "Longitud MQTT invalida"
        )

    # ==========================================
    # CONFIGURAR CALLBACK
    # ==========================================

    def set_callback(self, f):

        self.cb = f

    # ==========================================
    # CONFIGURAR ULTIMA VOLUNTAD
    # ==========================================

    def set_last_will(
        self,
        topic,
        msg,
        retain=False,
        qos=0
    ):

        assert 0 <= qos <= 2
        assert topic

        self.lw_topic = topic
        self.lw_msg = msg
        self.lw_qos = qos
        self.lw_retain = retain

    # ==========================================
    # ESTABLECER CONEXION MQTT
    # ==========================================

    def connect(
        self,
        clean_session=True,
        timeout=5
    ):

        self.timeout = timeout

        if self.sock:

            self.sock.close()

        # Conservar una referencia al socket TCP.

        self.tcp_sock = socket.socket()

        self.sock = self.tcp_sock

        self.tcp_sock.settimeout(
            self.timeout
        )

        addr = socket.getaddrinfo(
            self.server,
            self.port
        )[0][-1]

        self.sock.connect(addr)

        if self.ssl is True:

            import ssl

            self.sock = ssl.wrap_socket(
                self.sock,
                **self.ssl_params
            )

        elif self.ssl:

            self.sock = self.ssl.wrap_socket(
                self.sock,
                server_hostname=self.server
            )

        premsg = bytearray(
            b"\x10\0\0\0\0\0"
        )

        msg = bytearray(
            b"\x04MQTT\x04\x02\0\0"
        )

        sz = 10 + 2 + len(self.client_id)

        msg[6] = clean_session << 1

        if self.user:

            sz += (
                2 + len(self.user)
                + 2 + len(self.pswd)
            )

            msg[6] |= 0xC0

        if self.keepalive:

            assert self.keepalive < 65536

            msg[7] |= self.keepalive >> 8
            msg[8] |= self.keepalive & 0x00FF

        if self.lw_topic:

            sz += (
                2 + len(self.lw_topic)
                + 2 + len(self.lw_msg)
            )

            msg[6] |= (
                0x4
                | (self.lw_qos & 0x1) << 3
                | (self.lw_qos & 0x2) << 3
            )

            msg[6] |= self.lw_retain << 5

        i = _encode_len(premsg, sz)

        self.sock.write(premsg, i + 2)

        self.sock.write(msg)

        self._send_str(self.client_id)

        if self.lw_topic:

            self._send_str(self.lw_topic)
            self._send_str(self.lw_msg)

        if self.user:

            self._send_str(self.user)
            self._send_str(self.pswd)

        resp = self._read_exact(4)

        if (
            resp[0] == 0x20
            and resp[1] == 0x02
        ):

            if resp[3] == 0:

                return resp[2] & 1

            raise MQTTException(resp[3])

        raise MQTTException(-1)

    # ==========================================
    # DESCONECTAR DEL BROKER
    # ==========================================

    def disconnect(self):

        try:

            self.sock.write(b"\xe0\0")

        finally:

            self.sock.close()

    # ==========================================
    # MANTENER CONEXION ACTIVA
    # ==========================================

    def ping(self):

        self.sock.write(b"\xc0\0")

    # ==========================================
    # PUBLICAR MENSAJES MQTT
    # ==========================================

    def publish(
        self,
        topic,
        msg,
        retain=False,
        qos=0
    ):

        assert qos in (0, 1)

        pkt = bytearray(b"\x30\0\0\0")

        pkt[0] |= qos << 1 | retain

        sz = 2 + len(topic) + len(msg)

        if qos > 0:
            sz += 2

        assert sz < 2097152

        i = _encode_len(pkt, sz)

        self.sock.write(pkt, i + 1)

        self._send_str(topic)

        if qos > 0:

            self.pid = (
                self.pid % 65535
            ) + 1

            pid = self.pid

            struct.pack_into(
                "!H", pkt, 0, pid
            )

            self.sock.write(pkt, 2)

        self.sock.write(msg)

        # QoS 0 no requiere confirmacion.

        if qos == 0:
            return

        # QoS 1 espera confirmacion PUBACK.

        inicio = time.ticks_ms()

        while True:

            if time.ticks_diff(
                time.ticks_ms(),
                inicio
            ) >= self.timeout * 1000:

                raise OSError(
                    "Timeout esperando PUBACK"
                )

            op = self.wait_msg()

            if op == 0x40:

                sz = self._read_exact(1)[0]

                if sz != 2:

                    raise MQTTException(
                        "PUBACK invalido"
                    )

                rcv_pid = self._read_exact(2)

                rcv_pid = (
                    rcv_pid[0] << 8
                    | rcv_pid[1]
                )

                if pid == rcv_pid:

                    print("[MQTT] PUBACK recibido")

                    return

    # ==========================================
    # GESTIONAR SUSCRIPCIONES
    # ==========================================

    def _send_subunsub(
        self,
        topic,
        typ,
        ack_op,
        ack_n,
        qos=0
    ):

        pkt = bytearray(4)

        pkt[0] = typ

        self.pid = (
            self.pid % 65535
        ) + 1

        pid = self.pid

        i = _encode_len(
            pkt,
            4 + len(topic) + (ack_n > 3)
        )

        self.sock.write(pkt, i + 1)

        struct.pack_into(
            "!H", pkt, 0, pid
        )

        self.sock.write(pkt, 2)

        self._send_str(topic)

        if ack_n > 3:

            self.sock.write(bytes((qos,)))

        inicio = time.ticks_ms()

        while True:

            if time.ticks_diff(
                time.ticks_ms(),
                inicio
            ) >= self.timeout * 1000:

                raise OSError(
                    "Timeout esperando suscripcion"
                )

            op = self.wait_msg()

            if op == ack_op:

                resp = self._read_exact(
                    ack_n
                )

                assert (
                    resp[1] << 8 | resp[2]
                ) == pid

                if (
                    ack_n > 3
                    and resp[3] == 0x80
                ):

                    raise MQTTException(
                        resp[3]
                    )

                return

    # ==========================================
    # SUSCRIBIRSE A UN TOPICO
    # ==========================================

    def subscribe(self, topic, qos=0):

        assert self.cb is not None, \
            "Subscribe callback is not set"

        self._send_subunsub(
            topic,
            0x82,
            0x90,
            4,
            qos
        )

    # ==========================================
    # CANCELAR SUSCRIPCION
    # ==========================================

    def unsubscribe(self, topic):

        self._send_subunsub(
            topic,
            0xA2,
            0xB0,
            3
        )

    # ==========================================
    # RECIBIR Y PROCESAR MENSAJES
    # ==========================================

    def wait_msg(self):

        try:

            res = self.sock.read(1)

        finally:

            self._restaurar_timeout()

        if res is None:

            return None

        if res == b"":

            raise OSError(-1)

        # Respuesta PINGRESP.

        if res == b"\xd0":

            sz = self._read_exact(1)[0]

            assert sz == 0

            return None

        op = res[0]

        if op & 0xF0 != 0x30:

            return op

        sz = self._recv_len()

        topic_len = self._read_exact(2)

        topic_len = (
            topic_len[0] << 8
        ) | topic_len[1]

        topic = bytes(
            self._read_exact(topic_len)
        )

        sz -= topic_len + 2

        if op & 6:

            pid = self._read_exact(2)

            pid = pid[0] << 8 | pid[1]

            sz -= 2

        if sz < 0:

            raise MQTTException(
                "Mensaje MQTT invalido"
            )

        msg = bytes(
            self._read_exact(sz)
        )

        if self.cb is not None:

            self.cb(topic, msg)

        if op & 6 == 2:

            pkt = bytearray(
                b"\x40\x02\0\0"
            )

            struct.pack_into(
                "!H", pkt, 2, pid
            )

            self.sock.write(pkt)

        elif op & 6 == 4:

            assert 0

        return op

    # ==========================================
    # REVISAR MENSAJES SIN ESPERA INICIAL
    # ==========================================

    def check_msg(self):

        self.sock.setblocking(False)

        return self.wait_msg()
