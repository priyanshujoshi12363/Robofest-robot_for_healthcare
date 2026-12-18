#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include "link_core.h"

using namespace medibot;

const int I2C_SDA = 22;
const int I2C_SCL = 1;
const uint8_t PCA_ADDR = 0x40;
const int SERVO_MIN_US = 500;
const int SERVO_MAX_US = 2500;
const int SERVO_OE_PIN = -1;

const uint8_t CH[2][5] = {
  {0, 1, 2, 3, 4},
  {5, 6, 7, 8, 9},
};
const int16_t HOME_X10[2][5] = {
  {900, 600, 600, 0, 0},
  {900, 1200, 1200, 1800, 1800},
};

const int M1A = 2;
const int M1B = 3;
const int M2A = 4;
const int M2B = 5;
const int MOTOR_PWM_HZ = 20000;
const int MOTOR_PWM_BITS = 10;
const int TURN_PCT = 40;
const uint32_t TEL_PERIOD_MS = 20;

Adafruit_PWMServoDriver pca(PCA_ADDR);
bool pca_ok = false;
volatile bool motor_on = false;
volatile bool servo_on = false;
volatile bool estop_active = false;
int32_t drive_l = 0, drive_r = 0;
uint32_t turn_until = 0;
int16_t from_x10[2][5], to_x10[2][5], now_x10[2][5];
uint32_t move_t0[2] = {0, 0}, move_ms[2] = {0, 0};
bool moving[2] = {false, false};
bool was_busy[3] = {false, false, false};
Telemetry tel;

void writeSerial(const char* d, size_t n) { Serial.write((const uint8_t*)d, n); }

void writeServo(int side, int j, int16_t x10) {
  now_x10[side][j] = x10;
  if (!pca_ok || !servo_on) return;
  int us = map(constrain(x10, 0, 1800), 0, 1800, SERVO_MIN_US, SERVO_MAX_US);
  pca.writeMicroseconds(CH[side][j], us);
}

void motorPin(int a, int b, int32_t pct) {
  pct = constrain(pct, -100, 100);
  uint32_t duty = (uint32_t)(abs(pct) * ((1 << MOTOR_PWM_BITS) - 1) / 100);
  ledcWrite(a, pct > 0 ? duty : 0);
  ledcWrite(b, pct < 0 ? duty : 0);
}

void applyDrive() {
  bool turning = millis() < turn_until;
  int32_t l = motor_on ? drive_l : 0, r = motor_on ? drive_r : 0;
  if (!motor_on && turning) turn_until = 0;
  motorPin(M1A, M1B, l);
  motorPin(M2A, M2B, r);
}

void hStop() { drive_l = drive_r = 0; turn_until = 0; applyDrive(); }
bool hDrive(int32_t m1, int32_t m2) { drive_l = m1; drive_r = m2; turn_until = 0; applyDrive(); return true; }
bool hVel(int32_t v, int32_t w) {
  int32_t base = v / 5, diff = w / 40;
  return hDrive(base - diff, base + diff);
}
bool hFollow(int32_t s) { return hDrive(s / 5, s / 5); }
bool hTurn(int32_t d, int32_t) {
  if (millis() < turn_until) return false;
  drive_l = d > 0 ? -TURN_PCT : TURN_PCT;
  drive_r = -drive_l;
  turn_until = millis() + (uint32_t)(abs(d) * 10 / 9);
  applyDrive();
  return true;
}
bool hArm(char side, const int32_t* deg_x10, int32_t ms) {
  int s = side == 'L' ? 0 : 1;
  for (int j = 0; j < 5; j++) {
    from_x10[s][j] = now_x10[s][j];
    to_x10[s][j] = (int16_t)constrain(deg_x10[j], 0, 1800);
  }
  move_t0[s] = millis();
  move_ms[s] = ms < 20 ? 20 : (uint32_t)ms;
  moving[s] = true;
  return true;
}
void hServo(bool on) {
  servo_on = on;
  if (SERVO_OE_PIN >= 0) digitalWrite(SERVO_OE_PIN, on ? LOW : HIGH);
  if (on) for (int s = 0; s < 2; s++) for (int j = 0; j < 5; j++) writeServo(s, j, now_x10[s][j]);
}
void hMotor(bool on) { motor_on = on && !estop_active; if (!motor_on) drive_l = drive_r = 0; applyDrive(); }
void hZero() { for (int i = 0; i < 4; i++) tel.enc[i] = 0; tel.heading_x10 = 0; }
void hWatchdog() { drive_l = drive_r = 0; turn_until = 0; applyDrive(); }
bool hEstop() { return estop_active; }
bool hMotorEnabled() { return motor_on; }
bool hServoEnabled() { return servo_on; }

