// Пины для управления мотором M1 на L293D Motor Shield
const uint8_t DIR_PIN_1 = 12;   // Направление 1
const uint8_t DIR_PIN_2 = 13;   // Направление 2
const uint8_t PWM_PIN = 11;     // Управление мощностью (ШИМ)

void setup() {
  // Настраиваем пины управления как выходы
  pinMode(DIR_PIN_1, OUTPUT);
  pinMode(DIR_PIN_2, OUTPUT);
  pinMode(PWM_PIN, OUTPUT);
  
  // Изначально выключаем магнит
  digitalWrite(DIR_PIN_1, LOW);
  digitalWrite(DIR_PIN_2, LOW);
  analogWrite(PWM_PIN, 0);
}

void loop() {
  // Включение магнита
  digitalWrite(DIR_PIN_1, HIGH);  // Задаем направление
  digitalWrite(DIR_PIN_2, LOW);   // Противоположное направление
  analogWrite(PWM_PIN, 255);      // Максимальная мощность (255 = 100%)
  
  delay(2000);  // Ждем 2 секунды
  
  // Выключение магнита
  analogWrite(PWM_PIN, 0);        // Отключаем питание
  digitalWrite(DIR_PIN_1, LOW);   // Сбрасываем направление
  digitalWrite(DIR_PIN_2, LOW);   // Сбрасываем направление
  
  delay(2000);  // Ждем 2 секунды перед повторением цикла
}