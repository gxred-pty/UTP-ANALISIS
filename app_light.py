# -*- coding: utf-8 -*-
"""
Proyecto Final - Entregable 2: Dashboard (version ligera para hosting gratis)
Misma funcionalidad que app.py pero SIN geopandas ni scikit-learn en runtime:
  - El mapa se lee con json (el GeoJSON ya viene unido y simplificado).
  - El predictor usa una tabla pre-calculada del Random Forest (data/modelo_horas.json).
GeoPandas y scikit-learn se usan en el NOTEBOOK (donde la rubrica lo exige) y para
generar los datos; aqui solo se consumen los resultados.

Ejecutar:  python app_light.py     (o via WSGI:  from app_light import server as application)
"""
import os
import json
import pandas as pd
import plotly.express as px

from dash import Dash, dcc, html, Input, Output

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

# ----------------------------------------------------------------------
# 1. DATOS
# ----------------------------------------------------------------------
df = pd.read_csv(os.path.join(DATA, "adult_limpio.csv"))

# Modelo de regresion pre-calculado (tabla edad_educacion -> horas)
with open(os.path.join(DATA, "modelo_horas.json"), encoding="utf-8") as f:
    _modelo = json.load(f)
TABLA = _modelo["tabla"]
EDU_OPCIONES = _modelo["edu_opts"]
EDAD_MIN, EDAD_MAX = _modelo["edades"]


def predecir_horas(edad, edu):
    edad = int(max(EDAD_MIN, min(EDAD_MAX, edad)))
    edu = int(max(1, min(16, edu)))
    return TABLA.get(f"{edad}_{edu}")


# GeoJSON de distritos (real, ya unido con el ingreso del INEC)
REAL_GEO = os.path.join(DATA, "panama_distritos.geojson")
DEMO_GEO = os.path.join(DATA, "panama_demo.geojson")
USANDO_DEMO = not os.path.exists(REAL_GEO)
with open(REAL_GEO if not USANDO_DEMO else DEMO_GEO, encoding="utf-8") as f:
    geojson_dict = json.load(f)

# DataFrame del mapa a partir de las propiedades del GeoJSON
_filas = [ft["properties"] for ft in geojson_dict["features"]]
gdf = pd.DataFrame(_filas)
VARIABLES_MAPA = {"ingreso_mediano": "Mediana de ingreso mensual por persona (USD)"}
for _col in VARIABLES_MAPA:
    if _col not in gdf.columns:
        gdf[_col] = None

# ----------------------------------------------------------------------
# 2. APP
# ----------------------------------------------------------------------
app = Dash(__name__)
server = app.server
app.title = "Factores de Ingreso y Empleabilidad - UTP"

COLOR_BG = "#0e1117"
CARD = {"backgroundColor": "#161b22", "padding": "16px",
        "borderRadius": "10px", "marginBottom": "18px"}
TEMPLATE = "plotly_dark"

banner_demo = (html.Div(
    "DATOS DE DEMOSTRACION en el mapa.",
    style={"backgroundColor": "#7c2d12", "color": "white", "padding": "10px",
           "borderRadius": "8px", "marginBottom": "16px"})
    if USANDO_DEMO else html.Div())

app.layout = html.Div(style={"backgroundColor": COLOR_BG, "color": "#e6edf3",
                             "fontFamily": "Segoe UI, sans-serif",
                             "padding": "24px", "minHeight": "100vh"},
    children=[
        html.H1("Factores de Ingreso y Empleabilidad",
                style={"textAlign": "center"}),
        html.P("¿Que factores sociodemograficos determinan que los ingresos "
               "anuales superen los USD 50,000? — Dataset Adult (UCI) | UTP",
               style={"textAlign": "center", "color": "#9da7b3"}),
        banner_demo,

        html.Div(style=CARD, children=[
            html.H3("1-2. Distribucion por categoria sociodemografica"),
            html.Label("Controlador 1 — Variable categorica:"),
            dcc.Dropdown(id="dd-categoria",
                options=[{"label": c, "value": c} for c in
                         ["education", "marital-status", "occupation",
                          "relationship", "race", "sex", "workclass"]],
                value="education", clearable=False,
                style={"color": "#000", "maxWidth": "420px"}),
            html.Div(style={"display": "flex", "flexWrap": "wrap"}, children=[
                dcc.Graph(id="g-conteo", style={"flex": "1 1 480px"}),
                dcc.Graph(id="g-proporcion", style={"flex": "1 1 480px"}),
            ]),
        ]),

        html.Div(style=CARD, children=[
            html.H3("3. Distribucion de una variable numerica por ingreso"),
            html.Label("Controlador 2 — Variable numerica:"),
            dcc.RadioItems(id="rb-numerica",
                options=[{"label": v, "value": v} for v in
                         ["age", "hours-per-week", "education-num", "capital-gain"]],
                value="age", inline=True,
                labelStyle={"marginRight": "16px"}),
            html.Label("Numero de bins:"),
            dcc.Slider(id="sl-bins", min=10, max=60, step=5, value=30,
                       marks={i: str(i) for i in range(10, 61, 10)}),
            dcc.Graph(id="g-hist"),
        ]),

        html.Div(style=CARD, children=[
            html.H3("4. Mapa de calor de correlacion"),
            dcc.Graph(id="g-corr"),
        ]),

        html.Div(style=CARD, children=[
            html.H3("5. Predictor de horas de trabajo por semana"),
            html.P("Modelo: Random Forest Regressor (mejor R² del notebook). "
                   "Ingrese una instancia para predecir las horas semanales."),
            html.Div(style={"display": "flex", "gap": "24px", "flexWrap": "wrap",
                            "alignItems": "center"}, children=[
                html.Div([html.Label("Edad:"),
                          dcc.Input(id="in-edad", type="number", value=38,
                                    min=17, max=90, step=1)]),
                html.Div([html.Label("Nivel educativo:"),
                          dcc.Dropdown(id="in-edu", options=EDU_OPCIONES, value=10,
                                       clearable=False,
                                       style={"color": "#000", "width": "260px"})]),
            ]),
            html.H2(id="out-prediccion",
                    style={"color": "#58a6ff", "marginTop": "16px"}),
        ]),

        html.Div(style=CARD, children=[
            html.H3("6. Mapa interactivo — Panama a nivel de distritos"),
            html.Label("Variable sociodemografica:"),
            dcc.Dropdown(id="dd-mapa",
                options=[{"label": v, "value": k} for k, v in VARIABLES_MAPA.items()],
                value="ingreso_mediano", clearable=False,
                style={"color": "#000", "maxWidth": "420px"}),
            html.Div(style={"display": "flex", "flexWrap": "wrap"}, children=[
                dcc.Graph(id="g-mapa", style={"flex": "1 1 620px"}),
                dcc.Graph(id="g-mapa-resumen", style={"flex": "1 1 360px"}),
            ]),
        ]),

        html.P("Proyecto Final 2026 — Analisis de Datos y Toma de Decisiones | UTP-FISC",
               style={"textAlign": "center", "color": "#6e7681", "marginTop": "20px"}),
    ])


