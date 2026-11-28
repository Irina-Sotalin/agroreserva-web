"""AgroReserva: sistema de gestión de reservas para restaurante campestre.

Ejecutar desde la raíz del repositorio:
    py -m streamlit run app/app.py

Este archivo contiene la interfaz (Streamlit) y las validaciones del servidor.
La conexión y las consultas básicas están en db.py.
"""
import re
from datetime import date

import pandas as pd
import psycopg2
import streamlit as st
from psycopg2 import errors as pg_errors

from db import consultar, ejecutar

# Valores permitidos para estado_reserva. Coinciden con el CHECK de la base de datos.
ESTADOS_RESERVA = ["Pendiente", "Confirmada", "Cancelada"]

# Campos del formulario de cliente (se usan para limpiarlos tras un registro exitoso).
CAMPOS_CLIENTE = ("c_cedula", "c_nombres", "c_telefono", "c_correo")

# Colores para el estado de cada reserva en las tablas.
COLOR_ESTADO = {
    "Pendiente": "color: #e0a800; font-weight: 600;",
    "Confirmada": "color: #3fb950; font-weight: 600;",
    "Cancelada": "color: #f85149; font-weight: 600;",
}

st.set_page_config(page_title="AgroReserva", page_icon=":seedling:", layout="wide")

