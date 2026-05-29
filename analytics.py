import tkinter as tk
from tkinter import messagebox
import pandas as pd
import numpy as np
import sqlite3
import matplotlib.pyplot as plt

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import IsolationForest


class AnalyticsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📊 AI Analytics Dashboard")
        self.root.geometry("900x600")

        self.df = None
        self.model = None

        # ===== BUTTON FRAME =====
        frame = tk.Frame(root)
        frame.pack(pady=10)

        tk.Button(frame, text="Load Data", command=self.load_data).grid(row=0, column=0)
        tk.Button(frame, text="Line Graph", command=self.line_graph).grid(row=0, column=1)
        tk.Button(frame, text="Bar Graph", command=self.bar_graph).grid(row=0, column=2)
        tk.Button(frame, text="Pie Chart", command=self.pie_chart).grid(row=0, column=3)
        tk.Button(frame, text="Anomaly", command=self.anomaly).grid(row=0, column=4)
        tk.Button(frame, text="Train AI", command=self.train).grid(row=0, column=5)
        tk.Button(frame, text="Predict", command=self.predict).grid(row=0, column=6)

        # SQL buttons
        tk.Button(frame, text="Average", command=self.average_usage).grid(row=1, column=0)
        tk.Button(frame, text="High CPU", command=self.high_cpu).grid(row=1, column=1)
        tk.Button(frame, text="Peak Usage", command=self.peak_usage).grid(row=1, column=2)
        tk.Button(frame, text="Total Rows", command=self.total_records).grid(row=1, column=3)

        # CRUD buttons (FIXED)
        tk.Button(frame, text="Update CPU", command=self.update_latest_cpu).grid(row=2, column=0)
        tk.Button(frame, text="Delete High CPU", command=self.delete_high_cpu).grid(row=2, column=1)

        # ===== OUTPUT BOX =====
        self.output = tk.Text(root, height=12)
        self.output.pack(fill="both", expand=True)

        # auto refresh
        self.auto_refresh()

    # ===== LOAD DATA FROM SQL =====
    def load_data(self):
        try:
            conn = sqlite3.connect("system.db")
            self.df = pd.read_sql_query("SELECT * FROM system_data", conn)
            conn.close()

            self.clean_data()

            self.output.insert(tk.END, "✅ Data Loaded Successfully\n")
            self.output.insert(tk.END, f"Columns: {list(self.df.columns)}\n\n")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ===== CLEAN DATA =====
    def clean_data(self):
        for col in ["cpu", "ram", "disk", "gpu"]:
            self.df[col] = pd.to_numeric(self.df[col], errors="coerce")

        self.df = self.df.dropna()

    # ===== AUTO REFRESH =====
    def auto_refresh(self):
        try:
            conn = sqlite3.connect("system.db")
            self.df = pd.read_sql_query("SELECT * FROM system_data", conn)
            conn.close()

            self.clean_data()
        except:
            pass

        self.root.after(3000, self.auto_refresh)

    # ===== GRAPHS =====
    def line_graph(self):
        if self.df is None:
            return

        self.df[["cpu", "ram", "disk", "gpu"]].plot()
        plt.title("System Usage")
        plt.show()

    def bar_graph(self):
        if self.df is None:
            return

        avg = self.df[["cpu", "ram", "disk", "gpu"]].mean()
        avg.plot(kind="bar")
        plt.title("Average Usage")
        plt.show()

    def pie_chart(self):
        if self.df is None:
            return

        avg = self.df[["cpu", "ram", "disk", "gpu"]].mean()
        avg.plot(kind="pie", autopct="%1.1f%%")
        plt.title("Usage Distribution")
        plt.show()

    # ===== AI =====
    def train(self):
        if self.df is None or len(self.df) < 10:
            self.output.insert(tk.END, "❌ Not enough data\n")
            return

        cpu = self.df["cpu"].values

        X, y = [], []
        for i in range(len(cpu) - 5):
            X.append(cpu[i:i+5])
            y.append(cpu[i+5])

        self.model = LinearRegression().fit(X, y)
        self.output.insert(tk.END, "Model trained\n")

    def predict(self):
        if self.model is None:
            return

        cpu = self.df["cpu"].values[-5:]
        pred = self.model.predict([cpu])[0]

        self.output.insert(tk.END, f"Prediction: {pred:.2f}\n")

    def anomaly(self):
        if self.df is None:
            return

        model = IsolationForest(contamination=0.05, random_state=42)
        preds = model.fit_predict(self.df[["cpu", "ram", "disk"]])

        anomalies = (preds == -1).sum()
        self.output.insert(tk.END, f"Anomalies: {anomalies}\n")

    # ===== SQL QUERIES =====
    def average_usage(self):
        conn = sqlite3.connect("system.db")
        query = """
        SELECT AVG(cpu) AS avg_cpu,
               AVG(ram) AS avg_ram,
               AVG(disk) AS avg_disk,
               AVG(gpu) AS avg_gpu
        FROM system_data
        """
        df = pd.read_sql_query(query, conn)
        conn.close()

        self.output.insert(tk.END, "Average Usage:\n")
        self.output.insert(tk.END, df.to_string(index=False) + "\n\n")

    def high_cpu(self):
        conn = sqlite3.connect("system.db")
        df = pd.read_sql_query("SELECT * FROM system_data WHERE cpu > 80", conn)
        conn.close()

        self.output.insert(tk.END, "High CPU Records:\n")
        self.output.insert(tk.END, df.head().to_string(index=False) + "\n\n")

    def peak_usage(self):
        conn = sqlite3.connect("system.db")
        df = pd.read_sql_query("""
        SELECT MAX(cpu) AS max_cpu,
               MAX(ram) AS max_ram,
               MAX(disk) AS max_disk
        FROM system_data
        """, conn)
        conn.close()

        self.output.insert(tk.END, "Peak Usage:\n")
        self.output.insert(tk.END, df.to_string(index=False) + "\n\n")

    def total_records(self):
        conn = sqlite3.connect("system.db")
        df = pd.read_sql_query("SELECT COUNT(*) AS total FROM system_data", conn)
        conn.close()

        self.output.insert(tk.END, "Total Records:\n")
        self.output.insert(tk.END, df.to_string(index=False) + "\n\n")

    # ===== CRUD =====
    def update_latest_cpu(self):
        conn = sqlite3.connect("system.db")
        c = conn.cursor()

        c.execute("""
        UPDATE system_data
        SET cpu = 50
        WHERE id = (SELECT MAX(id) FROM system_data)
        """)

        conn.commit()
        conn.close()

        self.output.insert(tk.END, "Updated latest CPU to 50\n")

    def delete_high_cpu(self):
        conn = sqlite3.connect("system.db")
        c = conn.cursor()

        c.execute("DELETE FROM system_data WHERE cpu > 90")

        conn.commit()
        conn.close()

        self.output.insert(tk.END, "Deleted records with CPU > 90\n")


# ===== RUN =====
root = tk.Tk()
app = AnalyticsApp(root)
root.mainloop()