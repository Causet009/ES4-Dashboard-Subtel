
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Dashboard Subtel",
    page_icon="📊",
    layout="wide"
)

# Cargar los datos limpios de la EV3
@st.cache_data
def cargar_datos():
    df = pd.read_csv("subtel_internet_fija_comunas_limpio.csv")
    df["periodo"] = pd.to_datetime(df["periodo"])
    return df

df = cargar_datos()

st.title("📊 Conecta Chile | Dashboard Subtel")
st.write("Analisis de conexiones residenciales de internet fijo en Chile.")
st.caption("Fuente: Subtel | Datos desde enero de 2019 hasta junio de 2026")

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Registros analizados", f"{len(df):,}".replace(",", "."))

with col2:
    st.metric("Comunas", df["comuna"].nunique())

with col3:
    st.metric("Periodos mensuales", df["periodo"].nunique())

st.subheader("Vista previa de los datos")
st.dataframe(df.head(10), use_container_width=True)


# Filtro de region
st.sidebar.header("Filtros del dashboard")

regiones = sorted(df["region"].dropna().unique())

region_elegida = st.sidebar.selectbox(
    "Selecciona una region",
    ["Todas"] + list(regiones)
)

if region_elegida == "Todas":
    datos_region = df.copy()
else:
    datos_region = df[df["region"] == region_elegida].copy()

# Filtro de comuna
comunas = sorted(datos_region["comuna"].unique())

comuna_elegida = st.sidebar.selectbox(
    "Selecciona una comuna",
    ["Todas"] + comunas
)

if comuna_elegida == "Todas":
    datos_filtrados = datos_region.copy()
else:
    datos_filtrados = datos_region[
        datos_region["comuna"] == comuna_elegida
    ].copy()

st.subheader("Datos segun los filtros seleccionados")
st.dataframe(datos_filtrados.head(20), use_container_width=True)

st.write("Registros filtrados:", len(datos_filtrados))
