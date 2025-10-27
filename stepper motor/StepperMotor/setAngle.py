# import serial
# import time

# # Настройка COM-порта (замените 'COM3' на ваш порт)
# ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=1)


# def send_angle(angle):
#     # Отправляем угол как строку с символом новой строки
#     ser.write(f"{angle}\n".encode())
#     print(f"Отправлен угол: {angle}°")


# try:
#     while True:
#         angle = float(input("Введите угол поворота (в градусах): "))
#         send_angle(angle)
# except KeyboardInterrupt:
#     print("Программа завершена.")
#     ser.close()

import serial
import sys
import time


def send_angle(ser, angle):
    message = f"{angle}\n"
    ser.write(message.encode('utf-8'))
    print(f"Отправлен угол: {angle}°")
    time.sleep(1)  # Ждем завершения обработки


if len(sys.argv) < 2:
    print("Использование: python3 script.py <угол_в_градусах>")
    sys.exit(1)

try:
    angle = float(sys.argv[1])
except ValueError:
    print("Ошибка: Угол должен быть числом.")
    sys.exit(1)

try:
    ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=1)
    time.sleep(2)  # Ключевая задержка для перезагрузки Arduino
except serial.SerialException as e:
    print(f"Ошибка подключения: {e}")
    sys.exit(1)

send_angle(ser, angle)
ser.close()
print("Программа завершена.")
