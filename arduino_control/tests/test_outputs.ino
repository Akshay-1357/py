const int WHITE_LED = 8;
const int YELLOW_LED = 9;
const int BUZZER = 10;

void setup() {
  Serial.begin(9600);
  pinMode(WHITE_LED, OUTPUT);
  pinMode(YELLOW_LED, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  Serial.println("Output Pins Test");
  Serial.println("Cycling: White -> Yellow -> Buzzer");
}

void loop() {
  Serial.println("White LED (D8) ON");
  digitalWrite(WHITE_LED, HIGH);
  delay(1000);
  digitalWrite(WHITE_LED, LOW);

  Serial.println("Yellow LED (D9) ON");
  digitalWrite(YELLOW_LED, HIGH);
  delay(1000);
  digitalWrite(YELLOW_LED, LOW);

  Serial.println("Buzzer (D10) ON");
  digitalWrite(BUZZER, HIGH);
  delay(500);
  digitalWrite(BUZZER, LOW);
  delay(500);
}
