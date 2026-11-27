-- Clientes
INSERT INTO Clientes (cedula, nombres, telefono, correo) VALUES
('0912345678', 'Ana Pérez',        '0991234567', 'ana.perez@correo.com'),
('0923456789', 'Luis Mora',        '0982345678', 'luis.mora@correo.com'),
('0934567890', 'María Castillo',   '0973456789', NULL),
('0945678901', 'Carlos Vega',      '0964567890', 'carlos.vega@correo.com'),
('0956789012', 'Sofía Andrade',    '0955678901', 'sofia.andrade@correo.com');

-- Zonas_Mesas
INSERT INTO Zonas_Mesas (nombre_zona, capacidad_maxima, estado_zona) VALUES
('Terraza',          4,  'Disponible'),
('Salón principal',  8,  'Disponible'),
('Área de jardín',   20, 'Disponible'),
('Cabaña 1',         6,  'Disponible'),
('Cabaña 2',         6,  'Mantenimiento');

-- Menu_Platos
INSERT INTO Menu_Platos (nombre_plato, categoria, precio_unitario) VALUES
('Hornado con mote',    'Plato fuerte', 12.50),
('Fritada',             'Plato fuerte', 11.00),
('Ceviche de camarón',  'Entrada',       9.50),
('Encebollado',         'Sopa',          6.00),
('Jugo de maracuyá',    'Bebida',        2.50);

-- Reservas (se usan subconsultas para no depender de los IDs)
INSERT INTO Reservas (id_cliente, id_zona, id_plato, fecha_reserva, cantidad_personas, estado_reserva) VALUES
((SELECT id_cliente FROM Clientes WHERE cedula='0912345678'),
 (SELECT id_zona FROM Zonas_Mesas WHERE nombre_zona='Terraza'),
 (SELECT id_plato FROM Menu_Platos WHERE nombre_plato='Hornado con mote'),
 '2026-12-05', 4, 'Confirmada'),
((SELECT id_cliente FROM Clientes WHERE cedula='0923456789'),
 (SELECT id_zona FROM Zonas_Mesas WHERE nombre_zona='Salón principal'),
 (SELECT id_plato FROM Menu_Platos WHERE nombre_plato='Fritada'),
 '2026-12-06', 6, 'Pendiente'),
((SELECT id_cliente FROM Clientes WHERE cedula='0934567890'),
 (SELECT id_zona FROM Zonas_Mesas WHERE nombre_zona='Área de jardín'),
 (SELECT id_plato FROM Menu_Platos WHERE nombre_plato='Ceviche de camarón'),
 '2026-12-12', 10, 'Confirmada'),
((SELECT id_cliente FROM Clientes WHERE cedula='0945678901'),
 (SELECT id_zona FROM Zonas_Mesas WHERE nombre_zona='Cabaña 1'),
 (SELECT id_plato FROM Menu_Platos WHERE nombre_plato='Encebollado'),
 '2026-12-19', 2, 'Pendiente'),
((SELECT id_cliente FROM Clientes WHERE cedula='0956789012'),
 (SELECT id_zona FROM Zonas_Mesas WHERE nombre_zona='Terraza'),
 (SELECT id_plato FROM Menu_Platos WHERE nombre_plato='Jugo de maracuyá'),
 '2026-12-24', 3, 'Cancelada');