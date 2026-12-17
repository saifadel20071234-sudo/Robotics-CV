/* ============================================================================
   PharmaSort v3.0 — Complete Motion & Sorting Firmware (EXACT NOTEBOOK WIRING)
   Board  : Arduino Mega 2560 + RepRap RAMPS v1.4 Shield
   Serial : 115200 baud (USB to Raspberry Pi 5)
   ----------------------------------------------------------------------------
   خريطة التوصيلات الفعلية (مطابقة 100% لورقتي الكشكول + شيلد RAMPS v1.4):

   1) ماتور السير 1 (DC Motor عبر L298N):
      - ENA = D11  (PWM سرعة)
      - IN1 = D53
      - IN2 = D51
      - ENB = D6   (PWM احتياطي)

   2) ماتور السير 2 (DC Motor عبر L298N):
      - ENA = D5   (PWM سرعة)
      - IN1 = D47
      - IN2 = D49
      - ENB = D4   (PWM احتياطي)

   3) المنصة الدوارة 360° (Stepper Motor على RAMPS v1.4 — هيدر 2B / 2A / 1A / 1B):
      - الدرايفر (A4988 / DRV8825) راكب على سوكت E0، وموتور الستيبر واصل على الـ 4 بنات (2B, 2A, 1B, 1A) فوق السوكت:
        STEP=26, DIR=28, EN=24 (TURNTABLE_SOCKET_E0 = 1)
      - لو الدرايفر راكب على Z: استخدم 2، ولو على X: 3، ولو على Y: 4، ولو على E1: 5
      - لو اتجاه الدوران معكوس بسبب ترتيب 1B/1A، غيّر TURNTABLE_CW_LEVEL من HIGH إلى LOW

   4) الـ 3 سيرفوهات (سلك الإشارة البرتقالي على AUX-4، والكهرباء +/- من الباور/Buck):
      - سيرفو 1 (زق دخول للمنصة)  : D16
      - سيرفو 2 (زق خروج للسير 2) : D17
      - سيرفو 3 (بوابة الفرز Y)   : D23

   5) الـ 3 حساسات Ultrasonic (HC-SR04) على هيدرات Endstop في RAMPS v1.4:
      - US1 (بداية السير 1): TRIG = X-MIN (D3)  | ECHO = X-MAX (D2)
      - US2 (نهاية السير 1): TRIG = Y-MIN (D14) | ECHO = Y-MAX (D15)
      - US3 (بداية السير 2): TRIG = Z-MIN (D18) | ECHO = Z-MAX (D19)
      - VCC -> 5V Servos | GND -> GND Servos
   ============================================================================ */

#include <Servo.h>

// ===================== 1. EXACT PIN MAP =====================
// --- Conveyor Motor 1 (L298N DC Driver) ---
const uint8_t M1_ENA_PIN = 11;   // D11 (PWM)
const uint8_t M1_IN1_PIN = 53;   // D53
const uint8_t M1_IN2_PIN = 51;   // D51
const uint8_t M1_ENB_PIN = 6;    // D6  (PWM)

// --- Conveyor Motor 2 (L298N DC Driver) ---
const uint8_t M2_ENA_PIN = 5;    // D5  (PWM)
const uint8_t M2_IN1_PIN = 47;   // D47
const uint8_t M2_IN2_PIN = 49;   // D49
const uint8_t M2_ENB_PIN = 4;    // D4  (PWM)

// --- 360° Turntable Stepper on RAMPS v1.4 (2B / 2A / 1A / 1B header) ---
// Socket selector: 1 = E0 (default, matches RAMPS photo), 2 = Z, 3 = X, 4 = Y, 5 = E1
#define TURNTABLE_SOCKET 1
const uint8_t TURNTABLE_CW_LEVEL = HIGH;  // غيّرها إلى LOW لو لف عكس الاتجاه المطلوب

