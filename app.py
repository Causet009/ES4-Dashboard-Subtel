
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Conecta Chile | Subtel",
    page_icon="📊",
    layout="wide"
)

REGIONES = {
    1: "Tarapaca",
    2: "Antofagasta",
    3: "Atacama",
    4: "Coquimbo",
    5: "Valparaiso",
    6: "O'Higgins",
    7: "Maule",
    8: "Biobio",
    9: "La Araucania",
    10: "Los Lagos",
    11: "Aysen",
    12: "Magallanes",
    13: "Metropolitana",
    14: "Los Rios",
    15: "Arica y Parinacota",
    16: "Nuble"
}

NORTE = [
    "Arica y Parinacota",
    "Tarapaca",
    "Antofagasta",
    "Atacama"
]

def numero(valor):
    return f"{valor:,.0f}".replace(",", ".")

@st.cache_data
def cargar_datos():
    datos = pd.read_csv(
        "subtel_internet_fija_comunas_limpio.csv"
    )
    datos["periodo"] = pd.to_datetime(datos["periodo"])
    datos["region"] = datos["region"].astype(int)
    datos["conexiones"] = pd.to_numeric(datos["conexiones"])
    datos["region_nombre"] = datos["region"].map(REGIONES)
    return datos

df = cargar_datos()

st.title("📊 Conecta Chile | Dashboard Subtel")
st.caption(
    "Conexiones residenciales de internet fijo | "
    "Datos oficiales de Subtel"
)

# FILTROS
st.sidebar.header("Filtros")

regiones_elegidas = st.sidebar.multiselect(
    "Regiones",
    sorted(df["region_nombre"].dropna().unique()),
    default=NORTE
)

if not regiones_elegidas:
    st.warning("Selecciona al menos una region.")
    st.stop()

df_region = df[
    df["region_nombre"].isin(regiones_elegidas)
]

comunas_elegidas = st.sidebar.multiselect(
    "Comunas (opcional)",
    sorted(df_region["comuna"].unique())
)

df_lugar = df_region.copy()

if comunas_elegidas:
    df_lugar = df_lugar[
        df_lugar["comuna"].isin(comunas_elegidas)
    ]

meses = sorted(
    df["periodo"].dt.strftime("%Y-%m").unique().tolist()
)

desde, hasta = st.sidebar.select_slider(
    "Periodo de comparacion",
    options=meses,
    value=("2023-06", "2026-06")
)

if desde >= hasta:
    st.warning("Selecciona un periodo valido.")
    st.stop()

inicio = pd.Timestamp(desde)
fin = pd.Timestamp(hasta)

datos_filtrados = df_lugar[
    df_lugar["periodo"].between(inicio, fin)
].copy()

# COMPARAR LOS MISMOS MESES Y COMUNAS
columnas = ["region", "comuna", "conexiones"]

primer_mes = datos_filtrados[
    datos_filtrados["periodo"] == inicio
][columnas]

ultimo_mes = datos_filtrados[
    datos_filtrados["periodo"] == fin
][columnas]

comparables = ultimo_mes.merge(
    primer_mes,
    on=["region", "comuna"],
    how="inner",
    suffixes=("_final", "_inicial")
)

if comparables.empty:
    st.warning(
        "No hay comunas con registros en ambos meses. "
        "Cambia los filtros."
    )
    st.stop()

conexiones_final = comparables["conexiones_final"].sum()
conexiones_inicial = comparables["conexiones_inicial"].sum()

comunas_final = len(ultimo_mes)
comunas_inicial = len(primer_mes)

promedio_final = comparables["conexiones_final"].mean()
promedio_inicial = comparables["conexiones_inicial"].mean()

# KPI DINAMICOS
st.subheader("Indicadores principales")

c1, c2, c3 = st.columns(3)

with c1:
    st.metric(
        "Conexiones comparables (cantidad)",
        numero(conexiones_final),
        f"{conexiones_final - conexiones_inicial:+,} conexiones".replace(",", ".")
    )

with c2:
    st.metric(
        "Comunas con datos (cantidad)",
        numero(comunas_final),
        f"{comunas_final - comunas_inicial:+} comunas"
    )

with c3:
    st.metric(
        "Promedio por comuna comparable (conexiones)",
        numero(promedio_final),
        f"{promedio_final - promedio_inicial:+,.0f} conexiones".replace(",", ".")
    )

st.info(
    "Las comparaciones utilizan las mismas comunas "
    "con datos disponibles en ambos meses. "
    "No se reemplazan los datos faltantes por cero."
)

if inicio.month != fin.month:
    st.warning(
        "Para comparar mejor los resultados, "
        "se recomienda seleccionar el mismo mes "
        "en ambos años."
    )

st.subheader("Vista previa de los datos filtrados")
st.dataframe(
    datos_filtrados.head(20),
    use_container_width=True
)

st.caption(
    "Fuente: Subtel | Serie de conexiones fijas "
    "residenciales | Actualizacion: junio de 2026"
)
