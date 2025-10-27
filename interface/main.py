import sys
import numpy as np
from PyQt5.QtWidgets import (QApplication, QWidget, QLabel,
                             QLineEdit, QPushButton, QVBoxLayout,
                             QHBoxLayout, QWidget, QMessageBox,
                             QTabWidget, QGroupBox, QProgressBar)
from PyQt5.QtCore import QTimer, Qt
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# Импорт наших модулей
from piston_controller import PistonController
from modbus_controller import ModbusController


class RealTimePlotWidget(QWidget):
    """Виджет для отображения реального времени"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure(figsize=(8, 6), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.ax1 = self.figure.add_subplot(211)  # График заданных углов
        self.ax2 = self.figure.add_subplot(212)  # График реальных углов

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)

    def update_plots(self, set_angles, real_angles, time_data=None):
        """Обновление графиков"""
        self.ax1.clear()
        self.ax2.clear()

        piston_numbers = list(range(1, len(set_angles) + 1))

        # График заданных углов
        self.ax1.plot(piston_numbers, set_angles, 'b-',
                      linewidth=2, label='Заданные углы')
        self.ax1.set_title('Заданные углы поршней')
        self.ax1.set_xlabel('Номер поршня')
        self.ax1.set_ylabel('Угол (град)')
        self.ax1.grid(True, alpha=0.3)
        self.ax1.legend()

        # График реальных углов
        if real_angles and any(real_angles):
            self.ax2.plot(piston_numbers, real_angles, 'r-',
                          linewidth=2, label='Реальные углы')
            self.ax2.set_title('Реальные углы поршней')
            self.ax2.set_xlabel('Номер поршня')
            self.ax2.set_ylabel('Угол (град)')
            self.ax2.grid(True, alpha=0.3)
            self.ax2.legend()

        self.figure.tight_layout()
        self.canvas.draw()


class WavePlotWidget(QWidget):
    """Виджет для отображения волнового алгоритма"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure(figsize=(8, 6), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)

    def update_wave_plot(self, piston_controller, num_pistons=5):
        """Обновление графика волнового алгоритма"""
        self.ax.clear()

        # Определяем временной диапазон
        max_time = 0
        for i in range(1, num_pistons + 1):
            t_start, t_end = piston_controller.get_piston_active_time(i)
            max_time = max(max_time, t_end)

        max_time += 1.0
        t_values = np.linspace(0, max_time, 1000)

        # Цвета для разных поршней
        colors = plt.cm.viridis(np.linspace(0, 1, num_pistons))

        # Строим графики для каждого поршня
        for i in range(1, num_pistons + 1):
            angles = [piston_controller.compute_piston_angle(
                i, t) for t in t_values]
            self.ax.plot(t_values, angles,
                         label=f'Поршень {i}',
                         color=colors[i-1],
                         linewidth=2)

            # Показываем время начала и окончания активности
            t_start, t_end = piston_controller.get_piston_active_time(i)
            self.ax.axvline(
                x=t_start, color=colors[i-1], linestyle='--', alpha=0.5)
            self.ax.axvline(
                x=t_end, color=colors[i-1], linestyle='--', alpha=0.5)

        self.ax.set_title('Углы отклонения поршней (волновой алгоритм)')
        self.ax.set_xlabel('Время, с')
        self.ax.set_ylabel('Угол, град')
        self.ax.grid(True, alpha=0.3)
        self.ax.legend(loc='upper right')

        # Правильные пределы для верхней полуволны
        self.ax.set_ylim(-piston_controller.A * 0.1, piston_controller.A * 1.1)

        self.canvas.draw()


