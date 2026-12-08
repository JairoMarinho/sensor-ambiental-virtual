#pragma once

#define SENSOR_GPIO 23
#define SENSOR_MODELO DHT11

#define OLED_ATIVO 0
#define OLED_SDA 21
#define OLED_SCL 22

// Copie para config.h para ativar a rede. Campos vazios selecionam o modo local.
#define WIFI_SSID ""
#define WIFI_PASSWORD ""
#define MQTT_HOST ""
#define MQTT_PORT 1883
#define MQTT_TOPIC "cidade/sala-01/ambiente"

#define DEVICE_ID "esp32-c6-sala-01"
#define DEVICE_LOCATION "Sala de Aula"
