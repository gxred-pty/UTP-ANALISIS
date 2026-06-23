# -*- coding: utf-8 -*-
"""
Proyecto Final - Entregable 2: Dashboard de Resultados
Universidad Tecnologica de Panama (UTP)
Tema: Factores de Ingreso y Empleabilidad (Adult / Census Income)

Dashboard interactivo con Dash-Plotly:
  - 4+ graficas de analisis del dataset
  - 2+ controladores interactivos
  - Control de prediccion con el mejor modelo de regresion (RF Regressor)
  - Mapa interactivo de Panama a nivel de distritos (GeoPandas)

Ejecutar localmente:   python app.py
Despliegue (Render/Heroku/PythonAnywhere): ver README_deploy.md
"""

import os
import json
import pandas as pd
import numpy as np
import geopandas as gpd
import plotly.express as px
import plotly.graph_objects as go

from dash import Dash, dcc, html, Input, Output

from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor

# ----------------------------------------------------------------------
# 1. CARGA DE DATOS
# ----------------------------------------------------------------------
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

df = pd.read_csv(os.path.join(DATA, "adult_limpio.csv"))

# ----------------------------------------------------------------------
# 2. MODELO DE REGRESION (mejor del notebook: RF Regressor)
#    Predice horas-por-semana a partir de edad y nivel educativo.
#    Se entrena al iniciar la app (rapido, < 2 s).
# ----------------------------------------------------------------------
X_reg = df[["age", "education-num"]].values
y_reg = df["hours-per-week"].values
_scaler = StandardScaler().fit(X_reg)
_modelo_reg = RandomForestRegressor(n_estimators=120, random_state=42, n_jobs=-1)
_modelo_reg.fit(_scaler.transform(X_reg), y_reg)


def predecir_horas(edad, anios_educacion):
    x = _scaler.transform([[edad, anios_educacion]])
    return float(_modelo_reg.predict(x)[0])


# Mapa nivel educativo -> education-num (para mostrar etiquetas legibles)
EDU_MAP = (df[["education", "education-num"]]
           .drop_duplicates()
           .sort_values("education-num"))
EDU_OPCIONES = [{"label": f"{r.education} ({r['education-num']})",
                 "value": int(r["education-num"])}
                for _, r in EDU_MAP.iterrows()]

# ----------------------------------------------------------------------
# 3. MAPA: carga del GeoJSON de distritos.
#    Si existe el archivo REAL (geoBoundaries PAN ADM2), se usa;
#    de lo contrario se usa el demo incluido (DATOS DE DEMOSTRACION).
# ----------------------------------------------------------------------
REAL_GEO = os.path.join(DATA, "panama_distritos.geojson")
DEMO_GEO = os.path.join(DATA, "panama_demo.geojson")
USANDO_DEMO = not os.path.exists(REAL_GEO)
GEO_PATH = DEMO_GEO if USANDO_DEMO else REAL_GEO

gdf = gpd.read_file(GEO_PATH)          # <-- requisito: uso de GeoPandas
# Se asume una columna 'distrito' y al menos una variable socioeconomica.
# Variable elegida del INEC: INGRESO por distrito.
VARIABLES_MAPA = {
    "ingreso_mediano": "Mediana de ingreso mensual por persona (USD)",
}
for _col in VARIABLES_MAPA:
    if _col not in gdf.columns:
        gdf[_col] = np.nan
geojson_dict = json.loads(gdf.to_json())

# ----------------------------------------------------------------------
# 4. APP DASH
# ----------------------------------------------------------------------
app = Dash(__name__)
server = app.server          # necesario para despliegue (gunicorn)
app.title = "Factores de Ingreso y Empleabilidad - UTP"

COLOR_BG = "#0e1117"
CARD = {"backgroundColor": "#161b22", "padding": "16px",
        "borderRadius": "10px", "marginBottom": "18px",
        "boxShadow": "0 1px 4px rgba(0,0,0,0.4)"}

