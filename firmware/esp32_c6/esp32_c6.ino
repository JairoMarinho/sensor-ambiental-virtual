#include <ArduinoMqttClient.h>
#include <DHT.h>
#include <WiFi.h>
#include <time.h>

#if __has_include("config.h")
#include "config.h"
#else
#include "config.example.h"
#endif

#if OLED_ATIVO
#include <Adafruit_SSD1306.h>
#include <Wire.h>
Adafruit_SSD1306 oled(64, 48, &Wire, -1);
bool oledPronto = false;

void iniciarOled() {
  Wire.begin(OLED_SDA, OLED_SCL);
  Wire.beginTransmission(0x3C);
  oledPronto = Wire.endTransmission() == 0 &&
               oled.begin(SSD1306_SWITCHCAPVCC, 0x3C, false, false);
  Serial.println(oledPronto ? "OLED pronto." : "OLED sem resposta.");
}

void mostrarLeitura(float temperatura, float umidade) {
  if (!oledPronto) return;
  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setTextColor(SSD1306_WHITE);
  oled.setCursor(0, 4);
  if (!isfinite(temperatura) || !isfinite(umidade)) {
    oled.print("DHT11\nSem leitura");
  } else {
    oled.printf("%.1f C\n\n%.1f %% UR", temperatura, umidade);
  }
  oled.display();
}
#endif

constexpr unsigned long INTERVALO_MS = 5000;
constexpr time_t INICIO_2024 = 1704067200;

DHT sensor(SENSOR_GPIO, SENSOR_MODELO);
WiFiClient rede;
MqttClient mqtt(rede);
unsigned long ultimaLeitura = 0;
unsigned long ultimaTentativaMqtt = 0;

const char* classificar(float temperatura, float umidade) {
  if (temperatura >= 30.0) return "calor";
  if (temperatura <= 18.0) return "frio";
  if (umidade >= 80.0) return "umidade_alta";
  if (umidade <= 30.0) return "umidade_baixa";
  return "confortavel";
}

void atualizarMqtt() {
  if (WiFi.status() != WL_CONNECTED) {
    if (mqtt.connected()) mqtt.stop();
    return;
  }
  if (mqtt.connected()) {
    mqtt.poll();
    return;
  }
  const unsigned long agora = millis();
  if (agora - ultimaTentativaMqtt < INTERVALO_MS) return;
  ultimaTentativaMqtt = agora;
  if (mqtt.connect(MQTT_HOST, MQTT_PORT)) {
    Serial.println("MQTT conectado.");
  } else {
    Serial.printf("Falha MQTT (%d).\n", mqtt.connectError());
  }
}

void lerSensor() {
  const float umidade = sensor.readHumidity();
  const float temperatura = sensor.readTemperature();
#if OLED_ATIVO
  mostrarLeitura(temperatura, umidade);
#endif
  if (!isfinite(temperatura) || !isfinite(umidade)) {
    Serial.printf("DHT%d: sem leitura valida no GPIO%d.\n", SENSOR_MODELO, SENSOR_GPIO);
    return;
  }
  Serial.printf("DHT%d: %.1f C, %.1f %% UR\n", SENSOR_MODELO, temperatura, umidade);
  if (!mqtt.connected()) return;

  const time_t agora = time(nullptr);
  if (agora < INICIO_2024) {
    Serial.println("Aguardando sincronizacao NTP.");
    return;
  }
  struct tm instante;
  gmtime_r(&agora, &instante);
  char dataHora[25];
  strftime(dataHora, sizeof(dataHora), "%Y-%m-%dT%H:%M:%SZ", &instante);

  char payload[320];
  const int tamanho = snprintf(
      payload, sizeof(payload),
      "{\"identificador\":\"%s\",\"local\":\"%s\",\"data_hora\":\"%s\","
      "\"temperatura_c\":%.1f,\"umidade_percentual\":%.1f,\"situacao\":\"%s\"}",
      DEVICE_ID, DEVICE_LOCATION, dataHora, temperatura, umidade,
      classificar(temperatura, umidade));
  if (tamanho < 0 || tamanho >= static_cast<int>(sizeof(payload))) {
    Serial.println("Payload excede o limite do firmware.");
    return;
  }
  if (!mqtt.beginMessage(MQTT_TOPIC, static_cast<unsigned long>(tamanho), false, 1, false)) {
    Serial.println("Falha ao iniciar a publicacao.");
    return;
  }
  mqtt.print(payload);
  if (mqtt.endMessage()) {
    Serial.println(payload);
  } else {
    Serial.println("Falha ao publicar a leitura.");
    mqtt.stop();
  }
}

void setup() {
  Serial.begin(115200);
  sensor.begin();
#if OLED_ATIVO
  iniciarOled();
#endif
  Serial.printf("ESP32-C6 | DHT%d | GPIO%d\n", SENSOR_MODELO, SENSOR_GPIO);
  if (!WIFI_SSID[0] || !MQTT_HOST[0]) {
    Serial.println("Modo local: leituras somente no Monitor Serial.");
    return;
  }
  rede.setConnectionTimeout(1000);
  mqtt.setConnectionTimeout(1000);
  mqtt.setId(DEVICE_ID);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  configTime(0, 0, "pool.ntp.org", "time.nist.gov");
}

void loop() {
  if (millis() - ultimaLeitura >= INTERVALO_MS) {
    ultimaLeitura = millis();
    lerSensor();
  }
  atualizarMqtt();
  delay(10);
}