Handlers handlers = {hStop, hVel, hFollow, hTurn, hArm, hServo, hMotor, hZero, hWatchdog, hEstop, hMotorEnabled, hServoEnabled, hDrive};
LinkCore link_core(writeSerial, handlers, 300);

void stepServos(uint32_t now) {
  for (int s = 0; s < 2; s++) {
    if (!moving[s]) continue;
    uint32_t dt = now - move_t0[s];
    float t = dt >= move_ms[s] ? 1.0f : (float)dt / move_ms[s];
    float e = t * t * (3 - 2 * t);
    for (int j = 0; j < 5; j++) writeServo(s, j, (int16_t)(from_x10[s][j] + e * (to_x10[s][j] - from_x10[s][j])));
    if (t >= 1.0f) moving[s] = false;
  }
}

void setup() {
  Serial.setRxBufferSize(2048);
  Serial.begin(921600);
  for (int p : {M1A, M1B, M2A, M2B}) ledcAttach(p, MOTOR_PWM_HZ, MOTOR_PWM_BITS);
  hStop();
  if (SERVO_OE_PIN >= 0) { pinMode(SERVO_OE_PIN, OUTPUT); digitalWrite(SERVO_OE_PIN, HIGH); }
  Wire.begin(I2C_SDA, I2C_SCL);
  Wire.beginTransmission(PCA_ADDR);
  pca_ok = Wire.endTransmission() == 0;
  if (pca_ok) { pca.begin(); pca.setOscillatorFrequency(27000000); pca.setPWMFreq(50); }
  for (int s = 0; s < 2; s++) for (int j = 0; j < 5; j++) from_x10[s][j] = to_x10[s][j] = now_x10[s][j] = HOME_X10[s][j];
  memset(&tel, 0, sizeof(tel));
  link_core.sendEvt("BOOT", pca_ok ? "PCA_OK" : "PCA_MISSING");
}

void loop() {
  uint32_t now = millis();
  while (Serial.available()) link_core.feed((char)Serial.read(), now);
  link_core.tick(now);
  stepServos(now);
  if (turn_until && now >= turn_until) { turn_until = 0; drive_l = drive_r = 0; applyDrive(); }
  static uint32_t next_tel = 0;
  if ((int32_t)(now - next_tel) >= 0) {
    next_tel = now + TEL_PERIOD_MS;
    bool busy[3] = {moving[0], moving[1], now < turn_until};
    if (was_busy[0] && !busy[0]) link_core.sendEvt("ARM_DONE", "L");
    if (was_busy[1] && !busy[1]) link_core.sendEvt("ARM_DONE", "R");
    if (was_busy[2] && !busy[2]) link_core.sendEvt("TURN_DONE", "0");
    for (int i = 0; i < 3; i++) was_busy[i] = busy[i];
    tel.t_ms = now;
    tel.flags = (estop_active ? F_ESTOP : 0) | (motor_on ? F_MOTOR_EN : 0) | (servo_on ? F_SERVO_EN : 0) |
                (busy[0] ? F_ARM_L_BUSY : 0) | (busy[1] ? F_ARM_R_BUSY : 0) | (busy[2] ? F_TURNING : 0);
    link_core.sendTel(tel);
  }
}
