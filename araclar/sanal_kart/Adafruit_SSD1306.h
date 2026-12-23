// Sanal OLED: cizimler gercek Adafruit GFX ile yapilir, yalniz panele giden 1 KB tampon yakalanir.
#pragma once
#include "kart.h"
#include <Adafruit_GFX.h>

#define SSD1306_BLACK 0
#define SSD1306_WHITE 1
#define SSD1306_SWITCHCAPVCC 0x02

class Adafruit_SSD1306 : public Adafruit_GFX {
 public:
  Adafruit_SSD1306(uint8_t w, uint8_t h, TwoWire *, int8_t) : Adafruit_GFX(w, h) { clearDisplay(); }
  bool begin(uint8_t, uint8_t) { return true; }
  void clearDisplay() override {
    memset(tampon_, 0, sizeof(tampon_));
    yazi_.clear();
  }
  void drawPixel(int16_t x, int16_t y, uint16_t renk) override {
    if (x < 0 || x >= 128 || y < 0 || y >= 64) return;
    uint8_t bit = (uint8_t)(1u << (y & 7));
    if (renk) tampon_[x + (y / 8) * 128] |= bit;
    else tampon_[x + (y / 8) * 128] &= (uint8_t)~bit;
  }
  void setCursor(int16_t x, int16_t y) {             // farkli satira yazi: denemede okunur kalsin
    if (!yazi_.empty() && yazi_.back() != '\n' && y != cursor_y) yazi_ += '\n';
    Adafruit_GFX::setCursor(x, y);
  }
  size_t write(uint8_t c) override {
    if (c != '\r') yazi_ += (char)c;
    return Adafruit_GFX::write(c);
  }
  using Print::write;
  void display() override { sanalKareYayinla(tampon_, yazi_); }
  void dim(bool kisik) { sanalEkranKis(kisik); }

 private:
  uint8_t tampon_[1024];
  std::string yazi_;
};
