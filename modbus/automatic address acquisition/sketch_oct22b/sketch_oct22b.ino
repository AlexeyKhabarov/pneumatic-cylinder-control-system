#include <ModbusRtu.h>
#include <EEPROM.h>

// Конфигурация
#define TX_ENABLE_PIN 2
#define UNCONFIGURED_ADDRESS 0x00  // Адрес 0 для неподконфигурированных устройств
#define EEPROM_ADDRESS 0           // Адрес в EEPROM для хранения Modbus адреса

// Глобальные переменные
Modbus slave;
uint16_t modbus_data[8] = {0, 0, 0, 0, 0, 0, 0, 0}; // Увеличиваем буфер
unsigned long ledStartTime = 0;
uint16_t ledDuration = 0;
bool ledActive = false;
uint16_t receivedValue = 0;
uint8_t current_slave_id = UNCONFIGURED_ADDRESS;
bool needsReconfiguration = true;

// Функция для чтения адреса из EEPROM
uint8_t readStoredAddress() {
  uint8_t addr = EEPROM.read(EEPROM_ADDRESS);
  // Проверяем валидность адреса (1-247 - валидные Modbus адреса)
  if (addr >= 1 && addr <= 247) {
    return addr;
  }
  return UNCONFIGURED_ADDRESS;
}

// Функция для записи адреса в EEPROM
void storeAddress(uint8_t new_addr) {
  EEPROM.write(EEPROM_ADDRESS, new_addr);
  current_slave_id = new_addr;
  needsReconfiguration = false;
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LOW);
  
  // Инициализируем EEPROM (для Arduino)
  #ifdef EEPROM_EMULATION_START_ADDRESS
    eeprom_buffer_fill();
  #endif
  
  // Читаем сохраненный адрес из EEPROM
  current_slave_id = readStoredAddress();
  
  if (current_slave_id == UNCONFIGURED_ADDRESS) {
    // Устройство не сконфигурировано - используем адрес 0
    slave = Modbus(UNCONFIGURED_ADDRESS, 0, TX_ENABLE_PIN);
    needsReconfiguration = true;
    
    // Быстрое мигание - устройство не сконфигурировано
    for (int i = 0; i < 5; i++) {
      digitalWrite(LED_BUILTIN, HIGH);
      delay(200);
      digitalWrite(LED_BUILTIN, LOW);
      delay(200);
    }
  } else {
    // Устройство сконфигурировано
    slave = Modbus(current_slave_id, 0, TX_ENABLE_PIN);
    needsReconfiguration = false;
    
    // Медленное мигание - устройство сконфигурировано
    for (int i = 0; i < 3; i++) {
      digitalWrite(LED_BUILTIN, HIGH);
      delay(500);
      digitalWrite(LED_BUILTIN, LOW);
      delay(500);
    }
  }
  
  slave.begin(9600);
}

void loop() {
  // Обрабатываем Modbus запросы
  slave.poll(modbus_data, 8);
  
  // Если устройство не сконфигурировано, проверяем команду назначения адреса
  if (needsReconfiguration) {
    // Команда назначения адреса: запись в регистр 0x100 значение нового адреса
    // modbus_data[0] соответствует регистру 0x0000, modbus_data[1] - 0x0001 и т.д.
    // Используем регистр 0x0100 (256) для команды конфигурации - это modbus_data[256]
    // Но так как у нас только 8 регистров, используем специальную логику
    
    // Проверяем специальный маркер в регистре 7
    if (modbus_data[7] == 0xAA55) {
      // Новый адрес в регистре 6
      uint8_t new_address = modbus_data[6] & 0xFF;
      
      if (new_address >= 1 && new_address <= 247) {
        storeAddress(new_address);
        
        // Подтверждаем миганием LED
        for (int i = 0; i < new_address; i++) {
          digitalWrite(LED_BUILTIN, HIGH);
          delay(300);
          digitalWrite(LED_BUILTIN, LOW);
          delay(300);
        }
        
        // Перезагружаем Modbus с новым адресом
        slave.setID(new_address);
        
        // Сбрасываем маркер
        modbus_data[7] = 0;
        modbus_data[6] = 0;
        
        // Задержка для завершения операции
        delay(1000);
      }
    }
  }
  
  // Основная логика работы (для сконфигурированных устройств)
  if (!needsReconfiguration && modbus_data[0] != 0 && !ledActive) {
    receivedValue = modbus_data[0];
    
    // Проверяем, что это обычная команда, а не конфигурация
    if (receivedValue <= 10) {
      ledDuration = receivedValue * 1000;
      digitalWrite(LED_BUILTIN, HIGH);
      ledActive = true;
      ledStartTime = millis();
      
      modbus_data[0] = 0; // Сбрасываем команду
      modbus_data[1] = receivedValue + 20; // Устанавливаем ответ
    }
  }
  
  if (ledActive && (millis() - ledStartTime >= ledDuration)) {
    digitalWrite(LED_BUILTIN, LOW);
    ledActive = false;
  }
  
  delay(10);
}