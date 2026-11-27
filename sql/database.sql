-- 1. Tabla Clientes
CREATE TABLE Clientes (
    id_cliente SERIAL PRIMARY KEY,
    cedula VARCHAR(15) NOT NULL UNIQUE,
    nombres VARCHAR(100) NOT NULL,
    telefono VARCHAR(20) NOT NULL,
    correo VARCHAR(100)
);

-- 2. Tabla Zonas_Mesas
CREATE TABLE Zonas_Mesas (
    id_zona SERIAL PRIMARY KEY,
    nombre_zona VARCHAR(60) NOT NULL UNIQUE,
    capacidad_maxima INT NOT NULL CHECK (capacidad_maxima > 0),
    estado_zona VARCHAR(20) NOT NULL DEFAULT 'Disponible'
        CHECK (estado_zona IN ('Disponible', 'Mantenimiento'))
);

-- 3. Tabla Menu_Platos
CREATE TABLE Menu_Platos (
    id_plato SERIAL PRIMARY KEY,
    nombre_plato VARCHAR(100) NOT NULL UNIQUE,
    categoria VARCHAR(50) NOT NULL,
    precio_unitario DECIMAL(10, 2) NOT NULL CHECK (precio_unitario > 0)
);

-- 4. Tabla Reservas
CREATE TABLE Reservas (
    id_reserva SERIAL PRIMARY KEY,
    id_cliente INT NOT NULL,
    id_zona INT NOT NULL,
    id_plato INT NOT NULL,
    fecha_reserva DATE NOT NULL,
    cantidad_personas INT NOT NULL CHECK (cantidad_personas > 0),
    estado_reserva VARCHAR(20) NOT NULL DEFAULT 'Pendiente'
        CHECK (estado_reserva IN ('Pendiente', 'Confirmada', 'Cancelada')),
    CONSTRAINT fk_reserva_cliente FOREIGN KEY (id_cliente) REFERENCES Clientes(id_cliente)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_reserva_zona FOREIGN KEY (id_zona) REFERENCES Zonas_Mesas(id_zona)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_reserva_plato FOREIGN KEY (id_plato) REFERENCES Menu_Platos(id_plato)
        ON UPDATE CASCADE ON DELETE RESTRICT
);