banner_demo = (
    html.Div(
        "DATOS DE DEMOSTRACION en el mapa: reemplazar "
        "data/panama_demo.geojson por el GeoJSON real de geoBoundaries (PAN ADM2) "
        "y los valores por la variable del INEC.",
        style={"backgroundColor": "#7c2d12", "color": "white",
               "padding": "10px", "borderRadius": "8px",
               "marginBottom": "16px", "fontSize": "14px"})
    if USANDO_DEMO else html.Div()
)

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

        # ---------- FILA 1: dos graficas con un controlador comun ----------
        html.Div(style=CARD, children=[
            html.H3("1-2. Distribucion por categoria sociodemografica"),
            html.Label("Controlador 1 — Variable categorica:"),
            dcc.Dropdown(
                id="dd-categoria",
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

        # ---------- FILA 2: histograma con slider ----------
        html.Div(style=CARD, children=[
            html.H3("3. Distribucion de una variable numerica por ingreso"),
            html.Label("Controlador 2 — Variable numerica:"),
            dcc.RadioItems(
                id="rb-numerica",
                options=[{"label": v, "value": v} for v in
                         ["age", "hours-per-week", "education-num",
                          "capital-gain"]],
                value="age", inline=True,
                labelStyle={"marginRight": "16px"}),
            html.Label("Numero de bins:"),
            dcc.Slider(id="sl-bins", min=10, max=60, step=5, value=30,
                       marks={i: str(i) for i in range(10, 61, 10)}),
            dcc.Graph(id="g-hist"),
        ]),

        # ---------- FILA 3: correlacion ----------
        html.Div(style=CARD, children=[
            html.H3("4. Mapa de calor de correlacion"),
            dcc.Graph(id="g-corr"),
        ]),

        # ---------- FILA 4: control de prediccion (regresion) ----------
        html.Div(style=CARD, children=[
            html.H3("5. Predictor de horas de trabajo por semana"),
            html.P("Modelo: Random Forest Regressor (mejor R² del notebook). "
                   "Ingrese una instancia para predecir las horas semanales."),
            html.Div(style={"display": "flex", "gap": "24px",
                            "flexWrap": "wrap", "alignItems": "center"},
                children=[
                    html.Div([
                        html.Label("Edad:"),
                        dcc.Input(id="in-edad", type="number", value=38,
                                  min=17, max=90, step=1),
                    ]),
                    html.Div([
                        html.Label("Nivel educativo:"),
                        dcc.Dropdown(id="in-edu", options=EDU_OPCIONES,
                                     value=10, clearable=False,
                                     style={"color": "#000", "width": "260px"}),
                    ]),
                ]),
            html.H2(id="out-prediccion",
                    style={"color": "#58a6ff", "marginTop": "16px"}),
        ]),

        # ---------- FILA 5: mapa interactivo ----------
        html.Div(style=CARD, children=[
            html.H3("6. Mapa interactivo — Panama a nivel de distritos"),
            html.Label("Variable sociodemografica:"),
            dcc.Dropdown(
                id="dd-mapa",
                options=[{"label": v, "value": k}
                         for k, v in VARIABLES_MAPA.items()],
                value="ingreso_mediano", clearable=False,
                style={"color": "#000", "maxWidth": "360px"}),
            html.Div(style={"display": "flex", "flexWrap": "wrap"}, children=[
                dcc.Graph(id="g-mapa", style={"flex": "1 1 620px"}),
                dcc.Graph(id="g-mapa-resumen", style={"flex": "1 1 360px"}),
            ]),
        ]),

        html.P("Proyecto Final 2026 — Analisis de Datos y Toma de Decisiones | UTP-FISC",
               style={"textAlign": "center", "color": "#6e7681",
                      "marginTop": "20px"}),
    ])


# ----------------------------------------------------------------------
# 5. CALLBACKS
# ----------------------------------------------------------------------
TEMPLATE = "plotly_dark"


@app.callback(Output("g-conteo", "figure"), Output("g-proporcion", "figure"),
              Input("dd-categoria", "value"))
def actualizar_categoria(col):
    conteo = (df.groupby([col, "income"]).size()
              .reset_index(name="n"))
    fig1 = px.bar(conteo, x=col, y="n", color="income", barmode="group",
                  template=TEMPLATE,
                  title=f"Conteo por {col} segun ingreso")
    fig1.update_layout(xaxis_tickangle=-40, margin=dict(t=50, b=10))

    prop = (df.groupby(col)["income"]
            .apply(lambda s: (s == ">50K").mean())
            .reset_index(name="prop_mayor_50k")
            .sort_values("prop_mayor_50k", ascending=False))
    fig2 = px.bar(prop, x="prop_mayor_50k", y=col, orientation="h",
                  template=TEMPLATE, color="prop_mayor_50k",
                  color_continuous_scale="Tealgrn",
                  title=f"Proporcion que gana >50K por {col}")
    fig2.update_layout(margin=dict(t=50, b=10))
    return fig1, fig2


@app.callback(Output("g-hist", "figure"),
              Input("rb-numerica", "value"), Input("sl-bins", "value"))
def actualizar_histograma(col, bins):
    fig = px.histogram(df, x=col, color="income", nbins=bins,
                       barmode="overlay", opacity=0.7, template=TEMPLATE,
                       title=f"Distribucion de {col} segun nivel de ingreso")
    fig.update_layout(margin=dict(t=50, b=10))
    return fig


@app.callback(Output("g-corr", "figure"), Input("dd-categoria", "value"))
def actualizar_correlacion(_):
    num = df.select_dtypes(include=[np.number])
    corr = num.corr()
    fig = px.imshow(corr, text_auto=".2f", aspect="auto",
                    color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                    template=TEMPLATE,
                    title="Correlacion de Pearson (variables numericas)")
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
        color_continuous_scale="YlOrRd",
        mapbox_style="open-street-map",
        center={"lat": 8.5, "lon": -80.2}, zoom=6.0, opacity=0.75,
        hover_name="distrito", template=TEMPLATE,
        title=f"{VARIABLES_MAPA[variable]} por distrito")
    fig.update_layout(margin=dict(l=0, r=0, t=50, b=0))

    resumen = (gdf[["distrito", variable]]
               .dropna().sort_values(variable, ascending=True))
    fig2 = px.bar(resumen, x=variable, y="distrito", orientation="h",
                  template=TEMPLATE, color=variable,
                  color_continuous_scale="YlOrRd",
                  title=f"Resumen: {VARIABLES_MAPA[variable]}")
    fig2.update_layout(margin=dict(t=50, b=10))
    return fig, fig2


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8050))
    app.run(host="0.0.0.0", port=port, debug=False)
