
-- ==========================================
-- SMART WASTE MANAGEMENT
-- ESTRUCTURA DE BASE DE DATOS
-- SQLite
-- ==========================================

PRAGMA foreign_keys = ON;


-- ==========================================
-- TABLA DE CONTENEDORES
-- ==========================================

CREATE TABLE IF NOT EXISTS contenedores (

    id_contenedor INTEGER PRIMARY KEY AUTOINCREMENT,

    nombre TEXT NOT NULL,

    ubicacion TEXT NOT NULL,

    profundidad REAL NOT NULL CHECK (profundidad > 0),

    fecha_registro TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);


-- ==========================================
-- TABLA DE LECTURAS
-- ==========================================

CREATE TABLE IF NOT EXISTS lecturas (

    id_lectura INTEGER PRIMARY KEY AUTOINCREMENT,

    id_contenedor INTEGER NOT NULL,

    -- Identificador original generado por la Pico W

    id_lectura_origen TEXT,

    -- Identificacion del dispositivo IoT

    id_dispositivo TEXT,

    -- Mediciones de los sensores

    distancia REAL,

    llenado REAL CHECK (llenado BETWEEN 0 AND 100),

    temperatura REAL,

    humedad REAL CHECK (humedad BETWEEN 0 AND 100),

    movimiento INTEGER NOT NULL CHECK (movimiento IN (0, 1)),

    estado TEXT NOT NULL,

    tapa_abierta INTEGER NOT NULL CHECK (tapa_abierta IN (0, 1)),

    -- Indicador de almacenamiento resiliente

    recuperada INTEGER NOT NULL DEFAULT 0
        CHECK (recuperada IN (0, 1)),

    -- Fecha y hora original de la medicion
    -- Si no existe, se utiliza la hora de recepcion

    timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Fecha y hora de recepcion en el backend

    timestamp_recepcion TEXT DEFAULT CURRENT_TIMESTAMP,

    -- Indicador de disponibilidad de hora original

    hora_sincronizada INTEGER NOT NULL DEFAULT 0
        CHECK (hora_sincronizada IN (0, 1)),

    FOREIGN KEY (id_contenedor)
        REFERENCES contenedores(id_contenedor)

);


-- ==========================================
-- TABLA DE EVENTOS
-- ==========================================

CREATE TABLE IF NOT EXISTS eventos (

    id_evento INTEGER PRIMARY KEY AUTOINCREMENT,

    id_contenedor INTEGER NOT NULL,

    tipo_evento TEXT NOT NULL,

    descripcion TEXT NOT NULL,

    comando TEXT,

    resultado TEXT,

    timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (id_contenedor)
        REFERENCES contenedores(id_contenedor)

);


-- ==========================================
-- INDICES PARA OPTIMIZAR CONSULTAS
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_lecturas_timestamp
ON lecturas(timestamp);

CREATE INDEX IF NOT EXISTS idx_lecturas_contenedor
ON lecturas(id_contenedor);

CREATE INDEX IF NOT EXISTS idx_eventos_timestamp
ON eventos(timestamp);

CREATE INDEX IF NOT EXISTS idx_eventos_contenedor
ON eventos(id_contenedor);


-- ==========================================
-- INDICES DE TELEMETRIA RESILIENTE
-- ==========================================

-- Los indices de los nuevos campos se crean
-- desde database.py despues de verificar y
-- migrar la estructura de la base de datos.
--
-- Esto permite conservar la compatibilidad
-- con bases de datos creadas anteriormente.


-- ==========================================
-- REGISTRO DEL CONTENEDOR INICIAL
-- ==========================================

INSERT OR IGNORE INTO contenedores (
    id_contenedor,
    nombre,
    ubicacion,
    profundidad
)
VALUES (
    1,
    'Contenedor Inteligente 01',
    'Simulacion Wokwi',
    100
);
