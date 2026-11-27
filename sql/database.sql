CREATE DATABASE IF NOT EXISTS agroreserva_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE agroreserva_db;

CREATE TABLE Clientes (
    id_cliente INT AUTO_INCREMENT PRIMARY KEY,
    cedula VARCHAR(15) NOT NULL UNIQUE,
    nombres VARCHAR(100) NOT NULL,
    telefono VARCHAR(20) NOT NULL,
    correo VARCHAR(100)
);

CREATE TABLE Zonas_Mesas (
    id_zona INT AUTO_INCREMENT PRIMARY KEY,
    nombre_zona VARCHAR(60) NOT NULL UNIQUE,
    capacidad_maxima INT NOT NULL CHECK (capacidad_maxima > 0),
    estado_zona ENUM('Disponible', 'Mantenimiento') NOT NULL DEFAULT 'Disponible'
);

CREATE TABLE Menu_Platos (
    id_plato INT AUTO_INCREMENT PRIMARY KEY,
    nombre_plato VARCHAR(100) NOT NULL UNIQUE,
    categoria VARCHAR(50) NOT NULL,
    precio_unitario DECIMAL(10, 2) NOT NULL CHECK (precio_unitario > 0)
);

CREATE TABLE Reservas (
    id_reserva INT AUTO_INCREMENT PRIMARY KEY,
    id_cliente INT NOT NULL,
    id_zona INT NOT NULL,
    id_plato INT NOT NULL,
    fecha_reserva DATE NOT NULL,
    cantidad_personas INT NOT NULL CHECK (cantidad_personas > 0),
    estado_reserva ENUM('Pendiente', 'Confirmada', 'Cancelada') NOT NULL DEFAULT 'Pendiente',
    CONSTRAINT fk_reserva_cliente FOREIGN KEY (id_cliente) REFERENCES Clientes(id_cliente)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_reserva_zona FOREIGN KEY (id_zona) REFERENCES Zonas_Mesas(id_zona)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_reserva_plato FOREIGN KEY (id_plato) REFERENCES Menu_Platos(id_plato)
        ON UPDATE CASCADE ON DELETE RESTRICT
);