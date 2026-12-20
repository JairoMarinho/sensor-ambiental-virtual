"""Compara consultas periódicas à última leitura da série registrada por USB."""
from argparse import ArgumentParser
from bisect import bisect_right
from datetime import datetime
from pathlib import Path
from statistics import mean, median, stdev

from src.sensor_virtual.storage import carregar_leituras


def analisar(arquivo: Path) -> None:
    registros = carregar_leituras(arquivo)
    instantes = [datetime.fromisoformat(r["data_hora"]) for r in registros]
    ms = [round((t - instantes[0]).total_seconds() * 1000) for t in instantes]
    intervalos = [b - a for a, b in zip(ms, ms[1:])]
    if not intervalos or min(intervalos) <= 0:
        raise ValueError("A série deve conter ao menos duas amostras em ordem crescente")
    print("Registros, duração (s), mediana dos intervalos (ms):",
          len(registros), ms[-1] / 1000, median(intervalos))
    for i, intervalo in enumerate(intervalos):
        if intervalo > 3000:
            print("Lacuna:", instantes[i].isoformat(), intervalo / 1000)
    for campo in ("temperatura_c", "umidade_percentual"):
        serie = [r[campo] for r in registros]
        print(campo, min(serie), median(serie), mean(serie), stdev(serie), max(serie))
    for periodo in (2, 3, 5, 10, 30, 60):
        cobertura = []
        cobertura_historico = []
        picos_atuais = []
        for fase in range(periodo):
            consultas = range(fase * 1000, ms[-1] + 1, periodo * 1000)
            indices = [bisect_right(ms, t) - 1 for t in consultas]
            recentes = {i for i, t in zip(indices, consultas) if t - ms[i] <= 15000}
            picos_atuais.append(max(registros[i]["temperatura_c"] for i in recentes))
            janela = {j for i in indices for j in range(max(0, i - 19), i + 1)}
            cobertura.append(100 * len(set(indices)) / len(ms))
            cobertura_historico.append(100 * len(janela) / len(ms))
        print(periodo, "última / histórico (%):", mean(cobertura), mean(cobertura_historico),
              "fases com pico atual:", sum(p >= 30 for p in picos_atuais), periodo)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("arquivo", type=Path)
    analisar(parser.parse_args().arquivo)
