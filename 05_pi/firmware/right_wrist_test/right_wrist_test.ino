#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const int SDA_PIN = 22, SCL_PIN = 1, WRIST_CH = 8;
const int MIN_ANGLE = 40, CENTER = 90, MAX_ANGLE = 135;
const int STEP_MS = 15, PAUSE_MS = 1500;

Adafruit_PWMServoDriver pca(0x40);
int angle = CENTER;

void writeAngle(int a) {
  pca.writeMicroseconds(WRIST_CH, map(a, 0, 180, 500, 2500));
}

void moveTo(int target) {
  Serial.printf("Right wrist -> %d\n", target);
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
  writeAngle(CENTER);
  delay(PAUSE_MS);
}

void loop() {
  moveTo(MIN_ANGLE);
  moveTo(CENTER);
  delay(PAUSE_MS);
  moveTo(MAX_ANGLE);
  moveTo(CENTER);
  delay(PAUSE_MS);
}
