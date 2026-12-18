#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const int SDA_PIN = 22, SCL_PIN = 1, BASE_CH = 5;
const int STEP_MS = 30, PAUSE_MS = 3000;

Adafruit_PWMServoDriver pca(0x40);
int angle = 90;

void writeAngle(int a) {
  pca.writeMicroseconds(BASE_CH, map(a, 0, 180, 500, 2500));
}

void moveTo(int target) {
  Serial.printf("Right base -> %d\n", target);
  while (angle != target) {
    angle += target > angle ? 1 : -1;
    writeAngle(angle);
    delay(STEP_MS);
  }
  Serial.printf("Holding at %d\n", angle);
  delay(PAUSE_MS);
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
  writeAngle(angle);
  Serial.println("Holding at 90");
  delay(5000);
}

void loop() {
  moveTo(0);
  moveTo(180);
  moveTo(90);
}
