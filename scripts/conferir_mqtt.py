"""Confere dependências e duas leituras sucessivas no dashboard local."""
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import subprocess
import time

import paho.mqtt.client as mqtt
from urllib.request import urlopen


def consultar(rota):
    with urlopen(f"http://127.0.0.1:8000/api/{rota}", timeout=3) as resposta:
        return json.load(resposta)


def main():
    broker = shutil.which("mosquitto") or "work/broker/build/src/mosquitto"
    if Path(broker).is_file():
        ajuda = subprocess.run([broker, "-h"], capture_output=True, text=True, timeout=4)
        print("Broker local —", ajuda.stdout.splitlines()[0], "—", broker)
    else:
        print("Mosquitto local não encontrado. Verifique o contêiner ou o serviço externo.")
    print("Cliente USB — Eclipse Paho", version("paho-mqtt"), "—", mqtt.__file__)
    biblioteca = Path.home() / "Documents/Arduino/libraries/ArduinoMqttClient"
    dados = biblioteca / "library.properties"
    if dados.is_file() and (biblioteca / "src/ArduinoMqttClient.h").is_file():
        info = dict(linha.split("=", 1) for linha in dados.read_text().splitlines() if "=" in linha)
        print("Cliente Wi-Fi opcional — ArduinoMqttClient", info["version"], "—", biblioteca / "src/ArduinoMqttClient.h")
    else:
        print("ArduinoMqttClient não encontrada na pasta padrão do Arduino.")
    fonte = consultar("fonte")
    print("Fonte:", fonte)
    if fonte != {"modo": "mqtt", "topico": "cidade/usb/ambiente"}:
        raise SystemExit("A porta 8000 não está no modo USB + MQTT.")
    anterior = consultar("leitura")
    print("Primeira leitura:", anterior)
    for _ in range(8):
        time.sleep(1)
        atual = consultar("leitura")
        if atual["data_hora"] != anterior["data_hora"]:
            print("Nova leitura:", atual)
            print("Contadores:", consultar("status"))
            return
    raise SystemExit("Sem nova amostra em oito segundos. Confira o USB e o broker.")


if __name__ == "__main__":
    main()
