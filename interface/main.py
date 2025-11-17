import sys
import numpy as np
from PyQt5.QtWidgets import (QApplication, QWidget, QLabel,
                             QLineEdit, QPushButton, QVBoxLayout,
                             QHBoxLayout, QWidget, QMessageBox,
                             QTabWidget, QGroupBox, QProgressBar,
                             QGridLayout, QFrame)
from PyQt5.QtCore import QTimer, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QPalette
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# Импорт наших модулей
from piston_controller import PistonController
from modbus_controller import ModbusController


class StatusCheckThread(QThread):
    """Поток для проверки статуса устройств"""
    status_updated = pyqtSignal(list)
    progress_updated = pyqtSignal(int, int)
    finished_checking = pyqtSignal()

    def __init__(self, modbus_controller, devices_to_check=None):
        super().__init__()
        self.modbus_controller = modbus_controller
        self.devices_to_check = devices_to_check or list(range(1, 67))
        self.is_running = True

    def run(self):
        """Основной метод потока"""
        status_list = []
        total_devices = len(self.devices_to_check)

        for i, slave_id in enumerate(self.devices_to_check):
            if not self.is_running:
                break

            self.progress_updated.emit(i + 1, total_devices)

            # Проверяем устройство
            try:
                real_angle = self.modbus_controller.read_piston_angle(slave_id)

                if real_angle is not None:
                    status_info = {
                        'connected': True,
                        'error': False,
                        'real_angle': real_angle
                    }
                else:
                    status_info = {
                        'connected': False,
                        'error': True,
                        'real_angle': None
                    }
            except Exception as e:
                print(f"Error checking device {slave_id}: {e}")
                status_info = {
                    'connected': False,
                    'error': True,
                    'real_angle': None
                }

            status_list.append(status_info)

            # Небольшая задержка для стабильности
            self.msleep(50)

        # Отправляем результаты
        self.status_updated.emit(status_list)
        self.finished_checking.emit()
        self.progress_updated.emit(total_devices, total_devices)

    def stop(self):
        """Остановка потока"""
        self.is_running = False


class CombinedPlotWidget(QWidget):
    """Виджет для совмещенного отображения заданных и реальных углов"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure(figsize=(10, 6), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)

    def update_plot(self, set_angles, real_angles):
        """Обновление совмещенного графика"""
        self.ax.clear()

        piston_numbers = list(range(1, len(set_angles) + 1))

        # Совмещенный график
        line1 = self.ax.plot(piston_numbers, set_angles, 'b-',
                             linewidth=2, label='Заданные углы', marker='o')

        valid_real_angles = []
        valid_pistons = []
        for i, angle in enumerate(real_angles):
            if angle is not None:
                valid_real_angles.append(angle)
                valid_pistons.append(i + 1)

        if valid_real_angles:
            line2 = self.ax.plot(valid_pistons, valid_real_angles, 'r--',
                                 linewidth=2, label='Реальные углы', marker='x')

        self.ax.set_title('Заданные и реальные углы поршней')
        self.ax.set_xlabel('Номер поршня')
        self.ax.set_ylabel('Угол (град)')
        self.ax.grid(True, alpha=0.3)
        self.ax.legend()
        self.ax.set_ylim(-60, 60)

        self.figure.tight_layout()
        self.canvas.draw()


class StatusWidget(QWidget):
    """Виджет для отображения статуса всех устройств"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.status_labels = []
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        self.info_label = QLabel(
            "Статус устройств: нажмите 'Проверить статус' для обновления")
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setStyleSheet("font-weight: bold; padding: 10px;")
        layout.addWidget(self.info_label)

        grid_layout = QGridLayout()
        grid_layout.setSpacing(5)

        for i in range(66):
            row = i // 11
            col = i % 11

            status_frame = QFrame()
            status_frame.setFrameStyle(QFrame.Box)
            status_frame.setFixedSize(60, 60)

            device_label = QLabel(f"{i+1}")
            device_label.setAlignment(Qt.AlignCenter)
            device_label.setStyleSheet("font-weight: bold; font-size: 12px;")

            status_label = QLabel("?")
            status_label.setAlignment(Qt.AlignCenter)
            status_label.setStyleSheet("font-size: 10px; color: gray;")

            frame_layout = QVBoxLayout()
            frame_layout.addWidget(device_label)
            frame_layout.addWidget(status_label)
            status_frame.setLayout(frame_layout)

            status_frame.setStyleSheet(
                "background-color: lightgray; border: 2px solid gray;")

            grid_layout.addWidget(status_frame, row, col)
            self.status_labels.append({
                'frame': status_frame,
                'status_label': status_label
            })

        layout.addLayout(grid_layout)

        legend_layout = QHBoxLayout()
        legend_layout.addStretch()

        ready_legend = QLabel("● Готов")
        ready_legend.setStyleSheet(
            "color: green; font-weight: bold; padding: 5px;")

        error_legend = QLabel("● Ошибка")
        error_legend.setStyleSheet(
            "color: red; font-weight: bold; padding: 5px;")

        unknown_legend = QLabel("● Не отвечает")
        unknown_legend.setStyleSheet(
            "color: gray; font-weight: bold; padding: 5px;")

        legend_layout.addWidget(ready_legend)
        legend_layout.addWidget(error_legend)
        legend_layout.addWidget(unknown_legend)
        legend_layout.addStretch()

        layout.addLayout(legend_layout)
        self.setLayout(layout)

    def update_statuses(self, status_list):
        """Обновление статусов всех устройств"""
        connected_count = 0
        error_count = 0

        for i, status_info in enumerate(status_list):
            if i < len(self.status_labels):
                label_data = self.status_labels[i]
                device_id = i + 1

                if status_info['connected']:
                    connected_count += 1
                    if status_info['error']:
                        error_count += 1
                        # Красный - ошибка
                        color = "red"
                        status_text = "Ошибка"
                    else:
                        # Зеленый - готов
                        color = "green"
                        status_text = "Готов"
                else:
                    # Серый - не отвечает
                    color = "gray"
                    status_text = "Нет связи"

                if status_info['real_angle'] is not None:
                    status_text += f"\n{status_info['real_angle']:.1f}°"

                label_data['status_label'].setText(status_text)
                label_data['frame'].setStyleSheet(
                    f"background-color: {color}; border: 2px solid dark{color}; border-radius: 5px;"
                )

        self.info_label.setText(
            f"Статус устройств: подключено {connected_count}/66, ошибок: {error_count}"
        )


