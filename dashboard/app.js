const estado = {
  leituras: [],
  maximo: 8,
};

const elementos = {
  conexao: document.querySelector(".conexao"),
  textoConexao: document.querySelector("#texto-conexao"),
  identificador: document.querySelector("#identificador"),
  local: document.querySelector("#local"),
  atualizacao: document.querySelector("#atualizacao"),
  temperatura: document.querySelector("#temperatura"),
  umidade: document.querySelector("#umidade"),
  situacao: document.querySelector("#situacao"),
  linha: document.querySelector("#linha-grafico"),
  pontos: document.querySelector("#pontos-grafico"),
  historico: document.querySelector("#historico"),
  escalaMax: document.querySelector("#escala-max"),
  escalaMeio: document.querySelector("#escala-meio"),
  escalaMin: document.querySelector("#escala-min"),
};

function formatarSituacao(situacao) {
  const nomes = { confortavel: "Confortável", umidade_alta: "Umidade alta",
    umidade_baixa: "Umidade baixa", calor: "Calor", frio: "Frio" };
  return nomes[situacao] ?? "Sem classificação";
}

function desenharGrafico() {
  if (estado.leituras.length === 0) return;

  const largura = 610;
  const inicioX = 45;
  const baseY = 185;
  const altura = 165;
  const passo = estado.leituras.length === 1 ? 0 : largura / (estado.leituras.length - 1);
  const temperaturas = estado.leituras.map((leitura) => leitura.temperatura_c);
  const minimo = Math.floor(Math.min(...temperaturas)) - 1;
  const maximo = Math.ceil(Math.max(...temperaturas)) + 1;
  elementos.escalaMax.textContent = `${maximo}°`;
  elementos.escalaMeio.textContent = `${(maximo + minimo) / 2}°`;
  elementos.escalaMin.textContent = `${minimo}°`;

  const pontos = estado.leituras.map((leitura, indice) => {
    const x = inicioX + indice * passo;
    const y = baseY - ((leitura.temperatura_c - minimo) / (maximo - minimo)) * altura;
    return { x, y };
  });

  elementos.linha.setAttribute("points", pontos.map(({ x, y }) => `${x},${y}`).join(" "));
  elementos.pontos.innerHTML = pontos
    .map(({ x, y }) => `<circle class="ponto-grafico" cx="${x}" cy="${y}" r="5" />`)
    .join("");
}

function atualizarHistorico() {
  elementos.historico.innerHTML = [...estado.leituras]
    .reverse()
    .slice(0, 5)
    .map((leitura) => {
      const horario = new Date(leitura.data_hora).toLocaleTimeString("pt-BR");
      return `<li><div><strong>${leitura.temperatura_c} °C · ${leitura.umidade_percentual}%</strong><span>${formatarSituacao(leitura.situacao)}</span></div><span>${horario}</span></li>`;
    })
    .join("");
}

function exibirLeitura(leitura) {
  const chave = `${leitura.identificador}:${leitura.data_hora}`;
  const ultima = estado.leituras.at(-1);
  const chaveUltima = ultima ? `${ultima.identificador}:${ultima.data_hora}` : null;
  if (chave !== chaveUltima) {
    estado.leituras.push(leitura);
    estado.leituras = estado.leituras.slice(-estado.maximo);
  }

  elementos.identificador.textContent = leitura.identificador;
  elementos.local.textContent = leitura.local;
  elementos.atualizacao.textContent = new Date(leitura.data_hora).toLocaleTimeString("pt-BR");
  elementos.temperatura.textContent = leitura.temperatura_c.toFixed(1);
  elementos.umidade.textContent = leitura.umidade_percentual.toFixed(1);
  elementos.situacao.textContent = formatarSituacao(leitura.situacao);
  elementos.conexao.className = "conexao ativa";
  const idadeMs = Date.now() - new Date(leitura.data_hora).getTime();
  if (idadeMs > 15000) {
    elementos.conexao.className = "conexao";
    elementos.textoConexao.textContent = "Leitura desatualizada";
  } else {
    elementos.textoConexao.textContent = "Leitura recebida";
  }

  desenharGrafico();
  atualizarHistorico();
}

async function atualizarFonte() {
  const origem = document.querySelector("#origem");
  const contagem = document.querySelector("#contagem");
  try {
    const resposta = await fetch("/api/fonte", { cache: "no-store" });
    const { modo, topico } = await resposta.json();
    const fontes = {
      "cidade/usb/ambiente": "ESP32-C6 + DHT11 via USB",
      "cidade/reproducao/ambiente": "Reprodução de medições reais",
      "cidade/teste/ambiente": "Teste com dados sintéticos",
    };
    if (modo === "virtual") {
      origem.textContent = "Simulação local · dados sintéticos";
      contagem.textContent = "";
      return;
    }
    origem.textContent = modo === "serial" ? "USB direto" :
      [fontes[topico], "MQTT", topico].filter(Boolean).join(" · ");
    const status = await fetch("/api/status", { cache: "no-store" });
    const { mensagens_unicas, duplicatas } = await status.json();
    contagem.textContent = mensagens_unicas + " leituras únicas · " + duplicatas + " duplicatas";
  } catch {
    contagem.textContent = "Contadores indisponíveis";
  }
}

async function obterLeitura() {
  atualizarFonte();
  try {
    const resposta = await fetch("/api/leitura", { cache: "no-store" });
    if (resposta.status === 503) {
      elementos.conexao.className = "conexao";
      elementos.textoConexao.textContent = "Aguardando sensor";
      return;
    }
    if (!resposta.ok) throw new Error("Falha ao consultar o coletor");
    const leitura = await resposta.json();
    const historico = await fetch("/api/historico", { cache: "no-store" });
    if (historico.ok) {
      const { leituras } = await historico.json();
      if (leituras.length) {
        estado.leituras = leituras.slice(-estado.maximo);
        exibirLeitura(estado.leituras.at(-1));
        return;
      }
    }
    exibirLeitura(leitura);
  } catch (erro) {
    elementos.conexao.className = "conexao erro";
    elementos.textoConexao.textContent = "Sem conexão";
    console.error(erro);
  }
}

obterLeitura();
window.setInterval(obterLeitura, 3000);
