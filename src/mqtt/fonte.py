"""Publica no Mosquitto os valores físicos recebidos por USB ou lidos da base."""
import argparse
import json
from pathlib import Path
import time

import paho.mqtt.client as mqtt

from src.integracao.leituras import normalizar_leitura
from src.sensor_virtual.storage import carregar_leituras


def serie(arquivo, intervalo):
    for i, dado in enumerate(carregar_leituras(arquivo)):
        if i and intervalo:
            time.sleep(intervalo)
        yield normalizar_leitura(dado)


def usb(porta, dispositivo):
    from src.integracao.serial import linhas_usb, interpretar

    while True:
        try:
            for linha in linhas_usb(porta):
                try:
                    dado = interpretar(linha, dispositivo)
                except ValueError as erro:
                    print(f"Leitura rejeitada: {erro}")
                    continue
                if dado:
                    yield dado
        except OSError as erro:
            print(f"USB indisponível: {erro}")
        time.sleep(2)


def publicar(cliente, topico, dado):
    envio = cliente.publish(topico, json.dumps(dado, ensure_ascii=False), qos=1)
    if envio.rc != mqtt.MQTT_ERR_SUCCESS:
        raise ConnectionError(mqtt.error_string(envio.rc))
    envio.wait_for_publish(timeout=5)
    if not envio.is_published():
        raise TimeoutError("O broker não confirmou a mensagem em cinco segundos")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    origem = parser.add_mutually_exclusive_group(required=True)
    origem.add_argument("--serial-port", help="Porta USB CDC do ESP32-C6 (macOS/Linux)")
    origem.add_argument("--arquivo", type=Path, help="Série JSONL com horários originais")
    parser.add_argument("--intervalo", type=float, default=2, help="Segundos entre registros do arquivo")
    parser.add_argument("--device-id", default="esp32-c6-sala-01")
    parser.add_argument("--broker", default="127.0.0.1")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--topic")
    args = parser.parse_args()
    if args.intervalo < 0:
        parser.error("O intervalo não pode ser negativo")
    if args.arquivo:
        dados = serie(args.arquivo, args.intervalo)
        topico = args.topic or "cidade/reproducao/ambiente"
    else:
        dados = usb(args.serial_port, args.device_id)
        topico = args.topic or "cidade/usb/ambiente"

    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cliente.connect(args.broker, args.mqtt_port, keepalive=30)
    cliente.loop_start()
    print(f"Fonte: {args.serial_port or args.arquivo} | MQTT QoS 1 | {topico}")
    try:
        for dado in dados:
            if args.arquivo:
                publicar(cliente, topico, dado)
            else:
                try:
                    publicar(cliente, topico, dado)
                except (OSError, RuntimeError) as erro:
                    print(f"USB sem confirmação MQTT: {erro}")
                    continue
            print("PUBACK", json.dumps(dado, ensure_ascii=False), flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        cliente.disconnect()
        cliente.loop_stop()


if __name__ == "__main__":
    main()
