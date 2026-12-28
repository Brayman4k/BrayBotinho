// Página de rankings: /ranking/<tipo>?tipo=...&canal=...&ordem=menores (os mesmos links que o bot manda no chat)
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

const RANKINGS = {
  cookies: { nome: "Cookies", comando: "%top", tipos: { comidos: "Quem mais comeu", doados: "Quem mais doou", recebidos: "Quem mais recebeu" },
    valor: (l) => `${l[1]} ${l[1] === 1 ? "cookie" : "cookies"}`,
    vazio: (tipo) => (tipo === "comidos" ? "Ninguém comeu cookies ainda. Comece com %cookie" : "Ninguém deu cookies ainda. Dê um com %give") },
  dungeon: { nome: "Dungeon", comando: "%rank", tipos: { nivel: "Maior nível", vitorias: "Mais vitórias", derrotas: "Mais derrotas" },
    valor: (l, tipo) => (tipo === "vitorias" ? `${l[2]} ${l[2] === 1 ? "vitória" : "vitórias"}` : tipo === "derrotas" ? `${l[2]} ${l[2] === 1 ? "derrota" : "derrotas"}` : `nível ${l[1]}`),
    vazio: (tipo) => (tipo === "derrotas" ? "Ninguém perdeu na dungeon ainda" : "Ninguém entrou numa dungeon ainda. Use %ed") },
  penis: { nome: "%penis", comando: "%rankpenis", canal: true, ordem: true, valor: (l) => `${l[1]}cm ${l[2]}`, vazio: "Ninguém usou %penis aqui ainda" },
  boga: { nome: "%boga", comando: "%rankboga", canal: true, ordem: true, valor: (l) => `${l[1]}cm (${l[2]})`, vazio: "Ninguém usou %boga aqui ainda" },
  grelo: { nome: "%grelo", comando: "%rankgrelo", canal: true, ordem: true, valor: (l) => `${l[1]}cm (${l[2]})`, vazio: "Ninguém usou %grelo aqui ainda" },
  biceps: { nome: "%biceps", comando: "%rankbiceps", canal: true, ordem: true, valor: (l) => `${l[1]}cm (${l[2]})`, vazio: "Ninguém usou %biceps aqui ainda" },
  aura: { nome: "%aura", comando: "%rankaura", canal: true, ordem: true,
    valor: (l) => `${l[1] < 0 ? "−" : "+"}${new Intl.NumberFormat("pt-BR").format(Math.abs(l[1]))} de aura`, vazio: "Ninguém farmou aura aqui ainda. Use %aura" },
  apoiadores: { nome: "Apoiadores", comando: "%apoiar", tipos: { mensal: "Do mês", anual: "Do ano", geral: "De todos os tempos" },
    titulo: (tipo) => `Maiores apoiadores ${{ mensal: "do mês", anual: "do ano", geral: "de todos os tempos" }[tipo]}`,
    valor: () => "", vazio: (tipo) => `Ninguém apoiou o bot ${tipo === "mensal" ? "neste mês" : tipo === "anual" ? "neste ano" : ""} ainda. Veja como em %apoiar`.replace("  ", " ") },
  casas: { nome: "Casas de Hogwarts", comando: "%casas (ou %casa fulano)", canal: true, vazio: "Ninguém passou pelo Chapéu Seletor ainda. Use %chapeu" },
};

// o emoji de cada casa, o mesmo do chat
const EMOJI_CASAS = { "Grifinória": "🦁", "Sonserina": "🐍", "Corvinal": "🦅", "Lufa-Lufa": "🦡" };

// As abas trocam o ranking sem recarregar a página, e cada ranking baixado fica guardado aqui
const cache = {};
let atual, cfg, params;

function ler_endereco() {
  const tipo = location.pathname.split("/").filter(Boolean)[1] || "cookies";
  atual = RANKINGS[tipo] ? tipo : "cookies";
  cfg = RANKINGS[atual];
  params = new URLSearchParams(location.search);
}

function link(kind, extra = {}) {
  const q = new URLSearchParams(extra);
  for (const [k, v] of [...q]) if (!v) q.delete(k);
  return `/ranking/${kind}${q.toString() ? "?" + q : ""}`;
}

