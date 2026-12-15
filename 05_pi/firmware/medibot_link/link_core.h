#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace medibot {

enum AckCode { ACK_OK = 0, ACK_BAD_ARGS = 1, ACK_UNKNOWN = 2, ACK_BUSY = 3, ACK_ESTOP = 4, ACK_DISABLED = 5 };

enum Flag : uint16_t {
  F_ESTOP = 1 << 0, F_MOTOR_EN = 1 << 1, F_SERVO_EN = 1 << 2, F_LINE_SEEN = 1 << 3, F_JUNCTION = 1 << 4,
  F_ARM_L_BUSY = 1 << 5, F_ARM_R_BUSY = 1 << 6, F_TURNING = 1 << 7, F_HB_TIMEOUT = 1 << 8
};

inline uint16_t crc16(const char* d, size_t n) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < n; i++) {
    crc ^= (uint16_t)((uint8_t)d[i]) << 8;
    for (int b = 0; b < 8; b++) crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
  }
  return crc;
}

struct Telemetry {
  uint32_t t_ms;
  int32_t enc[4];
  uint8_t line;
  int16_t heading_x10;
  uint16_t us_mm[8];
  uint16_t batt_mv;
  uint16_t flags;
};

struct Handlers {
  void (*stop)();
  bool (*vel)(int32_t v_mm_s, int32_t w_mrad_s);
  bool (*follow)(int32_t speed_mm_s);
  bool (*turn)(int32_t deg_x10, int32_t speed);
  bool (*arm)(char side, const int32_t* deg_x10, int32_t ms);
  void (*servo)(bool on);
  void (*motor)(bool on);
  void (*zero)();
  void (*watchdog)();
  bool (*estop)();
  bool (*motor_enabled)();
  bool (*servo_enabled)();
  bool (*drive)(int32_t m1_pct, int32_t m2_pct);
};

class LinkCore {
 public:
  typedef void (*Writer)(const char* data, size_t len);

  LinkCore(Writer writer, const Handlers& handlers, uint32_t hb_timeout_ms = 300)
      : w_(writer), h_(handlers), hb_timeout_(hb_timeout_ms) {}

  uint32_t frames = 0, crc_errors = 0, frame_errors = 0;

  void feed(char c, uint32_t now) {
    if (c == '\n') {
      if (!overflow_ && len_ > 0) {
        buf_[len_] = 0;
        process(now);
      } else if (overflow_) {
        frame_errors++;
      }
      len_ = 0;
      overflow_ = false;
      return;
    }
    if (c == '\r') return;
    if (len_ < sizeof(buf_) - 1) buf_[len_++] = c;
    else overflow_ = true;
  }

  void tick(uint32_t now) {
    if (!timed_out_ && now - last_rx_ > hb_timeout_) {
      timed_out_ = true;
      if (h_.watchdog) h_.watchdog();
      sendEvt("HB_TIMEOUT", "0");
    }
  }

  bool hbTimedOut() const { return timed_out_; }
  uint16_t lastHb() const { return last_hb_; }

  void sendTel(const Telemetry& t) {
    char body[200];
    snprintf(body, sizeof(body), "TEL,%u,%lu,%ld,%ld,%ld,%ld,%u,%d,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",
             (unsigned)nextSeq(), (unsigned long)t.t_ms, (long)t.enc[0], (long)t.enc[1], (long)t.enc[2], (long)t.enc[3],
             (unsigned)t.line, (int)t.heading_x10, (unsigned)t.us_mm[0], (unsigned)t.us_mm[1], (unsigned)t.us_mm[2],
             (unsigned)t.us_mm[3], (unsigned)t.us_mm[4], (unsigned)t.us_mm[5], (unsigned)t.us_mm[6], (unsigned)t.us_mm[7],
             (unsigned)t.batt_mv, (unsigned)(t.flags | (timed_out_ ? F_HB_TIMEOUT : 0)), (unsigned)last_hb_);
    emit(body);
  }

  void sendEvt(const char* name, const char* arg) {
    char body[80];
    snprintf(body, sizeof(body), "EVT,%u,%s,%s", (unsigned)nextSeq(), name, arg);
    emit(body);
  }

 private:
  Writer w_;
  Handlers h_;
  uint32_t hb_timeout_;
  char buf_[256];
  size_t len_ = 0;
  bool overflow_ = false;
  uint16_t tx_seq_ = 0;
  uint16_t last_hb_ = 0;
  uint32_t last_rx_ = 0;
  bool timed_out_ = false;
  bool have_last_ = false;
  uint16_t last_seq_ = 0;
  int last_code_ = 0;

  uint16_t nextSeq() { return ++tx_seq_; }

  void emit(const char* body) {
    char out[256];
    int n = snprintf(out, sizeof(out), "$%s*%04X\n", body, (unsigned)crc16(body, strlen(body)));
    if (n > 0 && n < (int)sizeof(out)) w_(out, (size_t)n);
  }