# Estilos: fondo, encabezado, tarjetas, pestañas, campos y botones.
st.markdown(
    """
    <style>
        .block-container { padding: 2rem 3rem 3rem; max-width: 100%; }

        .hero {
            background: linear-gradient(120deg, #1d4d32 0%, #2e7d4f 55%, #3d9963 100%);
            color: #ffffff; padding: 1.8rem 2.2rem; border-radius: 18px;
            margin-bottom: 1.6rem; box-shadow: 0 10px 30px rgba(0, 0, 0, .25);
        }
        .hero .kicker {
            text-transform: uppercase; letter-spacing: .12em; font-size: .72rem;
            opacity: .85; margin-bottom: .35rem;
        }
        .hero h1 { margin: 0; font-size: 1.9rem; font-weight: 700; color: #ffffff; }
        .hero p { margin: .45rem 0 0; opacity: .92; font-size: .95rem; }

        div[data-testid="stMetric"] {
            background: #17201c;
            border: 1px solid rgba(255, 255, 255, .06);
            border-left: 4px solid #2e7d4f;
            padding: 1rem 1.2rem; border-radius: 14px;
        }
        div[data-testid="stMetricLabel"] p { font-size: .85rem; opacity: .75; }
        div[data-testid="stMetricValue"] { font-weight: 700; }

        div[data-baseweb="tab-list"] { gap: .4rem; border-bottom: 1px solid rgba(255,255,255,.08); }
        button[data-baseweb="tab"] {
            font-weight: 600; font-size: .95rem; padding: .6rem 1.1rem;
            border-radius: 10px 10px 0 0;
        }
        div[data-baseweb="tab-highlight"] { background-color: #3fb950 !important; height: 3px !important; }

        div[data-testid="stForm"] {
            border-radius: 16px !important;
            border: 1px solid rgba(255, 255, 255, .08) !important;
            background: #17201c;
            padding: 1.6rem 1.6rem .8rem;
        }
        .section-title { font-size: 1.35rem; font-weight: 700; margin: .2rem 0 .1rem; }
        .section-desc { color: #9aa8a0; font-size: .9rem; margin-bottom: 1rem; }

        div[data-baseweb="input"] > div,
        div[data-baseweb="select"] > div,
        div[data-baseweb="base-input"] {
            border-radius: 10px !important;
        }

        div[data-testid="stFormSubmitButton"] button,
        .stFormSubmitButton button {
            background: linear-gradient(120deg, #2e7d4f, #3d9963);
            color: #ffffff; border: none;
            border-radius: 999px; padding: .6rem 2rem; font-weight: 600;
            box-shadow: 0 4px 12px rgba(46, 125, 79, .35);
            transition: transform .15s ease, box-shadow .2s ease, filter .2s ease;
        }
        div[data-testid="stFormSubmitButton"] button:hover,
        .stFormSubmitButton button:hover {
            color: #ffffff; filter: brightness(1.08);
            transform: translateY(-2px); box-shadow: 0 8px 18px rgba(46, 125, 79, .45);
        }
        div[data-testid="stFormSubmitButton"] button:active,
        .stFormSubmitButton button:active { transform: translateY(0); }

        section[data-testid="stSidebar"] { border-right: 1px solid rgba(255,255,255,.06); }
        .brand { font-size: 1.25rem; font-weight: 700; margin-bottom: 0; }
        .brand-sub { color: #9aa8a0; font-size: .85rem; margin-top: .1rem; }

        .hint { color: #8a9891; font-size: .82rem; margin-top: -.5rem; margin-bottom: .6rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


# Validaciones del servidor.
# Devuelven un diccionario {campo: mensaje}. Vacío significa que todo es válido.
# El nombre del campo coincide con la key del widget, para poder marcarlo en rojo.

def validar_cliente(cedula, nombres, telefono, correo):
    """Revisa los datos del formulario de cliente."""
    errores = {}
    if not re.fullmatch(r"\d{10}", cedula):
        errores["c_cedula"] = "La cédula debe tener exactamente 10 dígitos numéricos."
    if not nombres:
        errores["c_nombres"] = "El nombre es obligatorio."
    if not re.fullmatch(r"\d{7,15}", telefono):
        errores["c_telefono"] = "El teléfono debe tener entre 7 y 15 dígitos, sin espacios ni guiones."
    if correo and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
        errores["c_correo"] = "El correo no tiene un formato válido (ejemplo: nombre@correo.com)."
    return errores


def validar_reserva(cantidad, fecha):
    """Revisa la cantidad de personas y la fecha de la reserva."""
    errores = {}
    if cantidad < 1:
        errores["r_cantidad"] = "La cantidad de personas debe ser mayor que cero."
    if fecha < date.today():
        errores["r_fecha"] = "La fecha de la reserva no puede ser anterior a hoy."
    return errores


def marcar_campos(campos):
    """Pinta de rojo el borde de los campos con error. Usa la key de cada widget."""
    if not campos:
        return
    reglas = "".join(
        f'div[class*="st-key-{k}"] input {{ border-color: #f85149 !important; '
        f'box-shadow: 0 0 0 1px #f85149 !important; }}'
        for k in campos
    )
    st.markdown(f"<style>{reglas}</style>", unsafe_allow_html=True)


def mostrar_errores(errores):
    """Marca los campos incorrectos y muestra el motivo de cada uno."""
    if not errores:
        return
    marcar_campos(errores.keys())
    st.error("Revise los datos marcados en rojo:\n\n" + "\n".join(f"- {m}" for m in errores.values()))


# Consultas para las listas desplegables, los indicadores y la sección de registros.

def cargar_clientes():
    """Clientes para la lista desplegable del formulario de reservas."""
    return consultar("SELECT id_cliente, cedula, nombres FROM Clientes ORDER BY nombres")


def cargar_zonas_disponibles():
    """Solo las zonas con estado 'Disponible', para no agendar en zonas en mantenimiento."""
    return consultar(
        """SELECT id_zona, nombre_zona, capacidad_maxima
           FROM Zonas_Mesas WHERE estado_zona = 'Disponible'
           ORDER BY nombre_zona"""
    )


def cargar_platos():
    """Platos del menú para la lista desplegable del formulario de reservas."""
    return consultar(
        "SELECT id_plato, nombre_plato, precio_unitario FROM Menu_Platos ORDER BY nombre_plato"
    )


def contar(tabla):
    """Cuenta los registros de una tabla. Solo se llama con nombres de tabla fijos del código."""
    return consultar(f"SELECT COUNT(*) AS total FROM {tabla}")[0]["total"]


def conexion_activa():
    """Prueba la conexión con una consulta mínima. Devuelve False si la base de datos no responde."""
    try:
        consultar("SELECT 1")
        return True
    except psycopg2.Error:
        return False


# Comprobación de conexión una sola vez por ejecución de la página.
hay_conexion = conexion_activa()

# Barra lateral: estado de la conexión.
with st.sidebar:
    st.markdown('<p class="brand">AgroReserva</p>', unsafe_allow_html=True)
    st.markdown('<p class="brand-sub">Sistema de gestión de reservas</p>', unsafe_allow_html=True)
    st.divider()
    if hay_conexion:
        st.success("Conectado a PostgreSQL", icon=":material/check_circle:")
    else:
        st.error("Sin conexión a PostgreSQL", icon=":material/error:")

# Encabezado.
st.markdown(
    """
    <div class="hero">
        <div class="kicker">Restaurante campestre</div>
        <h1>Registro de clientes y reservas</h1>
        <p>Los datos se almacenan directamente en la base de datos PostgreSQL.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sin conexión, la página sigue visible con un aviso. Los formularios se pueden revisar,
# pero no se guarda ni se consulta nada hasta conectar PostgreSQL.
if not hay_conexion:
    st.warning(
        "Sin conexión a la base de datos. Verifique que PostgreSQL esté en ejecución y que las "
        "variables DB_HOST, DB_PORT, DB_NAME, DB_USER y DB_PASS estén definidas en el archivo .env."
    )
else:
    # Indicadores.
    c1, c2, c3 = st.columns(3)
    c1.metric("Clientes registrados", contar("Clientes"))
    c2.metric("Reservas registradas", contar("Reservas"))
    c3.metric("Zonas disponibles", len(cargar_zonas_disponibles()))
st.write("")

# Pestañas: registro de cliente, registro de reserva, gestión de registros y reportes analíticos.
tab_cliente, tab_reserva, tab_registros, tab_reportes = st.tabs(
    ["Nuevo cliente", "Nueva reserva", "Registros almacenados", "Reportes"]
)

# Pestaña de cliente (INSERT en la tabla Clientes).
with tab_cliente:
    st.markdown('<p class="section-title">Registrar cliente</p>', unsafe_allow_html=True)
    st.markdown('<p class="section-desc">Los campos marcados con * son obligatorios.</p>', unsafe_allow_html=True)

    # Tras un registro exitoso se limpian los campos y se muestra la confirmación.
    # Se hace al inicio de la pestaña, antes de crear los widgets.
    if st.session_state.pop("_limpiar_cliente", False):
        for k in CAMPOS_CLIENTE:
            st.session_state[k] = ""
    if mensaje := st.session_state.pop("_msg_cliente", None):
        st.success(mensaje)

    with st.form("form_cliente", border=True):
        col1, col2 = st.columns(2)
        with col1:
            cedula = st.text_input("Cédula *", max_chars=10, placeholder="0912345678", key="c_cedula")
            st.markdown('<p class="hint">10 dígitos, sin guiones.</p>', unsafe_allow_html=True)
            telefono = st.text_input("Teléfono *", max_chars=15, placeholder="0991234567", key="c_telefono")
        with col2:
            nombres = st.text_input("Nombres y apellidos *", max_chars=100, placeholder="Ana Pérez", key="c_nombres")
            correo = st.text_input("Correo electrónico", max_chars=100, placeholder="ana@correo.com", key="c_correo")
        enviado_cliente = st.form_submit_button("Guardar cliente", type="primary")

        if enviado_cliente:
            cedula_l = cedula.strip()
            nombres_l = nombres.strip()
            telefono_l = telefono.strip().replace(" ", "")
            correo_l = correo.strip()

            errores = validar_cliente(cedula_l, nombres_l, telefono_l, correo_l)
            if not errores:
                try:
                    ejecutar(
                        """INSERT INTO Clientes (cedula, nombres, telefono, correo)
                           VALUES (%s, %s, %s, %s)""",
                        (cedula_l, nombres_l, telefono_l, correo_l or None),
                    )
                    st.session_state["_limpiar_cliente"] = True
                    st.session_state["_msg_cliente"] = f"El cliente {nombres_l} se registró correctamente."
                    st.rerun()
                except pg_errors.UniqueViolation:
                    # Código 23505: la cédula ya existe por la restricción UNIQUE de la base de datos.
                    errores["c_cedula"] = f"La cédula {cedula_l} ya está registrada en el sistema."
                except psycopg2.Error as e:
                    st.error(f"No se pudo guardar el cliente: {e.pgerror or e}")
            mostrar_errores(errores)


# Pestaña de reserva (INSERT en la tabla Reservas).
with tab_reserva:
    st.markdown('<p class="section-title">Agendar reserva</p>', unsafe_allow_html=True)
    st.markdown('<p class="section-desc">Seleccione el cliente, la zona y el plato desde las listas.</p>', unsafe_allow_html=True)

    if mensaje := st.session_state.pop("_msg_reserva", None):
        st.success(mensaje[0])
        st.info(mensaje[1])

    if not hay_conexion:
        st.info("Esta sección necesita conexión con la base de datos para cargar clientes, zonas y platos.")
    else:
        clientes = cargar_clientes()
        zonas = cargar_zonas_disponibles()
        platos = cargar_platos()

        # Sin datos base no se puede agendar: las llaves foráneas requieren registros existentes.
        if not clientes or not zonas or not platos:
            st.warning(
                "Para agendar una reserva se necesita al menos un cliente, una zona disponible "
                "y un plato registrado en la base de datos."
            )
        else:
            with st.form("form_reserva", border=True):
                col1, col2 = st.columns(2)
                with col1:
                    # Las listas guardan el registro completo; el ID se usa al insertar.
                    cliente = st.selectbox(
                        "Cliente *",
                        clientes,
                        format_func=lambda c: f"{c['nombres']} · {c['cedula']}",
                        key="r_cliente",
                    )
                    zona = st.selectbox(
                        "Zona *",
                        zonas,
                        format_func=lambda z: f"{z['nombre_zona']} (capacidad {z['capacidad_maxima']})",
                        key="r_zona",
                    )
                    fecha = st.date_input(
                        "Fecha de la reserva *", min_value=date.today(), format="DD/MM/YYYY", key="r_fecha"
                    )
                with col2:
                    plato = st.selectbox(
                        "Plato *",
                        platos,
                        format_func=lambda p: f"{p['nombre_plato']} · ${p['precio_unitario']}",
                        key="r_plato",
                    )
                    cantidad = st.number_input(
                        "Cantidad de personas *", min_value=1, max_value=500, step=1, value=2, key="r_cantidad"
                    )
                    estado = st.selectbox("Estado inicial", ESTADOS_RESERVA, index=0, key="r_estado")
                enviado_reserva = st.form_submit_button("Guardar reserva", type="primary")

                if enviado_reserva:
                    cantidad_int = int(cantidad)
                    errores = validar_reserva(cantidad_int, fecha)
                    if not errores:
                        try:
                            ejecutar(
                                """INSERT INTO Reservas
                                       (id_cliente, id_zona, id_plato, fecha_reserva,
                                        cantidad_personas, estado_reserva)
                                   VALUES (%s, %s, %s, %s, %s, %s)""",
                                (cliente["id_cliente"], zona["id_zona"], plato["id_plato"],
                                 fecha, cantidad_int, estado),
                            )
                            # Total estimado: precio unitario multiplicado por la cantidad de personas.
                            total = float(plato["precio_unitario"]) * cantidad_int
                            st.session_state["_msg_reserva"] = (
                                f"La reserva de {cliente['nombres']} se registró para el {fecha.strftime('%d/%m/%Y')}.",
                                f"Total estimado: ${total:,.2f} ({cantidad_int} × {plato['nombre_plato']})",
                            )
                            st.rerun()
                        except psycopg2.Error as e:
                            st.error(f"No se pudo guardar la reserva: {e.pgerror or e}")
                    mostrar_errores(errores)


# --- MÓDULO: CONSULTA (SELECT), EDICIÓN (UPDATE), ESTADO Y ELIMINACIÓN (DELETE) ---
with tab_registros:
    st.markdown('<p class="section-title">Gestión y consulta de reservas</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-desc">Consulta general con INNER JOIN, edición de reservas, '
        'cambio de estado y eliminación de registros de prueba.</p>',
        unsafe_allow_html=True,
    )

    if not hay_conexion:
        st.info("Esta sección necesita conexión con la base de datos.")
    else:
        # Mensajes de retroalimentación tras editar, cambiar estado o eliminar.
        if msg_gestion := st.session_state.pop("_msg_gestion", None):
            st.success(msg_gestion)
        if err_gestion := st.session_state.pop("_err_gestion", None):
            st.error(err_gestion)

        # 1. LISTAR INFORMACIÓN (SELECT con INNER JOIN)
        clientes_df = pd.DataFrame(
            consultar(
                """SELECT cedula, nombres, telefono, correo
                   FROM Clientes ORDER BY id_cliente DESC"""
            )
        )

        reservas_rows = consultar(
            """SELECT r.id_reserva,
                      r.id_cliente,
                      r.id_zona,
                      r.id_plato,
                      c.nombres AS cliente,
                      z.nombre_zona AS zona,
                      m.nombre_plato AS plato,
                      m.precio_unitario,
                      r.fecha_reserva,
                      r.cantidad_personas,
                      r.estado_reserva
               FROM Reservas r
               INNER JOIN Clientes c ON r.id_cliente = c.id_cliente
               INNER JOIN Zonas_Mesas z ON r.id_zona = z.id_zona
               INNER JOIN Menu_Platos m ON r.id_plato = m.id_plato
               ORDER BY r.id_reserva ASC"""
        )
        reservas_df = pd.DataFrame(reservas_rows)

        st.markdown("### 1. Listado general de reservas (INNER JOIN)")
        filtro_estado = st.selectbox(
            "Filtrar vista por estado",
            ["Todas", "Activas (Pendiente / Confirmada)", "Pendiente", "Confirmada", "Cancelada"],
            key="filtro_estado_reserva",
        )

        if reservas_df.empty:
            st.info("No hay reservas registradas.")
            df_visible = pd.DataFrame()
        else:
            if filtro_estado == "Activas (Pendiente / Confirmada)":
                df_visible = reservas_df[reservas_df["estado_reserva"].isin(["Pendiente", "Confirmada"])]
            elif filtro_estado != "Todas":
                df_visible = reservas_df[reservas_df["estado_reserva"] == filtro_estado]
            else:
                df_visible = reservas_df

            if df_visible.empty:
                st.info(f"No hay reservas con el filtro '{filtro_estado}'.")
            else:
                columnas_tabla = [
                    "id_reserva",
                    "cliente",
                    "zona",
                    "plato",
                    "fecha_reserva",
                    "cantidad_personas",
                    "estado_reserva",
                ]
                tabla_styled = df_visible[columnas_tabla].style.map(
                    lambda v: COLOR_ESTADO.get(v, ""), subset=["estado_reserva"]
                )
                st.dataframe(
                    tabla_styled,
                    hide_index=True,
                    use_container_width=True,
                    column_config={
                        "id_reserva": st.column_config.NumberColumn("N.º", format="%d"),
                        "cliente": st.column_config.TextColumn("Cliente"),
                        "zona": st.column_config.TextColumn("Zona"),
                        "plato": st.column_config.TextColumn("Plato"),
                        "fecha_reserva": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
                        "cantidad_personas": st.column_config.NumberColumn("Personas"),
                        "estado_reserva": st.column_config.TextColumn("Estado"),
                    },
                )

        st.divider()

        # Selector de reserva para editar, cambiar estado o eliminar.
        if reservas_rows:
            st.markdown("### Seleccionar reserva para gestionar")
            reserva_sel = st.selectbox(
                "Reserva seleccionada",
                reservas_rows,
                format_func=lambda r: (
                    f"#{r['id_reserva']} · {r['cliente']} · {r['plato']} · "
                    f"{r['fecha_reserva']} · {r['cantidad_personas']} pers. [{r['estado_reserva']}]"
                ),
                key="sel_reserva_gestion",
            )

            col_edit, col_acc = st.columns([1.2, 1])

            # 2. IMPLEMENTAR EDICIÓN (UPDATE: fecha, cantidad_personas, id_plato)
            with col_edit:
                st.markdown("#### 2. Editar reserva")
                platos_disp = cargar_platos()
                ids_platos = [p["id_plato"] for p in platos_disp]
                idx_plato = ids_platos.index(reserva_sel["id_plato"]) if reserva_sel["id_plato"] in ids_platos else 0

                fecha_actual = reserva_sel["fecha_reserva"]
                if isinstance(fecha_actual, str):
                    fecha_actual = date.fromisoformat(fecha_actual)
                min_fecha_edit = min(date.today(), fecha_actual)

                with st.form(f"form_editar_reserva_{reserva_sel['id_reserva']}", border=True):
                    nueva_fecha = st.date_input(
                        "Nueva fecha de reserva *",
                        value=fecha_actual,
                        min_value=min_fecha_edit,
                        format="DD/MM/YYYY",
                    )
                    nueva_cantidad = st.number_input(
                        "Cantidad de personas *",
                        min_value=1,
                        max_value=500,
                        step=1,
                        value=int(reserva_sel["cantidad_personas"]),
                    )
                    nuevo_plato = st.selectbox(
                        "Plato elegido *",
                        platos_disp,
                        index=idx_plato,
                        format_func=lambda p: f"{p['nombre_plato']} · ${p['precio_unitario']}",
                    )
                    guardar_edicion = st.form_submit_button("Guardar cambios", type="primary")

                    if guardar_edicion:
                        if int(nueva_cantidad) < 1:
                            st.error("La cantidad de personas debe ser mayor que cero.")
                        else:
                            try:
                                ejecutar(
                                    """UPDATE Reservas
                                       SET fecha_reserva = %s,
                                           cantidad_personas = %s,
                                           id_plato = %s
                                       WHERE id_reserva = %s""",
                                    (nueva_fecha, int(nueva_cantidad), nuevo_plato["id_plato"], reserva_sel["id_reserva"]),
                                )
                                st.session_state["_msg_gestion"] = (
                                    f"Reserva #{reserva_sel['id_reserva']} actualizada correctamente."
                                )
                                st.rerun()
                            except psycopg2.Error as e:
                                st.session_state["_err_gestion"] = f"Error al editar: {e.pgerror or e}"
                                st.rerun()

            # 3. CAMBIO DE ESTADO (UPDATE) Y ELIMINACIÓN CON CONFIRMACIÓN (DELETE)
            with col_acc:
                st.markdown("#### 3. Cambiar estado de reserva")
                st.write(f"Estado actual: **{reserva_sel['estado_reserva']}**")

                b1, b2, b3 = st.columns(3)
                if b1.button("Pendiente", use_container_width=True, key=f"btn_pend_{reserva_sel['id_reserva']}"):
                    try:
                        ejecutar(
                            "UPDATE Reservas SET estado_reserva = 'Pendiente' WHERE id_reserva = %s",
                            (reserva_sel["id_reserva"],),
                        )
                        st.session_state["_msg_gestion"] = f"Reserva #{reserva_sel['id_reserva']} marcada como Pendiente."
                        st.rerun()
                    except psycopg2.Error as e:
                        st.session_state["_err_gestion"] = f"Error al cambiar estado: {e.pgerror or e}"
                        st.rerun()

                if b2.button("Confirmada", type="primary", use_container_width=True, key=f"btn_conf_{reserva_sel['id_reserva']}"):
                    try:
                        ejecutar(
                            "UPDATE Reservas SET estado_reserva = 'Confirmada' WHERE id_reserva = %s",
                            (reserva_sel["id_reserva"],),
                        )
                        st.session_state["_msg_gestion"] = f"Reserva #{reserva_sel['id_reserva']} marcada como Confirmada."
                        st.rerun()
                    except psycopg2.Error as e:
                        st.session_state["_err_gestion"] = f"Error al cambiar estado: {e.pgerror or e}"
                        st.rerun()

                if b3.button("Cancelada", use_container_width=True, key=f"btn_canc_{reserva_sel['id_reserva']}"):
                    try:
                        ejecutar(
                            "UPDATE Reservas SET estado_reserva = 'Cancelada' WHERE id_reserva = %s",
                            (reserva_sel["id_reserva"],),
                        )
                        st.session_state["_msg_gestion"] = f"Reserva #{reserva_sel['id_reserva']} marcada como Cancelada."
                        st.rerun()
                    except psycopg2.Error as e:
                        st.session_state["_err_gestion"] = f"Error al cambiar estado: {e.pgerror or e}"
                        st.rerun()

                st.write("")
                st.markdown("#### Eliminar registro de prueba")
                confirmar_borrar = st.checkbox(
                    f"Confirmo que deseo eliminar permanentemente la reserva #{reserva_sel['id_reserva']}.",
                    key=f"chk_del_{reserva_sel['id_reserva']}",
                )
                if st.button(
                    "Eliminar reserva",
                    disabled=not confirmar_borrar,
                    key=f"btn_del_{reserva_sel['id_reserva']}",
                ):
                    try:
                        ejecutar(
                            "DELETE FROM Reservas WHERE id_reserva = %s",
                            (reserva_sel["id_reserva"],),
                        )
                        st.session_state["_msg_gestion"] = f"Reserva #{reserva_sel['id_reserva']} eliminada."
                        st.rerun()
                    except psycopg2.Error as e:
                        st.session_state["_err_gestion"] = f"Error al eliminar: {e.pgerror or e}"
                        st.rerun()

        st.divider()
        st.markdown("**Clientes registrados**")
        if clientes_df.empty:
            st.info("No hay clientes registrados.")
        else:
            st.dataframe(
                clientes_df,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "cedula": st.column_config.TextColumn("Cédula"),
                    "nombres": st.column_config.TextColumn("Nombres"),
                    "telefono": st.column_config.TextColumn("Teléfono"),
                    "correo": st.column_config.TextColumn("Correo"),
                },
            )


