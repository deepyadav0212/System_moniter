import numpy as np
import psutil
from sklearn.linear_model import LinearRegression


class AIEngine:
    def __init__(self):
        self.cpu_history = []

    def update(self, cpu):
        self.cpu_history.append(cpu)
        self.cpu_history = self.cpu_history[-30:]

    def get_top_process(self):
        procs = []
        for p in psutil.process_iter(['pid', 'name', 'cpu_percent']):
            try:
                cpu = p.info['cpu_percent'] or 0
                procs.append({
                    "pid": p.info['pid'],
                    "name": p.info['name'],
                    "cpu": cpu
                })
            except:
                pass

        if not procs:
            return None

        return sorted(procs, key=lambda x: x['cpu'], reverse=True)[0]

    def predict(self):
        if len(self.cpu_history) < 6:
            return None

        X, y = [], []
        data = self.cpu_history

        for i in range(len(data)-5):
            X.append(data[i:i+5])
            y.append(data[i+5])

        model = LinearRegression().fit(X, y)
        return model.predict([data[-5:]])[0]

    def analyze(self, cpu, ram, disk, gpu):
        self.update(cpu)

        messages = []
        top = self.get_top_process()
        pred = self.predict()

        if cpu > 85:
            messages.append(f"🔥 CPU Critical ({cpu}%)")
            if top:
                messages.append(f"{top['name']} using {top['cpu']}%")
                messages.append("Close this app")

        elif cpu > 60:
            messages.append("⚠️ CPU increasing")

        if ram > 85:
            messages.append("⚠️ RAM high")

        if disk > 90:
            messages.append("⚠️ Disk almost full")

        if gpu > 80:
            messages.append("🔥 GPU heavy usage")

        if pred:
            messages.append(f"Predicted CPU: {pred:.1f}%")

        if not messages:
            messages.append("🟢 System stable")

        return "\n".join(messages), top