#if TURNTABLE_SOCKET == 1      // E0 (STEP=26, DIR=28, EN=24)
const uint8_t PLAT_STEP_PIN = 26;
const uint8_t PLAT_DIR_PIN  = 28;
const uint8_t PLAT_EN_PIN   = 24;
#elif TURNTABLE_SOCKET == 2    // Z (STEP=46, DIR=48, EN=A8)
const uint8_t PLAT_STEP_PIN = 46;
const uint8_t PLAT_DIR_PIN  = 48;
const uint8_t PLAT_EN_PIN   = A8;
#elif TURNTABLE_SOCKET == 3    // X (STEP=A0, DIR=A1, EN=38)
const uint8_t PLAT_STEP_PIN = A0;
const uint8_t PLAT_DIR_PIN  = A1;
const uint8_t PLAT_EN_PIN   = 38;
#elif TURNTABLE_SOCKET == 4    // Y (STEP=A6, DIR=A7, EN=A2)
const uint8_t PLAT_STEP_PIN = A6;
const uint8_t PLAT_DIR_PIN  = A7;
const uint8_t PLAT_EN_PIN   = A2;
#else                          // E1 (STEP=36, DIR=34, EN=30)
const uint8_t PLAT_STEP_PIN = 36;
const uint8_t PLAT_DIR_PIN  = 34;
const uint8_t PLAT_EN_PIN   = 30;
#endif

// --- 3× Servos on RAMPS AUX-4 (D16, D17, D23) ---
const uint8_t SERVO1_IN_PIN   = 16;  // D16: Servo 1 (Push Belt 1 -> Turntable)
const uint8_t SERVO2_OUT_PIN  = 17;  // D17: Servo 2 (Push Turntable -> Belt 2)
const uint8_t SERVO3_GATE_PIN = 23;  // D23: Servo 3 (Y-Chute Gate: Left=Valid, Right=Expired)

// --- 3× Ultrasonic HC-SR04 on RAMPS Endstop Headers ---
const uint8_t US1_TRIG_PIN = 3;   // X-MIN (D3)  — Start of Belt 1
const uint8_t US1_ECHO_PIN = 2;   // X-MAX (D2)
const uint8_t US2_TRIG_PIN = 14;  // Y-MIN (D14) — End of Belt 1 (before Turntable)
const uint8_t US2_ECHO_PIN = 15;  // Y-MAX (D15)
const uint8_t US3_TRIG_PIN = 18;  // Z-MIN (D18) — Start of Belt 2
const uint8_t US3_ECHO_PIN = 19;  // Z-MAX (D19)

// ===================== 2. TUNABLE PARAMETERS =====================
const unsigned long SERIAL_BAUD      = 115200;
const float TRIGGER_DISTANCE_CM      = 14.0f;  // مسافة الالتراسونيك (< 14 سم)
const uint8_t DEBOUNCE_HITS          = 2;      // تأكيد قراءتين متتاليتين لمنع النويز
const unsigned long US_PULSE_TIMEOUT = 10000;  // 10ms (~170 سم كحد أقصى)

// DC Conveyor Motor speeds (0..255 PWM)
const uint8_t MOTOR1_SPEED_PWM = 200;
const uint8_t MOTOR2_SPEED_PWM = 200;

// Turntable Stepper tuning (1.8° Nema 17 = 200 steps/rev)
//   - DRV8825 @ 1/32 (3 jumpers) -> 6400 steps/rev -> 1600 steps per 90°
//   - DRV8825/A4988 @ 1/16       -> 3200 steps/rev ->  800 steps per 90°
//   - 1/8 microstepping          -> 1600 steps/rev ->  400 steps per 90°
//   - Full step (no jumpers)     ->  200 steps/rev ->   50 steps per 90°
const long PLAT_STEPS_PER_90_DEG = 800;
const unsigned long PLAT_START_US = 3200;
const unsigned long PLAT_RUN_US   = 1300;
const long PLAT_RAMP_STEPS        = 100;

// Servo angles (Servo.h range is 0..180 — all 3 servos rest upright at 90° center!)
// Servo 1 (Push In -> Right):  90° -> 135° -> 90°
const int SERVO1_HOME_DEG = 90;
const int SERVO1_PUSH_DEG = 135;

