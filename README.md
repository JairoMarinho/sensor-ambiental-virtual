# SAVF-ESP32-C6 — Sistema IoT de Monitoramento Ambiental

Projeto acadêmico desenvolvido para a disciplina **IN1061 — Tópicos Avançados em Sistemas Distribuídos 2: IoT, Tecnologias, Arquiteturas e Aplicações**, do Centro de Informática da Universidade Federal de Pernambuco.

## Descrição do projeto

O SAVF-ESP32-C6 acompanha temperatura e umidade em um ambiente interno. Um ESP32-C6 conectado a um módulo DHT11 coleta as medições e publica eventos em um broker MQTT. O servidor Python valida e armazena os eventos, enquanto o dashboard consulta a leitura mais recente e o histórico por HTTP e a apresenta em cartões, gráfico e histórico.

O projeto preserva um sensor virtual para testes sem o hardware. Para o ensaio do artigo, use as leituras físicas armazenadas e o script de reprodução MQTT em tópico isolado.

## Problema resolvido

Sem instrumentação, as condições térmicas de uma sala são avaliadas apenas pela percepção dos ocupantes e não formam um histórico verificável. O sistema transforma as medições do ambiente em eventos datados, mantém os registros e disponibiliza uma visualização atualizada.

## Fluxo de dados

```text
DHT11 → ESP32-C6 → Wi-Fi → Broker MQTT → Servidor Python → API HTTP → Dashboard
                                      └──────────────→ JSON Lines
```

Durante testes, o publicador virtual pode ocupar o lugar do ESP32-C6:

```text
Sensor virtual → Broker MQTT → Servidor Python → Dashboard
```

## Tecnologias escolhidas

- **ESP32-C6:** unidade de processamento e conectividade Wi-Fi do nó físico.
- **DHT11:** aquisição de temperatura e umidade relativa.
- **ST7789:** termômetro animado de 172 × 320 pixels.
- **C++ com framework Arduino:** firmware do nó físico.
- **MQTT com QoS 1:** comunicação Publish/Subscribe entre o coletor e o servidor.
- **Eclipse Mosquitto:** broker MQTT local usado na demonstração.
- **Python 3.10 ou superior:** servidor, validação, persistência e avaliação.
- **HTML, CSS e JavaScript:** interface de acompanhamento no navegador.

## Estrutura de pastas

```text
.
├── dashboard/                    # Interface web
├── data/                         # Leituras e resultados locais
├── docs/                         # Documentos das entregas
├── firmware/termometro_st7789/    # ESP32-C6, DHT11, tela e cliente MQTT
├── infra/mosquitto/              # Configuração do broker local
├── scripts/                      # Análise da série e ensaio de transporte MQTT
├── src/
│   ├── dashboard/                # Servidor HTTP e API
│   ├── experimentos/             # Cálculo das métricas
│   ├── integracao/               # Validação e estado das leituras
│   ├── mqtt/                     # Consumidor e publicador MQTT
│   └── sensor_virtual/           # Fonte simulada e armazenamento
├── tests/                        # Testes unitários e de integração
├── compose.yaml                  # Broker Mosquitto
├── pyproject.toml
└── README.md
```

## Contrato de dados

O tópico padrão é `cidade/sala-01/ambiente`. Cada mensagem contém um objeto JSON:

```json
{
  "identificador": "esp32-c6-sala-01",
  "local": "Sala de Aula",
  "data_hora": "2026-11-21T12:00:00Z",
  "temperatura_c": 25.4,
  "umidade_percentual": 61.2,
  "situacao": "confortavel"
}
```

O servidor rejeita campos ausentes, tipos incorretos, datas sem fuso e valores fora dos limites aceitos pelo projeto: temperatura entre -20 e 60 °C e umidade relativa entre 5 e 95%. Mensagens consecutivas com dispositivo, horário e valores idênticos são gravadas uma vez. O campo opcional `situacao` é calculado pelo servidor quando está ausente.

