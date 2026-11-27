import requests
from bs4 import BeautifulSoup
import streamlit as st
from streamlit_autorefresh import st_autorefresh
from datetime import datetime
from plyer import notification
import sqlite3
import pandas as pd
import plotly.graph_objects as go

try:
    import winsound
    WINDOWS = True
except:
    WINDOWS = False

# ==================================================
# CONFIGURACION PAGINA
# ==================================================

st.set_page_config(
    page_title="Monitor Divisas Tesorería",
    page_icon="💵",
    layout="wide"
)

st.markdown("""
<style>

/* Fondo general */
.stApp {
    background: #07111f;
}

/* KPI cards */
[data-testid="metric-container"] {
    background: linear-gradient(
        145deg,
        #0d1b2a,
        #132238
    );
    border: 1px solid #1f3b5c;
    padding: 15px;
    border-radius: 15px;
    box-shadow: 0px 2px 10px rgba(0,0,0,0.30);
}

/* Etiqueta KPI */
[data-testid="metric-container"] label {
    color: #8eb6ff !important;
}

/* Valor KPI */
[data-testid="metric-container"] div {
    color: white;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0a1627;
}

/* Títulos */
h1, h2, h3 {
    color: #ffffff;
}

/* Separadores */
hr {
    border-color: #20334a;
}

/* Tabla */
[data-testid="stDataFrame"] {
    border-radius: 12px;
}

/* Gráfico */
.js-plotly-plot {
    border-radius: 15px;
    overflow: hidden;
}

/* Banner superior */
.spot-banner {
    background: linear-gradient(
        90deg,
        #0d5a2a,
        #14803c
    );
    padding: 18px;
    border-radius: 15px;
    color: white;
    text-align: center;
    font-size: 20px;
    font-weight: bold;
    margin:auto;
}

</style>
""", unsafe_allow_html=True)

# ==================================================
# AUTO REFRESH
# ==================================================

contador_refresh = st_autorefresh(
    interval=60000,
    key="refresh"
)

# ==================================================
# SESSION STATE
# ==================================================

if "alerta_compra" not in st.session_state:
    st.session_state.alerta_compra = False

if "alerta_venta" not in st.session_state:
    st.session_state.alerta_venta = False

if "historial" not in st.session_state:
    st.session_state.historial = []

if "ultimo_spot" not in st.session_state:
    st.session_state.ultimo_spot = None

# ==================================================
# ALERTAS
# ==================================================

def lanzar_alerta(tipo, precio):

    try:

        if tipo == "compra":

            st.toast(
                "🔔 Nivel de compra alcanzado"
            )

            if WINDOWS:
                winsound.Beep(
                    1200,
                    1000
                )

            notification.notify(
                title="💵 Monitor Divisas",
                message=f"Compra alcanzada - SPOT ${precio:,.2f}",
                timeout=10
            )

        elif tipo == "venta":

            st.toast(
                "🚨 Nivel de venta alcanzado"
            )

            if WINDOWS:
                winsound.Beep(
                    1800,
                    1000
                )

            notification.notify(
                title="💵 Monitor Divisas",
                message=f"Venta alcanzada - SPOT ${precio:,.2f}",
                timeout=10
            )

    except Exception as e:

        print(f"Error: {e}")

# ==================================================
# WILKINSON
# ==================================================

@st.cache_data(ttl=15)
def obtener_spot():

    try:

        url = (
            "https://dolar.wilkinsonpc.com.co/"
            "dolar-hoy-spot-minuto-a-minuto/"
        )

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        respuesta = requests.get(
            url,
            headers=headers,
            timeout=20
        )

        soup = BeautifulSoup(
            respuesta.text,
            "html.parser"
        )

        valor = soup.select_one(
            "div.display-6.fw-bold.text-secondary.lh-1.my-1"
        )

        if valor:

            spot = float(
                valor.text
                .replace("$", "")
                .replace(",", "")
                .strip()
            )

            return spot, True

    except Exception:

        pass

    return 0.0, False

# ==================================================
# TRM APERTURA
# ==================================================

@st.cache_data(ttl=3600)
def obtener_trm():

    try:

        url = (
            "https://www.datos.gov.co/resource/32sa-8pi3.json"
            "?$order=vigenciadesde DESC"
            "&$limit=1"
        )

        data = requests.get(
            url,
            timeout=20
        ).json()

        trm = float(
            data[0]["valor"]
        )

        return trm, True

    except:

        return 0.0, False

# ==================================================
# DATOS
# ==================================================

def inicializar_db():

    conn = sqlite3.connect(
        "historico_divisas.db"
    )

    cursor = conn.cursor()

    conn.commit()
    conn.close()

