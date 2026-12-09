
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Conecta Chile | Subtel",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# DISEÑO COMPACTO
st.markdown("""
<style>
[data-testid="stAppViewContainer"] {
    background-color: #0e121b;
}
[data-testid="stSidebar"] {
    background-color: #171d29;
}
.block-container {
    padding-top: 2.2rem;       
    padding-bottom: 0.5rem;
    max-width: 1450px;
}
h1 {
    font-size: 1.65rem !important;
    margin-bottom: 0 !important;
}
[data-testid="stMetric"] {
    background: #1b2432;
    border: 1px solid #303d50;
    border-radius: 10px;
    padding: 8px 12px;
}
[data-testid="stMetricLabel"] {
    font-size: .80rem;
    color: #f3f5f9 !important;
}
[data-testid="stMetricValue"] {
    font-size: 1.5rem;
    color: #f3f5f9 !important;
}
[data-testid="stMetricDelta"] {
    font-size: .74rem;
}
</style>
""", unsafe_allow_html=True)

REGIONES = {
    1: "Tarapacá",
    2: "Antofagasta",
    3: "Atacama",
    4: "Coquimbo",
    5: "Valparaíso",
    6: "O'Higgins",
    7: "Maule",
    8: "Biobío",
    9: "La Araucanía",
    10: "Los Lagos",
    11: "Aysén",
    12: "Magallanes",
    13: "Metropolitana",
    14: "Los Ríos",
    15: "Arica y Parinacota",
    16: "Ñuble"
}

NORTE = [
    "Arica y Parinacota",
    "Tarapacá",
    "Antofagasta",
    "Atacama"
]

ROJO = "#ef4565"


def numero(valor):
    return f"{valor:,.0f}".replace(",", ".")


@st.cache_data
def cargar_datos():
    datos = pd.read_csv(
        "subtel_internet_fija_comunas_limpio.csv"
    )
    datos["periodo"] = pd.to_datetime(datos["periodo"])
    datos["region_nombre"] = datos["region"].map(REGIONES)
    return datos


df = cargar_datos()

# FILTROS DEL PANEL IZQUIERDO
st.sidebar.title("🔎 Explorar datos")

regiones = st.sidebar.multiselect(
    "Regiones",
    sorted(df["region_nombre"].dropna().unique()),
    default=NORTE
)

if not regiones:
    st.warning("Selecciona al menos una región.")
    st.stop()

base_regiones = df[
    df["region_nombre"].isin(regiones)
]

comunas = st.sidebar.multiselect(
    "Comunas (vacío = todas)",
    sorted(base_regiones["comuna"].unique())
)

if comunas:
    base = base_regiones[
        base_regiones["comuna"].isin(comunas)
    ]
else:
    base = base_regiones

periodos = sorted(
    df["periodo"].dt.strftime("%Y-%m").unique()
)

desde, hasta = st.sidebar.select_slider(
    "Comparar meses",
    options=periodos,
    value=("2023-06", "2026-06")
)

if desde >= hasta:
    st.warning(
        "El mes final debe ser posterior al inicial."
    )
    st.stop()

opciones = [
    "1 · Evolución mensual",
    "2 · Comunas con menos conexiones",
    "3 · Comparación regional",
    "4 · Variación por comuna"
]

vista = st.sidebar.radio(
    "Gráfico para presentar",
    opciones
)

equidad = st.sidebar.checkbox(
    "Priorizar equidad territorial",
    value=True
)

# PREPARACION DE DATOS
inicio = pd.Timestamp(desde)
fin = pd.Timestamp(hasta)

filtrado = base[
    base["periodo"].between(inicio, fin)
].copy()

claves = ["region", "comuna"]

primero = filtrado[
    filtrado["periodo"] == inicio
][claves + ["conexiones"]]

ultimo = filtrado[
    filtrado["periodo"] == fin
][claves + ["conexiones"]]

comparacion = primero.merge(
    ultimo,
    on=claves,
    how="inner",
    suffixes=("_inicio", "_final")
)

if comparacion.empty:
    st.warning(
        "No hay comunas con datos en ambos meses. "
        "Cambia los filtros."
    )
    st.stop()

