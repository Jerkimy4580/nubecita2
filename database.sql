-- =========================================================
-- BASE DE DATOS PARA SISTEMA WEB DE ALQUILER DE AUTOS
-- SQL SERVER
-- Base usada por la conexión: inventario_db
-- =========================================================

USE inventario_db;
GO

IF OBJECT_ID('alquileres', 'U') IS NOT NULL DROP TABLE alquileres;
IF OBJECT_ID('clientes', 'U') IS NOT NULL DROP TABLE clientes;
IF OBJECT_ID('autos', 'U') IS NOT NULL DROP TABLE autos;
IF OBJECT_ID('usuarios', 'U') IS NOT NULL DROP TABLE usuarios;
GO

CREATE TABLE usuarios (
    id INT IDENTITY(1,1) PRIMARY KEY,
    nombre NVARCHAR(100) NOT NULL,
    usuario NVARCHAR(50) NOT NULL UNIQUE,
    password_hash NVARCHAR(255) NOT NULL,
    rol NVARCHAR(30) NOT NULL DEFAULT 'Administrador',
    creado_en DATETIME NOT NULL DEFAULT GETDATE()
);
GO

CREATE TABLE autos (
    id INT IDENTITY(1,1) PRIMARY KEY,
    placa NVARCHAR(20) NOT NULL UNIQUE,
    marca NVARCHAR(80) NOT NULL,
    modelo NVARCHAR(80) NOT NULL,
    anio INT NOT NULL,
    color NVARCHAR(50) NOT NULL,
    tipo NVARCHAR(50) NOT NULL,
    precio_dia DECIMAL(10,2) NOT NULL,
    estado NVARCHAR(30) NOT NULL DEFAULT 'Disponible',
    kilometraje INT NOT NULL DEFAULT 0,
    descripcion NVARCHAR(500) NULL,
    creado_en DATETIME NOT NULL DEFAULT GETDATE()
);
GO

CREATE TABLE clientes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    cedula NVARCHAR(20) NOT NULL UNIQUE,
    nombres NVARCHAR(120) NOT NULL,
    telefono NVARCHAR(30) NOT NULL,
    correo NVARCHAR(120) NULL,
    direccion NVARCHAR(200) NULL,
    creado_en DATETIME NOT NULL DEFAULT GETDATE()
);
GO

CREATE TABLE alquileres (
    id INT IDENTITY(1,1) PRIMARY KEY,
    auto_id INT NOT NULL,
    cliente_id INT NOT NULL,
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE NOT NULL,
    total DECIMAL(10,2) NOT NULL,
    estado NVARCHAR(30) NOT NULL DEFAULT 'Activo',
    observacion NVARCHAR(500) NULL,
    creado_en DATETIME NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_alquileres_autos FOREIGN KEY (auto_id) REFERENCES autos(id),
    CONSTRAINT FK_alquileres_clientes FOREIGN KEY (cliente_id) REFERENCES clientes(id)
);
GO

-- IMPORTANTE:
-- El usuario admin se crea automáticamente al ejecutar app.py.
-- Usuario inicial: admin
-- Contraseña inicial: admin123
GO
