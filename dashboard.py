# dashboard.py
import sys, datetime as dt
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QHBoxLayout, QVBoxLayout, QFrame,
    QTableView, QLineEdit, QDateEdit, QPushButton, QSpinBox
)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex
import pyqtgraph as pg

class KpiCard(QFrame):
    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("Card")
        self.title = QLabel(title); self.title.setObjectName("CardTitle")
        self.value = QLabel("--"); self.value.setObjectName("CardValue")
        lay = QVBoxLayout(self)
        lay.addWidget(self.title); lay.addWidget(self.value); lay.addStretch(1)

    def set_value(self, text: str, bg_color: str = "#171722", text_color: str = "#e8eaed"):
        """Actualiza el valor y aplica colores dinámicos al fondo y texto."""
        self.value.setText(text)
        self.setStyleSheet(f"""
            #Card {{
                background: {bg_color};
                border-radius: 12px;
                padding: 12px;
            }}
            #CardTitle {{
                font-weight: 600;
                color: #9aa0a6;
            }}
            #CardValue {{
                font-size: 24px;
                font-weight: 700;
                color: {text_color};
            }}
        """)

class ClientesTableModel(QAbstractTableModel):
    HEADERS = [
        "ID","Cédula","Nombre","Empresa","Factura",
        "Ent Acc","Sal Acc","T Acc",
        "Ent Rec","Sal Rec","T Rec",
        "Ent ATC","Sal ATC","T ATC",
        "Ent Alm","Sal Alm","T Alm",
        "Fecha","Usuario","Estatus"
    ]
    COLS = [
        "idcliente","cedula","nombre","empresa","factura",
        "ent_acceso","sal_acceso","t_acceso",
        "ent_recep","sal_recep","t_recep",
        "ent_atc","sal_atc","t_atc",
        "ent_alm","sal_alm","t_alm",
        "dateadd","usuario_id","estatus"
    ]
    def __init__(self, rows): super().__init__(); self.rows = rows
    def rowCount(self, parent=None): return len(self.rows)
    def columnCount(self, parent=None): return len(self.HEADERS)
    def headerData(self, section, orientation, role):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.HEADERS[section]
    def data(self, index: QModelIndex, role):
        if not index.isValid(): return None
        row = self.rows[index.row()]
        col = self.COLS[index.column()]
        if role == Qt.ItemDataRole.DisplayRole:
            val = row.get(col)
            if isinstance(val, dt.datetime): return val.strftime("%Y-%m-%d %H:%M:%S")
            if isinstance(val, dt.time): return val.strftime("%H:%M:%S")
            return "" if val is None else str(val)
        return None