comparacion["variacion"] = (
    comparacion["conexiones_final"]
    - comparacion["conexiones_inicio"]
)

comparacion["region_nombre"] = (
    comparacion["region"].map(REGIONES)
)

serie_base = filtrado.merge(
    comparacion[claves],
    on=claves,
    how="inner"
)

# CALCULO DE KPI
valor_inicio = int(
    comparacion["conexiones_inicio"].sum()
)
valor_final = int(
    comparacion["conexiones_final"].sum()
)

variacion_total = valor_final - valor_inicio

if valor_inicio:
    porcentaje = variacion_total / valor_inicio * 100
else:
    porcentaje = None

mediana_inicio = comparacion[
    "conexiones_inicio"
].median()

mediana_final = comparacion[
    "conexiones_final"
].median()

comunas_inicial = len(primero)
comunas_final = len(ultimo)

# CABECERA
st.title("📡 CONECTA CHILE | Análisis territorial del internet fijo")

st.caption(
    f"Internet fijo residencial · {desde} a {hasta} "
    f"· {len(comparacion)} comunas comparables"
)

# CUATRO INDICADORES
k1, k2, k3, k4 = st.columns(4, gap="small")

with k1:
    st.metric(
        "Conexiones finales",
        numero(valor_final),
        f"{variacion_total:+,} vs. inicio".replace(",", ".")
    )

with k2:
    st.metric(
        "Crecimiento del período",
        f"{porcentaje:+.1f}%" if porcentaje is not None else "N/D",
        "respecto al mes inicial",
        delta_color="off"
    )

with k3:
    st.metric(
        "Comunas con datos",
        numero(comunas_final),
        f"{comunas_final - comunas_inicial:+} vs. inicio"
    )

with k4:
    st.metric(
        "Mediana por comuna",
        f"{numero(mediana_final)} conexiones",
        f"{mediana_final - mediana_inicio:+,.0f} vs. inicio".replace(",", ".")
    )

# GRAFICO 1: EVOLUCION
if vista.startswith("1"):

    grafico = serie_base.groupby(
        ["periodo", "region_nombre"],
        as_index=False
    )["conexiones"].sum()

    fig = px.line(
        grafico,
        x="periodo",
        y="conexiones",
        color="region_nombre",
        markers=True,
    title="Evolución mensual de conexiones residenciales",
        labels={
            "periodo": "Mes",
            "conexiones": "Conexiones",
            "region_nombre": "Región"
        }
    )

    fig.update_yaxes(rangemode="tozero")

# GRAFICO 2: COMUNAS CON MENOS CONEXIONES
elif vista.startswith("2"):

    grafico = comparacion.nsmallest(
        10, "conexiones_final"
    ).copy()

    grafico["ubicacion"] = (
        grafico["comuna"]
        + " · "
        + grafico["region_nombre"]
    )

    fig = px.bar(
        grafico.sort_values("conexiones_final"),
        x="conexiones_final",
        y="ubicacion",
        orientation="h",
        text="conexiones_final",
        title=f"Comunas con menor número de conexiones · {hasta}",
        labels={
            "conexiones_final": "Conexiones",
            "ubicacion": "Comuna"
        }
    )

    fig.update_traces(
        marker_color=ROJO,
        textposition="outside",
        cliponaxis=False
    )

    fig.update_xaxes(rangemode="tozero")

# GRAFICO 3: COMPARACION REGIONAL
elif vista.startswith("3"):

    grafico = comparacion.groupby(
        "region_nombre",
        as_index=False
    )[
        ["conexiones_inicio", "conexiones_final"]
    ].sum()

    grafico = grafico.melt(
        id_vars="region_nombre",
        var_name="mes",
        value_name="conexiones"
    )

    grafico["mes"] = grafico["mes"].map({
        "conexiones_inicio": desde,
        "conexiones_final": hasta
    })

    fig = px.bar(
        grafico,
        x="region_nombre",
        y="conexiones",
        color="mes",
        barmode="group",
        color_discrete_sequence=["#718096", ROJO],
        title="Comparación de conexiones residenciales por región",
        labels={
            "region_nombre": "Región",
            "conexiones": "Conexiones",
            "mes": "Mes"
        }
    )

    fig.update_yaxes(rangemode="tozero")