function abas() {
  $("#ranking-abas").replaceChildren(...Object.entries(RANKINGS).map(([kind, r]) => {
    const a = el("a", "chip", r.nome);
    a.href = link(kind);
    if (kind === atual) a.setAttribute("aria-current", "page");
    a.addEventListener("click", (e) => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return; // abrir em outra aba continua normal
      e.preventDefault();
      history.pushState(null, "", a.href);
      ler_endereco(); $("#placar-busca").value = ""; abas(); desenhar();
    });
    a.addEventListener("pointerenter", () => dados(kind).catch(() => {}), { once: true }); // já vai baixando
    return a;
  }));
}

function botoes(container, opcoes, escolhido, nome) {
  container.replaceChildren(...Object.entries(opcoes).map(([valor, rotulo]) => {
    const b = el("button", "chip", rotulo);
    b.type = "button";
    b.setAttribute("aria-pressed", String(valor === escolhido));
    b.addEventListener("click", () => { params.set(nome, valor); params.delete("pagina"); desenhar(); });
    return b;
  }));
}

function dados(kind) {
  if (!cache[kind]) cache[kind] = fetch(`/data/ranking/${kind}.json`, { cache: "no-cache" }).then((r) => {
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }).catch((erro) => { delete cache[kind]; throw erro; });
  return cache[kind];
}

let rodada = 0;
async function desenhar() {
  const vez = ++rodada;
  let d;
  try { d = await dados(atual); } catch {
    if (vez !== rodada) return;
    $("#placar-titulo").textContent = "Não consegui carregar o ranking agora";
    $("#placar-rodape").textContent = `Tente de novo daqui a pouco, ou use ${cfg.comando} no chat.`;
    return;
  }
  if (vez !== rodada) return; // outra aba foi clicada enquanto esta carregava
  const filtros = $("#ranking-filtros");
  filtros.hidden = !(cfg.tipos || cfg.canal || cfg.ordem);

  const tipo = cfg.tipos ? (cfg.tipos[params.get("tipo")] ? params.get("tipo") : Object.keys(cfg.tipos)[0]) : "";
  $("#filtro-tipo").hidden = !cfg.tipos;
  if (cfg.tipos) botoes($("#filtro-tipo"), cfg.tipos, tipo, "tipo");

  const canais = cfg.canal ? Object.keys(d.canais || {}) : [];
  let canal = cfg.canal && canais.includes(params.get("canal")) ? params.get("canal") : "";
  $("#filtro-canal-rotulo").hidden = !cfg.canal;
  if (cfg.canal) {
    // campo com sugestões: digitar parte do nome filtra a lista de canais
    const campo = $("#filtro-canal");
    $("#filtro-canais").replaceChildren(...canais.map((c) => new Option(c, c)));
    if (document.activeElement !== campo) campo.value = canal;
    campo.oninput = () => {
      const valor = campo.value.trim().toLowerCase();
      if (valor === "" || canais.includes(valor)) { params.set("canal", valor); params.delete("pagina"); desenhar(); }
    };
    campo.onchange = () => { if (!canais.includes(campo.value.trim().toLowerCase())) { campo.value = canal; } };
  }

  const ordem = cfg.ordem && params.get("ordem") === "menores" ? "menores" : "maiores";
  $("#filtro-ordem").hidden = !cfg.ordem;
  if (cfg.ordem) botoes($("#filtro-ordem"), { maiores: "Maiores", menores: "Menores" }, ordem, "ordem");

  history.replaceState(null, "", link(atual, { tipo: cfg.tipos && tipo !== Object.keys(cfg.tipos)[0] ? tipo : "", canal, ordem: ordem === "menores" ? "menores" : "", nome: (params.get("nome") || "").trim(), pagina: Number(params.get("pagina")) > 1 ? params.get("pagina") : "" }));

  const onde = canal ? `do canal ${canal}` : cfg.canal ? "de todos os canais" : "";
  const titulo = cfg.titulo ? cfg.titulo(tipo) : [cfg.tipos ? cfg.tipos[tipo] : (cfg.ordem ? (ordem === "menores" ? "Menores" : "Maiores") : ""), cfg.nome.startsWith("%") ? cfg.nome : cfg.tipos ? "" : cfg.nome, onde]
    .filter(Boolean).join(" ");
  $("#placar-titulo").textContent = titulo.charAt(0).toUpperCase() + titulo.slice(1);
  document.title = `${titulo.charAt(0).toUpperCase() + titulo.slice(1)}: rankings do BrayBotinho`;

  const lista = $("#placar-lista");
  animar_troca(lista, [atual, tipo, canal, ordem, params.get("pagina") || ""].join("|"));
  if (atual === "casas") {
    const contagem = canal ? d.canais[canal] : d.geral;
    const casas = Object.entries(contagem || {}).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
    const total = casas.reduce((s, c) => s + c[1], 0);
    lista.replaceChildren(...(total ? casas.map(([nome, n]) => linha(`${nome} ${EMOJI_CASAS[nome] || ""}`.trim(), `${n} ${n === 1 ? "pessoa" : "pessoas"}`, "")) : [el("li", "placar__vazio", typeof cfg.vazio === "function" ? cfg.vazio(tipo) : cfg.vazio)]));
  } else {
    let linhas = cfg.tipos ? d[tipo] || [] : (canal ? d.canais[canal] : d.geral) || [];
    if (ordem === "menores") linhas = [...linhas].sort((a, b) => a[1] - b[1] || a[0].localeCompare(b[0]));
    // posição de cada um antes da busca e das páginas: quem procura o próprio nome vê onde está
    let posicionadas = linhas.map((l, i) => [i + 1, l]);
    const busca = (params.get("nome") || "").trim().toLowerCase();
    if (busca) posicionadas = posicionadas.filter(([, l]) => l[0].toLowerCase().includes(busca));
    const paginas = Math.max(1, Math.ceil(posicionadas.length / POR_PAGINA));
    const pagina = Math.min(paginas, Math.max(1, Number(params.get("pagina")) || 1));
    const visiveis = posicionadas.slice((pagina - 1) * POR_PAGINA, pagina * POR_PAGINA);
    const vazio = busca ? `Ninguém com "${params.get("nome").trim()}" neste ranking` : typeof cfg.vazio === "function" ? cfg.vazio(tipo) : cfg.vazio;
    lista.replaceChildren(...(visiveis.length ? visiveis.map(([pos, l]) => linha(l[0], cfg.valor(l, tipo), l[l.length - 1], pos, atual !== "apoiadores")) : [el("li", "placar__vazio", vazio)]));
    paginar(pagina, paginas, linhas.length > POR_PAGINA);
  }
  const hora = d.atualizado ? new Date(d.atualizado).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }) : "";
  $("#placar-rodape").textContent = `No chat: ${cfg.comando}. Atualizado às ${hora}, a cada 5 minutos.`;
}