# Sección de reportes analíticos: filtros, agrupaciones (GROUP BY/COUNT) y resumen financiero (SUM).
with tab_reportes:
    st.markdown('<p class="section-title">Reportes y analítica</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-desc">Consultas SQL de filtrado, demanda por categoría y resumen financiero.</p>',
        unsafe_allow_html=True,
    )

    if not hay_conexion:
        st.info("Esta sección necesita conexión con la base de datos.")
    else:
        # ---------------------------------------------------------------------
        # REPORTE 1: Buscador de reservas por rango de fechas o estado
        # ---------------------------------------------------------------------
        st.markdown("### 1. Buscador de reservas por fecha y estado")

        rango_bd = consultar(
            """SELECT COALESCE(MIN(fecha_reserva), CURRENT_DATE) AS fecha_min,
                      COALESCE(MAX(fecha_reserva), CURRENT_DATE) AS fecha_max
               FROM Reservas"""
        )[0]

        f_col1, f_col2, f_col3 = st.columns(3)
        with f_col1:
            fecha_inicio = st.date_input(
                "Desde", value=rango_bd["fecha_min"], format="DD/MM/YYYY", key="rep_fecha_ini"
            )
        with f_col2:
            fecha_fin = st.date_input(
                "Hasta", value=rango_bd["fecha_max"], format="DD/MM/YYYY", key="rep_fecha_fin"
            )
        with f_col3:
            estado_filtro = st.selectbox(
                "Estado de reserva",
                ["Todos"] + ESTADOS_RESERVA,
                index=0,
                key="rep_estado",
            )

        if fecha_inicio > fecha_fin:
            st.warning("La fecha 'Desde' no puede ser posterior a la fecha 'Hasta'.")
        else:
            condicion_estado = ""
            if estado_filtro in ESTADOS_RESERVA:
                condicion_estado = f"AND r.estado_reserva = '{estado_filtro}'"

            sql_reporte_1 = f"""
                SELECT r.id_reserva,
                       c.nombres AS cliente,
                       z.nombre_zona AS zona,
                       m.nombre_plato AS plato,
                       r.fecha_reserva,
                       r.cantidad_personas,
                       (r.cantidad_personas * m.precio_unitario) AS subtotal,
                       r.estado_reserva
                FROM Reservas r
                INNER JOIN Clientes c ON r.id_cliente = c.id_cliente
                INNER JOIN Zonas_Mesas z ON r.id_zona = z.id_zona
                INNER JOIN Menu_Platos m ON r.id_plato = m.id_plato
                WHERE r.fecha_reserva BETWEEN '{fecha_inicio.isoformat()}' AND '{fecha_fin.isoformat()}'
                  {condicion_estado}
                ORDER BY r.fecha_reserva DESC, r.id_reserva DESC
            """
            df_rep1 = pd.DataFrame(consultar(sql_reporte_1))

            if df_rep1.empty:
                st.info("No se encontraron reservas con los filtros seleccionados.")
            else:
                df_rep1["subtotal"] = df_rep1["subtotal"].astype(float)
                tabla_rep1 = df_rep1.style.map(
                    lambda v: COLOR_ESTADO.get(v, ""), subset=["estado_reserva"]
                )
                st.dataframe(
                    tabla_rep1,
                    hide_index=True,
                    use_container_width=True,
                    column_config={
                        "id_reserva": st.column_config.NumberColumn("N.º", format="%d"),
                        "cliente": st.column_config.TextColumn("Cliente"),
                        "zona": st.column_config.TextColumn("Zona"),
                        "plato": st.column_config.TextColumn("Plato"),
                        "fecha_reserva": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
                        "cantidad_personas": st.column_config.NumberColumn("Personas"),
                        "subtotal": st.column_config.NumberColumn("Total estimado", format="$%.2f"),
                        "estado_reserva": st.column_config.TextColumn("Estado"),
                    },
                )

        st.divider()

        # ---------------------------------------------------------------------
        # REPORTE 2: Platos más solicitados y zonas más reservadas (GROUP BY / COUNT)
        # ---------------------------------------------------------------------
        st.markdown("### 2. Demanda de platos y ocupación de zonas")

        col_platos, col_zonas = st.columns(2)

        with col_platos:
            st.markdown("**Platos más solicitados**")
            sql_platos = """
                SELECT m.nombre_plato AS plato,
                       m.categoria,
                       COUNT(r.id_reserva) AS total_reservas,
                       COALESCE(SUM(r.cantidad_personas), 0) AS total_porciones
                FROM Menu_Platos m
                LEFT JOIN Reservas r ON m.id_plato = r.id_plato
                GROUP BY m.id_plato, m.nombre_plato, m.categoria
                ORDER BY total_reservas DESC, total_porciones DESC
            """
            df_platos = pd.DataFrame(consultar(sql_platos))
            if df_platos.empty:
                st.info("Sin datos de platos.")
            else:
                st.dataframe(
                    df_platos,
                    hide_index=True,
                    use_container_width=True,
                    column_config={
                        "plato": st.column_config.TextColumn("Plato"),
                        "categoria": st.column_config.TextColumn("Categoría"),
                        "total_reservas": st.column_config.NumberColumn("Reservas"),
                        "total_porciones": st.column_config.NumberColumn("Porciones"),
                    },
                )
                st.bar_chart(df_platos.set_index("plato")["total_reservas"], color="#2e7d4f")

        with col_zonas:
            st.markdown("**Zonas más reservadas**")
            sql_zonas = """
                SELECT z.nombre_zona AS zona,
                       z.capacidad_maxima,
                       COUNT(r.id_reserva) AS total_reservas,
                       COALESCE(SUM(r.cantidad_personas), 0) AS total_personas
                FROM Zonas_Mesas z
                LEFT JOIN Reservas r ON z.id_zona = r.id_zona
                GROUP BY z.id_zona, z.nombre_zona, z.capacidad_maxima
                ORDER BY total_reservas DESC, total_personas DESC
            """
            df_zonas = pd.DataFrame(consultar(sql_zonas))
            if df_zonas.empty:
                st.info("Sin datos de zonas.")
            else:
                st.dataframe(
                    df_zonas,
                    hide_index=True,
                    use_container_width=True,
                    column_config={
                        "zona": st.column_config.TextColumn("Zona"),
                        "capacidad_maxima": st.column_config.NumberColumn("Capacidad"),
                        "total_reservas": st.column_config.NumberColumn("Reservas"),
                        "total_personas": st.column_config.NumberColumn("Personas"),
                    },
                )
                st.bar_chart(df_zonas.set_index("zona")["total_reservas"], color="#3d9963")

        st.divider()

        # ---------------------------------------------------------------------
        # REPORTE 3: Resumen financiero de reservas confirmadas (SUM)
        # ---------------------------------------------------------------------
        st.markdown("### 3. Resumen financiero (Reservas confirmadas)")

        sql_ingresos = """
            SELECT m.nombre_plato AS plato,
                   COUNT(r.id_reserva) AS reservas_confirmadas,
                   SUM(r.cantidad_personas) AS total_personas,
                   m.precio_unitario,
                   SUM(r.cantidad_personas * m.precio_unitario) AS ingreso_estimado
            FROM Reservas r
            INNER JOIN Menu_Platos m ON r.id_plato = m.id_plato
            WHERE r.estado_reserva = 'Confirmada'
            GROUP BY m.id_plato, m.nombre_plato, m.precio_unitario
            ORDER BY ingreso_estimado DESC
        """
        df_ingresos = pd.DataFrame(consultar(sql_ingresos))

        if df_ingresos.empty:
            st.info("Aún no existen reservas con estado 'Confirmada' para calcular ingresos.")
        else:
            df_ingresos["precio_unitario"] = df_ingresos["precio_unitario"].astype(float)
            df_ingresos["ingreso_estimado"] = df_ingresos["ingreso_estimado"].astype(float)

            ingreso_total = df_ingresos["ingreso_estimado"].sum()
            total_confirmadas = int(df_ingresos["reservas_confirmadas"].sum())
            total_comensales = int(df_ingresos["total_personas"].sum())

            m1, m2, m3 = st.columns(3)
            m1.metric("Ingreso estimado confirmado", f"${ingreso_total:,.2f}")
            m2.metric("Reservas confirmadas", total_confirmadas)
            m3.metric("Comensales confirmados", total_comensales)
            st.write("")

            st.dataframe(
                df_ingresos,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "plato": st.column_config.TextColumn("Plato"),
                    "reservas_confirmadas": st.column_config.NumberColumn("Reservas conf."),
                    "total_personas": st.column_config.NumberColumn("Total personas"),
                    "precio_unitario": st.column_config.NumberColumn("Precio unitario", format="$%.2f"),
                    "ingreso_estimado": st.column_config.NumberColumn("Ingreso estimado", format="$%.2f"),
                },
            )