class Dashboard(QWidget):
    def __init__(self, ds):
        super().__init__()
        self.ds = ds
        self.setWindowTitle("Dashboard Operativo")
        self.resize(1280, 820)
        self._build_ui()
        self.refresh_all()

    def _build_ui(self):
        # KPIs
        self.kpi_clientes = KpiCard("Clientes hoy")
        self.kpi_personas = KpiCard("Personas hoy")
        self.kpi_proveedores = KpiCard("Proveedores hoy")
        self.kpi_tiempos = KpiCard("Promedios por área (HH:MM:SS)")
        kpi_layout = QHBoxLayout()
        for w in [self.kpi_clientes, self.kpi_personas, self.kpi_proveedores, self.kpi_tiempos]:
            kpi_layout.addWidget(w)

        # Gráfico throughput por hora
        self.plot = pg.PlotWidget()
        self.plot.setBackground("#111")
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        self.plot.setLabel("bottom", "Hora del día")
        self.plot.setLabel("left", "Clientes")

        # Top empresas
        self.top_persona_label = QLabel("Top empresas (Personas)")
        self.top_prov_label = QLabel("Top empresas (Proveedores)")

        # Filtros tabla
        self.filter_empresa = QLineEdit(); self.filter_empresa.setPlaceholderText("Empresa")
        self.filter_factura = QLineEdit(); self.filter_factura.setPlaceholderText("Factura")
        self.filter_estatus = QLineEdit(); self.filter_estatus.setPlaceholderText("Estatus (int)")
        self.filter_fecha = QDateEdit(dt.date.today()); self.filter_fecha.setCalendarPopup(True)
        self.page_size = QSpinBox(); self.page_size.setRange(10, 200); self.page_size.setValue(50)
        self.page_idx = QSpinBox(); self.page_idx.setRange(1, 100000); self.page_idx.setValue(1)
        self.btn_aplicar = QPushButton("Aplicar filtros"); self.btn_aplicar.clicked.connect(self.refresh_table)

        filters = QHBoxLayout()
        for w in [self.filter_empresa, self.filter_factura, self.filter_estatus, self.filter_fecha, self.page_size, self.page_idx, self.btn_aplicar]:
            filters.addWidget(w)

        # Tabla
        self.table = QTableView()
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)

        # Operaciones por usuario
        self.ops_usuario_label = QLabel("Operaciones por usuario (hoy)")

        # Barra de paginación avanzada
        self.btn_first = QPushButton("⏮ Primera")
        self.btn_prev = QPushButton("◀ Anterior")
        self.btn_next = QPushButton("▶ Siguiente")
        self.btn_last = QPushButton("⏭ Última")
        self.lbl_pages = QLabel("Página 1 de ?")

        self.btn_first.clicked.connect(lambda: self.change_page(1))
        self.btn_prev.clicked.connect(lambda: self.change_page(self.page_idx.value() - 1))
        self.btn_next.clicked.connect(lambda: self.change_page(self.page_idx.value() + 1))
        self.btn_last.clicked.connect(self.go_last_page)

        pagination_layout = QHBoxLayout()
        pagination_layout.addWidget(self.btn_first)
        pagination_layout.addWidget(self.btn_prev)
        pagination_layout.addWidget(self.lbl_pages)
        pagination_layout.addWidget(self.btn_next)
        pagination_layout.addWidget(self.btn_last)

        # Layout principal
        main = QVBoxLayout(self)
        main.addLayout(kpi_layout)
        main.addWidget(self.plot)
        main.addWidget(self.top_persona_label)
        main.addWidget(self.top_prov_label)
        main.addLayout(filters)
        main.addWidget(self.table)
        main.addLayout(pagination_layout)
        main.addWidget(self.ops_usuario_label)

        # Estilos base (el color de KPIs lo sobreescribe KpiCard.set_value)
        self.setStyleSheet("""
        QWidget { color: #ddd; background: #0b0b0f; }
        #Card { background: #171722; border-radius: 12px; padding: 12px; }
        #CardTitle { font-weight: 600; color: #9aa0a6; }
        #CardValue { font-size: 24px; font-weight: 700; color: #e8eaed; }
        QLineEdit, QDateEdit, QSpinBox {
            background: #121218; border: 1px solid #2b2b36; border-radius: 8px; padding: 6px;
        }
        QPushButton { background: #1f6feb; border-radius: 8px; padding: 8px; }
        QTableView { background: #101014; alternate-background-color: #141421; gridline-color: #2b2b36; }
        """)

    def refresh_all(self):
        self.refresh_kpis()
        self.refresh_chart()
        self.refresh_tops()
        self.refresh_table()
        self.refresh_ops_usuario()

    def refresh_kpis(self):
        try:
            k = self.ds.kpi_hoy()
            clientes = k["clientes_hoy"]
            personas = k["personas_hoy"]
            proveedores = k["proveedores_hoy"]
            avg = k["avg_times"]

            # Colores dinámicos por rango
            def kpi_color(val):
                if val == 0: return ("#2b2b36", "#888888")   # gris
                elif val <= 10: return ("#402d00", "#FFA500") # naranja
                elif val <= 30: return ("#0b2c4d", "#4CC9F0") # azul
                else: return ("#003f2d", "#00FF7F")           # verde

            bg_c, txt_c = kpi_color(clientes)
            self.kpi_clientes.set_value(str(clientes), bg_c, txt_c)

            bg_p, txt_p = kpi_color(personas)
            self.kpi_personas.set_value(str(personas), bg_p, txt_p)

            bg_pr, txt_pr = kpi_color(proveedores)
            self.kpi_proveedores.set_value(str(proveedores), bg_pr, txt_pr)

            # Tiempos promedio sin color dinámico (se puede extender si quieres umbrales)
            self.kpi_tiempos.set_value(
                f"Acc:{avg['acceso']}  Rec:{avg['recep']}  ATC:{avg['atc']}  Alm:{avg['alm']}",
                "#171722",
                "#e8eaed"
            )

        except Exception as e:
            self.kpi_clientes.set_value("Error", "#400000", "#FF0000")
            self.kpi_tiempos.set_value(str(e), "#400000", "#FF0000")

    def refresh_chart(self):
        try:
            data = self.ds.throughput_por_hora()
            xs = [d["hora"] for d in data]
            ys = [d["cnt"] for d in data]
            self.plot.clear()
            bg = pg.BarGraphItem(x=xs, height=ys, width=0.8, brush=pg.mkBrush("#4CC9F0"))
            self.plot.addItem(bg)
        except Exception:
            self.plot.clear()

    def refresh_tops(self):
        try:
            p = self.ds.top_empresas("persona", limit=5)
            pv = self.ds.top_empresas("proveedor", limit=5)
            self.top_persona_label.setText("Top empresas (Personas): " + ", ".join(f"{x['empresa']} ({x['cnt']})" for x in p))
            self.top_prov_label.setText("Top empresas (Proveedores): " + ", ".join(f"{x['empresa']} ({x['cnt']})" for x in pv))
        except Exception as e:
            self.top_persona_label.setText("Top personas: Error")
            self.top_prov_label.setText(str(e))

    def refresh_table(self):
        try:
            # Validación robusta de filtros
            empresa = self.filter_empresa.text().strip() or None
            factura = self.filter_factura.text().strip() or None

            estatus_text = self.filter_estatus.text().strip()
            estatus = None
            if estatus_text:
                if estatus_text.isdigit():
                    estatus = int(estatus_text)
                else:
                    print("⚠️ Estatus inválido, debe ser un número entero")
                    self.filter_estatus.clear()

            fecha = self.filter_fecha.date().toPyDate()
            if fecha > dt.date.today():
                print("⚠️ Fecha inválida (futura). Se ajusta a hoy.")
                fecha = dt.date.today()
                self.filter_fecha.setDate(fecha)

            # Datos paginados + total
            res = self.ds.tabla_clientes(
                page=self.page_idx.value(),
                page_size=self.page_size.value(),
                empresa=empresa,
                factura=factura,
                estatus=estatus,
                fecha=fecha
            )
            rows = res.get("rows", [])
            total = res.get("total", len(rows))

            # Actualizar tabla
            self.table.setModel(ClientesTableModel(rows))
            self.table.resizeColumnsToContents()

            # Calcular total de páginas y actualizar label
            page_size = max(1, self.page_size.value())
            total_pages = (total // page_size) + (1 if total % page_size else 0)
            self.total_pages = max(1, total_pages)
            current_page = self.page_idx.value()
            if current_page > self.total_pages:
                current_page = self.total_pages
                self.page_idx.setValue(current_page)
            self.lbl_pages.setText(f"Página {current_page} de {self.total_pages}")

            # Habilitar/deshabilitar navegación
            self.btn_first.setEnabled(current_page > 1)
            self.btn_prev.setEnabled(current_page > 1)
            self.btn_next.setEnabled(current_page < self.total_pages)
            self.btn_last.setEnabled(current_page < self.total_pages)

        except Exception as e:
            print("❌ Error al refrescar tabla:", e)

    def refresh_ops_usuario(self):
        try:
            ops = self.ds.operaciones_por_usuario()
            txt = "Operaciones por usuario: " + ", ".join(
                f"{x['usuario_nombre']} ({x.get('rol_nombre','--')}): {x['cnt']}" for x in ops
            )
            self.ops_usuario_label.setText(txt)
        except Exception as e:
            self.ops_usuario_label.setText("Error: " + str(e))

    def change_page(self, new_page: int):
        """Cambia página respetando límites y refresca la tabla."""
        if new_page < 1:
            new_page = 1
        if hasattr(self, "total_pages") and new_page > self.total_pages:
            new_page = self.total_pages
        self.page_idx.setValue(new_page)
        self.refresh_table()

    def go_last_page(self):
        """Navega a la última página si existe."""
        if hasattr(self, "total_pages"):
            self.change_page(self.total_pages)

def run_app(ds):
    """Inicializa la aplicación PyQt6 con el Dashboard."""
    app = QApplication(sys.argv)
    w = Dashboard(ds)
    w.show()
    sys.exit(app.exec())