#include "link_core.h"

using namespace medibot;

const int PIN_MOTOR_EN = 46;
const int PIN_SERVO_OE = 47;
const uint32_t TEL_PERIOD_MS = 20;

volatile bool motor_on = false;
volatile bool servo_on = false;
volatile bool estop_active = false;
int32_t target_v = 0, target_w = 0, follow_speed = 0;
uint32_t turn_until = 0, arm_until[2] = {0, 0};
bool was_busy[3] = {false, false, false};
Telemetry tel;

void writeSerial(const char* d, size_t n) { Serial.write((const uint8_t*)d, n); }

void applyMotorEnable(bool on) {
  motor_on = on && !estop_active;
  digitalWrite(PIN_MOTOR_EN, motor_on ? HIGH : LOW);
  if (!motor_on) target_v = target_w = follow_speed = 0;
}

void hStop() { target_v = target_w = follow_speed = 0; }
bool hVel(int32_t v, int32_t w) { target_v = v; target_w = w; follow_speed = 0; return true; }
bool hFollow(int32_t s) { follow_speed = s; target_v = s; target_w = 0; return true; }
bool hTurn(int32_t d, int32_t) {
  if (millis() < turn_until) return false;
  turn_until = millis() + (uint32_t)(abs(d) * 10 / 9);
  tel.heading_x10 = (int16_t)(((tel.heading_x10 + d) % 3600 + 3600) % 3600);
  return true;
}
bool hArm(char side, const int32_t*, int32_t ms) {
  int i = side == 'L' ? 0 : 1;
  if (millis() < arm_until[i]) return false;
  arm_until[i] = millis() + (uint32_t)ms;
  return true;
}
void hServo(bool on) { servo_on = on; digitalWrite(PIN_SERVO_OE, on ? LOW : HIGH); }
void hMotor(bool on) { applyMotorEnable(on); }
void hZero() { for (int i = 0; i < 4; i++) tel.enc[i] = 0; tel.heading_x10 = 0; }
void hWatchdog() { applyMotorEnable(false); }
bool hEstop() { return estop_active; }
bool hMotorEnabled() { return motor_on; }
bool hServoEnabled() { return servo_on; }

Handlers handlers = {hStop, hVel, hFollow, hTurn, hArm, hServo, hMotor, hZero, hWatchdog, hEstop, hMotorEnabled, hServoEnabled};
LinkCore link_core(writeSerial, handlers, 300);

void setup() {
  pinMode(PIN_MOTOR_EN, OUTPUT);
  digitalWrite(PIN_MOTOR_EN, LOW);
  pinMode(PIN_SERVO_OE, OUTPUT);
  digitalWrite(PIN_SERVO_OE, HIGH);
  Serial.setRxBufferSize(2048);
  Serial.begin(921600);
  memset(&tel, 0, sizeof(tel));
  for (int i = 0; i < 8; i++) tel.us_mm[i] = 0;
  link_core.sendEvt("BOOT", "0");
}

void loop() {
  uint32_t now = millis();
  while (Serial.available()) link_core.feed((char)Serial.read(), now);
  link_core.tick(now);
  static uint32_t next_tel = 0;
  if ((int32_t)(now - next_tel) >= 0) {
    next_tel = now + TEL_PERIOD_MS;
    bool busy[3] = {now < arm_until[0], now < arm_until[1], now < turn_until};
    if (was_busy[0] && !busy[0]) link_core.sendEvt("ARM_DONE", "L");
    if (was_busy[1] && !busy[1]) link_core.sendEvt("ARM_DONE", "R");
    if (was_busy[2] && !busy[2]) link_core.sendEvt("TURN_DONE", "0");
    for (int i = 0; i < 3; i++) was_busy[i] = busy[i];
    for (int i = 0; i < 4; i++) tel.enc[i] += target_v * (int32_t)TEL_PERIOD_MS * 2 / 1000;
    tel.t_ms = now;
    tel.line = follow_speed ? 0x18 : 0;
    tel.batt_mv = 0;
    tel.flags = (estop_active ? F_ESTOP : 0) | (motor_on ? F_MOTOR_EN : 0) | (servo_on ? F_SERVO_EN : 0) |
                (follow_speed ? F_LINE_SEEN : 0) | (busy[0] ? F_ARM_L_BUSY : 0) | (busy[1] ? F_ARM_R_BUSY : 0) |
                (busy[2] ? F_TURNING : 0);
    link_core.sendTel(tel);
  }
}
