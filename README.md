# Monitoramento ambiental com ESP32-C6, DHT11 e MQTT

**Jairo Marinho · CIn-UFPE · IN1061**

A aplicação acompanha temperatura e umidade em uma sala de aula. Uma leitura pode ficar de fora do gráfico quando o sensor mede a cada dois segundos e o navegador consulta apenas o valor mais recente a cada três. Para recuperar as medições intermediárias, o dashboard consulta também o histórico da plataforma.

[Artigo final em PDF](docs/artigo/IN1061-Jairo-Marinho.pdf) · [Projeto para o Overleaf](docs/artigo/IN1061-Overleaf.zip) · [Validação do sistema](docs/entrega-03.md) · [Dados e verificação dos experimentos](evidencias/README.md)

## Demonstração para avaliação

A demonstração usa **3.747 medições reais** do DHT11 de 10/12/2026, incluídas em [exemplos/sala-2026-12-10.jsonl](exemplos/sala-2026-12-10.jsonl). Funciona sem a placa e sem credenciais Wi-Fi. Requer Python 3.10 ou superior e Eclipse Mosquitto disponível no PATH ou Docker com Compose em execução. No macOS ou Linux, execute no terminal:

```bash
git clone https://github.com/JairoMarinho/sensor-ambiental-virtual.git
cd sensor-ambiental-virtual
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m scripts.demonstrar
```

