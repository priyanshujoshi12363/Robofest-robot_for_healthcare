#include <iostream>
#include <string>
#include "../medibot_link/link_core.h"

using namespace medibot;

static bool motor_on = false, servo_on = false, estop_on = false;

void out(const char* d, size_t n) { std::cout.write(d, n); std::cout.flush(); }
void hStop() { std::cout << "CALL STOP\n"; }
bool hVel(int32_t v, int32_t w) { std::cout << "CALL VEL " << v << " " << w << "\n"; return true; }
bool hFollow(int32_t s) { std::cout << "CALL FOLLOW " << s << "\n"; return true; }
bool hTurn(int32_t d, int32_t s) { std::cout << "CALL TURN " << d << " " << s << "\n"; return true; }
bool hArm(char side, const int32_t* a, int32_t ms) {
  std::cout << "CALL ARM " << side;
  for (int i = 0; i < 5; i++) std::cout << " " << a[i];
  std::cout << " " << ms << "\n";
  return true;
}
void hServo(bool on) { servo_on = on; std::cout << "CALL SERVO " << on << "\n"; }
void hMotor(bool on) { motor_on = on; std::cout << "CALL MOTOR " << on << "\n"; }
void hZero() { std::cout << "CALL ZERO\n"; }
void hWatchdog() { motor_on = false; std::cout << "CALL WATCHDOG\n"; }
bool hEstop() { return estop_on; }
bool hMotorEnabled() { return motor_on; }
bool hServoEnabled() { return servo_on; }

int main() {
  Handlers h = {hStop, hVel, hFollow, hTurn, hArm, hServo, hMotor, hZero, hWatchdog, hEstop, hMotorEnabled, hServoEnabled, nullptr};
  LinkCore core(out, h, 300);
  uint32_t now = 0;
  std::string line;
  while (std::getline(std::cin, line)) {
    if (line.size() > 2 && line[0] == 'T' && line[1] == ' ') {
      now = (uint32_t)std::stoul(line.substr(2));
      core.tick(now);
    } else if (line.size() > 2 && line[0] == 'E' && line[1] == ' ') {
      estop_on = line[2] == '1';
    } else if (line == "TEL") {
      Telemetry t;
      memset(&t, 0, sizeof(t));
      t.t_ms = now;
      t.enc[0] = -5;
      t.enc[3] = 123456;
      t.line = 0x18;
      t.heading_x10 = 900;
      for (int i = 0; i < 8; i++) t.us_mm[i] = (uint16_t)(100 * (i + 1));
      t.batt_mv = 11800;
      t.flags = F_MOTOR_EN;
      core.sendTel(t);
    } else if (line == "STATS") {
      std::cout << "STATS " << core.frames << " " << core.crc_errors << " " << core.frame_errors << "\n";
    } else {
      for (char c : line) core.feed(c, now);
      core.feed('\n', now);
    }
  }
  return 0;
}
