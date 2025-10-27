#include "HX711.h"

// HX711 circuit wiring
const int LOADCELL_DOUT_PIN = 2;
const int LOADCELL_SCK_PIN = 3;

HX711 scale;

void setup() {
  Serial.begin(9600);
  scale.begin(LOADCELL_DOUT_PIN, LOADCELL_SCK_PIN);
  delay(1000); // Задержка для стабилизации
  // scale.set_scale(100.f); // Установите ваш коэффициент калибровки
  Serial.println("HX711 is ready.");
}

void loop() {
  if (scale.is_ready()) {
    long reading = scale.read_average(50)*(-0.001998880); // Чтение среднего значения
    Serial.print("HX711 reading: ");
    Serial.println(reading);
  } else {
    Serial.println("HX711 not found.");
  }

  delay(1000);
}
