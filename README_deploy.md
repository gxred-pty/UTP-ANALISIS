# Dashboard — Guía de ejecución, datos reales y despliegue

## 1. Ejecutar localmente

```bash
cd dashboard
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Abrir en el navegador: http://localhost:8050

## 2. IMPORTANTE — Reemplazar los datos DEMO del mapa por los reales

El mapa arranca con datos de **demostración** (`data/panama_demo.geojson` y
`data/inec_variable_demo.csv`). Para cumplir la rúbrica deben sustituirlos por
los datos **reales a nivel de distrito**:

### a) Límites geográficos (geoBoundaries)
1. Ir a https://www.geoboundaries.org/
2. Descargar Panamá, nivel **ADM2** (distritos), formato **GeoJSON**.
3. Guardar el archivo como `data/panama_distritos.geojson`.
   - En cuanto exista ese archivo, la app lo usa automáticamente (deja de usar el demo).
4. Asegurarse de que la propiedad con el nombre del distrito se llame `distrito`.
   Si en geoBoundaries se llama `shapeName`, renómbrenla:
   ```python
   import geopandas as gpd
   g = gpd.read_file("shapeADM2.geojson")
   g = g.rename(columns={"shapeName": "distrito"})
   g.to_file("data/panama_distritos.geojson", driver="GeoJSON")
   ```

### b) Variable sociodemográfica (INEC – Mapi)
1. Ir a https://www.inec.gob.pa/mapi/
2. Variable elegida por distrito: **INGRESO** (mediana y/o promedio).
3. Exportar a CSV con columnas `distrito`, `ingreso_mediano`, `ingreso_promedio`.
   - Si solo tienes una de las dos (p. ej. solo el promedio), deja únicamente esa
     columna y borra la otra del diccionario `VARIABLES_MAPA` en `app.py`.
4. Unir esa tabla al GeoJSON por el nombre del distrito (merge), por ejemplo:
   ```python
   import geopandas as gpd, pandas as pd
   g = gpd.read_file("data/panama_distritos.geojson")
   inec = pd.read_csv("data/inec_variable.csv")
   g = g.merge(inec, on="distrito", how="left")
   g.to_file("data/panama_distritos.geojson", driver="GeoJSON")
   ```
   > Cuidado con tildes y mayúsculas en los nombres de distrito al hacer el merge.

## 3. Despliegue público (elige UNA plataforma)

### Opción A — Render (recomendada, gratis)
1. Subir esta carpeta `dashboard/` a un repositorio de GitHub.
2. En https://render.com → **New → Web Service** → conectar el repo.
3. Configuración:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:server`
   - **Runtime:** Python 3
4. Deploy. Render entrega una URL pública `https://<tu-app>.onrender.com`.

### Opción B — PythonAnywhere
1. Subir los archivos, crear una **Web app** (Manual config, Flask).
2. En el archivo WSGI apuntar a `from app import server as application`.
3. Instalar dependencias en una consola Bash con `pip install --user -r requirements.txt`.

### Opción C — Heroku
1. `Procfile` y `runtime.txt` ya están incluidos.
2. `heroku create` → `git push heroku main`.

## 4. Entregar el código fuente
Comprimir la carpeta `dashboard/` completa (con `data/`) e incluirla en el ZIP final.
Colocar la URL pública del dashboard en el informe (Sección de Resultados).