## Como executar a aplicação

### 1. Obter o projeto

```bash
git clone https://github.com/JairoMarinho/sensor-ambiental-virtual.git
cd sensor-ambiental-virtual
```

### 2. Preparar o Python

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
```

No Windows, ative o ambiente com `.venv\Scripts\activate`.

### 3. Iniciar o broker MQTT

Com Docker Desktop aberto:

```bash
docker compose up -d broker
docker compose ps
```

A configuração permite acesso anônimo somente para facilitar a demonstração em uma rede local confiável. Ela não deve ser exposta à Internet. Uma implantação externa exige autenticação, autorização por tópico e TLS.

### 4. Iniciar o servidor e o dashboard

```bash
python3 -m src.dashboard.server --source mqtt --device-id esp32-c6-sala-01
```

Abra [http://127.0.0.1:8000](http://127.0.0.1:8000). O dashboard exibirá **Aguardando sensor** até a primeira mensagem MQTT válida.

#### Leituras USB com o termômetro ST7789

Com o sketch `firmware/termometro_st7789/termometro_st7789.ino` gravado, conecte
a ESP32-C6 por USB e feche o Monitor Serial do Arduino IDE. No macOS, liste
as portas com `ls /dev/cu.usbmodem*` e informe a porta encontrada:

```bash
python3 -m src.dashboard.server --source serial --serial-port /dev/cu.usbmodem21301
```

Abra [127.0.0.1:8000](http://127.0.0.1:8000). O coletor registra temperatura
e umidade reais em `data/leituras-serial.jsonl` e usa o horário do computador
ao receber cada leitura. A tela segue funcionando na placa. Esse modo utiliza
USB CDC a 115200 baud, sem depender do broker.

### 5. Testar o software sem a placa

Para testar com amostras sintéticas, use uma instância separada e um tópico de teste. Em um terminal:

```bash
python3 -m src.dashboard.server --port 8001 --topic cidade/teste/ambiente --data-file data/leituras-teste.jsonl
```

Em outro terminal:

```bash
python3 -m src.mqtt.publisher --topic cidade/teste/ambiente --count 10 --interval 2
```

Confira o dashboard de teste em [127.0.0.1:8001](http://127.0.0.1:8001). As amostras sintéticas ficam em `data/leituras-teste.jsonl`. Para a coleta física, use o servidor do passo 4 e mantenha o identificador do firmware igual ao parâmetro `--device-id`.

### 6. Configurar o termômetro ST7789 com MQTT

O sketch usado na placa é [termometro_st7789.ino](firmware/termometro_st7789/termometro_st7789.ino).
O diretório `firmware/esp32_c6` corresponde ao protótipo anterior com outra tela.

1. Na montagem testada, o sinal do DHT11 está no **GPIO0**. O módulo recebe 3V3 e GND. Confira as inscrições antes de ligar o USB. A ST7789 usa SCK 7, MOSI 6, CS 14, DC 15, RST 21 e BL 22.
2. No Gerenciador de Placas do Arduino IDE, instale ESP32 da Espressif (versão testada 3.3.12). No Gerenciador de Bibliotecas, instale **ArduinoMqttClient 0.1.8**, **GFX Library for Arduino 1.6.9**, **DHT sensor library 1.4.7** e **Adafruit Unified Sensor 1.1.15**. O pacote da placa fornece WiFi e SPI.
3. Copie `firmware/termometro_st7789/config.example.h` para `config.h` na mesma pasta. Preencha `WIFI_SSID`, `WIFI_PASSWORD` e `MQTT_HOST` no arquivo local ignorado pelo Git. Use o IPv4 do computador acessível pela placa na mesma rede de 2,4 GHz. O endereço 127.0.0.1 na placa aponta para a própria placa. Mantenha porta 1883, identificador e tópico do exemplo. Sem configuração de rede, a tela e a saída USB funcionam sozinhas.
4. Inicie o broker e o servidor dos passos 3 e 4. No Arduino IDE, abra o sketch, escolha ESP32C6 Dev Module, habilite USB CDC On Boot para a porta nativa e grave na placa.
5. Confira no monitor a 115200 baud a mensagem de conexão ao broker e as medições a cada dois segundos. O relógio depende de acesso a NTP. Com o relógio sincronizado, o firmware envia JSON por MQTT com QoS 1. Após uma interrupção, o cliente tenta reconectar e retoma os próximos envios.
6. Confira o registro em [leitura](http://127.0.0.1:8000/api/leitura), os contadores em [status](http://127.0.0.1:8000/api/status) e os últimos vinte registros em [histórico](http://127.0.0.1:8000/api/historico). As mensagens válidas ficam em `data/leituras-mqtt.jsonl`.

O Eclipse Mosquitto é o processo broker, instalado pela imagem do Docker Compose.
ArduinoMqttClient publica na placa. O servidor Python usa o cliente Paho, instalado com o projeto no passo 2.

### 7. Executar os testes automatizados

```bash
python3 -m unittest discover -s tests -v
```

A suíte verifica geração, classificação, persistência, validação do payload MQTT, rejeição de valores inválidos, ausência inicial de leitura, deduplicação e o caminho completo `payload MQTT → repositório → API do dashboard`.

## Reprodução da avaliação do artigo

Com o Mosquitto em execução e o arquivo da coleta USB em `data/leituras-serial.jsonl`, execute:

```bash
python3 -m scripts.analisar_serie data/leituras-serial.jsonl
python3 -m scripts.avaliar_mqtt data/leituras-serial.jsonl --saida data/ensaio-mqtt.json
```

A análise compara a última leitura com janelas de vinte registros. O segundo comando cria um tópico exclusivo e inicia o consumidor e a API em uma porta local temporária. Ele aguarda a confirmação da assinatura antes do primeiro envio, compara as respostas HTTP e a sequência gravada com a entrada e informa a mediana, o percentil 95 e o máximo em milissegundos. Para repetir a avaliação, escolha outro arquivo de saída a cada execução. O tempo inclui MQTT, processamento e HTTP local. O ensaio preserva os horários originais e envia uma mensagem por vez, sem esperar o intervalo físico entre amostras. Os arquivos de medição locais ficam fora do Git.

## Teste de uma coleta ao vivo

Com broker, servidor e ESP32-C6 em execução, abra outro terminal e rode:

```bash
python3 -m scripts.teste_experimental \
  --duration 300 \
  --sensor-interval 2 \
  --poll-interval 1 \
  --output data/resultado-experimento.json
```

O ensaio de cinco minutos espera 150 mensagens e calcula:

- quantidade recebida e quantidade única;
- mensagens duplicadas;
- completude percentual;
- latência média e máxima entre coleta e consulta.

Use os horários de uma sessão ao vivo para calcular o atraso desde a aquisição. Esse cálculo não se aplica à reprodução de registros históricos.

## Teste rápido sem MQTT

Para verificar apenas o dashboard com a fonte virtual direta:

```bash
python3 -m src.dashboard.server --source virtual
```

Esse modo é útil para diagnóstico, mas não comprova o fluxo MQTT exigido na Entrega 3.

## Encerrar os serviços

Encerre o servidor com `Ctrl+C` e pare o broker:

```bash
docker compose down
```

## Limitações atuais

- O DHT11 é adequado à prova de conceito, mas sua exatidão e resolução não substituem um instrumento calibrado.
- O broker fornecido é destinado à rede local de demonstração.
- Os resultados físicos dependem da montagem e da execução do experimento com o hardware.
- O histórico utiliza arquivo local; uma implantação maior deve usar banco de séries temporais.

## Licença

Distribuído sob a licença MIT. Consulte [LICENSE](LICENSE).
