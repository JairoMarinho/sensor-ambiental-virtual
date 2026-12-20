"""Reproduz uma série física em um tópico isolado e verifica a API e o arquivo."""
import argparse
from contextlib import ExitStack
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
from statistics import median, quantiles
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, perf_counter_ns, sleep
from urllib.request import urlopen
from uuid import uuid4

import paho.mqtt.client as mqtt

from src.dashboard.server import criar_manipulador
from src.integracao.leituras import RepositorioLeituras, normalizar_leitura
from src.mqtt.consumer import ConsumidorMQTT
from src.sensor_virtual.storage import carregar_leituras


def ensaio(dados, broker, porta, saida):
    topico = f"cidade/ensaio/{uuid4().hex}"
    repo = RepositorioLeituras()
    with TemporaryDirectory() as pasta, ExitStack() as recursos:
        historico = Path(pasta) / "recebidas.jsonl"
        consumidor = ConsumidorMQTT(repo, broker, porta, topico, historico)
        consumidor.iniciar()
        recursos.callback(consumidor.encerrar)
        if not consumidor.assinatura_ativa.wait(timeout=10):
            raise RuntimeError("Sem confirmação de assinatura. Verifique o Mosquitto.")
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), criar_manipulador(repo))
        recursos.callback(servidor.server_close)
        Thread(target=servidor.serve_forever, daemon=True).start()
        recursos.callback(servidor.shutdown)
        base = f"http://127.0.0.1:{servidor.server_port}/api"
        cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        cliente.connect(broker, porta)
        cliente.loop_start()
        recursos.callback(cliente.loop_stop)
        recursos.callback(cliente.disconnect)
        tempos = []
        for indice, dado in enumerate(dados, start=1):
            payload = json.dumps(dado, ensure_ascii=False).encode()
            inicio = perf_counter_ns()
            envio = cliente.publish(topico, payload, qos=1)
            envio.wait_for_publish(timeout=5)
            if not envio.is_published():
                raise RuntimeError(f"Publicação {indice} sem PUBACK")
            limite = monotonic() + 5
            while repo.estatisticas()["mensagens_recebidas"] < indice:
                if monotonic() >= limite:
                    raise TimeoutError(f"Registro {indice} não recebido")
                sleep(0.001)
            with urlopen(base + "/leitura", timeout=3) as resposta:
                recebido = json.load(resposta)
            tempos.append((perf_counter_ns() - inicio) / 1e6)
            if recebido != dado:
                raise ValueError(f"API divergente na posição {indice}")
        with urlopen(base + "/status", timeout=3) as resposta:
            status = json.load(resposta)
        recursos.close()
        if carregar_leituras(historico) != dados:
            raise ValueError("O histórico persistido difere da sequência publicada")
        resultado = {
            **status, "publicadas": len(dados), "mediana_ms": median(tempos),
            "p95_ms": quantiles(tempos, n=100, method="inclusive")[94],
            "maximo_ms": max(tempos),
        }
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_text(json.dumps({**resultado, "tempos_ms": tempos}) + "\n")
        print(json.dumps(resultado, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivo", type=Path)
    parser.add_argument("--broker", default="127.0.0.1")
    parser.add_argument("--porta", type=int, default=1883)
    parser.add_argument("--saida", type=Path, default=Path("data/ensaio-mqtt.json"))
    args = parser.parse_args()
    dados = [normalizar_leitura(item) for item in carregar_leituras(args.arquivo)]
    if len(dados) < 2:
        parser.error("Forneça ao menos duas medições distintas")
    ensaio(dados, args.broker, args.porta, args.saida)
