# Sistema Web de Alquiler de Autos en Python + SQL Server

Este proyecto es una aplicación web hecha con **Python Flask**, interfaz gráfica en **HTML/CSS** y conexión a **SQL Server**.

## Funcionalidades

- Login de usuario.
- Panel principal con estadísticas.
- Registro de autos.
- Listado de autos desde SQL Server.
- Edición de autos.
- Eliminación de autos.
- Registro de clientes.
- Registro de alquileres.
- Al registrar un alquiler, el auto cambia a estado `Alquilado`.

## Acceso inicial

```txt
Usuario: admin
Contraseña: admin123
```

El usuario se crea automáticamente al ejecutar el sistema por primera vez.

## Conexión SQL Server

La conexión está configurada en el archivo `.env`:

```txt
DB_DRIVER=ODBC Driver 17 for SQL Server
DB_SERVER=18.226.60.160,1433
DB_DATABASE=inventario_db
DB_UID=sa
DB_PWD=Galoalcivar@
DB_TRUST_CERTIFICATE=yes
```

Si tu SQL Server cambia, modifica esos datos en el archivo `.env`.

## Requisitos

Debes tener instalado:

1. Python 3.10 o superior.
2. ODBC Driver 17 for SQL Server.
3. Conexión activa al servidor SQL Server.

## Cómo ejecutar en Windows

Opción fácil:

1. Descomprime el ZIP.
2. Entra a la carpeta del proyecto.
3. Haz doble clic en `ejecutar.bat`.
4. Se abrirá el navegador en:

```txt
http://127.0.0.1:5000
```

Opción manual:

```bash
pip install -r requirements.txt
python app.py
```

## Base de datos

El sistema crea automáticamente las tablas si no existen:

- `usuarios`
- `autos`
- `clientes`
- `alquileres`

También se incluye el archivo `database.sql` por si deseas crear las tablas manualmente desde SQL Server Management Studio.

## Comprobar que los autos se guardan en la base de datos

Después de agregar un auto desde la página web, puedes verificarlo con esta consulta SQL:

```sql
SELECT * FROM autos ORDER BY id DESC;
```

## Estructura del proyecto

```txt
alquiler_autos_web/
│── app.py
│── requirements.txt
│── .env
│── database.sql
│── ejecutar.bat
│── README.md
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── autos.html
│   ├── auto_form.html
│   ├── clientes.html
│   └── alquileres.html
│
└── static/
    ├── css/
    │   └── styles.css
    └── js/
        └── main.js
```
