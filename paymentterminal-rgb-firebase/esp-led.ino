// esp-led.ino
// Example ESP32/ESP8266 sketch to read LED state from Firebase and set RGB LED
// Requires: Firebase ESP Client library (by Mobizt), WiFi

#include <WiFi.h>
#include <Firebase_ESP_Client.h>

#define WIFI_SSID "YOUR_WIFI_SSID"
#define WIFI_PASSWORD "YOUR_WIFI_PASSWORD"
#define API_KEY "YOUR_FIREBASE_API_KEY"
#define DATABASE_URL "https://your-project-id.firebaseio.com/"
#define USER_EMAIL ""
#define USER_PASSWORD ""


// RGB LED pins
#define RED_PIN   15
#define GREEN_PIN 2
#define BLUE_PIN  4
#define BUZZER_PIN 8
#define VIBRATOR_PIN 20

enum PaymentState { IDLE, READY, PAID, CANCELLED, ERROR, UNKNOWN };
PaymentState currentState = UNKNOWN;
unsigned long feedbackStart = 0;
bool feedbackActive = false;

FirebaseData fbdo;
FirebaseAuth auth;
FirebaseConfig config;

void setLED(PaymentState state) {
  switch (state) {
    case IDLE:
      analogWrite(RED_PIN, 0); analogWrite(GREEN_PIN, 0); analogWrite(BLUE_PIN, 20); break;
    case READY:
      analogWrite(RED_PIN, 255); analogWrite(GREEN_PIN, 180); analogWrite(BLUE_PIN, 0); break;
    case PAID:
      analogWrite(RED_PIN, 0); analogWrite(GREEN_PIN, 255); analogWrite(BLUE_PIN, 0); break;
    case CANCELLED:
      analogWrite(RED_PIN, 255); analogWrite(GREEN_PIN, 0); analogWrite(BLUE_PIN, 0); break;
    case ERROR:
      analogWrite(RED_PIN, 100); analogWrite(GREEN_PIN, 0); analogWrite(BLUE_PIN, 100); break;
    default:
      analogWrite(RED_PIN, 0); analogWrite(GREEN_PIN, 0); analogWrite(BLUE_PIN, 0); break;
  }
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
  pinMode(RED_PIN, OUTPUT);
  pinMode(GREEN_PIN, OUTPUT);
  pinMode(BLUE_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(VIBRATOR_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);
  digitalWrite(VIBRATOR_PIN, LOW);

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected");

  config.api_key = API_KEY;
  config.database_url = DATABASE_URL;
  auth.user.email = USER_EMAIL;
  auth.user.password = USER_PASSWORD;
  Firebase.begin(&config, &auth);
  Firebase.reconnectWiFi(true);
}

void loop() {
  if (Firebase.ready()) {
    if (Firebase.RTDB.getString(&fbdo, "/ledState")) {
      String stateStr = fbdo.stringData();
      PaymentState newState = parseState(stateStr);
      if (newState != currentState) {
        currentState = newState;
        setLED(currentState);
        startFeedback();
        Serial.print("UI State: ");
        Serial.println(stateStr);
      }
    } else {
      Serial.print("Firebase get failed: ");
      Serial.println(fbdo.errorReason());
    }
  }
  updateFeedback();
  delay(50);
}
