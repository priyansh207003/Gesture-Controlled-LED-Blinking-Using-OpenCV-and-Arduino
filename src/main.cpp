#include <Arduino.h>

int leds[] = {2, 3, 4, 5, 6};
int numLeds = 5;
int fingerCount = 0;

void setup() {
  Serial.begin(9600);
  for (int i = 0; i < numLeds; i++) {
    pinMode(leds[i], OUTPUT);
  }
}

void loop() {
  if (Serial.available() > 0) {
    fingerCount = Serial.read() - '0';
    if (fingerCount >= 0 && fingerCount <= numLeds) {
      for (int i = 0; i < numLeds; i++) {
        digitalWrite(leds[i], i < fingerCount ? HIGH : LOW);
      }
    }
  }
}
