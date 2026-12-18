#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const int SDA_PIN = 22, SCL_PIN = 1;
const int BASE_CH = 5, SHOULDER_CH = 6;
const float BASE_MIN = 45, BASE_MAX = 135;
const float SHOULDER_MIN = 50, SHOULDER_MAX = 130;
const float MS_PER_DEG = 25;
const int HOLD_MS = 1000;

Adafruit_PWMServoDriver pca(0x40);
float base = 90, shoulder = 90;

void writeServo(int ch, float a) {
  pca.writeMicroseconds(ch, 500 + a * 2000.0f / 180.0f);
}

void moveTo(const char* name, float b, float s) {
  b = constrain(b, BASE_MIN, BASE_MAX);
  s = constrain(s, SHOULDER_MIN, SHOULDER_MAX);
  Serial.printf("%-10s base %3.0f  shoulder %3.0f\n", name, b, s);
  float b0 = base, s0 = shoulder;
  float ms = max(fabsf(b - b0), fabsf(s - s0)) * MS_PER_DEG + 200;
  uint32_t t0 = millis();
  float t = 0;
  while (t < 1) {
    t = min(1.0f, (millis() - t0) / ms);
    float e = t * t * (3 - 2 * t);
    base = b0 + (b - b0) * e;
    shoulder = s0 + (s - s0) * e;
    writeServo(BASE_CH, base);
    writeServo(SHOULDER_CH, shoulder);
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
  writeServo(SHOULDER_CH, shoulder);
  delay(1000);
  writeServo(BASE_CH, base);
  delay(2000);
}

void loop() {
  moveTo("HOME", 90, 90);
  moveTo("SHOULDER A", 90, 50);
  moveTo("SHOULDER B", 90, 130);
  moveTo("HOME", 90, 90);
  moveTo("TURN A", 45, 90);
  moveTo("TURN B", 135, 90);
  moveTo("BOTH A", 60, 60);
  moveTo("BOTH B", 120, 120);
}
