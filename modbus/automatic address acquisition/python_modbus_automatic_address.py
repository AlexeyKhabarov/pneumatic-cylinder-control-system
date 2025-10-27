#!/usr/bin/env python3
import serial
import time
import struct

PORT = '/dev/ttyUSB0'
BAUDRATE = 9600


def calculate_crc(data):
    crc = 0xFFFF
    for pos in data:
        crc ^= pos
        for i in range(8):
            if (crc & 1) != 0:
                crc >>= 1
                crc ^= 0xA001
            else:
                crc >>= 1
    return crc


def create_write_single_request(slave_id, register_addr, value):
    """Создает запрос на запись одного регистра (функция 0x06)"""
    request = bytearray([
        slave_id,
        0x06,
        (register_addr >> 8) & 0xFF, register_addr & 0xFF,
        (value >> 8) & 0xFF, value & 0xFF
    ])
    crc = calculate_crc(request)
    request.append(crc & 0xFF)
    request.append((crc >> 8) & 0xFF)
    return request


def create_write_multiple_request(slave_id, start_addr, values):
    """Создает запрос на запись нескольких регистров (функция 0x10)"""
    quantity = len(values)
    byte_count = quantity * 2
    request = bytearray([
        slave_id,
        0x10,
        (start_addr >> 8) & 0xFF, start_addr & 0xFF,
        (quantity >> 8) & 0xFF, quantity & 0xFF,
        byte_count
    ])

    for value in values:
        request.append((value >> 8) & 0xFF)
        request.append(value & 0xFF)

    crc = calculate_crc(request)
    request.append(crc & 0xFF)
    request.append((crc >> 8) & 0xFF)
    return request


def create_read_request(slave_id, start_addr, num_registers):
    request = bytearray([
        slave_id,
        0x03,
        (start_addr >> 8) & 0xFF, start_addr & 0xFF,
        (num_registers >> 8) & 0xFF, num_registers & 0xFF
    ])
    crc = calculate_crc(request)
    request.append(crc & 0xFF)
    request.append((crc >> 8) & 0xFF)
    return request


def send_command(ser, request, description=""):
    """Отправляет команду и возвращает ответ"""
    if description:
        print(f"{description}: {request.hex()}")

    ser.reset_input_buffer()
    ser.reset_output_buffer()
    time.sleep(0.1)

    ser.write(request)
    time.sleep(0.2)

    # Читаем ответ
    response = ser.read(256)  # Читаем достаточно байт
    if response:
        print(f"Response: {response.hex()}")
    else:
        print("No response")

    return response