# ----------------------------------------------------------------------
# 3. CALLBACKS
# ----------------------------------------------------------------------
@app.callback(Output("g-conteo", "figure"), Output("g-proporcion", "figure"),
              Input("dd-categoria", "value"))
def actualizar_categoria(col):
    conteo = df.groupby([col, "income"]).size().reset_index(name="n")
    fig1 = px.bar(conteo, x=col, y="n", color="income", barmode="group",
                  template=TEMPLATE, title=f"Conteo por {col} segun ingreso")
    fig1.update_layout(xaxis_tickangle=-40, margin=dict(t=50, b=10))

    prop = (df.groupby(col)["income"].apply(lambda s: (s == ">50K").mean())
            .reset_index(name="prop").sort_values("prop", ascending=False))
    fig2 = px.bar(prop, x="prop", y=col, orientation="h", template=TEMPLATE,
                  color="prop", color_continuous_scale="Tealgrn",
                  title=f"Proporcion que gana >50K por {col}")
    fig2.update_layout(margin=dict(t=50, b=10))
    return fig1, fig2


@app.callback(Output("g-hist", "figure"),
              Input("rb-numerica", "value"), Input("sl-bins", "value"))
def actualizar_histograma(col, bins):
    fig = px.histogram(df, x=col, color="income", nbins=bins, barmode="overlay",
                       opacity=0.7, template=TEMPLATE,
                       title=f"Distribucion de {col} segun nivel de ingreso")
    fig.update_layout(margin=dict(t=50, b=10))
    return fig


@app.callback(Output("g-corr", "figure"), Input("dd-categoria", "value"))
def actualizar_correlacion(_):
    num = df.select_dtypes(include="number")
    fig = px.imshow(num.corr(), text_auto=".2f", aspect="auto",
                    color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                    template=TEMPLATE, title="Correlacion de Pearson")
    fig.update_layout(margin=dict(t=50, b=10))
    return fig


@app.callback(Output("out-prediccion", "children"),
              Input("in-edad", "value"), Input("in-edu", "value"))
def actualizar_prediccion(edad, edu):
    if edad is None or edu is None:
        return "Ingrese edad y nivel educativo."
    horas = predecir_horas(edad, edu)
    return f"Prediccion: {horas:.1f} horas de trabajo por semana"


@app.callback(Output("g-mapa", "figure"), Output("g-mapa-resumen", "figure"),
              Input("dd-mapa", "value"))
def actualizar_mapa(variable):
    fig = px.choropleth_mapbox(
        gdf, geojson=geojson_dict, locations="distrito",
        featureidkey="properties.distrito", color=variable,
        color_continuous_scale="YlOrRd", mapbox_style="open-street-map",
        center={"lat": 8.5, "lon": -80.2}, zoom=6.0, opacity=0.75,
        hover_name="distrito", template=TEMPLATE,
        title=f"{VARIABLES_MAPA[variable]} por distrito")
    fig.update_layout(margin=dict(l=0, r=0, t=50, b=0))

    resumen = gdf[["distrito", variable]].dropna().sort_values(variable)
    fig2 = px.bar(resumen, x=variable, y="distrito", orientation="h",
                  template=TEMPLATE, color=variable,
                  color_continuous_scale="YlOrRd",
                  title=f"Resumen: {VARIABLES_MAPA[variable]}")
    fig2.update_layout(margin=dict(t=50, b=10), height=900)
    return fig, fig2


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8050))
    app.run(host="0.0.0.0", port=port, debug=False)
