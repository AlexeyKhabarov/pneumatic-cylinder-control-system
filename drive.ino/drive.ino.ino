#include <SoftwareSerial.h>
# include <ModbusRTUSlave.h>

#define DE 3
#define RE 2

// SoftwareSerial rs485(0, 1); // RX, TX

ModbusRTUSlave modbus_slave(Serial);

const uint8_t slaveID = 1;
const uint32_t baud = 9600;

uint16_t holdingRegisters[20] = {0};

void setup() {
  pinMode(DE, OUTPUT);
  pinMode(RE, OUTPUT);

  digitalWrite(DE, HIGH);
  digitalWrite(RE, HIGH);

  modbus_slave.configureHoldingRegisters(holdingRegisters, 20);
  modbus_slave.begin(slaveID, baud, SERIAL_8N1);
}

void loop() {

  holdingRegisters[0] = 127;  
  modbus_slave.poll();
  // if (rs485.available()) {
  //   Serial.write(rs485.read());
  // }

  // if (Serial.available()) {
  //   digitalWrite(DE, HIGH); // Enable transmission
  //   digitalWrite(RE, HIGH);
  //   rs485.write(8);
  //   // rs485.write(Serial.read());
  //   delay(1);
  //   digitalWrite(DE, LOW); // Disable transmission
  //   digitalWrite(RE, LOW);
  // }
}