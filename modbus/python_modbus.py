#!/usr/bin/env python3
import serial
import time

PORT = '/dev/ttyUSB0'
BAUDRATE = 9600
SLAVE_IDS = [1, 2]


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


def create_write_request(slave_id, register_addr, value):
    request = bytearray([
        slave_id,
        0x06,
        register_addr >> 8, register_addr & 0xFF,
        value >> 8, value & 0xFF,
        0, 0
    ])
    crc = calculate_crc(request[:-2])
    request[-2] = crc & 0xFF
    request[-1] = crc >> 8
    return request


def create_read_request(slave_id, start_addr, num_registers):
    request = bytearray([
        slave_id,
        0x03,
        start_addr >> 8, start_addr & 0xFF,
        num_registers >> 8, num_registers & 0xFF,
        0, 0
    ])
    crc = calculate_crc(request[:-2])
    request[-2] = crc & 0xFF
    request[-1] = crc >> 8
    return request


try:
    ser = serial.Serial(
        port=PORT,
        baudrate=BAUDRATE,
        bytesize=8,
        parity='N',
        stopbits=1,
        timeout=2
    )
    print(f"Connected to {PORT}")

    while True:
        try:
            # Запрос ввода от пользователя
            value = int(
                input("Enter a number between 0 and 10 (or -1 to exit): "))

            if value == -1:
                break

            if value < 0 or value > 10:
                print("Please enter a number between 0 and 10")
                continue

            for slave_id in SLAVE_IDS:
                print(f"\n--- Communicating with slave {slave_id} ---")

                # Сброс буферов
                ser.reset_input_buffer()
                ser.reset_output_buffer()
                time.sleep(0.1)

                # Запись значения
                write_request = create_write_request(slave_id, 0, value)
                print(f"Write request: {write_request.hex()}")
                ser.write(write_request)

                # Чтение ответа на запись
                time.sleep(0.1)
                write_response = ser.read(8)
                print(f"Write response: {write_response.hex()}")

                # Ожидание выполнения (разное для каждого устройства)
                wait_time = value + 2
                print(f"Waiting {wait_time} seconds for slave {slave_id}...")
                time.sleep(wait_time)

                # Чтение результата
                read_request = create_read_request(slave_id, 0, 2)
                print(f"Read request: {read_request.hex()}")
                ser.write(read_request)

                time.sleep(0.1)
                read_response = ser.read(9)
                print(f"Read response: {read_response.hex()}")

                if len(read_response) == 9:
                    received_crc = (read_response[8] << 8) | read_response[7]
                    calculated_crc = calculate_crc(read_response[:7])

                    if received_crc == calculated_crc:
                        reg0 = (read_response[3] << 8) | read_response[4]
                        reg1 = (read_response[5] << 8) | read_response[6]
                        print(f"Register 0: {reg0}")
                        print(f"Register 1: {reg1}")

                        if reg1 == value + 20:
                            print(f"✓ Slave {slave_id} responded correctly")
                        else:
                            print(f"✗ Slave {slave_id} wrong response")
                    else:
                        print(f"✗ Slave {slave_id} CRC error")
                else:
                    print(f"✗ Slave {slave_id} invalid response length")

        except ValueError:
            print("Please enter a valid number")
        except Exception as e:
            print(f"Error: {e}")

    ser.close()
    print("Exiting...")

except Exception as e:
    print(f"Error: {e}")
