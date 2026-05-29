import sys
import psutil
import subprocess
import sqlite3
import os

from PyQt6.QtWidgets import *
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QFont

from worker import init_db, save_to_db
from ai_engine import AIEngine
from threads import MonitorThread, AIThread

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class TaskManagerApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("🔥 AI Task Manager")
        self.setWindowIcon(QIcon("icon.ico"))
        self.resize(1100, 700)

        self.ai = AIEngine()

        # ===== CENTRAL =====
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # ===== INFO =====
        self.info = QLabel("System Info")
        self.info.setFont(QFont("Arial", 14))

        self.ai_label = QLabel("AI Loading...")
        self.ai_label.setStyleSheet("color: #00ffcc;")

        layout.addWidget(self.info)
        layout.addWidget(self.ai_label)

        # ===== BUTTONS =====
        self.analytics_btn = QPushButton("Open Analytics Dashboard")
        self.analytics_btn.clicked.connect(self.open_analytics)
        layout.addWidget(self.analytics_btn)

        self.db_btn = QPushButton("Show DB Stats")
        self.db_btn.clicked.connect(self.show_db_stats)
        layout.addWidget(self.db_btn)

        # ===== BARS =====
        bars = QHBoxLayout()
        self.cpu_bar = QProgressBar()
        self.ram_bar = QProgressBar()
        self.disk_bar = QProgressBar()
        self.gpu_bar = QProgressBar()

        bars.addWidget(self.cpu_bar)
        bars.addWidget(self.ram_bar)
        bars.addWidget(self.disk_bar)
        bars.addWidget(self.gpu_bar)

        layout.addLayout(bars)

        # ===== GRAPH =====
        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        layout.addWidget(self.canvas)

        self.ax = self.figure.add_subplot(111)

        # ===== TABLE =====
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Name", "CPU", "PID", "Action"])
        layout.addWidget(self.table)

        # ===== DATA =====
        self.cpu_data = []
        self.ram_data = []
        self.disk_data = []
        self.gpu_data = []

        # ===== THREADS =====
        self.monitor = MonitorThread()
        self.ai_thread = AIThread(self.ai)

        self.monitor.data_signal.connect(self.update_ui)
        self.ai_thread.ai_signal.connect(self.update_ai)

        self.monitor.start()
        self.ai_thread.start()

        # ===== INIT DB =====
        init_db()

    # ===== OPEN ANALYTICS =====
    def open_analytics(self):
        try:
            subprocess.Popen([sys.executable, os.path.abspath("analytics.py")])
        except Exception as e:
            QMessageBox.warning(self, "Error", str(e))

    # ===== UPDATE UI =====
    def update_ui(self, cpu, ram, disk, gpu):
        self.cpu_bar.setValue(int(cpu))
        self.ram_bar.setValue(int(ram))
        self.disk_bar.setValue(int(disk))
        self.gpu_bar.setValue(int(gpu))

        self.info.setText(f"CPU {cpu}% | RAM {ram}% | GPU {gpu}%")

        # ===== SAVE TO DB =====
        save_to_db(cpu, ram, disk, gpu)

        # ===== LIMIT DB SIZE =====
        conn = sqlite3.connect("system.db")
        c = conn.cursor()
        c.execute("""
        DELETE FROM system_data
        WHERE id NOT IN (
            SELECT id FROM system_data ORDER BY id DESC LIMIT 500
        )
        """)
        conn.commit()
        conn.close()

        # ===== AI INPUT =====
        self.ai_thread.update_input((cpu, ram, disk, gpu))

        try:
            gpu = float(gpu)
        except:
            gpu = 0

        # ===== STORE DATA =====
        self.cpu_data.append(cpu)
        self.ram_data.append(ram)
        self.disk_data.append(disk)
        self.gpu_data.append(gpu)

        self.cpu_data = self.cpu_data[-50:]
        self.ram_data = self.ram_data[-50:]
        self.disk_data = self.disk_data[-50:]
        self.gpu_data = self.gpu_data[-50:]

        # ===== UPDATE GRAPH =====
        self.ax.clear()

        self.ax.plot(self.cpu_data, label="CPU")
        self.ax.plot(self.ram_data, label="RAM")
        self.ax.plot(self.disk_data, label="Disk")
        self.ax.plot(self.gpu_data, label="GPU")

        for i, val in enumerate(self.cpu_data):
            if val > 85:
                self.ax.scatter(i, val)

        self.ax.set_ylim(0, 100)
        self.ax.legend()

        self.canvas.draw_idle()

        self.update_table()

    # ===== AI UPDATE =====
    def update_ai(self, text, top):
        self.ai_label.setText(text)

    # ===== PROCESS TABLE =====
    def update_table(self):
        procs = []

        for p in psutil.process_iter(['pid', 'name', 'cpu_percent']):
            try:
                cpu = p.info['cpu_percent'] or 0
                procs.append({
                    "name": p.info['name'],
                    "cpu": cpu,
                    "pid": p.info['pid']
                })
            except:
                pass

        procs = sorted(procs, key=lambda x: x['cpu'], reverse=True)[:10]

        self.table.setRowCount(len(procs))

        for i, p in enumerate(procs):
            name = QTableWidgetItem(p['name'])
            cpu = QTableWidgetItem(str(p['cpu']))
            pid = QTableWidgetItem(str(p['pid']))

            if p['cpu'] > 50:
                color = QColor("#ff4c4c")
            elif p['cpu'] > 20:
                color = QColor("#f1c40f")
            else:
                color = QColor("#2ecc71")

            name.setBackground(color)
            cpu.setBackground(color)
            pid.setBackground(color)

            self.table.setItem(i, 0, name)
            self.table.setItem(i, 1, cpu)
            self.table.setItem(i, 2, pid)

            btn = QPushButton("End")
            btn.clicked.connect(lambda _, pid=p['pid']: self.kill_process(pid))
            self.table.setCellWidget(i, 3, btn)

    # ===== KILL PROCESS =====
    def kill_process(self, pid):
        try:
            p = psutil.Process(pid)
            p.terminate()
        except Exception as e:
            QMessageBox.warning(self, "Error", str(e))

    # ===== DB STATS =====
    def show_db_stats(self):
        conn = sqlite3.connect("system.db")
        c = conn.cursor()

        c.execute("SELECT COUNT(*) FROM system_data")
        total = c.fetchone()[0]

        c.execute("SELECT AVG(cpu) FROM system_data")
        avg_cpu = c.fetchone()[0] or 0

        conn.close()

        size = os.path.getsize("system.db") / 1024

        QMessageBox.information(
            self,
            "Database Stats",
            f"Total Records: {total}\nAverage CPU: {avg_cpu:.2f}%\nDB Size: {size:.2f} KB"
        )


# ===== RUN =====
app = QApplication(sys.argv)
window = TaskManagerApp()
window.show()
sys.exit(app.exec())