// Servo 2 (Push Exit):         90° -> 135° -> 90°
const int SERVO2_HOME_DEG = 90;
const int SERVO2_PUSH_DEG = 135;

// Servo 3 (Y-Chute Sorting Gate): rests at 90°, swings Left (45° Valid) or Right (135° Expired)
const int GATE_CENTER_DEG = 90;   // وضع قائم في المنتصف
const int GATE_LEFT_DEG   = 45;   // مسار الشمال: سليم (VALID - 'V')
const int GATE_RIGHT_DEG  = 135;  // مسار اليمين: منتهي / مراجعة (EXPIRED/REVIEW - 'E'/'R')

// Timing limits (ms)
const unsigned long SERVO_PUSH_HOLD_MS        = 700;
const unsigned long BELT1_MAX_RUN_MS          = 12000;
const unsigned long BELT2_EXIT_RUN_MS         = 4500;
const unsigned long GATE_RETURN_EXTRA_DELAY_MS = 1000;  // تأخير إضافي لسيرفو 3 قبل الرجوع للمنتصف لضمان عبور العلبة بالكامل
const unsigned long WAIT_US3_TIMEOUT_MS       = 5000;

// ===================== 3. STATE MACHINE =====================
enum MachineState : uint8_t {
  STATE_IDLE = 0,
  STATE_BELT1_RUNNING,
  STATE_INSPECTING_360,
  STATE_WAIT_US3,
  STATE_BELT2_RUNNING,
  STATE_ESTOP
};

MachineState state = STATE_IDLE;
unsigned long stateEnteredMs = 0;

Servo servo1In;
Servo servo2Out;
Servo servo3Gate;
bool servosAttached = false;

uint8_t us1Hits = 0;
uint8_t us2Hits = 0;
uint8_t us3Hits = 0;
unsigned long lastUsSampleMs = 0;

char rxBuf[48];
uint8_t rxLen = 0;
bool rxOverflow = false;

// ===================== 4. HARDWARE HELPERS =====================
void setMotor1(bool run, uint8_t pwm = MOTOR1_SPEED_PWM) {
  if (run) {
    digitalWrite(M1_IN1_PIN, HIGH);
    digitalWrite(M1_IN2_PIN, LOW);
    analogWrite(M1_ENA_PIN, pwm);
    analogWrite(M1_ENB_PIN, pwm);
  } else {
    digitalWrite(M1_IN1_PIN, LOW);
    digitalWrite(M1_IN2_PIN, LOW);
    analogWrite(M1_ENA_PIN, 0);
    analogWrite(M1_ENB_PIN, 0);
  }
}

void setMotor2(bool run, uint8_t pwm = MOTOR2_SPEED_PWM) {
  if (run) {
    digitalWrite(M2_IN1_PIN, HIGH);
    digitalWrite(M2_IN2_PIN, LOW);
    analogWrite(M2_ENA_PIN, pwm);
    analogWrite(M2_ENB_PIN, pwm);
  } else {
    digitalWrite(M2_IN1_PIN, LOW);
    digitalWrite(M2_IN2_PIN, LOW);
    analogWrite(M2_ENA_PIN, 0);
    analogWrite(M2_ENB_PIN, 0);
  }
}

void setTurntableEnable(bool enabled) {
  digitalWrite(PLAT_EN_PIN, enabled ? LOW : HIGH);  // DRV8825/A4988/TMC2209: Active LOW
}

void attachServosOnce() {
  if (servosAttached) return;
  servo1In.attach(SERVO1_IN_PIN);
  servo2Out.attach(SERVO2_OUT_PIN);
  servo3Gate.attach(SERVO3_GATE_PIN);
  servo1In.write(SERVO1_HOME_DEG);
  servo2Out.write(SERVO2_HOME_DEG);
  servo3Gate.write(GATE_CENTER_DEG);
  servosAttached = true;
}

