#!/bin/zsh
set -eu
cd "${0:A:h}"
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
code --reuse-window "$PWD"
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv
    .venv/bin/python -m pip install -e .
fi
if [[ -f "$HOME/Documents/Arduino/libraries/ArduinoMqttClient/library.properties" ]]; then
    code --reuse-window --goto "$HOME/Documents/Arduino/libraries/ArduinoMqttClient/library.properties:2"
fi
code --reuse-window --goto "$PWD/firmware/termometro_st7789/termometro_st7789.ino:12"
if curl --silent --fail http://127.0.0.1:8000/api/fonte >/dev/null; then
    mkdir -p work
    .venv/bin/python -m scripts.conferir_mqtt | tee work/bibliotecas-e-leituras.txt
    code --reuse-window "$PWD/work/bibliotecas-e-leituras.txt"
fi
exec .venv/bin/python -u -m scripts.demonstrar --usb
