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

// State Variables
volatile bool clapDetected = false;
String currentState = "IDLE";

void setup() {
  Serial.begin(9600);
  while (!Serial)
    ;
  Serial.println("System starting...");

  pinMode(PIN_CLAP, INPUT);
  pinMode(PIN_WHITE, OUTPUT);
  pinMode(PIN_YELLOW, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  // Initial Stop
  stopAll();

  // Scan I2C for OLED
  scanI2C();

  // Initialize OLED
  if (!display.begin(SSD1306_SWITCHCAPVCC, oledAddr)) {
    Serial.println(F("OLED failed to initialize"));
  } else {
    Serial.println(F("OLED initialized"));
    updateDisplay("SYSTEM START", "Baud: 9600");
  }

  // Interrupt for Clap Sensor on Rising Edge
  attachInterrupt(digitalPinToInterrupt(PIN_CLAP), handleClap, RISING);

  Serial.println("System Ready.");
}

void loop() {
  // Handle Serial Input (Non-blocking)
  if (Serial.available() > 0) {
    char cmd = Serial.read();
    Serial.print("Received: ");
    Serial.println(cmd);
    processCommand(cmd);
  }

  // Handle Clap Detection
  if (clapDetected) {
    Serial.println("CLAP"); // Sending to Python
    displayDebug("CLAP DETECTED");
    clapDetected = false;
  }
}

void handleClap() { clapDetected = true; }

void processCommand(char cmd) {
  switch (cmd) {
  case CMD_READY: // 'W'
    digitalWrite(PIN_WHITE, HIGH);
    digitalWrite(PIN_YELLOW, LOW);
    digitalWrite(PIN_BUZZER, LOW);
    updateDisplay("READY", "White LED ON");
    break;

  case CMD_CONTROL: // 'S'
    digitalWrite(PIN_WHITE, LOW);
    digitalWrite(PIN_YELLOW, HIGH);
    digitalWrite(PIN_BUZZER, LOW);
    updateDisplay("CONTROL", "Yellow LED ON");
    break;

  case CMD_CALL: // 'C'
    digitalWrite(PIN_WHITE, HIGH);
    digitalWrite(PIN_YELLOW, HIGH);
    digitalWrite(PIN_BUZZER, LOW);
    updateDisplay("CALL", "Both LEDs ON");
    break;

  case CMD_EMERGENCY: // 'E'
    digitalWrite(PIN_WHITE, LOW);
    digitalWrite(PIN_YELLOW, LOW);
    digitalWrite(PIN_BUZZER, HIGH);
    updateDisplay("EMERGENCY", "Buzzer ON");
    break;

  case CMD_OFF: // 'R'
    stopAll();
    updateDisplay("OFF", "All Off");
    break;

  default:
    Serial.print("Unknown Cmd: ");
    Serial.println(cmd);
    break;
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
      Serial.print("OLED found at 0x");
      Serial.println(address, HEX);
      return;
    }
  }
  Serial.println("No OLED found, using default 0x3C");
}

void updateDisplay(String state, String details) {
  display.clearDisplay();
  display.setTextSize(2);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println(state);
  display.setTextSize(1);
  display.setCursor(0, 30);
  display.println(details);
  display.display();
}

void displayDebug(String msg) {
  // Temporary debug message on OLED
  display.setCursor(0, 50);
  display.setTextSize(1);
  display.println(msg);
  display.display();
}
