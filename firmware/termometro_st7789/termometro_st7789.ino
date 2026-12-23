/*
Termometro grafico - ESP32-C6 + ST7789 (172x320) + DHT11
Biblioteca: GFX Library for Arduino v1.6.9 + DHT sensor library + ArduinoMqttClient

A tela usa a ultima leitura valida do DHT11.
A temperatura tem prioridade sobre os avisos de umidade.
Os limites em classificacao.h seguem a regra do dashboard.
A interpolacao afeta apenas a animacao do termometro.
*/
#include <Arduino_GFX_Library.h>
#include <DHT.h>
#include <ArduinoMqttClient.h>
#include <WiFi.h>
#include <time.h>
#include "classificacao.h"
#if __has_include("config.h")
#include "config.h"
#else
#include "config.example.h"
#endif

enum PType { SNOW, LEAF, SUN };
struct Particle {
  int x, y, bx; // posicao atual desenhada e x base
  float ph; // fase do balanco lateral
  PType type;
  uint16_t col;
};

WiFiClient rede;
MqttClient mqtt(rede);
unsigned long ultimaTentativa = 0;

void iniciarRede() {
  if (!WIFI_SSID[0] || !MQTT_HOST[0]) {
    Serial.println("Modo USB. Configure config.h para publicar por Wi-Fi.");
    return;
  }
  rede.setConnectionTimeout(1000);
  mqtt.setId(DEVICE_ID);
  mqtt.setConnectionTimeout(1000);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  configTime(0, 0, "pool.ntp.org", "time.nist.gov");
}

void manterConexao() {
  if (!MQTT_HOST[0] || WiFi.status() != WL_CONNECTED) return;
  if (mqtt.connected()) {
    mqtt.poll();
    return;
  }
  if (millis() - ultimaTentativa < 5000) return;
  ultimaTentativa = millis();
  if (mqtt.connect(MQTT_HOST, MQTT_PORT)) {
    Serial.println("Conectado ao broker MQTT.");
  } else {
    Serial.printf("Falha MQTT: %d\n", mqtt.connectError());
  }
}

void publicarLeitura(float temperatura, float umidade) {
  if (!mqtt.connected()) return;
  const time_t agora = time(nullptr);
  if (agora < 1704067200) {
    Serial.println("Aguardando sincronizacao NTP.");
    return;
  }
  struct tm utc;
  gmtime_r(&agora, &utc);
  char horario[24];
  strftime(horario, sizeof(horario), "%Y-%m-%dT%H:%M:%SZ", &utc);
  char dados[256];
  const int tamanho = snprintf(
      dados, sizeof(dados),
      R"({"identificador":"%s","local":"%s","data_hora":"%s","temperatura_c":%.1f,"umidade_percentual":%.1f})",
      DEVICE_ID, DEVICE_LOCATION, horario, temperatura, umidade);
  if (tamanho <= 0 || tamanho >= static_cast<int>(sizeof(dados))) return;
  if (!mqtt.beginMessage(MQTT_TOPIC, static_cast<unsigned long>(tamanho), false, 1, false)) {
    mqtt.stop();
    return;
  }
  mqtt.print(dados);
  if (!mqtt.endMessage()) {
    Serial.println("Publicacao MQTT sem confirmacao.");
    mqtt.stop();
  }
}

