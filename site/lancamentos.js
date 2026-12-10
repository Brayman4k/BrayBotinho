// Página de lançamentos: /lancamentos/<tipo>?opcao=... (os mesmos links que o bot manda no chat)
const $ = (sel) => document.querySelector(sel);
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

const SEMANA = { esta: "Esta semana", proxima: "Semana que vem" };
const PERIODO = { semana: "Da semana", mes: "Do mês", ano: "Do ano" };
const LISTAS = {
  jogos: { nome: "Jogos da semana", comando: "%jogos", param: "semana", opcoes: SEMANA, ranking: false,
    titulo: (o) => `Jogos que lançam ${o === "proxima" ? "na semana que vem" : "nesta semana"}` },
  topjogos: { nome: "Top jogos", comando: "%topjogos", param: "periodo", opcoes: PERIODO, ranking: true,
    titulo: (o) => `Jogos mais bem avaliados ${PERIODO[o].toLowerCase()}` },
  filmes: { nome: "Estreias", comando: "%filmes", param: "semana", opcoes: SEMANA, ranking: false,
    titulo: (o) => `Estreias nos cinemas ${o === "proxima" ? "na semana que vem" : "nesta semana"}` },
  topfilmes: { nome: "Top filmes", comando: "%topfilmes", param: "periodo", opcoes: PERIODO, ranking: true,
    titulo: (o) => `Filmes mais bem avaliados ${PERIODO[o].toLowerCase()}` },
  gratis: { nome: "Jogos grátis", comando: "%jogosgratis", param: "loja", ranking: false,
    opcoes: { lojas: "Steam, Epic e GOG", steam: "Steam", epic: "Epic", gog: "GOG", itch: "itch.io", celular: "Celular", console: "Console" },
    titulo: (o, cfg) => `Jogos de graça agora${o === "lojas" ? "" : ` (${cfg.opcoes[o]})`}` },
  animes: { nome: "Top animes", comando: "%topanime", param: "periodo", ranking: true,
    opcoes: { temporada: "Da temporada", ano: "Do ano", geral: "De todos os tempos" },
    titulo: (o, cfg) => `Animes mais bem avaliados ${cfg.opcoes[o].toLowerCase()}` },
};

const tipo_pagina = location.pathname.split("/").filter(Boolean)[1] || "jogos";
const atual = LISTAS[tipo_pagina] ? tipo_pagina : "jogos";
const cfg = LISTAS[atual];
const params = new URLSearchParams(location.search);
let cache = null;

function abas() {
  $("#lanc-abas").replaceChildren(...Object.entries(LISTAS).map(([kind, l]) => {
    const a = el("a", "chip", l.nome);
    a.href = `/lancamentos/${kind}`;
    if (kind === atual) a.setAttribute("aria-current", "page");
    return a;
  }));
}

async function desenhar() {
  try {
    cache = cache || await (await fetch(`/data/lancamentos/${atual}.json`, { cache: "no-cache" })).json();
  } catch {
    $("#lanc-titulo").textContent = "Não consegui carregar a lista agora";
    $("#lanc-rodape").textContent = `Tente de novo daqui a pouco, ou use ${cfg.comando} no chat.`;
    return;
  }
  const padrao = Object.keys(cfg.opcoes)[0];
  const opcao = cfg.opcoes[params.get(cfg.param)] ? params.get(cfg.param) : padrao;
  $("#lanc-opcoes").replaceChildren(...Object.entries(cfg.opcoes).map(([valor, rotulo]) => {
    const b = el("button", "chip", rotulo);
    b.type = "button";
    b.setAttribute("aria-pressed", String(valor === opcao));
    b.addEventListener("click", () => { params.set(cfg.param, valor); desenhar(); });
    return b;
  }));
  history.replaceState(null, "", `/lancamentos/${atual}${opcao === padrao ? "" : `?${cfg.param}=${opcao}`}`);

  const titulo = cfg.titulo(opcao, cfg);
  $("#lanc-titulo").textContent = titulo;
  document.title = `${titulo}: BrayBotinho`;
  const lista = $("#lanc-lista");
  lista.classList.toggle("placar__lista--sem-posicao", !cfg.ranking);
  const itens = (cache.listas || {})[opcao] || [];
  lista.replaceChildren(...(itens.length ? itens.map((i) => {
    const li = el("li", "placar__linha");
    // o espaço da linha fica com o span; o link é só o texto do nome
    const nome = el("span", "placar__nome", i.link ? null : i.nome);
    if (i.link) {
      const a = el("a", "placar__link", i.nome);
      a.href = i.link; a.target = "_blank"; a.rel = "noopener";
      nome.append(a);
    }
    if (i.steam) {
      const steam = el("a", "placar__loja", "Steam");
      steam.href = i.steam; steam.target = "_blank"; steam.rel = "noopener";
      steam.setAttribute("aria-label", `${i.nome} na Steam`);
      nome.append(" ", steam);
    }
    li.append(nome, el("span", "placar__valor", i.detalhe));
    return li;
  }) : [el("li", "placar__vazio", "Nada por aqui agora. Volte mais tarde.")]));
  const hora = cache.atualizado ? new Date(cache.atualizado).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }) : "";
  $("#lanc-rodape").textContent = `No chat: ${cfg.comando} (o top 5). Atualizado às ${hora}, de hora em hora.`;
}

abas();
desenhar();
