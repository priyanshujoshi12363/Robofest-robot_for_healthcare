#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const int SDA_PIN = 22, SCL_PIN = 1;
const int WRIST_CH = 3, GRIP_CH = 4;

const float WRIST_MIN = 30, WRIST_MID = 90, WRIST_MAX = 150;
const float GRIP_MIN = 35, GRIP_MAX = 120;
const float GRIP_OPEN = 120, GRIP_CLOSED = 35;
const float MS_PER_DEG = 14;

Adafruit_PWMServoDriver pca(0x40);
float wrist = WRIST_MID, grip = GRIP_OPEN;

void writeServo(int ch, float a) {
  pca.writeMicroseconds(ch, 500 + a * 2000.0f / 180.0f);
}

void moveTo(const char* name, float w, float g) {
  w = constrain(w, WRIST_MIN, WRIST_MAX);
  g = constrain(g, GRIP_MIN, GRIP_MAX);
  Serial.printf("%-8s wrist %3.0f  gripper %3.0f\n", name, w, g);
  float w0 = wrist, g0 = grip;
  float ms = max(fabsf(w - w0), fabsf(g - g0)) * MS_PER_DEG + 150;
  uint32_t t0 = millis();
  float t = 0;
  while (t < 1) {
    t = min(1.0f, (millis() - t0) / ms);
    float e = t * t * (3 - 2 * t);
    wrist = w0 + (w - w0) * e;
    grip = g0 + (g - g0) * e;
    writeServo(WRIST_CH, wrist);
    writeServo(GRIP_CH, grip);
    delay(20);
  }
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
  writeServo(WRIST_CH, wrist);
  delay(500);
  writeServo(GRIP_CH, grip);
  delay(1000);
}

void loop() {
  moveTo("READY", WRIST_MID, GRIP_OPEN);
  delay(700);
  moveTo("REACH", WRIST_MAX, GRIP_OPEN);
  delay(400);
  moveTo("GRAB", WRIST_MAX, GRIP_CLOSED);
  delay(500);
  moveTo("LIFT", WRIST_MIN, GRIP_CLOSED);
  delay(700);
  moveTo("CARRY", WRIST_MID, GRIP_CLOSED);
  delay(500);
  moveTo("RELEASE", WRIST_MID, GRIP_OPEN);
  delay(500);
  for (int i = 0; i < 2; i++) {
    moveTo("WAVE", 65, GRIP_CLOSED);
    moveTo("WAVE", 115, GRIP_OPEN);
  }
}
