#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Wire.h>

// Pin Mappings
const int PIN_CLAP = 2;   // Sound Sensor DO
const int PIN_WHITE = 8;  // White LED
const int PIN_YELLOW = 9; // Yellow LED
const int PIN_BUZZER = 10;

// OLED Configuration
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);
uint8_t oledAddr = 0x3C; // Default, will scan

// Protocol Chars
const char CMD_READY = 'W';
const char CMD_CONTROL = 'S';
const char CMD_CALL = 'C';
const char CMD_EMERGENCY = 'E';
const char CMD_OFF = 'R';

// --- NEW CLAP DETECTION LOGIC ---
const unsigned long SUPPRESSION_MS = 200; // Ignore echo spikes
const unsigned long WINDOW_MIN_MS = 350;  // Min time between claps
const unsigned long WINDOW_MAX_MS = 800;  // Max time between claps

volatile unsigned long lastSpikeTime = 0;
volatile bool spikeOccurred = false;

unsigned long firstClapTime = 0;
bool waitingForSecondClap = false;
char lastDisplayedState = ' ';

void setup() {
  Serial.begin(9600);
  while (!Serial)
    ;
  Serial.println(F("System starting..."));

  pinMode(PIN_CLAP, INPUT);
  pinMode(PIN_WHITE, OUTPUT);
  pinMode(PIN_YELLOW, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  stopAll();
  scanI2C();

  if (display.begin(SSD1306_SWITCHCAPVCC, oledAddr)) {
    updateDisplay(CMD_OFF);
    Serial.println(F("OLED Ready"));
  }

  attachInterrupt(digitalPinToInterrupt(PIN_CLAP), handleSpike, RISING);
  Serial.println(F("System Ready."));
}

void loop() {
  // 1. Serial Handling
  if (Serial.available() > 0) {
    char cmd = Serial.read();
    if (cmd != '\n' && cmd != '\r') {
      Serial.print(F("Received: "));
      Serial.println(cmd);
      processCommand(cmd);
    }
  }

  // 2. Refined Clap Logic
  processClapLogic();
}

void handleSpike() { spikeOccurred = true; }

void processClapLogic() {
  if (spikeOccurred) {
    unsigned long currentTime = millis();
    spikeOccurred = false;

    // Suppression Window (Ignore echo/rebound)
    if (currentTime - lastSpikeTime > SUPPRESSION_MS) {
      lastSpikeTime = currentTime;

      if (!waitingForSecondClap) {
        // First Clap Detected
        firstClapTime = currentTime;
        waitingForSecondClap = true;
        Serial.println(F("DEBUG: 1st Clap"));
      } else {
        // Potential Second Clap
        unsigned long diff = currentTime - firstClapTime;

        if (diff >= WINDOW_MIN_MS && diff <= WINDOW_MAX_MS) {
          // VALID DOUBLE CLAP
          Serial.println(F("CLAP"));
          waitingForSecondClap = false;
        } else if (diff < WINDOW_MIN_MS) {
          // Too fast for a human, likely noise or echo passing initial debounce
          // We reset the timer to the latest spike to keep suppression moving
          firstClapTime = currentTime;
          Serial.println(F("DEBUG: Noise/Fast Spike - Resetting Window"));
        } else {
          // Too slow (already handled by timeout below, but safe to reset here)
          firstClapTime = currentTime;
          waitingForSecondClap = true;
          Serial.println(F("DEBUG: Too Slow - 1st Clap Again"));
        }
      }
    }
  }

  // Timeout reset
  if (waitingForSecondClap && (millis() - firstClapTime > WINDOW_MAX_MS)) {
    waitingForSecondClap = false;
    Serial.println(F("DEBUG: Clap Window Timeout"));
  }
}

void processCommand(char cmd) {
  switch (cmd) {
  case CMD_READY:
    digitalWrite(PIN_WHITE, HIGH);
    digitalWrite(PIN_YELLOW, LOW);
    digitalWrite(PIN_BUZZER, LOW);
    break;
  case CMD_CONTROL:
    digitalWrite(PIN_WHITE, LOW);
    digitalWrite(PIN_YELLOW, HIGH);
    digitalWrite(PIN_BUZZER, LOW);
    break;
  case CMD_CALL:
    digitalWrite(PIN_WHITE, HIGH);
    digitalWrite(PIN_YELLOW, HIGH);
    digitalWrite(PIN_BUZZER, LOW);
    break;
  case CMD_EMERGENCY:
    digitalWrite(PIN_WHITE, LOW);
    digitalWrite(PIN_YELLOW, LOW);
    digitalWrite(PIN_BUZZER, HIGH);
    break;
  case CMD_OFF:
    stopAll();
    break;
  }

  if (cmd != lastDisplayedState) {
    updateDisplay(cmd);
    lastDisplayedState = cmd;
  }
}

void stopAll() {
  digitalWrite(PIN_WHITE, LOW);
  digitalWrite(PIN_YELLOW, LOW);
  digitalWrite(PIN_BUZZER, LOW);
}

void scanI2C() {
  for (uint8_t address = 1; address < 127; address++) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      oledAddr = address;
      return;
    }
  }
}

void updateDisplay(char stateChar) {
  String title = "";
  String sub = "";

  switch (stateChar) {
  case CMD_READY:
    title = "STERILE READY";
    sub = "SYSTEM WAITING";
    break;
  case CMD_CONTROL:
    title = "CONTROL MODE";
    sub = "ACTIVE CONTROL";
    break;
  case CMD_CALL:
    title = "CALLING STAFF";
    sub = "WAITING NURSE";
    break;
  case CMD_EMERGENCY:
    title = "EMERGENCY";
    sub = "ALARM ACTIVE";
    break;
  case CMD_OFF:
    title = "SYSTEM OFF";
    sub = "POWER DOWN";
    break;
  default:
    return;
  }

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);
  int titleLen = title.length() * 6;
  display.setCursor((128 - titleLen) / 2, 12);
  display.println(title);

  display.drawFastHLine(10, 28, 108, SSD1306_WHITE);

  display.setTextSize(1);
  int subLen = sub.length() * 6;
  display.setCursor((128 - subLen) / 2, 42);
  display.println(sub);

  display.display();
}
