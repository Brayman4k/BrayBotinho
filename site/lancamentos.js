// Página de lançamentos: /lancamentos/<tipo>?opcao=... (os mesmos links que o bot manda no chat)
const $ = (sel) => document.querySelector(sel);
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

// a lista nova entra com um deslize curto quando a aba muda (não ao digitar na busca nem na primeira vez)
function animar_troca(no, chave) {
  const antes = no.dataset.chave;
  no.dataset.chave = chave;
  if (antes === undefined || antes === chave) return;
  no.classList.remove("troca");
  void no.offsetWidth; // reinicia a animação
  no.classList.add("troca");
}

const SEMANA = { esta: "Esta semana", proxima: "Semana que vem" };
const PERIODO = { semana: "Da semana", mes: "Do mês", ano: "Do ano" };
const LISTAS = {
  jogos: { nome: "Jogos da semana", comando: "%jogos", param: "semana", opcoes: SEMANA, ranking: false,
    titulo: (o) => `Jogos que lançam ${o === "proxima" ? "na semana que vem" : "nesta semana"}` },
  topjogos: { nome: "Top jogos", comando: "%topjogos", param: "periodo", opcoes: PERIODO, ranking: true, anos: "Jogos",
    titulo: (o) => `Jogos mais bem avaliados ${PERIODO[o].toLowerCase()}` },
  filmes: { nome: "Estreias", comando: "%filmes", param: "semana", opcoes: SEMANA, ranking: false,
    titulo: (o) => `Estreias nos cinemas ${o === "proxima" ? "na semana que vem" : "nesta semana"}` },
  topfilmes: { nome: "Top filmes", comando: "%topfilmes", param: "periodo", opcoes: PERIODO, ranking: true, anos: "Filmes",
    titulo: (o) => `Filmes mais bem avaliados ${PERIODO[o].toLowerCase()}` },
  animes: { nome: "Top animes", comando: "%topanime", param: "periodo", ranking: true, anos: "Animes",
    opcoes: { temporada: "Da temporada", ano: "Do ano", geral: "De todos os tempos" },
    titulo: (o, cfg) => `Animes mais bem avaliados ${cfg.opcoes[o].toLowerCase()}` },
};
// Jogos grátis tem página própria (/gratis), com o mesmo desenho: fica fora das abas de lançamentos
const GRATIS = { nome: "Jogos grátis", comando: "%jogosgratis", param: "loja", ranking: false,
  opcoes: { lojas: "Steam, Epic e GOG", steam: "Steam", epic: "Epic", gog: "GOG", itch: "itch.io", celular: "Celular", console: "Console" },
  titulo: (o, cfg) => `Jogos de graça agora${o === "lojas" ? "" : ` (${cfg.opcoes[o]})`}` };
const PAGINA_GRATIS = location.pathname.startsWith("/gratis");
// escolha de ano nos tops: do ano passado até 2000 (o ano atual é o botão "Do ano")
const ANO_ATUAL = new Date().getFullYear();
const ANOS = Array.from({ length: ANO_ATUAL - 2000 }, (_, i) => ANO_ATUAL - 1 - i);

// As abas trocam a lista sem recarregar a página, e cada lista baixada fica guardada aqui:
// voltar para uma aba já vista é instantâneo. (As APIs de jogos, filmes e animes nunca são chamadas
// pela página: o servidor as consulta de hora em hora e grava os arquivos em /data/lancamentos/.)
const cache = {};
let atual, cfg, params;

function ler_endereco() {
  const tipo = location.pathname.split("/").filter(Boolean)[1] || "jogos";
  atual = PAGINA_GRATIS ? "gratis" : LISTAS[tipo] ? tipo : "jogos";
  cfg = PAGINA_GRATIS ? GRATIS : LISTAS[atual];
  params = new URLSearchParams(location.search);
}

const caminho = (kind) => (kind === "gratis" ? "/gratis" : `/lancamentos/${kind}`);

async function dados(kind) {
  if (!cache[kind]) cache[kind] = fetch(`/data/lancamentos/${kind}.json`, { cache: "no-cache" }).then((r) => {
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }).catch((erro) => { delete cache[kind]; throw erro; });
  return cache[kind];
}

function abas() {
  $("#lanc-abas").hidden = PAGINA_GRATIS;
  if (PAGINA_GRATIS) return;
  $("#lanc-abas").replaceChildren(...Object.entries(LISTAS).map(([kind, l]) => {
    const a = el("a", "chip", l.nome);
    a.href = `/lancamentos/${kind}`;
    if (kind === atual) a.setAttribute("aria-current", "page");
    a.addEventListener("click", (e) => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return; // abrir em outra aba continua normal
      e.preventDefault();
      history.pushState(null, "", a.href);
      ler_endereco(); abas(); desenhar();
    });
    a.addEventListener("pointerenter", () => dados(kind).catch(() => {}), { once: true }); // já vai baixando
    return a;
  }));
}

// jogos grátis: loja, o preço original riscado (agora é de graça) e até quando fica
function detalhe_gratis(i) {
  const span = el("span", "placar__valor");
  const partes = [];
  if (i.loja) partes.push(document.createTextNode(i.loja));
  if (i.preco) {
    const preco = document.createDocumentFragment();
    // "≈" (preço em dólar convertido) fica fora do risco, para não parecer parte do valor
    const aprox = i.preco.startsWith("≈ ");
    if (aprox) preco.append("≈ ");
    preco.append(el("s", "placar__antigo", aprox ? i.preco.slice(2) : i.preco), " grátis");
    partes.push(preco);
  } else partes.push(document.createTextNode("grátis"));
  if (i.ate) partes.push(el("span", "placar__ate", `até ${i.ate}`));
  partes.forEach((p, n) => span.append(...(n ? [", ", p] : [p])));
  return span;
}

