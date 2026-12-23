"""Recalcula as estatísticas da avaliação a partir dos arquivos da entrega."""
import json
from bisect import bisect_right
from datetime import datetime
from pathlib import Path
from statistics import median, quantiles

dados = Path(__file__).resolve().parent / "dados"

def ler(nome):
    return [json.loads(linha) for linha in (dados / nome).read_text(encoding="utf-8").splitlines()]

def analisar(serie):
    datas = [datetime.fromisoformat(item["data_hora"]) for item in serie]
    ms = [round((t - datas[0]).total_seconds() * 1000) for t in datas]
    intervalos = [b - a for a, b in zip(ms, ms[1:])]
    assert min(intervalos) > 0
    print(len(ms), "registros. Intervalo mínimo, mediano e máximo (ms)", min(intervalos), median(intervalos), max(intervalos))
    for campo in ("temperatura_c", "umidade_percentual"):
        valores = [item[campo] for item in serie]
        print(campo, min(valores), "a", max(valores))
    for periodo in (2, 3, 5, 10, 30, 60):
        for k in (1, 20):
            totais = []
            for fase in range(periodo):
                vistos = set()
                for t in range(fase * 1000, ms[-1] + 1, periodo * 1000):
                    fim = bisect_right(ms, t)
                    vistos.update(range(max(0, fim - k), fim))
                totais.append(len(vistos))
            cobertura = 100 * sum(totais) / (periodo * len(ms))
            print(f"P={periodo}s, k={k}, cobertura média {cobertura:.2f}%", totais if periodo == 3 else "")

placa = ler("placa.jsonl")
publicacoes = ler("confirmacoes.jsonl")
assert len(placa) == 301 and len(publicacoes) == 318
assert publicacoes[17:] == placa
print("21/12/2026. As 301 mensagens após as 17 iniciais coincidem em conteúdo e ordem.")
analisar(placa)
assert placa[:90] == ler("../../exemplos/usb-mqtt-2026-12-21.jsonl")
historico = ler("../../exemplos/sala-2026-12-10.jsonl")
assert len(historico) == 3747
print("10/12/2026")
analisar(historico)
print("Reprodução local. Mediana, percentil 95 e máximo em ms")
for n in range(1, 7):
    ensaio = json.loads((dados / f"R{n}.json").read_text(encoding="utf-8"))
    tempos = ensaio["tempos_ms"]
    assert len(tempos) == ensaio["publicadas"] == ensaio["mensagens_recebidas"] == ensaio["mensagens_unicas"] == len(historico)
    assert ensaio["duplicatas"] == 0
    p95 = quantiles(tempos, n=100, method="inclusive")[94]
    print(f"R{n}  {median(tempos):.3f}  {p95:.3f}  {max(tempos):.3f}")

print("22/12/2026. Reteste independente após a gravação.")
reteste = ler("usb-22.jsonl")
contadores = json.loads((dados / "metricas-usb-22.json").read_text())
assert len(reteste) == contadores["mensagens_unicas"] == contadores["mensagens_recebidas"] == 30
assert contadores["duplicatas"] == 0
inicio = datetime.fromisoformat(contadores["inicio_utc"])
horas = [datetime.fromisoformat(r["data_hora"]) for r in reteste]
assert horas == sorted(set(horas))
assert inicio <= horas[0] and (horas[-1] - inicio).total_seconds() < contadores["duracao_s"]
assert {r["umidade_percentual"] for r in reteste} == {44.0}
temperaturas = [r["temperatura_c"] for r in reteste]
assert (min(temperaturas), max(temperaturas)) == (23.8, 24.1)
extra = json.loads((dados / "reproducao-22.json").read_text())
assert extra["publicadas"] == extra["mensagens_recebidas"] == extra["mensagens_unicas"] == len(historico)
assert len(extra["tempos_ms"]) == len(historico) and extra["duplicatas"] == 0
print("30 registros físicos e 3.747 na reprodução adicional, sem duplicatas.")
