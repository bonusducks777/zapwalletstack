#define BUTTON_PREV_PIN 9
#define BUTTON_NEXT_PIN 10
/*
  ui-state-demo.ino
  Demo for controlling and viewing UI states (IDLE, READY, PAID, CANCELLED, ERROR) via serial commands.
  For Grove 24 LED Ring (Neopixel). No blockchain/web3 logic, just UI state control.
*/

#include <Arduino.h>
#include <Adafruit_NeoPixel.h>


#define LED_PIN 7
#define NUM_LEDS 24
#define VIBRATOR_PIN 20
#define BUZZER_PIN 8

Adafruit_NeoPixel ring(NUM_LEDS, LED_PIN, NEO_GRB + NEO_KHZ800);

// State enums
enum PaymentState { IDLE, READY, PAID, CANCELLED, ERROR };
PaymentState currentState = IDLE;
PaymentState lastState = IDLE;

void setAll(uint32_t color) {
  for (int i = 0; i < NUM_LEDS; i++) ring.setPixelColor(i, color);
  ring.show();
}

unsigned long lastAnimTime = 0;
uint8_t idle_brightness = 0;
int8_t idle_dir = 5;
int ready_pos = 0;
unsigned long paid_anim_start = 0;
bool paid_anim_on = false;
unsigned long cancelled_anim_start = 0;
bool cancelled_anim_on = false;
uint8_t error_brightness = 0;
int8_t error_dir = 10;

void animateIdle() {
  if (millis() - lastAnimTime < 20) return;
  lastAnimTime = millis();
  idle_brightness += idle_dir;
  if (idle_brightness == 0 || idle_brightness == 255) idle_dir = -idle_dir;
  setAll(ring.Color(0, 0, idle_brightness));
}

void animateReady() {
  if (millis() - lastAnimTime < 30) return;
  lastAnimTime = millis();
  setAll(0);
  ring.setPixelColor(ready_pos, ring.Color(255, 180, 0));
  ring.show();
  ready_pos = (ready_pos + 1) % NUM_LEDS;
}

void animatePaid() {
  unsigned long now = millis();
  if (!paid_anim_on) {
    setAll(ring.Color(0, 255, 0));
    paid_anim_start = now;
    paid_anim_on = true;
  } else if (now - paid_anim_start > 500 && now - paid_anim_start <= 700) {
    setAll(0);
  } else if (now - paid_anim_start > 700) {
    paid_anim_on = false;
    // Optionally, auto-return to IDLE or READY after animation
  }
}

void animateCancelled() {
  unsigned long now = millis();
  if (!cancelled_anim_on) {
    setAll(ring.Color(255, 0, 0));
    cancelled_anim_start = now;
    cancelled_anim_on = true;
  } else if (now - cancelled_anim_start > 500 && now - cancelled_anim_start <= 700) {
    setAll(0);
  } else if (now - cancelled_anim_start > 700) {
    cancelled_anim_on = false;
    // Optionally, auto-return to IDLE or READY after animation
  }
}

void animateError() {
  if (millis() - lastAnimTime < 20) return;
  lastAnimTime = millis();
  error_brightness += error_dir;
  if (error_brightness == 0 || error_brightness == 255) error_dir = -error_dir;
  setAll(ring.Color(error_brightness, 0, error_brightness));
}

void printHelp() {
  Serial.println("\nUI State Demo Commands:");
  Serial.println("  idle      - Set state to IDLE");
  Serial.println("  ready     - Set state to READY");
  Serial.println("  paid      - Set state to PAID");
  Serial.println("  cancelled - Set state to CANCELLED");
  Serial.println("  error     - Set state to ERROR");
  Serial.println("  state     - Print current state");
  Serial.println("  help      - Show this help message\n");
}

void printState() {
  Serial.print("Current state: ");
  switch (currentState) {
    case IDLE: Serial.println("IDLE"); break;
    case READY: Serial.println("READY"); break;
    case PAID: Serial.println("PAID"); break;
    case CANCELLED: Serial.println("CANCELLED"); break;
    case ERROR: Serial.println("ERROR"); break;
  }
}

void setup() {
  Serial.begin(115200);
  ring.begin();
  ring.show();
  setAll(0);
  pinMode(VIBRATOR_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(VIBRATOR_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);
  pinMode(BUTTON_PREV_PIN, INPUT_PULLUP);
  pinMode(BUTTON_NEXT_PIN, INPUT_PULLUP);
  printHelp();
}


// Non-blocking feedback state
bool feedbackActive = false;
unsigned long feedbackStart = 0;

void startFeedback() {
  feedbackActive = true;
  feedbackStart = millis();
  digitalWrite(VIBRATOR_PIN, HIGH);
  digitalWrite(BUZZER_PIN, HIGH);
}

void updateFeedback() {
  if (!feedbackActive) return;
  unsigned long elapsed = millis() - feedbackStart;
  if (elapsed > 50 && digitalRead(BUZZER_PIN) == HIGH) {
    digitalWrite(BUZZER_PIN, LOW); // Stop beep after 50ms
  }
  if (elapsed > 1000) {
    digitalWrite(VIBRATOR_PIN, LOW); // Stop vibration after 1s
    feedbackActive = false;
  }
}

void loop() {
  static unsigned long lastButtonTime = 0;
  const unsigned long debounceDelay = 200;
  bool buttonPrevPressed = digitalRead(BUTTON_PREV_PIN) == LOW;
  bool buttonNextPressed = digitalRead(BUTTON_NEXT_PIN) == LOW;
  PaymentState newState = currentState;

  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd == "idle") newState = IDLE;
    else if (cmd == "ready") newState = READY;
    else if (cmd == "paid") newState = PAID;
    else if (cmd == "cancelled") newState = CANCELLED;
    else if (cmd == "error") newState = ERROR;
    else if (cmd == "state") printState();
    else if (cmd == "help") printHelp();
    else Serial.println("Unknown command. Type 'help' for options.");
  }

  // Button state scroll
  if ((buttonPrevPressed || buttonNextPressed) && millis() - lastButtonTime > debounceDelay) {
    int stateInt = (int)currentState;
    if (buttonPrevPressed) {
      stateInt = (stateInt - 1 + 5) % 5;
    } else if (buttonNextPressed) {
      stateInt = (stateInt + 1) % 5;
    }
    newState = (PaymentState)stateInt;
    lastButtonTime = millis();
  }


  if (newState != currentState) {
    currentState = newState;
    startFeedback();
    printState();
  }

  updateFeedback();

  switch (currentState) {
    case IDLE: animateIdle(); break;
    case READY: animateReady(); break;
    case PAID: animatePaid(); break;
    case CANCELLED: animateCancelled(); break;
    case ERROR: animateError(); break;
  }
}
