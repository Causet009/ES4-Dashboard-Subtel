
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


# COMMIT 3: CUATRO GRAFICOS INTERACTIVOS
import plotly.express as px
import plotly.graph_objects as go

st.divider()
st.header("📈 Análisis visual de las conexiones")

# Se utilizan las mismas comunas con registros
# en ambos extremos del periodo seleccionado.
llaves = comparables[["region", "comuna"]].drop_duplicates()

datos_graficos = datos_filtrados.merge(
    llaves, on=["region", "comuna"], how="inner"
)

izquierda, derecha = st.columns(2)

# GRAFICO 1: EVOLUCION MENSUAL
serie = (
    datos_graficos.groupby(
        ["periodo", "region_nombre"], as_index=False
    )
    .agg(
        conexiones=("conexiones", "sum"),
        comunas_con_datos=("comuna", "nunique")
    )
)

fig1 = px.line(
    serie,
    x="periodo",
    y="conexiones",
    color="region_nombre",
    markers=True,
    custom_data=["comunas_con_datos"],
    title="1. Evolución mensual por región",
    labels={
        "periodo": "Mes",
        "conexiones": "Conexiones",
        "region_nombre": "Región"
    }
)

fig1.update_traces(
    hovertemplate=(
        "Mes: %{x|%m/%Y}<br>"
        "Conexiones: %{y:,.0f}<br>"
        "Comunas con datos: %{customdata[0]}"
        "<extra>%{fullData.name}</extra>"
    )
)
fig1.update_layout(template="plotly_white")

with izquierda:
    st.plotly_chart(fig1, use_container_width=True)


# GRAFICO 2: COMUNAS CON MENOS CONEXIONES
menores = comparables.nsmallest(
    10, "conexiones_final"
).copy()

menores["ubicacion"] = (
    menores["comuna"] + " | "
    + menores["region"].map(REGIONES)
)

fig2 = px.bar(
    menores.sort_values("conexiones_final"),
    x="conexiones_final",
    y="ubicacion",
    orientation="h",
    text="conexiones_final",
    title=f"2. Comunas con menos conexiones ({hasta})",
    labels={
        "conexiones_final": "Conexiones",
        "ubicacion": "Comuna"
    }
)

fig2.update_layout(
    template="plotly_white",
    yaxis_title=None
)
fig2.update_traces(
    textposition="outside",
    cliponaxis=False
)

with derecha:
    st.plotly_chart(fig2, use_container_width=True)


# GRAFICO 3: COMPARACION REGIONAL
resumen_region = (
    comparables.groupby("region", as_index=False)[
        ["conexiones_inicial", "conexiones_final"]
    ].sum()
)

resumen_region["region_nombre"] = (
    resumen_region["region"].map(REGIONES)
)

region_larga = resumen_region.melt(
    id_vars="region_nombre",
    value_vars=[
        "conexiones_inicial",
        "conexiones_final"
    ],
    var_name="periodo_comparado",
    value_name="conexiones"
)

region_larga["periodo_comparado"] = (
    region_larga["periodo_comparado"].map({
        "conexiones_inicial": desde,
        "conexiones_final": hasta
    })
)

fig3 = px.bar(
    region_larga,
    x="region_nombre",
    y="conexiones",
    color="periodo_comparado",
    barmode="group",
    title="3. Comparación regional",
    labels={
        "region_nombre": "Región",
        "conexiones": "Conexiones",
        "periodo_comparado": "Mes"
    }
)

fig3.update_layout(template="plotly_white")


# GRAFICO 4: MAPA DE CALOR
serie_total = (
    datos_graficos.groupby(
        "periodo", as_index=False
    )["conexiones"].sum()
)

serie_total["anio"] = (
    serie_total["periodo"].dt.year
)
serie_total["mes"] = (
    serie_total["periodo"].dt.month
)

matriz = (
    serie_total.pivot(
        index="mes",
        columns="anio",
        values="conexiones"
    )
    .reindex(index=range(1, 13))
)

meses_nombres = [
    "Ene", "Feb", "Mar", "Abr",
    "May", "Jun", "Jul", "Ago",
    "Sep", "Oct", "Nov", "Dic"
]

fig4 = go.Figure(
    data=go.Heatmap(
        x=[str(anio) for anio in matriz.columns],
        y=meses_nombres,
        z=matriz.values,
        colorscale="Blues",
        hoverongaps=False,
        hovertemplate=(
            "Año: %{x}<br>"
            "Mes: %{y}<br>"
            "Conexiones: %{z:,.0f}"
            "<extra></extra>"
        )
    )
)

fig4.update_layout(
    title="4. Mapa de calor mensual",
    xaxis_title="Año",
    yaxis_title="Mes",
    template="plotly_white"
)

izquierda2, derecha2 = st.columns(2)

with izquierda2:
    st.plotly_chart(fig3, use_container_width=True)

with derecha2:
    st.plotly_chart(fig4, use_container_width=True)

st.caption(
    "Los gráficos utilizan comunas con registros "
    "en ambos meses comparados. La cantidad de "
    "comunas informadas puede variar en meses "
    "intermedios. Los datos faltantes no "
    "se consideran cero conexiones."
)