class SignalGenerator(QWidget):
    def __init__(self):
        super().__init__()
        self.piston_controller = PistonController()
        self.modbus_controller = ModbusController()

        # Данные для графиков
        self.set_angles = [0] * 66
        self.real_angles = [0] * 66
        self.device_statuses = [
            {'connected': False, 'error': True, 'real_angle': None} for _ in range(66)]
        self.current_time = 0

        # Поток для проверки статуса
        self.status_thread = None

        self.initUI()
        self.setup_communication()

    def initUI(self):
        # Создаем основной layout
        main_layout = QHBoxLayout()

        # Левая часть - элементы управления
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        # Группа параметров волны
        wave_group = QGroupBox("Параметры волны")
        wave_layout = QVBoxLayout(wave_group)

        self.amplitude_label = QLabel('Амплитуда A (град):')
        self.amplitude_input = QLineEdit()
        self.amplitude_input.setText("25")

        self.frequency_label = QLabel('Частота ω (рад/с):')
        self.frequency_input = QLineEdit()
        self.frequency_input.setText("0.95")

        self.delay_label = QLabel('Задержка Z:')
        self.delay_input = QLineEdit()
        self.delay_input.setText("12")

        wave_layout.addWidget(self.amplitude_label)
        wave_layout.addWidget(self.amplitude_input)
        wave_layout.addWidget(self.frequency_label)
        wave_layout.addWidget(self.frequency_input)
        wave_layout.addWidget(self.delay_label)
        wave_layout.addWidget(self.delay_input)

        # Группа связи
        comm_group = QGroupBox("Настройки связи")
        comm_layout = QVBoxLayout(comm_group)

        self.port_label = QLabel('Порт:')
        self.port_input = QLineEdit()
        self.port_input.setText("/dev/ttyUSB0")

        self.baudrate_label = QLabel('Скорость:')
        self.baudrate_input = QLineEdit()
        self.baudrate_input.setText("9600")

        self.connect_button = QPushButton('Подключиться')
        self.connect_button.clicked.connect(self.toggle_connection)

        comm_layout.addWidget(self.port_label)
        comm_layout.addWidget(self.port_input)
        comm_layout.addWidget(self.baudrate_label)
        comm_layout.addWidget(self.baudrate_input)
        comm_layout.addWidget(self.connect_button)

        # Группа статуса
        status_group = QGroupBox("Проверка статуса")
        status_layout = QVBoxLayout(status_group)

        self.status_check_button = QPushButton('Проверить статус устройств')
        self.status_check_button.clicked.connect(self.check_devices_status)
        self.status_check_button.setEnabled(False)

        self.status_progress = QProgressBar()
        self.status_progress.setVisible(False)
        self.status_progress_label = QLabel("")
        self.status_progress_label.setVisible(False)

        status_layout.addWidget(self.status_check_button)
        status_layout.addWidget(self.status_progress)
        status_layout.addWidget(self.status_progress_label)

        # Кнопки управления
        control_group = QGroupBox("Управление")
        control_layout = QVBoxLayout(control_group)

        self.start_button = QPushButton('Старт системы')
        self.start_button.clicked.connect(self.start_system)
        self.start_button.setEnabled(False)

        self.stop_button = QPushButton('Стоп системы')
        self.stop_button.clicked.connect(self.stop_system)
        self.stop_button.setEnabled(False)

        self.reset_button = QPushButton('Поршни в начальное положение')
        self.reset_button.clicked.connect(self.reset_pistons)
        self.reset_button.setEnabled(False)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 66)

        control_layout.addWidget(self.start_button)
        control_layout.addWidget(self.stop_button)
        control_layout.addWidget(self.reset_button)
        control_layout.addWidget(self.progress_bar)

        left_layout.addWidget(wave_group)
        left_layout.addWidget(comm_group)
        left_layout.addWidget(status_group)
        left_layout.addWidget(control_group)
        left_layout.addStretch(1)

        right_widget = QTabWidget()
        self.plot_tab = CombinedPlotWidget()
        self.status_tab = StatusWidget()

        right_widget.addTab(self.plot_tab, "Графики углов")
        right_widget.addTab(self.status_tab, "Статус устройств")

        main_layout.addWidget(left_widget)
        main_layout.addWidget(right_widget)

        main_layout.setStretchFactor(left_widget, 0)
        main_layout.setStretchFactor(right_widget, 1)

        self.setLayout(main_layout)
        self.setWindowTitle('Управление пневмоприводами - Modbus система')
        self.resize(1400, 800)

        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_system)
        self.update_timer.setInterval(100)  # 10 Hz

    def setup_communication(self):
        """Настройка коммуникации"""
        self.system_running = False
        self.is_connected = False

    def toggle_connection(self):
        """Подключение/отключение от устройств"""
        if self.is_connected:
            # Отключаемся
            self.disconnect_devices()
        else:
            # Подключаемся
            self.connect_devices()

    def connect_devices(self):
        """Подключение к устройствам"""
        if self.status_thread and self.status_thread.isRunning():
            QMessageBox.warning(
                self, "Внимание", "Дождитесь завершения проверки статуса")
            return

        port = self.port_input.text()
        baudrate = int(self.baudrate_input.text())
        self.modbus_controller.port = port
        self.modbus_controller.baudrate = baudrate

        # Блокируем кнопку на время подключения
        self.connect_button.setEnabled(False)
        self.connect_button.setText('Подключение...')

        if self.modbus_controller.connect():
            self.is_connected = True
            self.connect_button.setText('Отключиться')
            self.status_check_button.setEnabled(True)
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(True)
            self.reset_button.setEnabled(True)
            QMessageBox.information(self, "Успех", "Подключение установлено")

            # Автоматически запускаем проверку статуса после подключения
            self.check_devices_status()
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось подключиться")
            self.connect_button.setText('Подключиться')

        self.connect_button.setEnabled(True)

    def disconnect_devices(self):
        """Отключение от устройств"""
        # Останавливаем систему
        self.stop_system()

        # Останавливаем проверку статуса
        if self.status_thread and self.status_thread.isRunning():
            self.status_thread.stop()
            self.status_thread.wait(1000)  # Ждем до 1 секунды для завершения

        # Отключаем Modbus
        self.modbus_controller.disconnect()
        self.is_connected = False
        self.connect_button.setText('Подключиться')
        self.status_check_button.setEnabled(False)
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.reset_button.setEnabled(False)

        # Сбрасываем статусы
        self.device_statuses = [
            {'connected': False, 'error': True, 'real_angle': None} for _ in range(66)]
        self.status_tab.update_statuses(self.device_statuses)

    def check_devices_status(self):
        """Запуск проверки статуса устройств в отдельном потоке"""
        if not self.is_connected:
            QMessageBox.warning(
                self, "Ошибка", "Сначала подключитесь к устройствам")
            return

        if self.status_thread and self.status_thread.isRunning():
            QMessageBox.warning(
                self, "Внимание", "Проверка статуса уже выполняется")
            return

        # Блокируем кнопки на время проверки
        self.status_check_button.setEnabled(False)
        self.status_progress.setVisible(True)
        self.status_progress_label.setVisible(True)
        self.status_progress.setValue(0)
        self.status_progress_label.setText("Начало проверки...")

        # Создаем и запускаем поток
        self.status_thread = StatusCheckThread(self.modbus_controller)
        self.status_thread.status_updated.connect(self.on_status_updated)
        self.status_thread.progress_updated.connect(self.on_progress_updated)
        self.status_thread.finished_checking.connect(
            self.on_status_check_finished)
        self.status_thread.start()

    def on_status_updated(self, status_list):
        """Обработка обновления статусов"""
        self.device_statuses = status_list
        self.status_tab.update_statuses(status_list)

    def on_progress_updated(self, current, total):
        """Обработка обновления прогресса"""
        self.status_progress.setMaximum(total)
        self.status_progress.setValue(current)
        self.status_progress_label.setText(
            f"Проверка устройств: {current}/{total}")

    def on_status_check_finished(self):
        """Обработка завершения проверки статуса"""
        self.status_check_button.setEnabled(True)
        self.status_progress.setVisible(False)
        self.status_progress_label.setVisible(False)

        # Подсчитываем статистику
        connected_count = sum(
            1 for status in self.device_statuses if status['connected'])
        error_count = sum(
            1 for status in self.device_statuses if status['connected'] and status['error'])

        QMessageBox.information(
            self,
            "Проверка завершена",
            f"Подключено устройств: {connected_count}/66\n"
            f"Устройств с ошибками: {error_count}"
        )

    def start_system(self):
        """Запуск системы"""
        if not self.is_connected:
            QMessageBox.warning(
                self, "Ошибка", "Сначала подключитесь к устройствам")
            return

        try:
            # Обновление параметров
            A = float(self.amplitude_input.text())
            omega = float(self.frequency_input.text())
            Z = float(self.delay_input.text())

            self.piston_controller.set_wave_parameters(A=A, omega=omega, Z=Z)

            # Запуск таймера обновления
            self.current_time = 0
            self.system_running = True
            self.update_timer.start()

            QMessageBox.information(self, "Система", "Система запущена")

        except ValueError as e:
            QMessageBox.warning(self, "Ошибка", "Проверьте параметры волны")

    def stop_system(self):
        """Остановка системы"""
        self.system_running = False
        self.update_timer.stop()
        QMessageBox.information(self, "Система", "Система остановлена")

    def reset_pistons(self):
        """Возврат всех поршней в нулевое положение"""
        if not self.is_connected:
            QMessageBox.warning(
                self, "Ошибка", "Сначала подключитесь к устройствам")
            return

        self.stop_system()
        self.current_time = 0
        self.set_angles = [0] * 66

        try:
            zero_angles = [0.0] * 66
            # Отправляем нулевые углы только на подключенные устройства
            for i, status in enumerate(self.device_statuses):
                if status['connected'] and not status['error']:
                    slave_id = i + 1
                    self.modbus_controller.send_angle_to_piston(slave_id, 0.0)

            QMessageBox.information(self, "Сброс", "Команда сброса отправлена")

        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Ошибка при сбросе: {e}")

        self.plot_tab.update_plot(self.set_angles, self.real_angles)
        self.progress_bar.setValue(0)

    def update_system(self):
        """Обновление системы - основной цикл"""
        if not self.system_running or not self.is_connected:
            return

        try:
            # Вычисление углов для текущего времени
            self.set_angles = self.piston_controller.compute_all_pistons(
                self.current_time, 66
            )

            # Преобразование углов в положительные значения (0-90 градусов)
            set_angles_positive = [max(0, angle) for angle in self.set_angles]

            # Отправка углов только на подключенные устройства
            real_angles_temp = [None] * 66

            for i, status in enumerate(self.device_statuses):
                if status['connected'] and not status['error']:
                    slave_id = i + 1
                    angle = set_angles_positive[i]

                    # Отправляем угол
                    success = self.modbus_controller.send_angle_to_piston(
                        slave_id, angle)

                    if success:
                        # Читаем реальный угол
                        real_angle = self.modbus_controller.read_piston_angle(
                            slave_id)
                        real_angles_temp[i] = real_angle

            self.real_angles = real_angles_temp

            # Обновление прогресс-бара
            active_pistons = sum(1 for angle in self.set_angles if angle != 0)
            self.progress_bar.setValue(active_pistons)

            # Обновление графиков
            self.plot_tab.update_plot(set_angles_positive, self.real_angles)

            # Увеличение времени
            self.current_time += 0.1  # 100ms interval

        except Exception as e:
            print(f"System update error: {e}")

    def closeEvent(self, event):
        """Обработка закрытия приложения"""
        self.disconnect_devices()
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = SignalGenerator()
    window.show()
    sys.exit(app.exec_())
