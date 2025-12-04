import dash
from dash import dcc, html, dash_table
import datetime as dt
from data_service import load_config, DataService

# Inicializar servicio de datos
cfg = load_config("config.json")
ds = DataService(cfg)

app = dash.Dash(__name__)
app.title = "Dashboard Operativo"

# KPIs
kpi = ds.kpi_hoy()

def kpi_card(title, value, color):
    return html.Div(
        style={
            "backgroundColor": color,
            "borderRadius": "10px",
            "padding": "20px",
            "textAlign": "center",
            "color": "white",
            "fontWeight": "bold",
            "flex": "1"
        },
        children=[
            html.H4(title),
            html.H2(value)
        ]
    )

# Colores dinámicos
def kpi_color(val):
    if val == 0: return "#555555"   # gris
    elif val <= 10: return "#FFA500" # naranja
    elif val <= 30: return "#4CC9F0" # azul
    else: return "#00FF7F"           # verde

# Función para formatear timedelta
def format_timedelta(td: dt.timedelta) -> str:
    total_seconds = int(td.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"

# Función para limpiar datos (timedelta y datetime → string)
def sanitize_rows(rows):
    for row in rows:
        for key, value in row.items():
            if isinstance(value, dt.timedelta):
                row[key] = format_timedelta(value)
            elif isinstance(value, dt.datetime):
                row[key] = value.strftime("%Y-%m-%d %H:%M:%S")
    return rows

# Layout principal
app.layout = html.Div([
    html.H1("📊 Dashboard Operativo", style={"textAlign": "center"}),

    # KPIs
    html.Div([
        kpi_card("Clientes hoy", kpi["clientes_hoy"], kpi_color(kpi["clientes_hoy"])),
        kpi_card("Personas hoy", kpi["personas_hoy"], kpi_color(kpi["personas_hoy"])),
        kpi_card("Proveedores hoy", kpi["proveedores_hoy"], kpi_color(kpi["proveedores_hoy"])),
        kpi_card("Promedios", f"Acc:{kpi['avg_times']['acceso']} Rec:{kpi['avg_times']['recep']} ATC:{kpi['avg_times']['atc']} Alm:{kpi['avg_times']['alm']}", "#171722")
    ], style={"display": "flex", "gap": "10px"}),

    html.Hr(),

    # Gráfico throughput por hora
    html.H3("Throughput por hora"),
    dcc.Graph(
        figure={
            "data": [{
                "x": [d["hora"] for d in ds.throughput_por_hora()],
                "y": [d["cnt"] for d in ds.throughput_por_hora()],
                "type": "bar",
                "marker": {"color": "#4CC9F0"}
            }],
            "layout": {"title": "Clientes por hora"}
        }
    ),

    html.Hr(),

    # Top empresas
    html.H3("Top empresas"),
    html.Div([
        html.P("👥 Personas: " + ", ".join(f"{x['empresa']} ({x['cnt']})" for x in ds.top_empresas("persona", limit=5))),
        html.P("🚚 Proveedores: " + ", ".join(f"{x['empresa']} ({x['cnt']})" for x in ds.top_empresas("proveedor", limit=5)))
    ]),

    html.Hr(),

    # Tabla de clientes
    html.H3("Tabla de clientes"),
])

# Obtener datos de clientes y sanitizar
clientes_data = ds.tabla_clientes(page=1, page_size=20)
rows = sanitize_rows(clientes_data["rows"])

# Definir columnas dinámicamente
if rows:
    columns = [{"name": col, "id": col} for col in rows[0].keys()]
else:
    columns = []

app.layout.children.append(
    dash_table.DataTable(
        columns=columns,
        data=rows,
        style_table={"overflowX": "auto"},
        style_cell={"textAlign": "left", "padding": "5px"},
        page_size=20
    )
)

app.layout.children.extend([
    html.Hr(),

    # Operaciones por usuario
    html.H3("Operaciones por usuario"),
    html.P(", ".join(f"{x['usuario_nombre']} ({x.get('rol_nombre','--')}): {x['cnt']}" for x in ds.operaciones_por_usuario()))
])

import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8050))  # Render asigna PORT
    app.run(host="0.0.0.0", port=port, debug=True)