// ---------------- Pinos ----------------
#define TFT_SCK 7
#define TFT_MOSI 6
#define TFT_CS 14
#define TFT_DC 15
#define TFT_RST 21
#define TFT_BL 22
#define DHT_PIN 0
#define DHT_TYPE DHT11
// ---------------- Cores (RGB565) ----------------
#define C_BG 0x0000 // preto
#define C_WHITE 0xFFFF
#define C_GRAY 0x8410
#define C_DGRAY 0x2104
#define C_BLUE 0x34DF
#define C_LBLUE 0xAEFF
#define C_GREEN 0x2EE6
#define C_DGREEN 0x1C83
#define C_BROWN 0x9A60
#define C_YELLOW 0xFFE0
#define C_ORANGE 0xFC60
#define C_RED 0xF800
// ---------------- Display ----------------
Arduino_DataBus *bus = new Arduino_ESP32SPI(TFT_DC, TFT_CS, TFT_SCK, TFT_MOSI, GFX_NOT_DEFINED);
Arduino_GFX *gfx = new Arduino_ST7789(bus, TFT_RST, 0 /* rotação */, true /* IPS */,
172, 320, 34, 0, 34, 0);
DHT dht(DHT_PIN, DHT_TYPE);
// ---------------- Layout ----------------
#define SCR_W 172
#define SCR_H 320
#define TUBE_CX 86
#define TUBE_TOP 20
#define TUBE_BOT 200
#define TUBE_OW 18 // largura externa do tubo
#define TUBE_IW 10 // largura interna (mercurio)
#define BULB_CY 218
#define BULB_OR 16
#define BULB_IR 12
#define T_MIN 10.0f
#define T_MAX 40.0f
#define VALUE_Y 244
#define STATUS_Y 290
#define PART_YMIN 4
#define PART_YMAX 236
#define NP 8
Particle parts[NP];
// ---------------- Estado ----------------
float temp = NAN; // ultima leitura real
float ultimaUmidade = NAN;
float dispTemp = NAN; // valor interpolado exibido
bool leituraValida = false;
bool telaPronta = false;
unsigned long lastRead = 0;
unsigned long lastFrame = 0;
int lastMercY = -1;
uint16_t lastMercCol = 0;
int lastValue = -999;
Condicao lastCat = Condicao::Confortavel;
// ================= Funcoes de cor =================
uint16_t lerp565(uint16_t a, uint16_t b, float t) {
  if (t < 0) t = 0;
  if (t > 1) t = 1;
  int ar = (a >> 11) & 0x1F, ag = (a >> 5) & 0x3F, ab = a & 0x1F;
  int br = (b >> 11) & 0x1F, bg = (b >> 5) & 0x3F, bb = b & 0x1F;
  int r = ar + (int)((br - ar) * t);
  int g = ag + (int)((bg - ag) * t);
  int bl = ab + (int)((bb - ab) * t);
  return (uint16_t)((r << 11) | (g << 5) | bl);
}
uint16_t currentColor() {
  if (temp <= LIMITE_FRIO) return C_BLUE;
  if (temp < LIMITE_CALOR) return C_GREEN;
  return lerp565(C_ORANGE, C_RED, (temp - LIMITE_CALOR) / 5.0f);
}