let rodada = 0;
async function desenhar() {
  const vez = ++rodada;
  const ano = cfg.anos && ANOS.includes(Number(params.get("ano"))) ? Number(params.get("ano")) : null;
  let lista_dados;
  try {
    lista_dados = await dados(ano ? `anos/${atual}-${ano}` : atual);
  } catch {
    if (vez !== rodada) return;
    $("#lanc-titulo").textContent = "Não consegui carregar a lista agora";
    $("#lanc-rodape").textContent = `Tente de novo daqui a pouco, ou use ${cfg.comando} no chat.`;
    return;
  }
  if (vez !== rodada) return; // outra aba foi clicada enquanto esta carregava
  const padrao = Object.keys(cfg.opcoes)[0];
  const opcao = cfg.opcoes[params.get(cfg.param)] ? params.get(cfg.param) : padrao;
  const botoes = Object.entries(cfg.opcoes).map(([valor, rotulo]) => {
    const b = el("button", "chip", rotulo);
    b.type = "button";
    b.setAttribute("aria-pressed", String(!ano && valor === opcao));
    b.addEventListener("click", () => { params.delete("ano"); params.set(cfg.param, valor); desenhar(); });
    return b;
  });
  if (cfg.anos) {
    // os anos anteriores ficam num campo de escolha, para não encher a tela de botões
    const rotulo = el("label", "filtro");
    rotulo.append(el("span", "visually-hidden", "Escolher um ano"));
    const sel = el("select", "filtro__campo");
    sel.name = "ano";
    sel.append(new Option("Outro ano", ""), ...ANOS.map((a) => new Option(String(a), String(a))));
    sel.value = ano ? String(ano) : "";
    if (ano) sel.classList.add("filtro__campo--ativo");
    sel.addEventListener("change", () => {
      if (sel.value) { params.delete(cfg.param); params.set("ano", sel.value); } else params.delete("ano");
      desenhar();
    });
    rotulo.append(sel);
    botoes.push(rotulo);
  }
  $("#lanc-opcoes").replaceChildren(...botoes);
  const q = ano ? `?ano=${ano}` : opcao === padrao ? "" : `?${cfg.param}=${opcao}`;
  history.replaceState(null, "", `${caminho(atual)}${q}`);

  const titulo = ano ? `${cfg.anos} mais bem avaliados de ${ano}` : cfg.titulo(opcao, cfg);
  $("#lanc-titulo").textContent = titulo;
  document.title = `${titulo}: BrayBotinho`;
  const lista = $("#lanc-lista");
  lista.classList.toggle("placar__lista--sem-posicao", !cfg.ranking);
  const itens = (ano ? lista_dados.itens : (lista_dados.listas || {})[opcao]) || [];
  animar_troca(lista, `${atual}|${opcao}|${ano}`);
  lista.replaceChildren(...(itens.length ? itens.map((i) => {
    const li = el("li", "placar__linha");
    // o espaço da linha fica com o span; o link é só o texto do nome
    const nome = el("span", "placar__nome", i.link ? null : i.nome);
    if (i.imagem) {
      // imagem do jogo à esquerda do nome (decorativa: o nome do lado já diz qual é)
      const img = el("img", "placar__capa");
      img.src = i.imagem; img.alt = ""; img.loading = "lazy"; img.decoding = "async"; img.width = 96; img.height = 54;
      img.addEventListener("error", () => img.remove(), { once: true });
      li.classList.add("placar__linha--capa");
      li.append(img);
    }
    if (i.link) {
      const a = el("a", "placar__link", i.nome);
      a.href = i.link; a.target = "_blank"; a.rel = "noopener";
      nome.append(a);
    }
    if (i.loja_nome && i.link) {
      // o nome já leva à loja; a etiqueta diz qual é
      const loja = el("a", "placar__loja", i.loja_nome);
      loja.href = i.link; loja.target = "_blank"; loja.rel = "noopener";
      loja.setAttribute("aria-label", `${i.nome} na ${i.loja_nome}`);
      nome.append(" ", loja);
    } else if (i.steam) {
      // listas geradas antes da mudança (anos ainda não refeitos)
      const steam = el("a", "placar__loja", "Steam");
      steam.href = i.steam; steam.target = "_blank"; steam.rel = "noopener";
      steam.setAttribute("aria-label", `${i.nome} na Steam`);
      nome.append(" ", steam);
    }
    if (i.categorias && i.categorias.length) {
      // categorias do jogo, em texto menor, embaixo do nome
      const bloco = el("span", "placar__jogo");
      bloco.append(...nome.childNodes);
      bloco.append(el("span", "placar__categorias", i.categorias.join(", ")));
      nome.append(bloco);
    }
    li.append(nome, "loja" in i ? detalhe_gratis(i) : el("span", "placar__valor", i.detalhe));
    return li;
  }) : [el("li", "placar__vazio", "Nada por aqui agora. Volte mais tarde.")]));
  const hora = lista_dados.atualizado ? new Date(lista_dados.atualizado).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }) : "";
  $("#lanc-rodape").textContent = ano
    ? `Os 20 mais bem avaliados de ${ano}. A lista de cada ano é atualizada toda semana.`
    : PAGINA_GRATIS
      ? `Do mais caro para o mais barato, pelo preço original: o da loja no Brasil ou, com ≈, o preço em dólar convertido. No chat: ${cfg.comando} (os 5 mais populares). Atualizado às ${hora}, de hora em hora.`
      : `No chat: ${cfg.comando} (o top 5). Atualizado às ${hora}, de hora em hora.`;
}

window.addEventListener("popstate", () => { ler_endereco(); abas(); desenhar(); });
ler_endereco();
abas();
desenhar();
