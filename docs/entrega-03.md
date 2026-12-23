# Validação do projeto IN1061

**Jairo Marinho · Centro de Informática da UFPE**

## Fluxo em operação

O DHT11 envia temperatura e umidade ao ESP32-C6. A placa atualiza a tela ST7789 e informa o par de medidas ao computador pela porta USB CDC. O [leitor serial](../src/integracao/serial.py) valida a linha, registra o horário de recepção em UTC e entrega a amostra ao [publicador Paho](../src/mqtt/fonte.py). O broker Eclipse Mosquitto encaminha a mensagem MQTT ao [assinante](../src/mqtt/consumer.py). A aplicação consulta o servidor por HTTP. O servidor mantém o histórico mesmo quando o navegador está fechado.

```mermaid
flowchart LR
    A[DHT11] --> B[ESP32-C6]
    B --> T[Tela ST7789]
    B -->|USB CDC| C[Publicador Python]
    F[Base real JSONL] --> V[Sensor virtual]
    V -->|MQTT QoS 1| M
    C -->|MQTT QoS 1| M[Broker Mosquitto]
    M --> S[Assinante e API]
    S --> H[Histórico JSONL]
    S -->|HTTP| D[Dashboard]
```

## Ensaio físico de 21/12/2026

O assinante gravou [301 leituras](../evidencias/dados/placa.jsonl) entre 19h08min13,547s e 19h18min13,545s no horário de Recife. As [318 confirmações](../evidencias/dados/confirmacoes.jsonl) incluem 17 publicações anteriores à assinatura. As 301 seguintes correspondem ao arquivo do assinante em ordem e conteúdo. A temperatura variou de 30,8 a 31,3 °C e a umidade de 65 a 66%. O [recorte original](../exemplos/usb-mqtt-2026-12-21.jsonl) conserva as primeiras 90 leituras. O relógio do computador marca a recepção USB.

O teste da interface acompanhou a mudança de horário, o contador de mensagens, oito pontos no gráfico e cinco entradas no histórico. O dashboard indica leituras com mais de quinze segundos. Um valor que se repete com um novo horário constitui uma nova observação.

O firmware compilou para ESP32C6 Dev Module com USB CDC On Boot habilitado, núcleo Espressif 3.3.12 e [ArduinoMqttClient 0.1.8](../firmware/termometro_st7789/termometro_st7789.ino#L12). A placa usou o firmware serial que já estava em funcionamento. O teste ao vivo validou USB e MQTT local, com Eclipse Paho 2.2.0 e Mosquitto 2.1.4 no Mac. A publicação direta por Wi-Fi com ArduinoMqttClient permanece uma opção separada, sem validação física neste ensaio.

## Sensor virtual e conferência do transporte

A [base de 10/12/2026](../exemplos/sala-2026-12-10.jsonl) contém 3.747 medições físicas. O sensor virtual lê os registros em ordem, preserva identidade, local, valores e datas e publica no tópico `cidade/reproducao/ambiente`. A tela informa que os dados são históricos. Essa demonstração é independente do gerador de números aleatórios disponível para testes unitários.

Para medir a integridade da transmissão, o módulo `scripts.avaliar_mqtt` usa um tópico temporário, espera a assinatura e solicita a leitura HTTP após cada publicação confirmada. Ao final, compara toda a sequência gravada com a base. Nas cinco repetições de 20/12/2026, o serviço recebeu 18.735 mensagens no total. O teste complementar de 21/12/2026 reproduziu os 3.747 eventos com 3.747 registros únicos e zero duplicatas consecutivas. As cinco primeiras execuções correspondem a R1 a R5 em Docker. A sexta, com o broker nativo, corresponde a R6 na Tabela 1 do artigo.

## Reteste após gravação em 22/12/2026

O VS Code executou o Arduino CLI para gravar o ESP32-C6 com USB CDC habilitado. O esptool verificou a gravação e reiniciou a placa. O publicador Paho enviou as medições ao Mosquitto pelo tópico USB com QoS 1. Em uma janela de 60 segundos, o assinante registrou 30 das 30 mensagens esperadas, todas distintas. O DHT11 indicou de 23,8 a 24,1 °C e 44% de umidade. A interface atualizou o horário, a contagem, o gráfico e a lista.

Em tópico isolado, a reprodução de 3.747 registros também terminou sem duplicatas. Os [dados de 22 de dezembro](../evidencias/README.md) ficam separados das seis execuções da tabela. Não houve teste de publicação direta por Wi-Fi.

## Como verificar

Consulte o [guia de execução](../README.md) e execute as tarefas de demonstração ou os comandos abaixo na pasta do projeto com o ambiente virtual ativo.

```bash
python evidencias/verificar.py
python -m unittest discover -s tests -v
python -m scripts.analisar_serie exemplos/sala-2026-12-10.jsonl
```

Com o broker ativo, use outro terminal para executar o teste de integridade:

```bash
python -m scripts.avaliar_mqtt exemplos/sala-2026-12-10.jsonl --saida data/reteste.json
```

Com a placa e a demonstração USB ativas, execute `python -m scripts.conferir_mqtt`. O resultado esperado inclui a versão das bibliotecas, duas leituras com horários diferentes e os contadores da API. O indicador de leitura atual deve permanecer ativo enquanto a placa fornece dados válidos.