class ModbusAutoConfig:
    def __init__(self, port, baudrate):
        self.ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            bytesize=8,
            parity='N',
            stopbits=1,
            timeout=1
        )
        self.discovered_slaves = set()
        self.next_address = 1

    def discover_unconfigured_devices(self):
        """Обнаруживает неподконфигурированные устройства (адрес 0)"""
        print("Searching for unconfigured devices (address 0)...")

        # Пытаемся прочитать регистры у устройства с адресом 0
        read_request = create_read_request(0, 0, 8)
        response = send_command(self.ser, read_request,
                                "Discovery read request")

        if len(response) >= 5:
            # Проверяем, что это валидный ответ (не ошибка)
            if response[1] == 0x03:  # Функция чтения
                print("✓ Found unconfigured device at address 0")
                return [0]

        print("No unconfigured devices found")
        return []

    def assign_address(self, new_address):
        """Назначает адрес неподконфигурированному устройству"""
        print(f"Assigning address {new_address}...")

        # Используем функцию 0x10 для записи в несколько регистров
        # Пишем в регистры 6 и 7: регистр 6 = новый адрес, регистр 7 = 0xAA55 (маркер)
        assign_request = create_write_multiple_request(
            0, 6, [new_address, 0xAA55])
        response = send_command(self.ser, assign_request,
                                "Address assignment request")

        if len(response) == 8:
            # Проверяем успешность записи
            if (response[0] == 0x00 and response[1] == 0x10) or \
               (response[0] == new_address and response[1] == 0x10):
                print(f"✓ Address assignment successful")

                # Даем устройству время на перезагрузку
                time.sleep(2)

                # Проверяем, отвечает ли устройство по новому адресу
                if self.test_device(new_address):
                    self.discovered_slaves.add(new_address)
                    return True

        print("✗ Address assignment failed")
        return False

    def test_device(self, slave_id):
        """Проверяет работоспособность устройства"""
        print(f"Testing device {slave_id}...")

        # Пытаемся прочитать регистры
        read_request = create_read_request(slave_id, 0, 2)
        response = send_command(self.ser, read_request,
                                f"Test read for device {slave_id}")

        if len(response) >= 5:
            if response[1] == 0x03:  # Функция чтения
                print(f"✓ Device {slave_id} is responding")
                return True

        print(f"✗ Device {slave_id} is not responding")
        return False

    def auto_configure(self):
        """Автоматическая конфигурация устройств"""
        print("Starting automatic configuration...")

        # Ищем неподконфигурированные устройства
        unconfigured = self.discover_unconfigured_devices()

        if not unconfigured:
            print("No unconfigured devices to configure")
            return list(self.discovered_slaves)

        # Назначаем адреса
        for device in unconfigured:
            if self.assign_address(self.next_address):
                self.next_address += 1
            else:
                break

            time.sleep(1)

        print(
            f"Configuration complete. Found slaves: {sorted(self.discovered_slaves)}")
        return list(self.discovered_slaves)

    def normal_operation(self, value):
        """Нормальная работа с устройствами"""
        if not self.discovered_slaves:
            print("No configured devices found")
            return

        for slave_id in sorted(self.discovered_slaves):
            print(f"\n--- Operating device {slave_id} ---")

            # Записываем значение в регистр 0
            write_request = create_write_single_request(slave_id, 0, value)
            response = send_command(
                self.ser, write_request, f"Write value {value} to device {slave_id}")

            if len(response) == 8:
                # Проверяем успешность записи
                if response[1] == 0x06:  # Функция записи
                    print(f"✓ Write successful")

                    # Ждем выполнения
                    wait_time = value + 2
                    print(f"Waiting {wait_time} seconds...")
                    time.sleep(wait_time)

                    # Читаем результат
                    read_request = create_read_request(slave_id, 0, 2)
                    response = send_command(
                        self.ser, read_request, f"Read result from device {slave_id}")

                    if len(response) >= 7:
                        if response[1] == 0x03:  # Функция чтения
                            byte_count = response[2]
                            if byte_count >= 4:
                                reg0 = (response[3] << 8) | response[4]
                                reg1 = (response[5] << 8) | response[6]
                                print(
                                    f"Register 0: {reg0}, Register 1: {reg1}")

                                if reg1 == value + 20:
                                    print(
                                        f"✓ Device {slave_id} operation successful")
                                else:
                                    print(
                                        f"✗ Device {slave_id} unexpected response")

    def close(self):
        self.ser.close()


def main():
    modbus = ModbusAutoConfig(PORT, BAUDRATE)
    print(f"Connected to {PORT}")

    try:
        # Автоконфигурация
        slaves = modbus.auto_configure()

        while True:
            try:
                cmd = input(
                    "\nEnter value 0-10 (or 'scan' to rescan, 'quit' to exit): ").strip().lower()

                if cmd == 'quit':
                    break
                elif cmd == 'scan':
                    slaves = modbus.auto_configure()
                    continue

                value = int(cmd)
                if 0 <= value <= 10:
                    modbus.normal_operation(value)
                else:
                    print("Please enter value between 0 and 10")

            except ValueError:
                print("Please enter valid number or command")
            except Exception as e:
                print(f"Error: {e}")

    finally:
        modbus.close()
        print("Exiting...")


if __name__ == "__main__":
    main()