inicializar_db()

def guardar_spot(spot):

    conn = sqlite3.connect(
        "historico_divisas.db"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO historial_spot(
            fecha,
            spot
        )
        VALUES (?,?)
        """,
        (
            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            spot
        )
    )

    conn.commit()
    conn.close()

def cargar_historico():

    conn = sqlite3.connect(
        "historico_divisas.db"
    )

    try:

        df = pd.read_sql_query(
            """
            SELECT fecha, spot
            FROM historial_spot
            ORDER BY fecha
            """,
            conn
        )

        df["fecha"] = pd.to_datetime(
            df["fecha"]
        )

        return df

    except Exception:

        return pd.DataFrame(
            columns=[
                "fecha",
                "spot"
            ]
        )

    finally:

        conn.close()

def obtener_apertura_guardada():

    conn = sqlite3.connect(
        "historico_divisas.db"
    )

    try:

        cursor = conn.cursor()

        hoy = datetime.now().strftime(
            "%Y-%m-%d"
        )

        cursor.execute(
            """
            SELECT apertura
            FROM apertura_diaria
            WHERE fecha = ?
            """,
            (hoy,)
        )

        dato = cursor.fetchone()

        if dato:
            return float(dato[0])

        return None

    except:

        return None

    finally:

        conn.close()

    dato = cursor.fetchone()

    conn.close()

    if dato:
        return float(dato[0])

    return None

spot, conectado = obtener_spot()

if conectado:
    guardar_spot(spot)

trm, conectado_trm = obtener_trm()

apertura_dia = trm

if not conectado:

    st.error(
        "🔴 No fue posible conectar con Wilkinson."
    )

    st.stop()

# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.title(
    "⚙️ Configuración"
)

ajuste_banco = st.sidebar.number_input(
    "Ajuste Banco ($)",
    value=10
)

objetivo_compra = st.sidebar.number_input(
    "Nivel deseado de compra",
    value=0.0,
    step=1.0
)

objetivo_venta = st.sidebar.number_input(
    "Nivel deseado de venta",
    value=0.0,
    step=1.0
)

prealerta = st.sidebar.number_input(
    "Margen de prealerta ($)",
    value=20.0
)

activar_alertas = st.sidebar.checkbox(
    "Activar alertas",
    value=True
)

st.sidebar.divider()

if st.sidebar.button(
    "🔔 Probar Alerta"
):
    lanzar_alerta(
        "compra",
        spot
    )

# ==================================================
# CALCULOS
# ==================================================

if st.session_state.ultimo_spot is None:
    variacion = 0
else:
    variacion = (
        spot -
        st.session_state.ultimo_spot
    )

spread_trm = (
    spot - trm
)

color_spread = (
    "#22c55e"
    if spread_trm >= 0
    else "#ef4444"
)

icono = (
    "▲"
    if spread_trm >= 0
    else "▼"
)

if spread_trm > 50:
    estado = "Mercado Muy Alcista"

elif spread_trm > 20:
    estado = "Mercado Alcista"

elif spread_trm < -20:
    estado = "Mercado Bajista"

else:
    estado = "Mercado Estable"

# ==================================================
# TITULO
# ==================================================

st.markdown(
"""
<h2 style='margin-bottom:0'>
Monitor Divisas
</h2>
""",
unsafe_allow_html=True
)

st.caption(
    f"Última actualización: "
    f"{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
)

st.markdown(f"""
<div style="
background:linear-gradient(
145deg,
#0f172a,
#111827
);
padding:40px;
border-radius:25px;
border:1px solid #1e293b;
box-shadow:
0 0 40px rgba(0, 212, 255, 0.08);
">

<div style="
font-size:18px;
color:#94a3b8;
letter-spacing:2px;
">
TRM SPOT DÍA
</div>

<div style="
font-size:90px;
font-weight:700;
color:white;
text-shadow:
0 0 20px rgba(255,255,255,0.15);
">
${spot:,.2f}
</div>

<div style="
font-size:22px;
font-weight:600;
color:{color_spread};
">
{icono} ${abs(spread_trm):,.2f} vs TRM OFICIAL
</div>

<div style="
font-size:18px;
color:#94a3b8;
margin:auto;
font-weight:500;
">
{estado}
</div>

</div>
""",
unsafe_allow_html=True)

# ==================================================
# KPIs
# ==================================================

k1, k2, k3, = st.columns(3)

k1.metric(
    "TRM Referencia",
    f"${trm:,.2f}"
)

k2.metric(
    "Compra",
    f"${objetivo_compra:,.0f}"
)

k3.metric(
    "Venta",
    f"${objetivo_venta:,.0f}"
)

# ==================================================
# SITUACION OPERATIVA
# ==================================================

st.divider()

# ==================================================
# COMPRA
# ==================================================

if objetivo_compra > 0:

    st.markdown(
        "### 🟢 Compra"
    )

    diferencia_compra = (
        spot - objetivo_compra
    )

    if spot <= objetivo_compra:

        mejora = (
            objetivo_compra - spot
        )

        st.success(
            f"""
✅ Nivel de compra alcanzado

Objetivo: ${objetivo_compra:,.2f}

Actual SPOT: ${spot:,.2f}

Mejora: ${mejora:,.2f}
"""
        )

        if not st.session_state.alerta_compra:

            if activar_alertas:

                lanzar_alerta(
                    "compra",
                    spot
                )

            st.session_state.historial.append(
                f"{datetime.now().strftime('%H:%M:%S')} - Compra alcanzada (${spot:,.2f})"
            )

            st.session_state.alerta_compra = True

    elif spot <= (
        objetivo_compra + prealerta
    ):

        st.warning(
            "⚠️ Cerca del nivel de compra"
        )

        st.session_state.alerta_compra = False

    else:

        st.info(
            "⚪ Compra pendiente"
        )

        st.session_state.alerta_compra = False

# ==================================================
# VENTA
# ==================================================

if objetivo_venta > 0:

    st.markdown(
        "### 🔴 Venta"
    )

    diferencia_venta = (
        objetivo_venta - spot
    )

    if spot >= objetivo_venta:

        mejora = (
            spot - objetivo_venta
        )

        st.error(
            f"""
🚨 Nivel de venta alcanzado

Objetivo: ${objetivo_venta:,.2f}

Actual SPOT: ${spot:,.2f}

Mejora: ${mejora:,.2f}
"""
        )

        if not st.session_state.alerta_venta:

            if activar_alertas:

                lanzar_alerta(
                    "venta",
                    spot
                )

            st.session_state.historial.append(
                f"{datetime.now().strftime('%H:%M:%S')} - Venta alcanzada (${spot:,.2f})"
            )

            st.session_state.alerta_venta = True

    elif spot >= (
        objetivo_venta - prealerta
    ):

        st.warning(
            "⚠️ Cerca del nivel de venta"
        )

        st.session_state.alerta_venta = False

    else:

        st.info(
            "⚪ Venta pendiente"
        )

        st.session_state.alerta_venta = False

# ==================================================
# SIN OBJETIVOS
# ==================================================

if (
    objetivo_compra == 0
    and objetivo_venta == 0
):

    st.info(
        "Configure niveles de compra o venta."
    )

# ==================================================
# GRAFICAS
# ==================================================

st.divider()

df_hist = cargar_historico()

st.subheader("📈 Comportamiento del Día")

if len(df_hist) > 0:

    df_hist["fecha"] = pd.to_datetime(df_hist["fecha"])

    hoy = datetime.now().date()

    df_intradia = df_hist[
        df_hist["fecha"].dt.date == hoy
    ].copy()

    if len(df_intradia) > 0:

        # Agregar TRM como punto inicial
        hora_apertura = pd.Timestamp(
            datetime.now().strftime("%Y-%m-%d") + " 08:00:00"
        )

        fila_apertura = pd.DataFrame({
    "fecha": [hora_apertura],
    "spot": [trm]
})

        df_intradia = pd.concat(
            [fila_apertura, df_intradia],
            ignore_index=True
        )

        df_intradia = df_intradia.sort_values(
            by="fecha"
        )

        color_linea = (
    "green"
    if spot >= apertura_dia
    else "red"
)

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=df_intradia["fecha"],
                y=df_intradia["spot"],
                mode="lines+markers",
                name="TRM Spot",
                line=dict(
                    color="#00D4FF",
                    width=4
                )
            )
        )

        fig.add_hline(
    y=trm,
    line_dash="dash",
    line_color="#FFD700",
    annotation_text="TRM Oficial"
)

        fig.update_layout(
            height=450,
            hovermode="x unified"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info(
            "No hay datos del día."
        )

else:

    st.info(
        "No hay información para graficar."
    )
# ==================================================
# HISTORIAL
# ==================================================

st.divider()

st.subheader(
    "📋 Historial de Alertas"
)

if len(
    st.session_state.historial
) == 0:

    st.info(
        "Aún no se han generado alertas."
    )

else:

    for alerta in reversed(
        st.session_state.historial
    ):
        st.write(alerta)

# ==================================================
# FOOTER
# ==================================================

st.session_state.ultimo_spot = spot

st.divider()

st.caption(
    "Monitor Divisas Tesorería v14.0 | SQLite | Actualización automática | Histórico persistente"
)# SESSION STATE