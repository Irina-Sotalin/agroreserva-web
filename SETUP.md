# AgroReserva: puesta en marcha

Guía para replicar el proyecto en tu computadora.

## 1. Requisitos

- Python 3.10 o superior.
- PostgreSQL (versión 14 o superior) con pgAdmin.
- Git.

## 2. Clonar el repositorio

```bash
git clone https://github.com/Irina-Sotalin/agroreserva-web.git
cd agroreserva-web
```

## 3. Crear la base de datos

1. En pgAdmin, clic derecho en **Databases** → **Create** → **Database…**.
2. Nombre: `agroreserva`.
3. Selecciona la base `agroreserva` y abre el **Query Tool**.
4. Abre el archivo `sql/database.sql` y ejecútalo con `F5`.
5. Carga los datos de prueba (los `INSERT`) en el mismo orden: primero Clientes, Zonas_Mesas y Menu_Platos, y al final Reservas.

## 4. Configurar las credenciales

1. Copia el archivo de ejemplo:

   ```bash
   cp .env.example .env
   ```

2. Abre `.env` y reemplaza `DB_PASS` por la contraseña de tu PostgreSQL.

El archivo `.env` es personal: no lo subas al repositorio.

## 5. Instalar las dependencias

```bash
py -m pip install -r app/requirements.txt
```

## 6. Ejecutar la aplicación

Desde la raíz del repositorio:

```bash
py -m streamlit run app/app.py
```

Abre en el navegador la dirección que aparece (normalmente `http://localhost:8501`).

## Solución de problemas

| Mensaje | Causa probable |
|---|---|
| `no password supplied` | No existe el archivo `.env` o `DB_PASS` está vacío. |
| `password authentication failed` | La contraseña de `.env` no coincide con la de PostgreSQL. |
| `database "agroreserva" does not exist` | No se creó la base de datos (paso 3). |
| `connection refused` | PostgreSQL no está en ejecución (revisa `services.msc`). |
| `streamlit: command not found` | Usa `py -m streamlit` en lugar de `streamlit`. |