  void ack(uint16_t seq, int code) {
    have_last_ = true;
    last_seq_ = seq;
    last_code_ = code;
    char body[32];
    snprintf(body, sizeof(body), "ACK,%u,%d", (unsigned)seq, code);
    emit(body);
  }

  static int hexval(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
  }

  static bool toInt(const char* s, int32_t* out) {
    if (!s || !*s) return false;
    char* end;
    long v = strtol(s, &end, 10);
    if (*end) return false;
    *out = (int32_t)v;
    return true;
  }

  void process(uint32_t now) {
    if (len_ < 8 || buf_[0] != '$' || buf_[len_ - 5] != '*') { frame_errors++; return; }
    uint16_t got = 0;
    for (int i = 0; i < 4; i++) {
      int v = hexval(buf_[len_ - 4 + i]);
      if (v < 0) { frame_errors++; return; }
      got = (uint16_t)((got << 4) | v);
    }
    char* body = buf_ + 1;
    size_t blen = len_ - 6;
    if (crc16(body, blen) != got) { crc_errors++; return; }
    body[blen] = 0;
    char* tok[12];
    int n = 0;
    char* p = body;
    while (n < 12) {
      tok[n++] = p;
      char* c = strchr(p, ',');
      if (!c) break;
      *c = 0;
      p = c + 1;
    }
    int32_t seq32;
    if (n < 2 || !toInt(tok[1], &seq32)) { frame_errors++; return; }
    uint16_t seq = (uint16_t)seq32;
    frames++;
    last_rx_ = now;
    if (timed_out_) {
      timed_out_ = false;
      sendEvt("HB_OK", "0");
    }
    const char* kind = tok[0];
    int nargs = n - 2;
    char** a = tok + 2;
    if (!strcmp(kind, "HB")) { last_hb_ = seq; return; }
    if (!strcmp(kind, "PING")) {
      char out[64];
      snprintf(out, sizeof(out), "PONG,%u,%s,%lu", (unsigned)seq, nargs ? a[0] : "0", (unsigned long)now);
      emit(out);
      return;
    }
    if (have_last_ && seq == last_seq_) { ack(seq, last_code_); return; }
    int32_t v[7] = {0};
    bool motion = false, armcmd = false;
    int need;
    if (!strcmp(kind, "STOP")) need = 0;
    else if (!strcmp(kind, "VEL")) { need = 2; motion = true; }
    else if (!strcmp(kind, "FOLLOW")) { need = 1; motion = true; }
    else if (!strcmp(kind, "TURN")) { need = 2; motion = true; }
    else if (!strcmp(kind, "DRIVE")) { need = 2; motion = true; }
    else if (!strcmp(kind, "ARM")) { need = 7; armcmd = true; }
    else if (!strcmp(kind, "SERVO") || !strcmp(kind, "MOTOR")) need = 1;
    else if (!strcmp(kind, "ZERO")) need = 0;
    else { ack(seq, ACK_UNKNOWN); return; }
    if (nargs != need) { ack(seq, ACK_BAD_ARGS); return; }
    char side = 0;
    for (int i = 0; i < nargs; i++) {
      if (armcmd && i == 0) {
        side = a[0][0];
        if ((side != 'L' && side != 'R') || a[0][1]) { ack(seq, ACK_BAD_ARGS); return; }
        continue;
      }
      if (!toInt(a[i], &v[armcmd ? i - 1 : i])) { ack(seq, ACK_BAD_ARGS); return; }
    }
    if ((motion || armcmd) && h_.estop && h_.estop()) { ack(seq, ACK_ESTOP); return; }
    if (motion && h_.motor_enabled && !h_.motor_enabled()) { ack(seq, ACK_DISABLED); return; }
    if (armcmd && h_.servo_enabled && !h_.servo_enabled()) { ack(seq, ACK_DISABLED); return; }
    bool ok = true;
    if (!strcmp(kind, "STOP")) { if (h_.stop) h_.stop(); }
    else if (!strcmp(kind, "VEL")) ok = h_.vel && h_.vel(v[0], v[1]);
    else if (!strcmp(kind, "FOLLOW")) ok = h_.follow && h_.follow(v[0]);
    else if (!strcmp(kind, "TURN")) ok = h_.turn && h_.turn(v[0], v[1]);
    else if (!strcmp(kind, "DRIVE")) ok = h_.drive && h_.drive(v[0], v[1]);
    else if (armcmd) ok = h_.arm && h_.arm(side, v, v[5]);
    else if (!strcmp(kind, "SERVO")) { if (h_.servo) h_.servo(v[0] != 0); }
    else if (!strcmp(kind, "MOTOR")) { if (h_.motor) h_.motor(v[0] != 0); }
    else if (!strcmp(kind, "ZERO")) { if (h_.zero) h_.zero(); }
    ack(seq, ok ? ACK_OK : ACK_BUSY);
  }
};

}
