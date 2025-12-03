# data_service.py
from dataclasses import dataclass
from typing import Dict, Any, List, Optional
import datetime as dt
from sqlalchemy import create_engine, text
import json
from pathlib import Path

# Configuración de conexión
@dataclass
class DBConfig:
    host: str
    port: int
    user: str
    password: str
    database: str

def load_config(path: str = "config.json") -> DBConfig:
    """Carga configuración desde config.json"""
    cfg_path = Path(path)
    with cfg_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return DBConfig(**data)

def make_conn_string(cfg: DBConfig) -> str:
    """Construye el string de conexión MySQL."""
    return f"mysql+pymysql://{cfg.user}:{cfg.password}@{cfg.host}:{cfg.port}/{cfg.database}?charset=utf8mb4"

# Servicio de datos
class DataService:
    def __init__(self, cfg: DBConfig):
        self.engine = create_engine(make_conn_string(cfg), pool_pre_ping=True, pool_recycle=1800)

    # Utilidad para formatear segundos a HH:MM:SS
    @staticmethod
    def _fmt_secs_to_str(secs: Optional[float]) -> str:
        if secs is None:
            return "--:--:--"
        secs = int(secs)
        h, rem = divmod(secs, 3600)
        m, s = divmod(rem, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def kpi_hoy(self) -> Dict[str, Any]:
        """KPIs principales del día."""
        sql = """
        SELECT
          (SELECT COUNT(*) FROM cliente WHERE DATE(dateadd)=CURDATE()) AS clientes_hoy,
          (SELECT COUNT(*) FROM persona WHERE DATE(dateadd)=CURDATE() AND estatus=1) AS personas_hoy,
          (SELECT COUNT(*) FROM proveedor WHERE fecha=CURDATE() AND estatus=1) AS proveedores_hoy
        """
        tiempos = """
        SELECT
          AVG(TIME_TO_SEC(t_acceso)) AS acc_avg,
          AVG(TIME_TO_SEC(t_recep))  AS rec_avg,
          AVG(TIME_TO_SEC(t_atc))    AS atc_avg,
          AVG(TIME_TO_SEC(t_alm))    AS alm_avg
        FROM cliente
        WHERE DATE(dateadd)=CURDATE()
        """
        with self.engine.connect() as c:
            kpi = c.execute(text(sql)).mappings().first()
            tm = c.execute(text(tiempos)).mappings().first()
            return {
                "clientes_hoy": int(kpi["clientes_hoy"]),
                "personas_hoy": int(kpi["personas_hoy"]),
                "proveedores_hoy": int(kpi["proveedores_hoy"]),
                "avg_times": {
                    "acceso": self._fmt_secs_to_str(tm["acc_avg"]),
                    "recep":  self._fmt_secs_to_str(tm["rec_avg"]),
                    "atc":    self._fmt_secs_to_str(tm["atc_avg"]),
                    "alm":    self._fmt_secs_to_str(tm["alm_avg"]),
                }
            }

    def throughput_por_hora(self) -> List[Dict[str, Any]]:
        """Clientes por hora de entrada (Acceso)."""
        sql = """
        SELECT HOUR(ent_acceso) AS hora, COUNT(*) AS cnt
        FROM cliente
        WHERE DATE(dateadd)=CURDATE()
          AND ent_acceso IS NOT NULL
        GROUP BY HOUR(ent_acceso)
        ORDER BY hora
        """
        with self.engine.connect() as c:
            return [dict(r) for r in c.execute(text(sql)).mappings().all()]

    def top_empresas(self, tabla: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Top empresas de Personas o Proveedores."""
        if tabla == "persona":
            sql = """
            SELECT empresa, COUNT(*) AS cnt
            FROM persona
            WHERE DATE(dateadd)=CURDATE() AND estatus=1
            GROUP BY empresa
            ORDER BY cnt DESC
            LIMIT :lim
            """
        elif tabla == "proveedor":
            sql = """
            SELECT empresa, COUNT(*) AS cnt
            FROM proveedor
            WHERE fecha=CURDATE() AND estatus=1
            GROUP BY empresa
            ORDER BY cnt DESC
            LIMIT :lim
            """
        else:
            raise ValueError("Tabla no soportada")
        with self.engine.connect() as c:
            return [dict(r) for r in c.execute(text(sql), {"lim": limit}).mappings().all()]

    def operaciones_por_usuario(self) -> List[Dict[str, Any]]:
        """Conteo de operaciones por usuario y rol."""
        sql = """
        SELECT u.idusuario, u.nombre AS usuario_nombre, r.rol AS rol_nombre, COUNT(c.idcliente) AS cnt
        FROM usuario u
        LEFT JOIN rol r ON r.idrol = u.rol
        LEFT JOIN cliente c ON c.usuario_id = u.idusuario AND DATE(c.dateadd)=CURDATE()
        WHERE u.estatus=1
        GROUP BY u.idusuario, u.nombre, r.rol
        ORDER BY cnt DESC
        """
        with self.engine.connect() as c:
            return [dict(r) for r in c.execute(text(sql)).mappings().all()]

    def tabla_clientes(
        self,
        page: int = 1, page_size: int = 50,
        empresa: Optional[str] = None,
        factura: Optional[str] = None,
        estatus: Optional[int] = None,
        fecha: Optional[dt.date] = None
    ) -> Dict[str, Any]:
        """Tabla paginada y filtrada de clientes."""
        offset = (page - 1) * page_size
        where = ["1=1"]
        params = {"limit": page_size, "offset": offset}

        if empresa:
            where.append("empresa LIKE :empresa")
            params["empresa"] = f"%{empresa}%"
        if factura:
            where.append("factura LIKE :factura")
            params["factura"] = f"%{factura}%"
        if estatus is not None:
            where.append("estatus = :estatus")
            params["estatus"] = estatus
        if fecha:
            where.append("DATE(dateadd) = :fecha")
            params["fecha"] = fecha

        sql_rows = f"""
        SELECT idcliente, cedula, nombre, empresa, factura,
               ent_acceso, sal_acceso, t_acceso,
               ent_recep, sal_recep, t_recep,
               ent_atc,   sal_atc,   t_atc,
               ent_alm,   sal_alm,   t_alm,
               dateadd, usuario_id, estatus
        FROM cliente
        WHERE {' AND '.join(where)}
        ORDER BY dateadd DESC
        LIMIT :limit OFFSET :offset
        """
        sql_cnt = f"SELECT COUNT(*) AS cnt FROM cliente WHERE {' AND '.join(where)}"

        with self.engine.connect() as c:
            rows = [dict(r) for r in c.execute(text(sql_rows), params).mappings().all()]
            total = c.execute(text(sql_cnt), params).scalar_one()
            return {"rows": rows, "total": int(total)}