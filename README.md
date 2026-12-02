# ♻️ Smart Waste Management

![Smart Waste Management](docs/imagenes/portada.png)

**Universidad Tecnológica de Panamá · Desarrollo de Software VIII · 2026**  
**Grupo #8 | Profesor: Tomas Calderón**

Sistema IoT ciberfísico para el monitoreo y control autónomo de un contenedor de residuos urbanos, desarrollado con Raspberry Pi Pico W, MicroPython, MQTT, SQLite, Streamlit y ThingSpeak.

## Contenido

1. [Descripción y objetivos](#1-descripción-y-objetivos)
2. [Equipo](#2-equipo)
3. [Arquitectura IoT](#3-arquitectura-iot)
4. [Hardware](#4-hardware)
5. [Funcionamiento](#5-funcionamiento)
6. [Estructura y programación](#6-estructura-y-programación)
7. [MQTT y seguridad](#7-mqtt-y-seguridad)
8. [Base de datos](#8-base-de-datos)
9. [Resiliencia](#9-resiliencia)
10. [Configuración cloud](#10-configuración-cloud)
11. [Dashboard](#11-dashboard)
12. [Instalación y ejecución](#12-instalación-y-ejecución)
13. [Consultas](#13-consultas)
14. [Pruebas finales](#14-pruebas-finales)
15. [Limitaciones](#15-limitaciones)
16. [Cumplimiento y entregables](#16-cumplimiento-y-entregables)

## 1. Descripción y objetivos

La gestión de residuos requiere conocer la disponibilidad de los contenedores y evitar aperturas cuando están llenos. El sistema mide el nivel de llenado, temperatura, humedad y presencia de personas; responde localmente y permite consultar y controlar el dispositivo a distancia. El escenario seleccionado corresponde a Smart Waste Management del proyecto final de DS8.

**Objetivo general:** implementar un sistema IoT distribuido que integre percepción, control reactivo, comunicación segura, persistencia y visualización.

Objetivos específicos:
- Medir variables físicas y ambientales periódicamente.
- Automatizar la tapa y las señales de advertencia.
- Mantener el control local ante interrupciones de comunicación.
- Recuperar telemetría pendiente conservando su identidad y fecha original cuando esté disponible.
- Registrar lecturas, eventos y respuestas a comandos; presentar históricos y reportes.

## 2. Equipo

| Integrante | Cédula | Responsabilidad y tema de sustentación |
|---|---|---|
| Marleni Barría | 8-977-1987 | Desarrollo integral e integración; exposición de arquitectura y resiliencia. |
| Ameth Díaz | 8-1012-447 | Tema asignado: circuito, sensores, actuadores, IRQ y temporizadores. |
| Yomayri Martínez | 8-1026-1938 | Tema asignado: backend, MQTT, TLS, SQLite, POO y consultas. |
| Carolina Rodríguez | 8-963-2307 | Tema asignado: Streamlit, ThingSpeak, TalkBack y reportes. |

Las asignaciones de sustentación no constituyen evidencia de contribuciones de programación.

## 3. Arquitectura IoT

```mermaid
flowchart TD
 S[HC-SR04 / DHT22 / PIR] --> P[Pico W - MicroPython]
 P --> A[LED RGB / Servo / Buzzer]
 P <--> Q[Cola local JSONL]
 P <-->|MQTT TLS 8883| M[EMQX Cloud]
 M <-->|Telemetría y comandos| B[Backend Python]
 B --> D[(SQLite)]
 D --> U[Streamlit]
 D --> C[consultar.py]
 U -->|Comandos MQTT| M
 B -->|HTTPS métricas| T[ThingSpeak]
 T -->|TalkBack vía HTTPS| B
 U --> R[Excel y PDF]
```

La capa de percepción adquiere datos y la capa de borde ejecuta decisiones sin depender de la nube. EMQX transporta mensajes entre clientes. El backend valida y persiste registros, y conecta con servicios cloud. La capa de aplicación presenta datos y permite enviar comandos. ThingSpeak no se conecta directamente a la Pico W: el backend actúa como puente.

### Flujo de datos

```mermaid
flowchart TD
 A[IRQ y temporizadores] --> B[Lectura de sensores]
 B --> C[Evaluar estado y actualizar actuadores]
 C --> D[Crear JSON con ID y timestamp]
 D --> E{MQTT disponible y cola vacía?}
 E -->|Sí| F[Publicar QoS 1]
 E -->|No| G[Guardar en JSONL]
 F --> H{PUBACK?}
 H -->|No| G
 H -->|Sí| I[Broker]
 G --> J[Reconectar y reenviar como recuperada]
 J --> K{PUBACK?}
 K -->|No| G2[Conservar pendiente]
 K -->|Sí| L[Eliminar primera pendiente]
 J --> I
 I --> M[Backend valida y deduplica]
 M --> N[(SQLite)]
 N --> O{Lectura normal vigente en orden temporal?}
 O -->|Sí| P[Eventos y actualización ThingSpeak]
 O -->|No| Q[Conservar histórico]
 N --> R[Dashboard y consultas]
```

## 4. Hardware

| Componente | Función | GPIO |
|---|---|---|
| HC-SR04 | Distancia a residuos | TRIG GP3, ECHO GP4 |
| DHT22 | Temperatura y humedad | GP2 |
| PIR | Movimiento | GP5 |
| Servo | Apertura y cierre | GP6 |
| LED RGB cátodo común | Estado de llenado | R GP10, G GP11, B GP12 |
| Buzzer | Alerta sonora | GP13 |

El LED utiliza resistencias de 220 Ω por canal. En hardware físico, ECHO del HC-SR04 requiere adaptación de nivel a 3,3 V; usar divisor de tensión adecuado y tierra común. Verificar alimentación del servo antes de trasladar el circuito simulado a hardware real. El archivo `diagram.json` conserva el circuito de Wokwi.

## 5. Funcionamiento

El llenado se estima como `100 * (profundidad - distancia) / profundidad`, limitado a 0–100 %, con profundidad de 100 cm. No representa una medición de masa ni de volumen real de residuos irregulares.

| Estado | Llenado | Respuesta |
|---|---|---|
| 🟢 DISPONIBLE | Menor de 70 % | LED verde, apertura automática por PIR en modo automático. |
| 🟡 CASI LLENO | 70 % a menos de 90 % | LED amarillo, advertencia visual. |
| 🔴 LLENO | 90 % o más | LED rojo, buzzer, tapa cerrada y apertura bloqueada. |
| ERROR | Medición ultrasónica inválida | Estado de seguridad, no autorizar apertura. |

El servo usa 0° cerrado y 90° abierto. En modo automático, la tapa se cierra tras el tiempo configurado de 3000 ms según la lógica de movimiento. El control remoto puede establecer un modo de apertura o cierre; la seguridad local prevalece cuando el contenedor está lleno o existe error.

### Temporización y eventos

| Tarea | Intervalo / disparador |
|---|---|
| Ultrasónico | 500 ms |
| Ambiente | 3000 ms |
| Reporte | 3000 ms |
| PIR | IRQ por flancos ascendente y descendente |
| Reenvío | Comprobación cada 1000 ms, máximo 3 por ciclo |

Las interrupciones y temporizadores establecen banderas; el bucle principal procesa el trabajo. No se ejecutan todas las tareas simultáneamente ni se garantiza tiempo real estricto. Las operaciones de red pueden retrasar el bucle y agrupar banderas.

## 6. Estructura y programación

```text
SmartWasteManagement/
├── .streamlit/config.toml
├── .gitignore
├── README.md
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── .env.example
│   ├── database.py
│   ├── models.py
│   ├── mqtt_client.py
│   ├── thingspeak_service.py
│   ├── consultar.py
│   ├── schema.sql
│   ├── emqx_ca.txt
│   └── requirements.txt
├── dashboard/
│   ├── app.py
│   ├── data_service.py
│   ├── mqtt_service.py
│   ├── components.py
│   ├── export_service.py
│   └── styles.css
└── wokwi/
    └── ProyectoFinal-DS8 (Final)/
        ├── main.py
        ├── config.example.py
        ├── sensors.py
        ├── actuators.py
        ├── logic.py
        ├── timers.py
        ├── mqtt_client.py
        ├── umqtt.py
        ├── storage.py
        ├── telemetry.py
        ├── emqx_ca.txt
        ├── diagram.json
        └── wokwi-project.txt
```

Los archivos privados `.env`, `config.py` de Wokwi y la base de datos se crean localmente y no se publican.

| Módulo | Responsabilidad |
|---|---|
| Wokwi `main.py` | Inicialización, ciclo principal y recepción de comandos. |
| `sensors.py` / `actuators.py` | Adquisición GPIO y control físico/PWM. |
| `logic.py` / `timers.py` | Reglas de seguridad, estados y temporización. |
| `mqtt_client.py` / `umqtt.py` (Wokwi) | Wi-Fi, NTP, TLS, MQTT, reconexión y protocolo. |
| `storage.py` / `telemetry.py` | Cola local, identidad, timestamps y reenvío. |
| `config.py` (ambos entornos) | Parámetros centralizados. |
| Backend `main.py` | Orquestación de servicios. |
| `models.py` | Modelos Contenedor, Lectura y Evento; validación. |
| `database.py` / `schema.sql` | Persistencia, migración, índices y consultas. |
| Backend `mqtt_client.py` | Suscripción, procesamiento, deduplicación y eventos. |
| `thingspeak_service.py` | API REST, métricas y comandos TalkBack. |
| `consultar.py` | Menú de consultas de SQLite. |
| Dashboard `app.py` / `styles.css` | Navegación e interfaz. |
| `data_service.py` | Consultas, fechas, estadísticas y actividad reciente. |
| `mqtt_service.py` | Publicación de comandos. |
| `components.py` / `export_service.py` | Gráficas y exportaciones. |

La programación modular separa responsabilidades y facilita pruebas. La POO se evidencia en `Database`, `Lectura`, `ClienteMQTT`, `ThingSpeakService` y `DataService`: encapsulan estado y comportamiento; los servicios colaboran mediante composición. No es necesario afirmar que todo el firmware usa clases: gran parte está organizada mediante funciones y módulos. La orientación a eventos se evidencia en IRQ, temporizadores y callbacks MQTT.

## 7. MQTT y seguridad

EMQX Cloud utiliza TLS en el puerto 8883, autenticación y certificado CA. Los clientes deben tener identificadores distintos. El backend utiliza sesión persistente MQTT 3.1.1 y suscripción QoS 1. La Pico W publica telemetría QoS 1; los comandos y respuestas emplean QoS 0 en la implementación actual.

| Tópico | Uso |
|---|---|
| `swm/contenedor/datos` | Lecturas, estados y respuestas. |
| `swm/contenedor/comandos` | Solicitudes de control. |

Ejemplo ilustrativo de telemetría (no es una captura de prueba):

```json
{"tipo":"lectura","id_lectura":"ejemplo_1","id_dispositivo":"pico_demo","timestamp":"2026-12-02T16:00:00Z","recuperada":false,"distancia":25.0,"llenado":75.0,"temperatura":24.0,"humedad":40.0,"movimiento":false,"estado":"CASI LLENO","tapa_abierta":false}
```

Los comandos disponibles son abrir, cerrar y consultar estado. Para pruebas usar los botones de Streamlit o los comandos de TalkBack compatibles con el firmware. La publicación de un comando no confirma su ejecución: verificar la respuesta y el estado físico simulado.

## 8. Base de datos

```mermaid
erDiagram
 CONTENEDORES ||--o{ LECTURAS : registra
 CONTENEDORES ||--o{ EVENTOS : genera
 CONTENEDORES {
 int id_contenedor PK
 string nombre
 string ubicacion
 float profundidad
 string fecha_registro
 }
 LECTURAS {
 int id_lectura PK
 int id_contenedor FK
 string id_lectura_origen UK
 string id_dispositivo
 float distancia
 float llenado
 float temperatura
 float humedad
 int movimiento
 string estado
 int tapa_abierta
 int recuperada
 string timestamp
 string timestamp_recepcion
 int hora_sincronizada
 }
 EVENTOS {
 int id_evento PK
 int id_contenedor FK
 string tipo_evento
 string descripcion
 string comando
 string resultado
 string timestamp
 }
```

`schema.sql` define tablas, restricciones e índices iniciales. `database.py` inicializa y migra la base, agrega los campos de resiliencia y el índice único de identidad. Las operaciones se ejecutan con transacciones SQLite. La fecha original se normaliza a UTC; si no existe hora sincronizada se usa recepción como referencia y se identifica ese origen. El dashboard presenta fechas en America/Panama. Los registros anteriores a la migración no adquieren retrospectivamente una hora original verificable.

Consultas SQL de diagnóstico (solo lectura):

```sql
SELECT recuperada, COUNT(*) FROM lecturas GROUP BY recuperada;
SELECT id_lectura_origen, COUNT(*) FROM lecturas
WHERE id_lectura_origen IS NOT NULL GROUP BY id_lectura_origen HAVING COUNT(*) > 1;
SELECT id_lectura, estado, timestamp, timestamp_recepcion
FROM lecturas WHERE recuperada = 1 ORDER BY timestamp DESC LIMIT 20;
SELECT * FROM eventos ORDER BY id_evento DESC LIMIT 20;
```

## 9. Resiliencia

1. La Pico W genera una identidad por dispositivo, sesión y secuencia, con fecha NTP cuando está disponible.
2. Si no hay conexión, o existe una cola anterior, guarda la lectura en `lecturas_pendientes.jsonl`.
3. La reconexión es automática. Se reenvía primero la lectura más antigua, marcada como recuperada, conservando identidad y fecha.
4. Solo se retira de la cola tras confirmación MQTT PUBACK.
5. SQLite evita insertar dos veces el mismo identificador mediante índice único y `ON CONFLICT DO NOTHING`.
6. Las lecturas recuperadas alimentan el histórico, no sustituyen el estado actual ni generan alertas actuales o actualizaciones de ThingSpeak.

La cola admite hasta 300 lecturas; al alcanzar el límite se descarta la más antigua. PUBACK confirma recepción por el broker, no una transacción SQLite. La solución demuestra recuperación ante cortes de red, no garantía absoluta frente a apagados o fallos de almacenamiento.

## 10. Configuración cloud

### EMQX Cloud

Crear un despliegue MQTT con TLS, obtener el hostname y certificado CA, crear credenciales y autorizar publicación/suscripción en los dos tópicos. Configurar los mismos tópicos en ambos entornos y usar IDs distintos para backend, dispositivo y clientes de prueba. Copiar el certificado CA correspondiente en backend y Wokwi. No publicar contraseñas.

### ThingSpeak

Crear un canal y habilitar siete campos:

| Campo | Variable |
|---|---|
| 1 | Llenado (%) |
| 2 | Temperatura (°C) |
| 3 | Humedad (%) |
| 4 | Distancia (cm) |
| 5 | Movimiento (0/1) |
| 6 | Tapa (0/1) |
| 7 | Estado (0 disponible, 1 casi lleno, 2 lleno, 3 error) |

Configurar Channel ID, Write API Key y Read API Key en `.env`. Crear gráficas, indicadores y medidores en la vista del canal. Mantenerlo privado si contiene información no destinada al público. El backend envía la última lectura normal elegible con intervalo mínimo configurado de 20 segundos; no replica todo el historial SQLite.

### TalkBack

Crear un TalkBack, asociar el canal para registro si corresponde y configurar su ID y API Key en `.env`. Agregar comandos `abrir`, `cerrar` o `estado` según la lógica implementada. El backend consulta la cola mediante HTTPS cada 5 segundos como mínimo cuando dispone de MQTT, y reenvía comandos a la Pico W. Comprobar respuesta del dispositivo y registro en SQLite. La extracción de un comando de TalkBack no garantiza su ejecución.

## 11. Dashboard

| Sección | Funcionalidad |
|---|---|
| Monitoreo | Nivel, distancia, temperatura, humedad, movimiento, tapa, estado y actividad reciente. |
| Análisis histórico | Gráficas, estadísticas, filtro de lecturas normales/recuperadas y reportes. |
| Eventos y alertas | Historial de cambios y comandos. |
| Control remoto | Abrir, cerrar y consultar estado; verificar respuestas. |

La interfaz separa actividad de comunicación (recepción normal en los últimos 15 s) y vigencia de la medición. Una lectura atrasada puede coexistir con recepción reciente. La advertencia temporal no debe interpretarse como desconexión física. Los reportes Excel y PDF incluyen información histórica; la proporción recuperada no es una tasa de éxito de recuperación.

## 12. Instalación y ejecución

Requisitos: Python 3.14 (entorno utilizado), PowerShell, acceso a Internet, cuenta Wokwi, broker MQTT TLS y opcionalmente ThingSpeak/TalkBack. Ejecutar desde la raíz del repositorio. No instalar módulos MicroPython en el entorno CPython.

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m pip check
Copy-Item backend/.env.example backend/.env
Copy-Item 'wokwi/ProyectoFinal-DS8 (Final)/config.example.py' 'wokwi/ProyectoFinal-DS8 (Final)/config.py'
```

Los dos comandos Copy-Item son para instalación nueva: no sobrescribir configuraciones existentes. Completar credenciales, tópicos, certificados y los identificadores. Habilitar `THINGSPEAK_ENABLED=True` solo después de configurar el canal y TalkBack. Para ejecutar Wokwi, importar los archivos de la subcarpeta en un proyecto Pico W MicroPython, incluyendo `diagram.json`, el `config.py` local y certificado CA. Iniciar la simulación y observar la consola.

**Terminal 1 (backend):**

```powershell
.\.venv\Scripts\Activate.ps1
python backend/main.py
```

**Terminal 2 (dashboard):**

```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run dashboard/app.py
```

Abrir http://127.0.0.1:8501. Si PowerShell impide activar el entorno, ejecutar la política de alcance Process indicada arriba en esa terminal. El backend inicializa SQLite automáticamente. Para detener, Ctrl+C en cada terminal y detener Wokwi.

## 13. Consultas

En una tercera terminal, desde la raíz:

```powershell
.\.venv\Scripts\Activate.ps1
python backend/consultar.py
```

El menú permite consultar últimas lecturas, eventos, estado del contenedor, estadísticas, comandos y datos del contenedor, además de salir. Seleccionar el número mostrado por el menú para cada opción. Puede utilizarse con el backend activo o para revisar datos ya almacenados sin conexión al broker. Para distinguir recuperadas y normales usar también el filtro del dashboard o las consultas SQL anteriores. No se presupone que el menú original tenga un filtro específico de recuperación.

## 14. Pruebas finales

### Pruebas de módulos

Desde la raíz, con el entorno activo:

```powershell
python -m pip check
python -m compileall -q backend dashboard
python backend/models.py
python backend/database.py
python dashboard/data_service.py
python dashboard/export_service.py
```

La prueba de base de datos puede inicializar o migrar la base local; respaldarla antes de ejecutarla sobre datos importantes. La prueba de exportación puede generar archivos locales. No ejecutar firmware MicroPython directamente con CPython.

### Pruebas de integración

Mantener Wokwi, backend y Streamlit activos. Esperar a que lleguen lecturas normales antes de empezar. Registrar los resultados de cada prueba.

| Prueba | Procedimiento | Resultado esperado |
|---|---|---|
| Disponible | Distancia 100 cm | Verde, llenado cercano a 0 %. |
| Advertencia | Distancia 25 cm | Amarillo, aproximadamente 75 %. |
| Lleno | Distancia 5 cm | Rojo, buzzer, aproximadamente 95 %. |
| Movimiento | Con distancia 100 cm activar PIR y esperar cierre | Servo abre en modo automático y cierra según temporización. |
| Seguridad | Con distancia 5 cm activar PIR y solicitar abrir | Tapa permanece cerrada. |
| Ambiente | Cambiar DHT22 a 24 °C y 40 % | Valores en consola, SQLite y dashboard. |
| Control remoto | Con contenedor disponible, abrir, cerrar y consultar desde Streamlit | Respuesta y registro del comando. |
| Cloud | Esperar intervalo de actualización y revisar canal | Campos actualizados. |
| TalkBack | Encolar comando válido con contenedor disponible | Backend lo transmite; verificar respuesta y actuador. |
| Desconexión | Interrumpir comunicación Wi-Fi de la simulación sin detenerla | Control local y cola pendiente; dashboard sin recepción normal reciente tras 15 s. |
| Estados offline | Cambiar 100 → 25 → 5 → 100 cm, esperar registro local en cada estado | Señales y seguridad siguen funcionando. |
| Recuperación | Restaurar Wi-Fi y esperar reenvío | PUBACK, cola vacía, registros recuperados con fecha original cuando exista. |
| Deduplicación | Revisar consulta SQL de IDs duplicados y consola | Ningún ID no nulo repetido. |
| Reinicio | Reiniciar Wokwi con red disponible | Nueva sesión e IDs distintos, nuevas lecturas aceptadas. |
| Historial | Filtrar recuperadas en Streamlit | Registros históricos sin reemplazar estado actual. |
| Consultas | Ejecutar consultar.py y recorrer menú | Registros y estadísticas accesibles. |
| Reportes | Exportar Excel y PDF y abrirlos | Archivos legibles con fechas y registros. |

Las pruebas funcionales e integración fueron confirmadas por el equipo durante el desarrollo. Como evidencia textual de una ejecución, se registraron 1001 lecturas (990 normales y 11 recuperadas), 64 eventos y 109 segundos de diferencia entre fecha original y recepción de una lectura. Son cifras de una prueba, no valores fijos. `pip check` devolvió `No broken requirements found.` No se ha comprobado una instalación limpia en otro equipo.

### Evidencias visuales

Los diagramas Mermaid anteriores son renderizables en GitHub. Las capturas seleccionadas del funcionamiento real del proyecto se encuentran en la carpeta [docs/imagenes](docs/imagenes/). Estas evidencias complementan la documentación técnica y pueden consultarse directamente en el repositorio. Se mantienen como archivos independientes, sin insertarlas en el README. Antes de publicar, verificar que no contengan contraseñas ni claves API visibles.

## 15. Limitaciones

- Simulación, no validación eléctrica ni despliegue industrial real.
- Diferencia observada entre reloj simulado y recepción; no se ha aislado su causa. La actividad reciente es un indicador indirecto de comunicación, no prueba de conectividad física.
- Cola limitada a 300 lecturas; operaciones de red bloqueantes pueden retrasar muestreo. No se garantiza recuperación tras reinicio de simulación ni ante corrupción de archivos.
- Identidades diferenciadas en reinicios probados; no garantía matemática de unicidad ante cualquier reinicio offline.
- QoS 1 admite duplicados; deduplicación en SQLite. PUBACK no equivale a confirmación extremo a extremo.
- Comandos QoS 0 y TalkBack sin garantía de ejecución; comprobar respuesta.
- Los eventos históricos no se reconstruyen a partir de lecturas recuperadas.
- Credenciales privadas excluidas mediante `.gitignore`; comprobar también archivos rastreados e historial Git. Rotar credenciales expuestas y revisar `wokwi-project.txt` y ZIP antes de compartir.

Mejoras futuras: sincronización periódica del reloj, confirmación de persistencia extremo a extremo, recuperación de archivos dañados, pruebas automatizadas y validación en hardware físico.

## 16. Cumplimiento y entregables

Matriz basada en el documento Proyecto Final – Desarrollo de Software VIII (UTP).

| Requisito | Evidencia de implementación |
|---|---|
| Escenario IoT ciberfísico | Smart Waste Management, arquitectura y flujo anteriores. |
| Wokwi, Pico W y MicroPython | Subcarpeta Wokwi y diagram.json. |
| Tres sensores y tres actuadores | Tabla GPIO, sensors.py y actuators.py. |
| Código modular documentado, GPIO y control reactivo | Módulos de firmware y lógica de estados. |
| Eventos, IRQ y temporizadores asíncronos | sensors.py, timers.py y callbacks MQTT. |
| Lecturas en tiempo real | Ciclo de adquisición y reportes periódicos. |
| MQTT | Clientes MicroPython y Python, EMQX TLS. |
| Base de datos, timestamps, eventos y comandos | schema.sql, database.py, models.py. |
| Consultas históricas | consultar.py, data_service.py y dashboard. |
| Almacenamiento local resiliente | storage.py y telemetry.py. |
| Cloud, visualización y comandos bidireccionales | ThingSpeak, TalkBack y Streamlit. |

### Lista de entrega

- [x] Código fuente desarrollado y dependencias documentadas.
- [x] Scripts SQL y descripción de arquitectura y flujo de datos.
- [x] README con configuración cloud, ejecución y pruebas.
- [x] Evidencias visuales recopiladas en `docs/imagenes/`, según confirmación del equipo.
- [ ] Preparar ZIP Wokwi de entrega sin credenciales expuestas.
- [ ] Confirmar aportes reales de cada participante en la entrega privada y en requirements.txt según indicación docente.
- [ ] Publicar código en GitHub y entregar en Teams.
- [ ] Sustentación oral.

| Criterio docente | Peso |
|---|---:|
| Funcionamiento completo | 30 % |
| Calidad del código | 10 % |
| Integración | 5 % |
| Documentación | 5 % |
| Sustentación | 50 % |

## Conclusión

Smart Waste Management integra percepción, control local, mensajería segura, persistencia, visualización y control remoto. Las pruebas confirmadas muestran que el sistema conserva su lógica de seguridad durante cortes de comunicación y recupera lecturas pendientes al restablecerse la conexión. La separación de fechas, actividad y vigencia permite interpretar correctamente el histórico y las limitaciones de la simulación.