void stopAllMotors(bool cutTurntableHold) {
  setMotor1(false);
  setMotor2(false);
  if (cutTurntableHold) {
    setTurntableEnable(false);
  }
  digitalWrite(PLAT_STEP_PIN, LOW);
}

// Smooth ramped 90° turntable rotation (prevents medicine box from sliding)
void rotateTurntableSteps(long steps, bool clockwise) {
  if (state == STATE_ESTOP || steps <= 0) return;
  setTurntableEnable(true);
  uint8_t dirLevel = clockwise ? TURNTABLE_CW_LEVEL : (TURNTABLE_CW_LEVEL == HIGH ? LOW : HIGH);
  digitalWrite(PLAT_DIR_PIN, dirLevel);
  delayMicroseconds(10);

  for (long i = 0; i < steps; i++) {
    long rem = steps - 1 - i;
    long rampIdx = (i < rem) ? i : rem;
    unsigned long interval = PLAT_RUN_US;
    if (rampIdx < PLAT_RAMP_STEPS && PLAT_START_US > PLAT_RUN_US) {
      unsigned long span = PLAT_START_US - PLAT_RUN_US;
      interval = PLAT_START_US - (span * (unsigned long)rampIdx) / (unsigned long)PLAT_RAMP_STEPS;
    }
    digitalWrite(PLAT_STEP_PIN, HIGH);
    delayMicroseconds(5);
    digitalWrite(PLAT_STEP_PIN, LOW);
    delayMicroseconds(interval);
  }
}

void actuateServoPush(Servo &sv, int pushDeg, int homeDeg) {
  attachServosOnce();
  sv.write(pushDeg);
  delay(SERVO_PUSH_HOLD_MS);
  sv.write(homeDeg);
  delay(350);
}

float readUltrasonicCm(uint8_t trigPin, uint8_t echoPin) {
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);

  unsigned long duration = pulseIn(echoPin, HIGH, US_PULSE_TIMEOUT);
  if (duration == 0) return 999.0f;
  return (duration * 0.0343f) * 0.5f;
}

bool isBoxDetected(uint8_t trigPin, uint8_t echoPin, uint8_t &hits) {
  float cm = readUltrasonicCm(trigPin, echoPin);
  if (cm > 1.0f && cm < TRIGGER_DISTANCE_CM) {
    if (hits < DEBOUNCE_HITS) hits++;
  } else {
    hits = 0;
  }
  return hits >= DEBOUNCE_HITS;
}

void enterState(MachineState next) {
  state = next;
  stateEnteredMs = millis();
  us1Hits = 0;
  us2Hits = 0;
  us3Hits = 0;
}

