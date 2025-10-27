import serial
import time
import csv

# Настройки порта
ser = serial.Serial('/dev/ttyACM0', 115200)  # Укажите ваш COM-порт
ser.timeout = 0.1

print("Запись данных...")
with open('sensor_data.csv', 'w', newline='') as file:
    writer = csv.writer(file)
    writer.writerow(['Time_ms', 'Displacement_mm'])

    start_time = time.time()
    first_value_time = None  # Для хранения времени первого измерения

    while time.time() - start_time < 10:  # Запись 10 секунд
        try:
            line = ser.readline().decode().strip()
            if line:
                data = line.split(',')
                if len(data) == 2:
                    # Получаем текущее время в миллисекундах
                    current_time_ms = int((time.time() - start_time) * 1000)

                    # Если это первое значение, запоминаем его время
                    if first_value_time is None:
                        first_value_time = current_time_ms

                    # Вычисляем время относительно первого значения
                    relative_time = current_time_ms - first_value_time

                    # Записываем время (начиная с 0) и смещение
                    writer.writerow([relative_time, data[1]])
        except:
            pass

print("Запись завершена")
ser.close()
