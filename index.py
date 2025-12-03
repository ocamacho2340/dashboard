# dashboard_web.py
import streamlit as st
import datetime as dt
from data_service import load_config, DataService

# Inicializar servicio de datos
cfg = load_config("config.json")
ds = DataService(cfg)

st.set_page_config(page_title="Dashboard Operativo", layout="wide")

st.title("📊 Dashboard Operativo (Web)")

# KPIs
kpi = ds.kpi_hoy()
col1, col2, col3, col4 = st.columns(4)

col1.metric("Clientes hoy", kpi["clientes_hoy"])
col2.metric("Personas hoy", kpi["personas_hoy"])
col3.metric("Proveedores hoy", kpi["proveedores_hoy"])
col4.write(f"Acc:{kpi['avg_times']['acceso']} | Rec:{kpi['avg_times']['recep']} | ATC:{kpi['avg_times']['atc']} | Alm:{kpi['avg_times']['alm']}")

# Gráfico throughput por hora
data = ds.throughput_por_hora()
if data:
    st.subheader("Throughput por hora")
    st.bar_chart({d["hora"]: d["cnt"] for d in data})

# Top empresas
st.subheader("Top empresas")
top_p = ds.top_empresas("persona", limit=5)
top_pr = ds.top_empresas("proveedor", limit=5)
st.write("👥 Personas:", ", ".join(f"{x['empresa']} ({x['cnt']})" for x in top_p))
st.write("🚚 Proveedores:", ", ".join(f"{x['empresa']} ({x['cnt']})" for x in top_pr))

# Filtros tabla clientes
st.subheader("Tabla de clientes")
empresa = st.text_input("Empresa")
factura = st.text_input("Factura")
estatus = st.number_input("Estatus", min_value=0, step=1, format="%d")
fecha = st.date_input("Fecha", dt.date.today())
page_size = st.slider("Tamaño de página", 10, 200, 50)
page = st.number_input("Página", min_value=1, step=1, value=1)

res = ds.tabla_clientes(page=page, page_size=page_size, empresa=empresa or None,
                        factura=factura or None, estatus=estatus or None, fecha=fecha)
rows = res["rows"]
total = res["total"]

st.write(f"Página {page} de {(total // page_size) + (1 if total % page_size else 0)}")
st.dataframe(rows)

# Operaciones por usuario
st.subheader("Operaciones por usuario")
ops = ds.operaciones_por_usuario()
st.write(", ".join(f"{x['usuario_nombre']} ({x['rol_nombre']}): {x['cnt']}" for x in ops))