"""Executa o dashboard com o sensor USB ou a reprodução de uma sessão real."""
import argparse
import json
from contextlib import ExitStack
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
import webbrowser

from src.mqtt.consumer import ConsumidorMQTT
from src.integracao.leituras import RepositorioLeituras

BASE = Path("exemplos/sala-2026-12-10.jsonl")
HOST = "127.0.0.1"


def conectado(porta):
    try:
        with socket.create_connection((HOST, porta), timeout=0.4):
            return True
    except OSError:
        return False


def iniciar_broker(recursos):
    if conectado(1883):
        return
    local = Path("work/broker/build/src/mosquitto")
    broker = shutil.which("mosquitto") or (str(local) if local.is_file() else None)
    if broker:
        processo = subprocess.Popen([broker, "-p", "1883"])
        recursos.callback(processo.wait)
        recursos.callback(processo.terminate)
    elif shutil.which("docker"):
        subprocess.run(["docker", "compose", "up", "-d", "broker"], check=True)
    else:
        raise SystemExit("Inicie o Mosquitto ou instale o Docker com Compose.")
    for _ in range(50):
        if conectado(1883):
            return
        time.sleep(0.2)
    raise SystemExit("Mosquitto indisponível em 127.0.0.1:1883.")


def encontrar_porta():
    portas = sorted(Path("/dev").glob("cu.usbmodem*"))
    if len(portas) != 1:
        raise SystemExit("Informe --porta /dev/cu.usbmodem... para selecionar a ESP32-C6.")
    return str(portas[0])


def executar(args):
    from http.server import ThreadingHTTPServer
    from threading import Thread
    from src.dashboard.server import criar_manipulador

    url = f"http://{HOST}:{args.http}/"
    modo = "usb" if args.usb else "reproducao"
    topico = f"cidade/{modo}/ambiente"
    if conectado(args.http):
        try:
            with urlopen(url + "api/fonte", timeout=2) as resposta:
                mesma_fonte = json.load(resposta).get("topico") == topico
        except (OSError, ValueError, AttributeError):
            mesma_fonte = False
        if not mesma_fonte:
            raise SystemExit(f"Porta {args.http} ocupada por outra fonte. Use --http.")
        print(f"Dashboard já iniciado em {url} — confira a hora da leitura.")
        if not args.sem_navegador:
            webbrowser.open(url)
        return
    if args.usb:
        fonte = ["--serial-port", args.porta or encontrar_porta()]
    else:
        fonte = ["--arquivo", str(BASE), "--intervalo", "2"]
    with ExitStack() as recursos:
        iniciar_broker(recursos)
        repo = RepositorioLeituras()
        arquivo = Path("data") / f"leituras-{modo}-mqtt.jsonl"
        consumidor = ConsumidorMQTT(repo, HOST, 1883, topico, arquivo,
                                    dispositivo="esp32-c6-sala-01")
        consumidor.iniciar()
        recursos.callback(consumidor.encerrar)
        if not consumidor.assinatura_ativa.wait(8):
            raise SystemExit("O broker não confirmou a assinatura.")
        http = ThreadingHTTPServer((HOST, args.http), criar_manipulador(repo, "mqtt", topico))
        recursos.callback(http.server_close)
        Thread(target=http.serve_forever, daemon=True).start()
        recursos.callback(http.shutdown)
        print(f"Dashboard em {url} | {topico} | Ctrl+C para encerrar", flush=True)
        if not args.sem_navegador:
            webbrowser.open(url)
        processo = subprocess.Popen([sys.executable, "-u", "-m", "src.mqtt.fonte", *fonte])
        try:
            if processo.wait() != 0:
                raise SystemExit("Publicador encerrado com erro.")
            if not args.usb:
                print("Reprodução concluída. Use Ctrl+C para encerrar.")
                while True:
                    time.sleep(1)
        finally:
            if processo.poll() is None:
                processo.terminate()
                processo.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--usb", action="store_true", help="Usar o DHT11 conectado por USB")
    parser.add_argument("--porta", help="Porta serial da placa, com --usb")
    parser.add_argument("--http", type=int, help="Porta HTTP (USB 8000, reprodução 8001)")
    parser.add_argument("--sem-navegador", action="store_true")
    args = parser.parse_args()
    if args.porta and not args.usb:
        parser.error("--porta exige --usb")
    args.http = args.http or (8000 if args.usb else 8001)
    try:
        executar(args)
    except KeyboardInterrupt:
        print("Demonstração encerrada.")


if __name__ == "__main__":
    main()
