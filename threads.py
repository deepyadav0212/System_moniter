from PyQt6.QtCore import QThread, pyqtSignal
from worker import get_system_data


class MonitorThread(QThread):
    data_signal = pyqtSignal(float, float, float, float)

    def run(self):
        while True:
            cpu, ram, disk, gpu = get_system_data()
            self.data_signal.emit(cpu, ram, disk, gpu)
            self.msleep(1000)


class AIThread(QThread):
    ai_signal = pyqtSignal(str, object)

    def __init__(self, ai):
        super().__init__()
        self.ai = ai
        self.data = None

    def update_input(self, data):
        self.data = data

    def run(self):
        while True:
            if self.data:
                result, top = self.ai.analyze(*self.data)
                self.ai_signal.emit(result, top)
            self.msleep(1200)