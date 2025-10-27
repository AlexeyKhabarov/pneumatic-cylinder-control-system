#define ENABLE_PIN 8  // Пин для включения двигателя
#define STEP_PIN 9    // Пин для шага
#define DIR_PIN 10     // Пин для направления

void setup() {
  Serial.begin(9600); // Начало работы с COM-портом
  pinMode(ENABLE_PIN, OUTPUT);
  pinMode(STEP_PIN, OUTPUT);
  pinMode(DIR_PIN, OUTPUT);

  // Включаем двигатель (LOW активирует)
  digitalWrite(ENABLE_PIN, LOW);
}

void loop() {
  if (Serial.available()) { // Проверяем наличие данных из COM-порта
    String angleStr = Serial.readStringUntil('\n'); // Читаем строку до символа '\n'
    angleStr.trim(); // Удаляем лишние пробелы
    digitalWrite(ENABLE_PIN, LOW);

    if (angleStr.length() > 0) { // Если строка не пустая
      float angle = angleStr.toFloat(); // Преобразуем строку в число
      rotateMotor(angle); // Выполняем поворот на заданный угол
      digitalWrite(ENABLE_PIN, HIGH);
    }
  }
}

void rotateMotor(float angle) {
  int microsteps = 16; 
  int stepsPerRevolution = 865; 
  float stepAngle = 360.0 / stepsPerRevolution; 
  int stepsToTurn = round(angle / stepAngle);

  digitalWrite(DIR_PIN, stepsToTurn > 0 ? HIGH : LOW);
  stepsToTurn = abs(stepsToTurn);

  for (int i = 0; i < stepsToTurn; i++) {
    digitalWrite(STEP_PIN, HIGH);
    delayMicroseconds(2000);
    digitalWrite(STEP_PIN, LOW);
    delayMicroseconds(2000);
  }
}
