// esp-led.ino
// Example ESP32/ESP8266 sketch to read LED state from Firebase and set RGB LED
// Requires: Firebase ESP Client library (by Mobizt), WiFi



#include <WiFi.h>
#include <Firebase_ESP_Client.h>
#include <Adafruit_NeoPixel.h>


#define WIFI_SSID "ducky repeater"
#define WIFI_PASSWORD "chigga123"
#define API_KEY "AIzaSyD1M35TwdVR0ClV9eeFlTRhGLRTDKKtO8o"
#define DATABASE_URL "https://terminal-api-3504c-default-rtdb.europe-west1.firebasedatabase.app"



// RGB LED pins

#define LED_PIN 7
#define NUM_LEDS 24
#define BUZZER_PIN 8
#define VIBRATOR_PIN 20


Adafruit_NeoPixel ring(NUM_LEDS, LED_PIN, NEO_GRB + NEO_KHZ800);

enum PaymentState { IDLE, READY, PAID, CANCELLED, ERROR, UNKNOWN };
PaymentState currentState = IDLE;
PaymentState lastState = IDLE;

// Animation state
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

// Feedback state
bool feedbackActive = false;
unsigned long feedbackStart = 0;


FirebaseData fbdo;
FirebaseAuth auth;
FirebaseConfig config;


void setAll(uint32_t color) {
  for (int i = 0; i < NUM_LEDS; i++) ring.setPixelColor(i, color);
  ring.show();
}

// --- Fancy fade animation functions ---
void animateIdle() {
  if (millis() - lastAnimTime < 20) return;
  lastAnimTime = millis();
  idle_brightness += idle_dir;
  if (idle_brightness == 0 || idle_brightness == 255) idle_dir = -idle_dir;
  setAll(ring.Color(0, 0, idle_brightness));
}

void animateReady() {
  // Spinning yellow circle with one short trail, half speed
  if (millis() - lastAnimTime < 20) return; // half as fast
  lastAnimTime = millis();
  setAll(0);
  int trailLen = 3; // Short trail
  int pos = ready_pos % NUM_LEDS;
  for (int i = 0; i < trailLen; i++) {
    int led = (pos + i) % NUM_LEDS;
    float fade = 1.0 - (float)i / trailLen;
    uint8_t r = 255 * fade;
    uint8_t g = 180 * fade;
    ring.setPixelColor(led, ring.Color(r, g, 0));
  }
  ring.show();
  ready_pos = (ready_pos + 1) % NUM_LEDS;
}

void animatePaid() {
  // Green pulsing effect, like old idle but green
  if (millis() - lastAnimTime < 20) return;
  lastAnimTime = millis();
  static uint8_t paid_brightness = 0;
  static int8_t paid_dir = 5;
  paid_brightness += paid_dir;
  if (paid_brightness == 0 || paid_brightness == 255) paid_dir = -paid_dir;
  setAll(ring.Color(0, paid_brightness, 0));
}

void animateCancelled() {
  unsigned long now = millis();
  if (!cancelled_anim_on) {
    cancelled_anim_start = now;
    cancelled_anim_on = true;
  }
  float t = (now - cancelled_anim_start) / 700.0;
  for (int i = 0; i < NUM_LEDS; i++) {
    float fade = 0.5 + 0.5 * sin(3.14159 * t + (float)i / NUM_LEDS * 2 * 3.14159);
    uint8_t r = 255 * fade;
    ring.setPixelColor(i, ring.Color(r, 0, 0));
  }
  ring.show();
  if (now - cancelled_anim_start > 700) {
    cancelled_anim_on = false;
  }
}

void animateError() {
  if (millis() - lastAnimTime < 10) return;
  lastAnimTime = millis();
  error_brightness += error_dir;
  if (error_brightness <= 10 || error_brightness >= 200) error_dir = -error_dir;
  for (int i = 0; i < NUM_LEDS; i++) {
    uint8_t fade = error_brightness * (0.7 + 0.3 * sin((float)i / NUM_LEDS * 2 * 3.14159 + millis() * 0.002));
    ring.setPixelColor(i, ring.Color(fade, 0, fade));
  }
  ring.show();
}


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

PaymentState parseState(const String &state) {
  if (state == "IDLE") return IDLE;
  if (state == "READY") return READY;
  if (state == "PAID") return PAID;
  if (state == "CANCELLED") return CANCELLED;
  if (state == "ERROR") return ERROR;
  return UNKNOWN;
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

  Serial.print("Connecting to WiFi");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  unsigned long wifiStart = millis();
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
    if (millis() - wifiStart > 20000) { // 20s timeout
      Serial.println("\nWiFi connection failed! Retrying...");
      WiFi.disconnect();
      delay(1000);
      WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
      wifiStart = millis();
    }
  }
  Serial.println("\nWiFi connected");

  config.api_key = API_KEY;
  config.database_url = DATABASE_URL;
  if (Firebase.signUp(&config, &auth, "", "")) {
    Serial.println("Firebase anonymous signUp succeeded");
  } else {
    Serial.print("Firebase signUp failed: ");
    Serial.println(config.signer.signupError.message.c_str());
  }
  Firebase.begin(&config, &auth);
  Firebase.reconnectWiFi(true);

  Serial.println("Waiting for Firebase to be ready...");
  unsigned long startWait = millis();
  while (!Firebase.ready()) {
    delay(100);
    if (millis() - startWait > 10000) { // 10s timeout
      Serial.println("ERROR: Firebase not ready after 10 seconds. Check API key, DB URL, and network.");
      break;
    }
  }
  if (Firebase.ready()) {
    Serial.println("Firebase is ready!");
  }
}


void loop() {
  // Poll Firebase for state
  static unsigned long lastPoll = 0;
  if (millis() - lastPoll > 200) { // Poll every 200ms
    lastPoll = millis();
    Serial.print("Polling Firebase for /ledState... ");
    if (Firebase.ready()) {
      if (Firebase.RTDB.getString(&fbdo, "/ledState")) {
        String stateStr = fbdo.stringData();
        Serial.print("Received: ");
        Serial.println(stateStr);
        PaymentState newState = parseState(stateStr);
        if (newState != currentState) {
          lastState = currentState;
          currentState = newState;
          startFeedback();
          Serial.print("UI State changed to: ");
          Serial.println(stateStr);
          // Reset animation triggers
          paid_anim_on = false;
          cancelled_anim_on = false;
        }
      } else {
        Serial.print("Firebase get failed: ");
        Serial.println(fbdo.errorReason());
      }
    } else {
      Serial.println("Firebase not ready");
    }
  }
  updateFeedback();

  // Animation logic
  switch (currentState) {
    case IDLE: animateIdle(); break;
    case READY: animateReady(); break;
    case PAID: animatePaid(); break;
    case CANCELLED: animateCancelled(); break;
    case ERROR: animateError(); break;
    default: setAll(0); break;
  }
  delay(10);
}
