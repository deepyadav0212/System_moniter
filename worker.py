import psutil
import csv
from datetime import datetime
import os
import sqlite3

# Optional GPU support
try:
    import GPUtil
except:
    GPUtil = None


# ===== INITIALIZE CSV =====
def initialize_csv():
    if not os.path.exists("data.csv"):
        with open("data.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "cpu", "ram", "disk", "gpu"])


# ===== GPU USAGE =====
def get_gpu_usage():
    if GPUtil:
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                return gpus[0].load * 100
        except:
            return 0
    return 0

#===== DISK USAGE =====
def get_disk_activity(prev):
    current = psutil.disk_io_counters()

    read_bytes = current.read_bytes - prev.read_bytes
    write_bytes = current.write_bytes - prev.write_bytes

    total = (read_bytes + write_bytes) / (1024 * 1024)  # MB

    return total, current

# ===== SYSTEM DATA =====
prev_disk = psutil.disk_io_counters()

def get_system_data():
    global prev_disk

    cpu = psutil.cpu_percent(interval=None)
    ram = psutil.virtual_memory().percent

    # 🔥 NEW disk activity
    disk_activity, prev_disk = get_disk_activity(prev_disk)

    gpu = get_gpu_usage()

    return cpu, ram, disk_activity, gpu


# ===== SAVE DATA =====
def save_to_db(cpu, ram, disk, gpu):
    conn = sqlite3.connect("system.db")
    c = conn.cursor()

    c.execute("""
    INSERT INTO system_data (timestamp, cpu, ram, disk, gpu)
    VALUES (?, ?, ?, ?, ?)
    """, (str(datetime.now()), cpu, ram, disk, gpu))

    conn.commit()
    conn.close()

#===== SQL USAGE =====
def init_db():
    conn = sqlite3.connect("system.db")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS system_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        cpu REAL,
        ram REAL,
        disk REAL,
        gpu REAL
    )
    """)

    conn.commit()
    conn.close()