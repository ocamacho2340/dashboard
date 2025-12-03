# test_count.py
import sys
import pymysql
from data_service import load_config

def main():
    try:
        # Cargar configuración
        cfg = load_config("config.json")
        print("📂 Configuración cargada:", cfg)

        # Abrir conexión directa con pymysql
        conn = pymysql.connect(
            host=cfg.host,
            port=cfg.port,
            user=cfg.user,
            password=cfg.password,
            database=cfg.database
        )

        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM cliente")  # 👈 usamos la tabla correcta
        count = cursor.fetchone()[0]

        print(f"✅ Conexión exitosa. Total de registros en 'cliente': {count}")

        cursor.close()
        conn.close()

    except Exception as e:
        print("❌ Error de conexión o consulta:", e)
        sys.exit(1)

if __name__ == "__main__":
    main()