const POR_PAGINA = 25;

// páginas de 25 e a busca por nome só aparecem quando o ranking passa de uma página
function paginar(pagina, paginas, grande) {
  $("#placar-busca-caixa").hidden = !grande && !params.get("nome");
  $("#placar-paginas").hidden = paginas < 2;
  $("#pagina-atual").textContent = `Página ${pagina} de ${paginas}`;
  const ir = (n) => { params.set("pagina", String(n)); desenhar(); $("#placar-titulo").scrollIntoView({ block: "start" }); };
  $("#pagina-anterior").disabled = pagina <= 1;
  $("#pagina-proxima").disabled = pagina >= paginas;
  $("#pagina-anterior").onclick = () => ir(pagina - 1);
  $("#pagina-proxima").onclick = () => ir(pagina + 1);
}

function linha(nome, valor, badge, pos, perfil) {
  const li = el("li", "placar__linha");
  if (pos) {
    li.style.counterSet = `pos ${pos}`; // o número da posição segue o ranking inteiro, não a página
    if (pos <= 3) li.classList.add("placar__linha--podio");
  }
  const quem = el("span", "placar__nome", perfil ? null : badge ? `${nome} ${badge}` : nome);
  if (perfil) { // o nome leva ao perfil da pessoa; os apoiadores ficam de fora, porque o nome deles pode não ser um nick
    const a = el("a", "placar__link", nome);
    a.href = `/perfil/${encodeURIComponent(nome)}`;
    quem.append(a, badge ? ` ${badge}` : "");
  }
  li.append(quem, el("span", "placar__valor", valor));
  return li;
}

window.addEventListener("popstate", () => { ler_endereco(); abas(); $("#placar-busca").value = params.get("nome") || ""; desenhar(); });
let espera_busca;
$("#placar-busca").addEventListener("input", (e) => {
  clearTimeout(espera_busca);
  espera_busca = setTimeout(() => {
    e.target.value.trim() ? params.set("nome", e.target.value) : params.delete("nome");
    params.delete("pagina");
    desenhar();
  }, 150);
});
ler_endereco();
$("#placar-busca").value = params.get("nome") || "";
abas();
desenhar();
