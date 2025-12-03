# test_console.py
from data_service import DataService, DBConfig
import datetime as dt

def main():
    # Configuración de conexión (ajusta con tus credenciales reales)
    cfg = DBConfig(
        host="localhost",
        port=3306,
        user="root",
        password="",
        database="clientes"
    )

    ds = DataService(cfg)

    print("=== PRUEBA DE SERVICIO DE DATOS ===")

    # KPIs del día
    print("\n[KPIs Hoy]")
    kpi = ds.kpi_hoy()
    print(kpi)

    # Throughput por hora
    print("\n[Throughput por hora]")
    print(ds.throughput_por_hora())

    # Top empresas Personas
    print("\n[Top Empresas - Personas]")
    print(ds.top_empresas("persona"))

    # Top empresas Proveedores
    print("\n[Top Empresas - Proveedores]")
    print(ds.top_empresas("proveedor"))

    # Operaciones por usuario
    print("\n[Operaciones por Usuario]")
    print(ds.operaciones_por_usuario())

    # Tabla Clientes (primer página)
    print("\n[Tabla Clientes]")
    tabla = ds.tabla_clientes(page=1, page_size=10, fecha=dt.date.today())
    print("Total registros:", tabla["total"])
    for row in tabla["rows"]:
        print(row)

if __name__ == "__main__":
    main()