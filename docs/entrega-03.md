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

O [trecho de 90 leituras consecutivas](../exemplos/usb-mqtt-2026-12-21.jsonl) corresponde aos primeiros registros do assinante nesta sessão. O intervalo vai de 19h08min13,547s a 19h11min11,546s no horário de Recife. A temperatura oscilou entre 30,8 e 31,3 °C, e a umidade permaneceu em 65%. Os 90 registros coincidiram, em ordem e conteúdo, com os eventos confirmados pelo broker no tópico `cidade/usb/ambiente`. Cada horário é distinto. A aquisição usa um único relógio no computador e não mede o atraso entre o DHT11 e a porta USB.

O teste da interface acompanhou a mudança de horário, o contador de mensagens, oito pontos no gráfico e cinco entradas no histórico. O dashboard indica leituras com mais de quinze segundos. Um valor que se repete com um novo horário constitui uma nova observação.

O firmware compilou para ESP32C6 Dev Module com USB CDC On Boot habilitado, núcleo Espressif 3.3.12 e [ArduinoMqttClient 0.1.8](../firmware/termometro_st7789/termometro_st7789.ino#L12). A placa usou o firmware serial que já estava em funcionamento. O teste ao vivo validou USB e MQTT local, com Eclipse Paho 2.2.0 e Mosquitto 2.1.4 no Mac. A publicação direta por Wi-Fi com ArduinoMqttClient permanece uma opção separada, sem validação física neste ensaio.

## Sensor virtual e conferência do transporte

A [base de 10/12/2026](../exemplos/sala-2026-12-10.jsonl) contém 3.747 medições físicas. O sensor virtual lê os registros em ordem, preserva identidade, local, valores e datas e publica no tópico `cidade/reproducao/ambiente`. A tela informa que os dados são históricos. Essa demonstração é independente do gerador de números aleatórios disponível para testes unitários.

Para medir a integridade da transmissão, o módulo `scripts.avaliar_mqtt` usa um tópico temporário, espera a assinatura e solicita a leitura HTTP após cada publicação confirmada. Ao final, compara toda a sequência gravada com a base. Nas cinco repetições de 20/12/2026, o serviço recebeu 18.735 mensagens no total. O teste complementar de 21/12/2026 reproduziu os 3.747 eventos com 3.747 registros únicos e zero duplicatas consecutivas. Os tempos desse reteste são independentes das cinco repetições do artigo.

## Como verificar

Consulte o [guia de execução](../README.md) e execute as tarefas de demonstração ou os comandos abaixo na pasta do projeto com o ambiente virtual ativo.

```bash
python -m unittest discover -s tests -v
python -m scripts.analisar_serie exemplos/sala-2026-12-10.jsonl
```

Com o broker ativo, use outro terminal para executar o teste de integridade:

```bash
python -m scripts.avaliar_mqtt exemplos/sala-2026-12-10.jsonl --saida data/reteste.json
```

Com a placa e a demonstração USB ativas, execute `python -m scripts.conferir_mqtt`. O resultado esperado inclui a versão das bibliotecas, duas leituras com horários diferentes e os contadores da API. O indicador de leitura atual deve permanecer ativo enquanto a placa fornece dados válidos.