// ===================== 5. SERIAL COMMAND HANDLER (RPi 5) =====================
void handleSerialCommand(char *line) {
  while (*line == ' ' || *line == '\t') line++;
  if (*line == '\0') return;

  if (!strcasecmp(line, "PING")) {
    Serial.println(F("PONG"));
    return;
  }
  if (!strcasecmp(line, "ESTOP") || !strcasecmp(line, "HALT") || !strcasecmp(line, "STOP")) {
    stopAllMotors(true);
    enterState(STATE_ESTOP);
    Serial.println(F("EVT:ESTOP"));
    return;
  }
  if (!strcasecmp(line, "RESUME")) {
    enterState(STATE_IDLE);
    Serial.println(F("OK:RESUME"));
    return;
  }

  if (state == STATE_ESTOP) {
    Serial.println(F("ERR:ESTOP"));
    return;
  }

  // Turntable 90° steps from Raspberry Pi 5 (`ROTATE:90`, `ROTATE:180`, `ROTATE:270`)
  if (!strncasecmp(line, "ROTATE:", 7) || !strncasecmp(line, "TURNTABLE_STEP:", 15)) {
    rotateTurntableSteps(PLAT_STEPS_PER_90_DEG, true);
    Serial.println(F("ROTATE_DONE"));
    return;
  }

  // Sorting Gate (Servo 3 on D23):
  //   V / GATE_LEFT  -> Left (Valid / Not Expired)
  //   E / R / GATE_RIGHT -> Right (Expired / Manual Review <= 70%)
  if (!strcasecmp(line, "V") || !strcasecmp(line, "GATE_LEFT")) {
    attachServosOnce();
    servo3Gate.write(GATE_LEFT_DEG);
    Serial.println(F("OK:GATE_LEFT"));
    return;
  }
  if (!strcasecmp(line, "E") || !strcasecmp(line, "R") || !strcasecmp(line, "GATE_RIGHT")) {
    attachServosOnce();
    servo3Gate.write(GATE_RIGHT_DEG);
    Serial.println(F("OK:GATE_RIGHT"));
    return;
  }

  // Exit Push (Servo 2 on D17) after 360° + 1s settle -> pushes box onto Conveyor 2 (US3)
  if (!strcasecmp(line, "PUSH_EXIT")) {
    setTurntableEnable(false);
    actuateServoPush(servo2Out, SERVO2_PUSH_DEG, SERVO2_HOME_DEG);
    Serial.println(F("OK:PUSH_EXIT"));
    enterState(STATE_WAIT_US3);
    return;
  }

  // Live Servo Calibration commands via Serial Monitor (`S1:0..180`, `S2:0..180`, `S3:0..180`)
  if (!strncasecmp(line, "S1:", 3)) {
    attachServosOnce();
    int deg = constrain(atoi(line + 3), 0, 180);
    servo1In.write(deg);
    Serial.print(F("OK:S1=")); Serial.println(deg);
    return;
  }
  if (!strncasecmp(line, "S2:", 3)) {
    attachServosOnce();
    int deg = constrain(atoi(line + 3), 0, 180);
    servo2Out.write(deg);
    Serial.print(F("OK:S2=")); Serial.println(deg);
    return;
  }
  if (!strncasecmp(line, "S3:", 3)) {
    attachServosOnce();
    int deg = constrain(atoi(line + 3), 0, 180);
    servo3Gate.write(deg);
    Serial.print(F("OK:S3=")); Serial.println(deg);
    return;
  }

  Serial.print(F("ERR:UNKNOWN:"));
  Serial.println(line);
}

void pollSerial() {
  while (Serial.available()) {
    char ch = (char)Serial.read();
    if (ch == '\r') continue;
    if (ch == '\n') {
      if (!rxOverflow && rxLen > 0) {
        rxBuf[rxLen] = '\0';
        handleSerialCommand(rxBuf);
      }
      rxLen = 0;
      rxOverflow = false;
    } else if (!rxOverflow) {
      if (rxLen < sizeof(rxBuf) - 1) rxBuf[rxLen++] = ch;
      else {
        rxOverflow = true;
        Serial.println(F("ERR:TOO_LONG"));
      }
    }
  }
}

// ===================== 6. SETUP & MAIN LOOP =====================
void setup() {
  // L298N DC Motor 1 & Motor 2 pins
  pinMode(M1_ENA_PIN, OUTPUT);
  pinMode(M1_IN1_PIN, OUTPUT);
  pinMode(M1_IN2_PIN, OUTPUT);
  pinMode(M1_ENB_PIN, OUTPUT);

  pinMode(M2_ENA_PIN, OUTPUT);
  pinMode(M2_IN1_PIN, OUTPUT);
  pinMode(M2_IN2_PIN, OUTPUT);
  pinMode(M2_ENB_PIN, OUTPUT);

  // Turntable Stepper pins
  pinMode(PLAT_STEP_PIN, OUTPUT);
  pinMode(PLAT_DIR_PIN, OUTPUT);
  pinMode(PLAT_EN_PIN, OUTPUT);

  // 3× Ultrasonic pins (X-MIN/MAX, Y-MIN/MAX, Z-MIN/MAX)
  pinMode(US1_TRIG_PIN, OUTPUT); pinMode(US1_ECHO_PIN, INPUT);
  pinMode(US2_TRIG_PIN, OUTPUT); pinMode(US2_ECHO_PIN, INPUT);
  pinMode(US3_TRIG_PIN, OUTPUT); pinMode(US3_ECHO_PIN, INPUT);

  // Start completely IDLE (all motors OFF)
  stopAllMotors(true);
  digitalWrite(PLAT_DIR_PIN, HIGH);

  Serial.begin(SERIAL_BAUD);
  enterState(STATE_IDLE);
  Serial.println(F("READY"));
}

