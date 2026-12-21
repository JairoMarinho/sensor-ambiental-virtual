"""Confere dependências e duas leituras sucessivas no dashboard local."""
from importlib.metadata import version
import json
from pathlib import Path
import time
from urllib.request import urlopen


def consultar(rota):
    with urlopen(f"http://127.0.0.1:8000/api/{rota}", timeout=3) as resposta:
        return json.load(resposta)


def main():
    biblioteca = Path.home() / "Documents/Arduino/libraries/ArduinoMqttClient"
    dados = biblioteca / "library.properties"
    if dados.is_file() and (biblioteca / "src/ArduinoMqttClient.h").is_file():
        info = dict(linha.split("=", 1) for linha in dados.read_text().splitlines() if "=" in linha)
        print("ArduinoMqttClient", info["version"], "—", dados)
    else:
        print("ArduinoMqttClient não encontrada na pasta padrão do Arduino.")
    print("Eclipse Paho para Python", version("paho-mqtt"))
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
