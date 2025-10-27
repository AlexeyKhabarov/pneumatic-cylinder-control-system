#include <ModbusRtu.h>

#define TX_ENABLE_PIN 2

Modbus slave;
uint16_t modbus_data[2] = {0, 0};
unsigned long ledStartTime = 0;
uint16_t ledDuration = 0;
bool ledActive = false;
uint16_t receivedValue = 0;

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LOW);
  
  // Измените адрес на 2 для Nano
  slave = Modbus(2, 0, TX_ENABLE_PIN); // <-- ВАЖНО: поменяйте на 2
  slave.begin(9600);
}

void loop() {
  slave.poll(modbus_data, 2);
  
  if (modbus_data[0] != 0 && !ledActive) {
    receivedValue = modbus_data[0];
    ledDuration = receivedValue * 1000;
    digitalWrite(LED_BUILTIN, HIGH);
    ledActive = true;
    ledStartTime = millis();
    
    modbus_data[0] = 0;
  }
  
  if (ledActive && (millis() - ledStartTime >= ledDuration)) {
    digitalWrite(LED_BUILTIN, LOW);
    ledActive = false;
    
    modbus_data[1] = receivedValue + 20;
  }
  
  delay(10);
}