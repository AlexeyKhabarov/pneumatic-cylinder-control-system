import serial
import time
from typing import List, Optional


class ModbusController:
    """Класс для управления Arduino контроллерами по Modbus RTU"""

    def __init__(self, port: str = '/dev/ttyUSB0', baudrate: int = 9600,
                 slave_ids: List[int] = None, timeout: float = 2.0):
        self.port = port
        self.baudrate = baudrate
        self.slave_ids = slave_ids or list(range(1, 67))
        self.timeout = timeout
        self.ser = None

    def calculate_crc(self, data: bytearray) -> int:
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

    def create_write_request(self, slave_id: int, register_addr: int, value: int) -> bytearray:
        request = bytearray([
            slave_id,
            0x06,
            register_addr >> 8, register_addr & 0xFF,
            value >> 8, value & 0xFF
        ])
        crc = self.calculate_crc(request)
        request.append(crc & 0xFF)
        request.append(crc >> 8)
        return request

    def create_read_request(self, slave_id: int, start_addr: int, num_registers: int) -> bytearray:
        request = bytearray([
            slave_id,
            0x03,
            start_addr >> 8, start_addr & 0xFF,
            num_registers >> 8, num_registers & 0xFF
        ])
        crc = self.calculate_crc(request)
        request.append(crc & 0xFF)
        request.append(crc >> 8)
        return request

    def connect(self) -> bool:
        try:
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=8,
                parity='N',
                stopbits=1,
                timeout=self.timeout
            )
            print(f"Connected to {self.port}")
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False

    def disconnect(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("Disconnected")

    def send_angle_to_piston(self, slave_id: int, angle: float) -> bool:
        if not self.ser or not self.ser.is_open:
            print("Serial port not connected")
            return False

        try:
            # Преобразование угла в значение для регистра (0-1000)
            value = int(angle * 10)  # 0.1° разрешение

            # Сброс буферов
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            time.sleep(0.05)

            # Отправка команды
            write_request = self.create_write_request(slave_id, 0, value)
            self.ser.write(write_request)

            # Чтение ответа
            time.sleep(0.05)
            write_response = self.ser.read(8)

            if len(write_response) == 8:
                received_crc = (write_response[7] << 8) | write_response[6]
                calculated_crc = self.calculate_crc(write_response[:-2])

                if received_crc == calculated_crc:
                    return True
                else:
                    print(f"Slave {slave_id}: CRC error")
            else:
                print(f"Slave {slave_id}: Invalid response length")

            return False

        except Exception as e:
            print(f"Slave {slave_id} write error: {e}")
            return False

    def read_piston_angle(self, slave_id: int) -> Optional[float]:
        if not self.ser or not self.ser.is_open:
            return None

        try:
            # Сброс буферов
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            time.sleep(0.05)

            # Чтение регистров
            read_request = self.create_read_request(slave_id, 0, 2)
            self.ser.write(read_request)

            time.sleep(0.05)
            read_response = self.ser.read(9)

            if len(read_response) == 9:
                received_crc = (read_response[8] << 8) | read_response[7]
                calculated_crc = self.calculate_crc(read_response[:7])

                if received_crc == calculated_crc:
                    real_angle = (read_response[3] << 8) | read_response[4]
                    return real_angle / 10.0
                else:
                    print(f"Slave {slave_id}: CRC error on read")
            else:
                print(f"Slave {slave_id}: Invalid read response length")

            return None

        except Exception as e:
            print(f"Slave {slave_id} read error: {e}")
            return None

    def update_all_pistons(self, angles: List[float]) -> List[Optional[float]]:
        """
        Обновление всех поршней и чтение реальных углов

        Parameters:
        angles - список углов для каждого поршня (длина должна быть 66)

        Returns:
        Список реальных углов для каждого поршня
        """
        real_angles = [None] * len(self.slave_ids)

        for i, slave_id in enumerate(self.slave_ids):
            if i < len(angles):
                try:
                    # Отправка заданного угла
                    success = self.send_angle_to_piston(slave_id, angles[i])

                    if success:
                        # Чтение реального угла
                        real_angle = self.read_piston_angle(slave_id)
                        real_angles[i] = real_angle
                    else:
                        print(f"Failed to send angle to slave {slave_id}")

                except Exception as e:
                    print(f"Error updating slave {slave_id}: {e}")

                # Уменьшенная задержка между устройствами для скорости
                time.sleep(0.02)

        return real_angles
