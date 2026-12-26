// A small sketch for trying the virtual board without Pıtırcık.
// One task reads a button through an interrupt and a queue, another draws the count on the OLED.
// The count survives a restart (Preferences). Every tenth press blinks the LED.
#include <Arduino.h>
#include <Preferences.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const int BUTTON = 4, LED = 2;
Adafruit_SSD1306 oled(128, 64, &Wire, -1);
Preferences prefs;
QueueHandle_t presses;
int count = 0;

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON, INPUT_PULLUP);
  pinMode(LED, OUTPUT);
  Wire.begin(8, 9);
  if (!oled.begin(SSD1306_SWITCHCAPVCC, 0x3C)) Serial.println("no OLED");
  prefs.begin("counter");
  count = prefs.getInt("count", 0);
  presses = xQueueCreate(8, sizeof(uint32_t));
  attachInterrupt(digitalPinToInterrupt(BUTTON), onPress, FALLING);
  xTaskCreate(drawTask, "draw", 4096, NULL, 1, NULL);
  Serial.println("ready, count = " + String(count));
}

void loop() {
  uint32_t t;
  static uint32_t last = -1000;                    // so that a press right after boot counts
  if (xQueueReceive(presses, &t, portMAX_DELAY) != pdTRUE || t - last < 30) return;   // 30 ms debounce
  last = t;
  count++;
  prefs.putInt("count", count);
  digitalWrite(LED, count % 10 == 0 ? HIGH : LOW);
  Serial.printf("press %d (0x%s)\n", count, String(count, HEX).c_str());
}

void IRAM_ATTR onPress() {
  uint32_t t = millis();
  xQueueSendFromISR(presses, &t, NULL);
}

void drawTask(void *) {
  for (;;) {
    oled.clearDisplay();
    oled.setTextSize(2);
    oled.setTextColor(SSD1306_WHITE);
    oled.setCursor(0, 20);
    oled.printf("Count %d", count);
    oled.display();
    vTaskDelay(pdMS_TO_TICKS(100));
  }
}