Abra [127.0.0.1:8001](http://127.0.0.1:8001/). O sensor virtual publica uma linha a cada dois segundos, na ordem da coleta e com a data original. O aviso **Leitura desatualizada** é esperado na reprodução. A primeira amostra contém 22,6 °C e 71% de umidade. O contador avança mesmo quando os valores se repetem. A reprodução completa leva cerca de duas horas. Use Ctrl+C para encerrar a qualquer momento.

O comando usa um broker existente na porta 1883 ou inicia o Mosquitto local. Se necessário, recorre ao Docker Compose. O contêiner pode ser encerrado com `docker compose down` na pasta do projeto. O endereço 127.0.0.1 sempre aponta para o computador que executa o projeto.

## Leituras ao vivo no VS Code

No macOS, com o comando `code` disponível no PATH, um duplo clique em [Abrir no VS Code.command](Abrir%20no%20VS%20Code.command) na pasta baixada abre o firmware na inclusão de ArduinoMqttClient, mostra a biblioteca instalada na pasta padrão e inicia ou reabre a demonstração USB. Se o dashboard já estiver ativo, o atalho também abre a conferência das leituras.

Como alternativa, com o ambiente preparado, abra a pasta do repositório. Conecte a placa com o [firmware do termômetro](firmware/termometro_st7789/termometro_st7789.ino) e feche o Monitor Serial. Use **Terminal → Executar Tarefa** no VS Code.

| Tarefa IN1061 | O que faz |
| --- | --- |
| Gravar o termômetro ESP32-C6 por USB (macOS) | Compila e grava a placa pelo Arduino IDE instalado em Aplicativos. Feche o monitor e encerre a tarefa do dashboard antes de informar a porta USB da placa. |
| Dashboard ao vivo (USB + MQTT) | Abre o servidor na porta 8000 e publica as leituras da placa pelo computador. No Mac, use também ⇧⌘B. |
| Mostrar bibliotecas e conferir leituras MQTT | Mostra as versões do Mosquitto local, do ArduinoMqttClient e do Paho, a origem, dois horários distintos e os contadores. |
| Reproduzir a base real sem a placa | Inicia a demonstração histórica na porta 8001. |
| Testes automatizados | Executa os testes locais. |

No terminal com a `.venv` ativa, o equivalente para a placa é:

```bash
python -m scripts.demonstrar --usb
```

No macOS, a seleção automática usa a porta `cu.usbmodem` quando há somente uma. Se houver mais de uma, execute `ls /dev/cu.usbmodem*` e informe a correta, por exemplo `python -m scripts.demonstrar --usb --porta /dev/cu.usbmodem1401`. No Linux, use `--porta /dev/ttyACM0` ou a porta identificada. O leitor serial requer um sistema POSIX.

Abra [dashboard ao vivo](http://127.0.0.1:8000/), [leitura](http://127.0.0.1:8000/api/leitura), [histórico](http://127.0.0.1:8000/api/historico), [origem](http://127.0.0.1:8000/api/fonte) e [contadores](http://127.0.0.1:8000/api/status). Em outro terminal, rode `.venv/bin/python -m scripts.conferir_mqtt`. A temperatura pode permanecer estável. Confira se o horário muda e o contador aumenta. Se o USB mudar de porta, encerre a execução anterior antes de selecionar a nova.

## Componentes e caminhos de comunicação

| Origem | Publicação | Tópico MQTT |
| --- | --- | --- |
| DHT11 e ESP32-C6 via USB | O computador recebe pela serial e publica com Eclipse Paho | `cidade/usb/ambiente` |
| Sensor virtual com a base real | O publicador Python preserva os valores e horários originais | `cidade/reproducao/ambiente` |
| Placa via Wi-Fi, opcional | Cliente ArduinoMqttClient no firmware, requer configuração e validação física separada | `cidade/sala-01/ambiente` |

A **plataforma IoT** reúne o broker Eclipse Mosquitto, o assinante Python, a validação, o armazenamento JSONL e a API HTTP. O [publicador](src/mqtt/fonte.py) exige confirmação MQTT com QoS 1. O [assinante](src/mqtt/consumer.py) registra as mensagens únicas e as disponibiliza à aplicação. Os dados ao vivo ficam em `data/leituras-usb-mqtt.jsonl` e os reproduzidos em `data/leituras-reproducao-mqtt.jsonl`.

O **dashboard** em HTML, CSS e JavaScript consulta a API a cada três segundos. O serviço mantém 120 registros em memória e devolve até vinte por consulta. O gráfico usa oito leituras e a lista, cinco. A interface sinaliza amostras com mais de quinze segundos.

[Verificação da integração e resultados](docs/entrega-03.md) · [Dependências Python](pyproject.toml) · [Tarefas do VS Code](.vscode/tasks.json)

## Estrutura de pastas

```text
.
├── dashboard/                    # Interface web
├── data/                         # Leituras e resultados locais
├── exemplos/                     # Base real para reproduzir a avaliação
├── docs/                         # Documentos das entregas
├── firmware/termometro_st7789/    # ESP32-C6, DHT11, tela e cliente MQTT
├── infra/mosquitto/              # Configuração do broker local
├── scripts/                      # Demonstração, diagnóstico e avaliação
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

Os três tópicos usam o mesmo formato JSON. Exemplo de estrutura:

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

## Configurar o termômetro ST7789 com MQTT

A [regra do visor](firmware/termometro_st7789/classificacao.h) e a classificação da API usam a temperatura antes de arredondá-la para o visor. A partir de 30 °C a condição é calor e até 18 °C é frio. Entre esses limites, umidade a partir de 80% ou até 30% gera aviso de umidade alta ou baixa. Os demais casos recebem o rótulo convencional “Confortável”.

O sketch usado na placa é [termometro_st7789.ino](firmware/termometro_st7789/termometro_st7789.ino).
O diretório `firmware/esp32_c6` corresponde ao protótipo anterior com outra tela.

1. Na montagem testada, o sinal do DHT11 está no **GPIO0**. O módulo recebe 3V3 e GND. Confira as inscrições antes de ligar o USB. A ST7789 usa SCK 7, MOSI 6, CS 14, DC 15, RST 21 e BL 22.
2. No Gerenciador de Placas do Arduino IDE, instale ESP32 da Espressif (versão testada 3.3.12). No Gerenciador de Bibliotecas, instale **ArduinoMqttClient 0.1.8**, **GFX Library for Arduino 1.6.9**, **DHT sensor library 1.4.7** e **Adafruit Unified Sensor 1.1.15**. O pacote da placa fornece WiFi e SPI.
3. Para USB, abra o sketch no Arduino IDE, selecione ESP32C6 Dev Module, habilite USB CDC On Boot e grave na placa caso ainda esteja sem o termômetro. O modo USB dispensa credenciais.
4. Para Wi-Fi opcional, copie `firmware/termometro_st7789/config.example.h` para `config.h` na mesma pasta. Preencha `WIFI_SSID`, `WIFI_PASSWORD` e `MQTT_HOST` no arquivo local ignorado pelo Git. Use o IPv4 do computador acessível pela placa na mesma rede de 2,4 GHz. O endereço 127.0.0.1 na placa aponta para a própria placa. Mantenha porta 1883, identificador e tópico do exemplo. Sem configuração de rede, a tela e a saída USB funcionam sozinhas.
5. Apenas para testar a publicação direta por Wi-Fi, use uma rede isolada e confiável. Encerre a demonstração local, defina MQTT_BIND como o IP de rede do computador e execute `docker compose up -d broker`. O broker de demonstração aceita conexões anônimas. O padrão do Compose restringe a porta ao próprio computador. Inicie `python -m src.dashboard.server --source mqtt --device-id esp32-c6-sala-01`. No Arduino IDE, abra o sketch, escolha ESP32C6 Dev Module, habilite USB CDC On Boot para a porta nativa e grave na placa.
6. Confira no monitor a 115200 baud a mensagem de conexão ao broker e as medições a cada dois segundos. O relógio depende de acesso a NTP. Com o relógio sincronizado, o firmware envia JSON por MQTT com QoS 1. Após uma interrupção, o cliente tenta reconectar e retoma os próximos envios.
7. Confira o registro em [leitura](http://127.0.0.1:8000/api/leitura), os contadores em [status](http://127.0.0.1:8000/api/status) e os últimos vinte registros em [histórico](http://127.0.0.1:8000/api/historico). As mensagens válidas ficam em `data/leituras-mqtt.jsonl`.

O broker Eclipse Mosquitto pode ser executado localmente ou pelo Docker Compose.

**Modo USB testado.** O ESP32-C6 envia as medições do DHT11 ao computador pela porta USB. No computador, o publicador Python usa o Eclipse Paho para enviar as mensagens ao broker Eclipse Mosquitto no tópico `cidade/usb/ambiente` com QoS 1. Outro cliente Paho assina o tópico, grava as leituras e as disponibiliza pela API HTTP que o dashboard consulta.

**Modo Wi-Fi opcional.** Com a rede e o broker configurados, o firmware pode usar a biblioteca ArduinoMqttClient para publicar diretamente a partir do ESP32-C6. Essa modalidade ainda requer validação física.

## Executar os testes automatizados

```bash
python3 -m unittest discover -s tests -v
```

Os 17 testes verificam geração, classificação, persistência, validação do payload MQTT, rejeição de valores inválidos, ausência inicial de leitura, deduplicação e o caminho completo `payload MQTT → repositório → API do dashboard`.

## Reprodução da avaliação do artigo

Com o Mosquitto em execução e o arquivo da coleta USB em `exemplos/sala-2026-12-10.jsonl`, execute:

```bash
python3 -m scripts.analisar_serie exemplos/sala-2026-12-10.jsonl
python3 -m scripts.avaliar_mqtt exemplos/sala-2026-12-10.jsonl --saida data/nova-avaliacao.json
```

A análise compara a última leitura com janelas de vinte registros. O segundo comando cria um tópico exclusivo e inicia o consumidor e a API em uma porta local temporária. Ele aguarda a confirmação da assinatura antes do primeiro envio, compara as respostas HTTP e a sequência gravada com a entrada e informa a mediana, o percentil 95 e o máximo em milissegundos. Para repetir a avaliação, escolha outro arquivo de saída a cada execução. O tempo inclui MQTT, processamento e HTTP local. O ensaio preserva os horários originais e envia uma mensagem por vez, sem esperar o intervalo físico entre amostras. Os arquivos de medição locais ficam fora do Git.

## Teste de uma coleta ao vivo

Com a demonstração USB na porta 8000, abra outro terminal com o ambiente ativo e rode:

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
- tempo médio e máximo entre a recepção USB no computador e a primeira consulta HTTP que recuperou cada registro.

No modo USB, o horário do registro é atribuído pelo computador. O cálculo inclui a espera pela consulta e não mede o tempo entre a aquisição no DHT11 e a recepção USB. Na reprodução, o horário original é preservado e esse cálculo de atraso não se aplica.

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