class SignalGenerator(QWidget):
    def __init__(self):
        super().__init__()
        self.piston_controller = PistonController()
        self.modbus_controller = ModbusController()

        # Данные для графиков
        self.set_angles = [0] * 66
        self.real_angles = [0] * 66
        self.current_time = 0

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

        # Кнопки управления
        control_group = QGroupBox("Управление")
        control_layout = QVBoxLayout(control_group)

        self.start_button = QPushButton('Старт системы')
        self.start_button.clicked.connect(self.start_system)

        self.stop_button = QPushButton('Стоп системы')
        self.stop_button.clicked.connect(self.stop_system)

        # НОВАЯ КНОПКА - сброс в нулевое положение
        self.reset_button = QPushButton('Поршни в начальное положение')
        self.reset_button.clicked.connect(self.reset_pistons)

        self.wave_plot_button = QPushButton('Обновить график волны')
        self.wave_plot_button.clicked.connect(self.update_wave_plot)

        # Прогресс-бар
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 66)

        control_layout.addWidget(self.start_button)
        control_layout.addWidget(self.stop_button)
        control_layout.addWidget(self.reset_button)  # Добавляем новую кнопку
        control_layout.addWidget(self.wave_plot_button)
        control_layout.addWidget(self.progress_bar)

        # Добавляем группы в левый layout
        left_layout.addWidget(wave_group)
        left_layout.addWidget(comm_group)
        left_layout.addWidget(control_group)
        left_layout.addStretch(1)

        # Правая часть - вкладки с графиками
        right_widget = QTabWidget()
        self.realtime_tab = RealTimePlotWidget()
        self.wave_tab = WavePlotWidget()

        right_widget.addTab(self.realtime_tab, "Реальное время")
        right_widget.addTab(self.wave_tab, "Волновой алгоритм")

        # Добавляем левую и правую части в основной layout
        main_layout.addWidget(left_widget)
        main_layout.addWidget(right_widget)

        # Устанавливаем соотношение растяжения
        main_layout.setStretchFactor(left_widget, 0)
        main_layout.setStretchFactor(right_widget, 1)

        self.setLayout(main_layout)
        self.setWindowTitle('Управление поршнями - Волновой алгоритм с Modbus')
        self.resize(1200, 800)

        # Таймер для обновления данных
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_system)
        self.update_timer.setInterval(100)  # 10 Hz

    def setup_communication(self):
        """Настройка коммуникации"""
        self.system_running = False

    def toggle_connection(self):
        """Подключение/отключение от устройств"""
        if self.modbus_controller.ser and self.modbus_controller.ser.is_open:
            self.modbus_controller.disconnect()
            self.connect_button.setText('Подключиться')
        else:
            port = self.port_input.text()
            baudrate = int(self.baudrate_input.text())
            self.modbus_controller.port = port
            self.modbus_controller.baudrate = baudrate

            if self.modbus_controller.connect():
                self.connect_button.setText('Отключиться')
                QMessageBox.information(
                    self, "Успех", "Подключение установлено")
            else:
                QMessageBox.warning(self, "Ошибка", "Не удалось подключиться")

    def start_system(self):
        """Запуск системы"""
        try:
            # Обновление параметров волны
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
        # Останавливаем систему
        self.stop_system()

        # Сбрасываем время
        self.current_time = 0

        # Устанавливаем все углы в 0
        self.set_angles = [0] * 66

        # Отправляем команды на все поршни для установки угла 0
        if self.modbus_controller.ser and self.modbus_controller.ser.is_open:
            try:
                # Отправляем нулевые углы на все поршни
                zero_angles = [0.0] * 66
                self.modbus_controller.update_all_pistons(zero_angles)

                # Читаем реальные углы для обновления графика
                self.real_angles = self.modbus_controller.update_all_pistons(
                    zero_angles)

                QMessageBox.information(
                    self, "Сброс", "Все поршни установлены в нулевое положение")
            except Exception as e:
                QMessageBox.warning(
                    self, "Ошибка", f"Ошибка при сбросе поршней: {e}")
        else:
            # Если нет подключения, просто обнуляем данные
            self.real_angles = [0] * 66
            QMessageBox.information(
                self, "Сброс", "Углы сброшены (нет подключения к устройствам)")

        # Обновляем графики
        self.realtime_tab.update_plots(self.set_angles, self.real_angles)
        self.progress_bar.setValue(0)

    def update_system(self):
        """Обновление системы - основной цикл"""
        if not self.system_running:
            return

        try:
            # Вычисление углов для текущего времени
            self.set_angles = self.piston_controller.compute_all_pistons(
                self.current_time, 66
            )

            # Преобразование углов в положительные значения (0-90 градусов)
            set_angles_positive = [abs(angle) for angle in self.set_angles]

            # Отправка углов на устройства и чтение реальных углов
            if (self.modbus_controller.ser and
                    self.modbus_controller.ser.is_open):
                self.real_angles = self.modbus_controller.update_all_pistons(
                    set_angles_positive
                )

            # Обновление прогресс-бара
            active_pistons = sum(1 for angle in self.set_angles if angle != 0)
            self.progress_bar.setValue(active_pistons)

            # Обновление графиков
            self.realtime_tab.update_plots(
                set_angles_positive, self.real_angles)

            # Увеличение времени
            self.current_time += 0.1  # 100ms interval

        except Exception as e:
            print(f"System update error: {e}")

    def update_wave_plot(self):
        """Обновление графика волнового алгоритма"""
        try:
            # ОБНОВЛЯЕМ ПАРАМЕТРЫ ПЕРЕД ПОСТРОЕНИЕМ ГРАФИКА!
            A = float(self.amplitude_input.text())
            omega = float(self.frequency_input.text())
            Z = float(self.delay_input.text())

            self.piston_controller.set_wave_parameters(A=A, omega=omega, Z=Z)

            num_pistons = 5  # Показываем первые 5 поршней для наглядности
            self.wave_tab.update_wave_plot(self.piston_controller, num_pistons)

        except ValueError as e:
            QMessageBox.warning(self, "Ошибка", f"Некорректные параметры: {e}")

    def closeEvent(self, event):
        """Обработка закрытия приложения"""
        if self.modbus_controller.ser and self.modbus_controller.ser.is_open:
            self.modbus_controller.disconnect()
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = SignalGenerator()
    window.show()
    sys.exit(app.exec_())
