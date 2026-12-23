# Dados de avaliação

Todos os comandos partem da raiz do repositório. O verificador requer apenas a biblioteca padrão do Python. Execute sem a opção de otimização para manter as verificações por assert.

```bash
python evidencias/verificar.py
```

| Data em Recife | Arquivos | O que conferir |
| --- | --- | --- |
| 10/12/2026 | [Série histórica](../exemplos/sala-2026-12-10.jsonl) | 3.747 registros reais. A simulação varia o período das consultas e o número de leituras por resposta. |
| 20 e 21/12 | R1.json a R6.json em [dados](dados/) | Cada arquivo traz 3.747 tempos em ms entre a publicação e a resposta HTTP local. A Tabela 1 usa cinco execuções em Docker e uma nativa. |
| 21/12 | [Publicações confirmadas](dados/confirmacoes.jsonl) e [assinante](dados/placa.jsonl) | Desconte os 17 envios anteriores à assinatura. Compare as 301 mensagens restantes em ordem, incluindo os horários. |
| 22/12 | [Reteste USB](dados/usb-22.jsonl) e [contadores](dados/metricas-usb-22.json) | Janela de 60 segundos a partir das 21h16min21s. Os horários em UTC já correspondem ao dia 23. A latência desta consulta inclui a espera até a próxima sondagem da API. |
| 22/12 | [Reprodução adicional](dados/reproducao-22.json) | Validação em tópico separado, fora da Tabela 1. |

Para repetir o teste da interface, inicie o dashboard USB como descrito no [README](../README.md), aguarde pelo menos oito registros e, em outro terminal com Node.js 20 ou posterior, execute os comandos abaixo. O teste carrega somente o dashboard local, executa seu JavaScript no jsdom e verifica os elementos atualizados.

```bash
npm install --prefix work jsdom@26
NODE_PATH="$PWD/work/node_modules" node evidencias/test-ui.cjs
```