// ================= Particulas =================
PType pickType() {
  switch (classificar(temp, ultimaUmidade)) {
  case Condicao::Frio: return SNOW;
  case Condicao::Calor: return SUN;
  default: return LEAF;
  }
}
void spawn(Particle &p, bool anywhere) {
  p.type = pickType();
  bool left = random(2) == 0;
  // x base com margem para o balanco ficar dentro de 14-42 / 142-160
  p.bx = left ? random(20, 37) : random(147, 156);
  p.ph = random(0, 628) / 100.0f;
  p.x = p.bx;
  switch (p.type) {
  case SNOW:
    p.col = random(2) ? C_WHITE : C_LBLUE;
    p.y = anywhere ? random(PART_YMIN, PART_YMAX) : PART_YMIN;
    break;
  case LEAF: {
      const uint16_t lc[3] = { C_GREEN, C_DGREEN, C_BROWN };
      p.col = lc[random(3)];
      p.y = anywhere ? random(PART_YMIN, PART_YMAX) : PART_YMIN;
      break;
    }
  case SUN:
    p.col = random(2) ? C_YELLOW : C_ORANGE;
    p.y = anywhere ? random(PART_YMIN, PART_YMAX) : PART_YMAX;
    break;
  }
}
void drawParticle(const Particle &p, bool erase) {
  uint16_t c = erase ? C_BG : p.col;
  int x = p.x, y = p.y;
  switch (p.type) {
  case SNOW:
    gfx->drawLine(x - 4, y, x + 4, y, c);
    gfx->drawLine(x, y - 4, x, y + 4, c);
    gfx->drawLine(x - 3, y - 3, x + 3, y + 3, c);
    gfx->drawLine(x - 3, y + 3, x + 3, y - 3, c);
    break;
  case LEAF:
    gfx->fillEllipse(x, y, 4, 2, c);
    gfx->drawLine(x + 4, y, x + 6, y + 2, erase ? C_BG : C_BROWN);
    break;
  case SUN:
    gfx->fillCircle(x, y, 3, c);
    gfx->drawLine(x - 6, y, x - 4, y, c);
    gfx->drawLine(x + 4, y, x + 6, y, c);
    gfx->drawLine(x, y - 6, x, y - 4, c);
    gfx->drawLine(x, y + 4, x, y + 6, c);
    break;
  }
}
void initParticles() {
  for (int i = 0; i < NP; i++) {
    spawn(parts[i], true);
    drawParticle(parts[i], false);
  }
}
void updateParticles() {
  for (int i = 0; i < NP; i++) {
    Particle &p = parts[i];
    drawParticle(p, true); // apaga posicao antiga
    switch (p.type) {
    case SNOW:
      p.y += 1;
      p.ph += 0.08f;
      p.x = p.bx + (int)(sinf(p.ph) * 4);
      if (p.y > PART_YMAX) spawn(p, false);
      break;
    case LEAF:
      p.y += 1;
      p.ph += 0.06f;
      p.x = p.bx + (int)(sinf(p.ph) * 6);
      if (p.y > PART_YMAX) spawn(p, false);
      break;
    case SUN:
      p.y -= 1;
      p.ph += 0.05f;
      p.x = p.bx + (int)(sinf(p.ph) * 2);
      if (p.y < PART_YMIN) spawn(p, false);
      break;
    }
    drawParticle(p, false);
  }
}
// ================= Termometro =================
int tempToY(float t) {
  if (t < T_MIN) t = T_MIN;
  if (t > T_MAX) t = T_MAX;
  return TUBE_BOT - (int)((t - T_MIN) / (T_MAX - T_MIN) * (TUBE_BOT - TUBE_TOP - 6));
}
void drawThermoFrame() {
  int ox = TUBE_CX - TUBE_OW / 2;
  // contorno do tubo e do bulbo
  gfx->fillRoundRect(ox, TUBE_TOP - 4, TUBE_OW, TUBE_BOT - TUBE_TOP + 8, TUBE_OW / 2, C_WHITE);
  gfx->fillCircle(TUBE_CX, BULB_CY, BULB_OR, C_WHITE);
  // interior escuro
  gfx->fillRoundRect(TUBE_CX - TUBE_IW / 2, TUBE_TOP - 2, TUBE_IW, TUBE_BOT - TUBE_TOP + 6, TUBE_IW / 2, C_DGRAY);
  gfx->fillCircle(TUBE_CX, BULB_CY, BULB_OR - 3, C_DGRAY);
  // escala 10..40 C, marcas a cada 5 C
  gfx->setTextSize(1);
  gfx->setTextColor(C_GRAY);
  for (int t = 10; t <= 40; t += 5) {
    int y = tempToY(t);
    gfx->drawFastHLine(ox - 8, y, 6, C_WHITE);
    gfx->setCursor(ox - 22, y - 3);
    gfx->print(t);
  }
  // marcas menores a cada 1 C
  for (int t = 10; t <= 40; t++) {
    if (t % 5) gfx->drawFastHLine(ox - 5, tempToY(t), 3, C_GRAY);
  }
  // faixas coloridas ao lado direito do tubo
  int bx = TUBE_CX + TUBE_OW / 2 + 3;
  int yFrioTop = tempToY(LIMITE_FRIO);
  int yConfortoTop = tempToY(LIMITE_CALOR);
  int yQuenteTop = tempToY(T_MAX);
  gfx->fillRect(bx, yFrioTop, 4, tempToY(T_MIN) - yFrioTop + 1, C_BLUE);
  gfx->fillRect(bx, yConfortoTop, 4, yFrioTop - yConfortoTop, C_GREEN);
  gfx->fillRect(bx, yQuenteTop, 4, yConfortoTop - yQuenteTop, C_ORANGE);
}
void drawMercury(bool force) {
  int y = tempToY(dispTemp);
  uint16_t col = currentColor();
  if (!force && y == lastMercY && col == lastMercCol) return;
  int ix = TUBE_CX - TUBE_IW / 2 + 2;
  int iw = TUBE_IW - 4;
  int top = TUBE_TOP;
  int bot = BULB_CY;
  if (y > top) gfx->fillRect(ix, top, iw, y - top, C_DGRAY); // parte vazia
  gfx->fillRect(ix, y, iw, bot - y, col); // mercurio
  if (force || col != lastMercCol) gfx->fillCircle(TUBE_CX, BULB_CY, BULB_IR - 2, col);
  lastMercY = y;
  lastMercCol = col;
}
void drawValue(bool force) {
  int v = (int)roundf(temp);
  if (!force && v == lastValue) return;
  lastValue = v;
  gfx->fillRect(0, VALUE_Y - 2, SCR_W, 36, C_BG);
  char buf[8];
  snprintf(buf, sizeof(buf), "%d", v);
  int n = strlen(buf);
  int w = n * 24 + 14 + 24; // numero + grau + "C" (tamanho 4 = 24px/char)
  int x = (SCR_W - w) / 2;
  gfx->setTextSize(4);
  gfx->setTextColor(C_WHITE);
  gfx->setCursor(x, VALUE_Y);
  gfx->print(buf);
  int gx = x + n * 24 + 6;
  gfx->drawCircle(gx, VALUE_Y + 5, 5, C_WHITE);
  gfx->drawCircle(gx, VALUE_Y + 5, 4, C_WHITE);
  gfx->setCursor(gx + 8, VALUE_Y);
  gfx->print("C");
}
void drawStatus(bool force) {
  Condicao cat = classificar(temp, ultimaUmidade);
  if (!force && cat == lastCat) return;
  lastCat = cat;
  const char *txt;
  uint16_t col;
  switch (cat) {
  case Condicao::Frio: txt = "FRIO"; col = C_BLUE; break;
  case Condicao::Calor: txt = "CALOR"; col = C_ORANGE; break;
  case Condicao::UmidadeAlta: txt = "UMIDADE ALTA"; col = C_ORANGE; break;
  case Condicao::UmidadeBaixa: txt = "UMIDADE BAIXA"; col = C_ORANGE; break;
  default: txt = "CONFORTAVEL"; col = C_GREEN; break;
  }
  gfx->fillRect(0, STATUS_Y - 2, SCR_W, 20, C_BG);
  gfx->setTextSize(2);
  gfx->setTextColor(col);
  int w = strlen(txt) * 12;
  gfx->setCursor((SCR_W - w) / 2, STATUS_Y);
  gfx->print(txt);
}
// ================= Sensor =================
void readTemp() {
  float t = dht.readTemperature();
  float umidade = dht.readHumidity();
  if (isnan(t) || isnan(umidade)) {
    Serial.println("Falha ao ler DHT11 no GPIO0");
    leituraValida = false;
    return;
  }
  ultimaUmidade = umidade;
  temp = t;
  if (!leituraValida) dispTemp = t;
  leituraValida = true;
  Serial.printf("Temperatura: %.1f C, Umidade: %.1f %% UR\n", temp, umidade);
  publicarLeitura(temp, umidade);
}
// ================= Setup / Loop =================
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("IN1061 ESP32-C6 DHT11 ST7789 v2");
  pinMode(TFT_BL, OUTPUT);
  digitalWrite(TFT_BL, HIGH);
  telaPronta = gfx->begin();
  if (!telaPronta) Serial.println("Falha ao iniciar a tela ST7789");
  dht.begin();
  iniciarRede();
  delay(1000); // DHT11 precisa de um tempo apos ligar
  randomSeed(micros());
  readTemp();
  lastRead = millis();
}
void loop() {
  manterConexao();
  unsigned long now = millis();
  if (now - lastRead >= 2000) {
    lastRead = now;
    readTemp();
  }
  if (!telaPronta) return;
  static int telaComLeitura = -1;
  if (telaComLeitura != leituraValida) {
    gfx->fillScreen(C_BG);
    telaComLeitura = leituraValida;
    if (!leituraValida) {
      gfx->setTextSize(2);
      gfx->setTextColor(C_WHITE);
      gfx->setCursor(20, 148);
      gfx->print("Sem leitura");
    } else {
      drawThermoFrame();
      drawMercury(true);
      drawValue(true);
      drawStatus(true);
      initParticles();
    }
  }
  if (leituraValida && now - lastFrame >= 33) { // ~30 FPS
    lastFrame = now;
    // transicao suave
    dispTemp += (temp - dispTemp) * 0.04f;
    drawMercury(false);
    drawValue(false);
    drawStatus(false);
    updateParticles();
  }
}