# GRAFICO 4: VARIACION POR COMUNA
else:

    grafico = comparacion.nlargest(
        12, "variacion"
    ).copy()

    grafico["ubicacion"] = (
        grafico["comuna"]
        + " · "
        + grafico["region_nombre"]
    )

    grafico["sentido"] = grafico["variacion"].apply(
        lambda valor: (
            "Aumentó" if valor >= 0 else "Disminuyó"
        )
    )

    fig = px.bar(
        grafico.sort_values("variacion"),
        x="variacion",
        y="ubicacion",
        orientation="h",
        color="sentido",
        color_discrete_map={
            "Aumentó": ROJO,
            "Disminuyó": "#718096"
        },
        title="Comunas con mayores aumentos de conexiones",
        labels={
            "variacion": "Cambio en conexiones",
            "ubicacion": "Comuna",
            "sentido": "Resultado"
        }
    )

    fig.add_vline(
        x=0,
        line_color="#b7becb",
        line_width=1
    )

# TAMAÑO UNICO PARA TODOS LOS GRAFICOS
fig.update_layout(
    template="plotly_dark",
    height=355,
    margin=dict(l=8, r=28, t=45, b=25),
    font=dict(size=12),
    legend=dict(
        orientation="h",
        y=-0.21,
        x=0
    )
)

st.plotly_chart(
    fig,
    use_container_width=True,
    config={"displaylogo": False}
)

# RECOMENDACION DINAMICA

# RECOMENDACION ESTRATEGICA

st.markdown("#### 🎯 Recomendación estratégica")

alza = comparacion[
    comparacion["variacion"] > 0
]

if equidad:
    seleccion = comparacion.nsmallest(
        4, "conexiones_final"
    )
    seleccion = seleccion[
        seleccion["variacion"] > 0
    ].nlargest(3, "variacion")
else:
    seleccion = alza.nlargest(3, "variacion")

if equidad and len(comparacion) < 4:
    st.info(
        "Se necesitan al menos cuatro comunas "
        "comparables para aplicar este criterio "
        "de priorización territorial."
    )

elif seleccion.empty:
    st.info(
        "No se identificaron candidatas con "
        "crecimiento positivo. Se recomienda "
        "ampliar el análisis."
    )

else:
    nombres = ", ".join(
        fila.comuna
        for fila in seleccion.itertuples()
    )

    detalles = "; ".join(
        f"{fila.comuna}: "
        f"{numero(fila.conexiones_final)} conexiones "
        f"(+{numero(fila.variacion)})"
        for fila in seleccion.itertuples()
    )

    motivo = (
        "su bajo número de conexiones y "
        "el crecimiento observado"
        if equidad
        else "sus mayores aumentos absolutos"
    )

    st.success(
        f"**Se recomienda evaluar la factibilidad "
        f"de expansión de internet fijo en "
        f"{nombres}**, considerando {motivo} "
        f"entre {desde} y {hasta}."
    )

    st.caption(
        f"**Datos que respaldan la propuesta:** "
        f"{detalles}. La decisión requiere "
        f"evaluación técnica, económica y social."
    )


# ETICA Y FUENTE
st.caption(
    "⚠️ **Decisión ética:** pocas conexiones no "
    "demuestran falta de cobertura ni demanda "
    "insatisfecha. Antes de invertir se deben "
    "verificar hogares, infraestructura, costos "
    "y necesidades locales."
)

st.caption(
    "**Fuente:** Subtel, conexiones fijas "
    "residenciales por comuna. Último mes "
    "de la base: junio de 2026. "
    "Los valores faltantes no se consideran cero."
)

# DATOS ADICIONALES, SIN OCUPAR PANTALLA
with st.expander("Ver datos y metodología"):

    st.write(
        "Los totales y gráficos comparativos "
        "consideran comunas presentes en ambos "
        "meses. La serie mensual puede tener "
        "distinta cantidad de comunas informadas."
    )

    st.dataframe(
        filtrado,
        hide_index=True,
        use_container_width=True
    )
