#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const int SDA_PIN = 22, SCL_PIN = 1, GRIP_CH = 9;
const int START = 120, MIN_ANGLE = 60, MAX_ANGLE = 145;
const int STEP_MS = 15, PAUSE_MS = 1000;

Adafruit_PWMServoDriver pca(0x40);
int angle = START;

void writeAngle(int a) {
  pca.writeMicroseconds(GRIP_CH, map(a, 0, 180, 500, 2500));
}

void moveTo(int target) {
  Serial.printf("Right gripper -> %d\n", target);
  while (angle != target) {
    angle += target > angle ? 1 : -1;
    writeAngle(angle);
    delay(STEP_MS);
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
  writeAngle(START);
  delay(PAUSE_MS);
}

void loop() {
  moveTo(MIN_ANGLE);
  delay(PAUSE_MS);
  moveTo(MAX_ANGLE);
  delay(PAUSE_MS);
}
