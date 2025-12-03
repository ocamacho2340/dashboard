# test_connection.py
import sys
from data_service import DataService, load_config

def main():
    try:
        # Cargar configuración desde config.json
        cfg = load_config("config.json")
        print("📂 Configuración cargada:", cfg)

        # Crear instancia de DataService
        ds = DataService(cfg)

        # Probar una consulta simple, por ejemplo KPI de hoy
        kpi = ds.kpi_hoy()
        print("✅ Conexión exitosa. KPI de hoy:", kpi)

    except Exception as e:
        print("❌ Error de conexión:", e)
        sys.exit(1)

if __name__ == "__main__":
    main()