const int magnetPin = 4; // PWM-пин Arduino

void setup() {
  pinMode(magnetPin, OUTPUT);
}

void loop() {
  digitalWrite(magnetPin, HIGH); // Включить магнит
  delay(1000);
  digitalWrite(magnetPin, LOW);  // Выключить магнит
  delay(1000);
}