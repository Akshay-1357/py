const int PIN_CLAP = 2;
volatile bool clapDetected = false;

void setup() {
  Serial.begin(9600);
  pinMode(PIN_CLAP, INPUT);

  // Attach interrupt to D2 (Clap Sensor)
  attachInterrupt(digitalPinToInterrupt(PIN_CLAP), handleClap, RISING);

  Serial.println("Clap Sensor Test Initialized");
  Serial.println("Trigger the sound sensor to see 'CLAP' message.");
}

void loop() {
  if (clapDetected) {
    Serial.println("CLAP");
    Serial.println("DEBUG: Clap detected on Pin 2 (Rising Edge)");
    clapDetected = false;
  }

  // Test serial RX
  if (Serial.available() > 0) {
    char rc = Serial.read();
    Serial.print("Echo RX: ");
    Serial.println(rc);
  }
}

void handleClap() { clapDetected = true; }