void loop() {
  pollSerial();

  unsigned long nowMs = millis();

  switch (state) {
    // 1. IDLE: Everything stopped — wait for Ultrasonic 1 (< 14 cm)
    case STATE_IDLE:
      if (nowMs - lastUsSampleMs >= 45) {
        lastUsSampleMs = nowMs;
        if (isBoxDetected(US1_TRIG_PIN, US1_ECHO_PIN, us1Hits)) {
          Serial.println(F("EVT:US1_DETECTED"));
          setMotor1(true);
          enterState(STATE_BELT1_RUNNING);
        }
      }
      break;

    // 2. BELT 1 RUNNING (Motor 1 ON, Motor 2 OFF) until Ultrasonic 2 (< 14 cm)
    case STATE_BELT1_RUNNING:
      if (nowMs - lastUsSampleMs >= 40) {
        lastUsSampleMs = nowMs;
        if (isBoxDetected(US2_TRIG_PIN, US2_ECHO_PIN, us2Hits)) {
          // Stop Motor 1 immediately!
          setMotor1(false);
          Serial.println(F("EVT:US2_DETECTED"));

          // Servo 1 (D16) pushes box onto 360° Turntable
          actuateServoPush(servo1In, SERVO1_PUSH_DEG, SERVO1_HOME_DEG);

          // Hold turntable steady and notify Raspberry Pi 5
          setTurntableEnable(true);
          Serial.println(F("BOX_READY"));
          enterState(STATE_INSPECTING_360);
        }
      } else if (nowMs - stateEnteredMs > BELT1_MAX_RUN_MS) {
        setMotor1(false);
        Serial.println(F("EVT:BELT1_TIMEOUT"));
        enterState(STATE_IDLE);
      }
      break;

    // 3. INSPECTING 360°: Raspberry Pi 5 sends ROTATE:90/180/270, then V/E/R, then PUSH_EXIT
    case STATE_INSPECTING_360:
      break;

    // 4. WAIT FOR ULTRASONIC 3 (< 14 cm) after Servo 2 (D17) pushed box to Belt 2
    case STATE_WAIT_US3:
      if (nowMs - lastUsSampleMs >= 40) {
        lastUsSampleMs = nowMs;
        if (isBoxDetected(US3_TRIG_PIN, US3_ECHO_PIN, us3Hits)) {
          Serial.println(F("EVT:US3_DETECTED"));
          // Run Motor 2 ONLY (Motor 1 stays OFF!)
          setMotor2(true);
          enterState(STATE_BELT2_RUNNING);
        }
      } else if (nowMs - stateEnteredMs > WAIT_US3_TIMEOUT_MS) {
        Serial.println(F("EVT:US3_FALLBACK_RUN"));
        setMotor2(true);
        enterState(STATE_BELT2_RUNNING);
      }
      break;

    // 5. BELT 2 RUNNING: Carry box through Y-Chute Gate (Servo 3 on D23 already positioned!)
    case STATE_BELT2_RUNNING:
      if (nowMs - stateEnteredMs >= BELT2_EXIT_RUN_MS) {
        setMotor2(false);
        if (servosAttached) {
          delay(GATE_RETURN_EXTRA_DELAY_MS);  // مهلة إضافية عشان العلبة تعدّي البوابة بالكامل قبل رجوع سيرفو 3
          servo3Gate.write(GATE_CENTER_DEG);
        }
        Serial.println(F("EVT:SORT_DONE"));
        enterState(STATE_IDLE);
      }
      break;

    // 6. EMERGENCY STOP
    case STATE_ESTOP:
      break;
  }
}
