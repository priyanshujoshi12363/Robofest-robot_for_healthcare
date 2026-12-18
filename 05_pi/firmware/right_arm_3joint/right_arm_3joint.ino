#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const int SDA_PIN = 22, SCL_PIN = 1;
const int CH[3] = {5, 6, 7};
const float LOW_LIMIT[3] = {60, 70, 70};
const float HIGH_LIMIT[3] = {120, 110, 120};
const float MS_PER_DEG = 35;
const int HOLD_MS = 1000;

Adafruit_PWMServoDriver pca(0x40);
float pos[3] = {90, 90, 90};

void writeServo(int j) {
  pca.writeMicroseconds(CH[j], 500 + pos[j] * 2000.0f / 180.0f);
}

void moveTo(const char* name, float base, float shoulder, float elbow) {
  float target[3] = {base, shoulder, elbow}, start[3], far = 0;
  for (int j = 0; j < 3; j++) {
    target[j] = constrain(target[j], LOW_LIMIT[j], HIGH_LIMIT[j]);
    start[j] = pos[j];
    far = max(far, fabsf(target[j] - start[j]));
  }
  Serial.printf("%-9s base %3.0f  shoulder %3.0f  elbow %3.0f\n", name, target[0], target[1], target[2]);
  float ms = far * MS_PER_DEG + 200;
  uint32_t t0 = millis();
  float t = 0;
  while (t < 1) {
    t = min(1.0f, (millis() - t0) / ms);
    float e = t * t * (3 - 2 * t);
    for (int j = 0; j < 3; j++) {
      pos[j] = start[j] + (target[j] - start[j]) * e;
      writeServo(j);
    }
    delay(20);
  }
  delay(HOLD_MS);
}

void setup() {
  Serial.begin(115200);
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.beginTransmission(0x40);
  Serial.println(Wire.endTransmission() == 0 ? "PCA9685 found" : "PCA9685 NOT found - check wiring");
  pca.begin();
  pca.setOscillatorFrequency(27000000);
  pca.setPWMFreq(50);
  delay(10);
  for (int j : {1, 2, 0}) {
    writeServo(j);
    delay(1000);
  }
  delay(1000);
}

void loop() {
  moveTo("HOME", 90, 90, 90);
  moveTo("ELBOW", 90, 90, 120);
  moveTo("ELBOW", 90, 90, 70);
  moveTo("HOME", 90, 90, 90);
  moveTo("SHOULDER", 90, 70, 90);
  moveTo("SHOULDER", 90, 110, 90);
  moveTo("HOME", 90, 90, 90);
  moveTo("BASE", 60, 90, 90);
  moveTo("BASE", 120, 90, 90);
  moveTo("HOME", 90, 90, 90);
  moveTo("TOGETHER", 75, 80, 105);
  moveTo("TOGETHER", 105, 100, 80);
}
