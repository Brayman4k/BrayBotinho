// Página da loja do Fortnite: /fortnite?tipo=skins&busca=... (dados em /data/fortnite.json, gerados pelo servidor)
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

const TIPOS = { todos: "Tudo", novos: "Novos hoje", skins: "Skins", pacotes: "Pacotes", gestos: "Gestos", "acessórios": "Acessórios",
  picaretas: "Picaretas", planadores: "Planadores", carros: "Carros", "músicas": "Músicas", outros: "Outros" };
const params = new URLSearchParams(location.search);
const sem_acento = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const vbucks = (n) => `${n.toLocaleString("pt-BR")} V-Bucks`;
const dia = (iso) => (iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}` : "");
let loja = null;

// os itens aparecem em lotes: a lista inteira é filtrada e ordenada, mas só um lote vira cartão por vez;
// o próximo entra quando a rolagem chega perto do fim (ou pelo botão "Mostrar mais")
const POR_LOTE = 48;
let lista = [];
let mostrados = 0;
let observador = null;

// "Já tenho": os itens marcados ficam guardados só neste navegador, pela identificação fixa de cada
// item (vale também quando ele volta à loja outro dia)
const CHAVE_TENHO = "fortnite-tenho";
const CHAVE_ESCONDER = "fortnite-esconder";
const guardado = (chave, padrao) => { try { return JSON.parse(localStorage.getItem(chave)) ?? padrao; } catch { return padrao; } };
const guardar = (chave, valor) => { try { localStorage.setItem(chave, JSON.stringify(valor)); } catch {} };
const tenho = new Set(guardado(CHAVE_TENHO, []));
let esconder = Boolean(guardado(CHAVE_ESCONDER, false));
let selecionando = false;
const selecionados = new Set();

function marcar(ids, valor) {
  for (const id of ids) valor ? tenho.add(id) : tenho.delete(id);
  guardar(CHAVE_TENHO, [...tenho]);
}

// ordenações do campo "Ordenar por"; o desempate é sempre pelo nome
const nome_az = (a, b) => a.nome.localeCompare(b.nome, "pt-BR");
const ORDENS = {
  nome: nome_az,
  tipo: (a, b) => a.tipo.localeCompare(b.tipo, "pt-BR") || nome_az(a, b),
  menor: (a, b) => a.preco - b.preco || nome_az(a, b),
  maior: (a, b) => b.preco - a.preco || nome_az(a, b),
  saindo: (a, b) => (a.sai || "9").localeCompare(b.sai || "9") || nome_az(a, b),
  recentes: (a, b) => (b.lancado || "").localeCompare(a.lancado || "") || nome_az(a, b),
  raridade: (a, b) => b.raridade_ordem - a.raridade_ordem || nome_az(a, b),
};

function filtros() {
  const tipo = TIPOS[params.get("tipo")] ? params.get("tipo") : "todos";
  const presentes = new Set(loja.itens.flatMap((i) => [i.grupo, ...(i.grupos || [])]));
  $("#loja-filtros").replaceChildren(...Object.entries(TIPOS)
    .filter(([k]) => k === "todos" || k === "novos" || presentes.has(k))
    .map(([k, rotulo]) => {
      const b = el("button", "chip", rotulo);
      b.type = "button";
      b.setAttribute("aria-pressed", String(k === tipo));
      b.addEventListener("click", () => { params.set("tipo", k); desenhar(); });
      return b;
    }));
  return tipo;
}

function cartao(i) {
  const li = el("li", "loja__item");
  li.dataset.id = i.id;
  li.classList.toggle("loja__item--tenho", tenho.has(i.id));
  li.classList.toggle("loja__item--selecionado", selecionados.has(i.id));
  const img = el("img", "loja__img");
  img.src = i.imagem; img.alt = ""; img.loading = "lazy"; img.decoding = "async"; img.width = 256; img.height = 256;
  img.addEventListener("error", () => img.remove(), { once: true });
  const preco = el("p", "loja__preco");
  preco.append(el("span", "loja__valor", vbucks(i.preco)));
  if (i.preco_normal > i.preco) preco.append(" ", el("s", "loja__antigo", i.preco_normal.toLocaleString("pt-BR")));
  li.append(img, el("h2", "loja__nome", i.nome), el("p", "loja__tipo", i.raridade ? `${i.tipo}, ${i.raridade}` : i.tipo), preco);
  if (i.sai) li.append(el("p", "loja__sai", `Fica até ${dia(i.sai)}`));
  const botao = el("button", "loja__tenho");
  botao.type = "button";
  atualizar_botao(botao, i);
  botao.addEventListener("click", () => {
    if (selecionando) return alternar_selecao(i.id, li, botao, i);
    marcar([i.id], !tenho.has(i.id));
    li.classList.toggle("loja__item--tenho", tenho.has(i.id));
    atualizar_botao(botao, i);
    contar();
    if (esconder && tenho.has(i.id)) li.remove();
  });
  li.append(botao);
  // selecionando, um clique em qualquer parte do cartão também marca (o botão continua sendo o caminho pelo teclado)
  li.addEventListener("click", (e) => { if (selecionando && !botao.contains(e.target)) alternar_selecao(i.id, li, botao, i); });
  return li;
}

function atualizar_botao(botao, i) {
  if (selecionando) {
    const marcado = selecionados.has(i.id);
    botao.textContent = marcado ? "Selecionado" : "Selecionar";
    botao.setAttribute("aria-pressed", String(marcado));
    botao.setAttribute("aria-label", `${marcado ? "Tirar da seleção" : "Selecionar"}: ${i.nome}`);
  } else {
    const meu = tenho.has(i.id);
    botao.textContent = meu ? "Já tenho" : "Marcar: já tenho";
    botao.setAttribute("aria-pressed", String(meu));
    botao.setAttribute("aria-label", `${i.nome}: ${meu ? "você já tem (clique para desmarcar)" : "marcar que você já tem"}`);
  }
}

function alternar_selecao(id, li, botao, i) {
  selecionados.has(id) ? selecionados.delete(id) : selecionados.add(id);
  li.classList.toggle("loja__item--selecionado", selecionados.has(id));
  atualizar_botao(botao, i);
  contar_selecao();
}

function contar_selecao() {
  const n = selecionados.size;
  $("#selecao-conta").textContent = n ? `${n} ${n === 1 ? "item selecionado" : "itens selecionados"}` : "Nenhum item selecionado";
  $("#selecao-tenho").disabled = $("#selecao-nao").disabled = !n;
}

function contar() {
  const total = lista.length;
  const meus = loja.itens.filter((i) => tenho.has(i.id)).length;
  const base = total ? `${total} ${total === 1 ? "item" : "itens"}` : (esconder && meus ? "Você já tem tudo o que está nesta lista." : "Nenhum item com esse nome na loja de hoje.");
  $("#loja-total").textContent = meus ? `${base}, você já tem ${meus} da loja de hoje${esconder ? " (escondidos)" : ""}` : base;
}

function modo_selecao(ligar) {
  selecionando = ligar;
  selecionados.clear();
  $("#loja-selecionar").setAttribute("aria-pressed", String(ligar));
  $("#loja-selecao").hidden = !ligar;
  document.body.classList.toggle("selecionando", ligar);
  contar_selecao();
  desenhar(true);
}

function desenhar(manter_posicao = false) {
  const tipo = filtros();
  const busca = sem_acento(params.get("busca") || "");
  let itens = loja.itens;
  if (tipo === "novos") itens = itens.filter((i) => i.entrou === loja.dia);
  // "grupos" põe um pacote também na categoria do que vem dentro (ex.: pacote com carro em "Carros")
  else if (tipo !== "todos") itens = itens.filter((i) => i.grupo === tipo || (i.grupos || []).includes(tipo));
  if (busca) itens = itens.filter((i) => sem_acento(`${i.nome} ${i.secao} ${i.tipo} ${i.raridade}`).includes(busca));
  if (esconder) itens = itens.filter((i) => !tenho.has(i.id));
  const ordem = ORDENS[params.get("ordem")] ? params.get("ordem") : "";
  if (ordem) itens = [...itens].sort(ORDENS[ordem]);
  $("#loja-ordem").value = ordem;
  const q = new URLSearchParams();
  if (tipo !== "todos") q.set("tipo", tipo);
  if (ordem) q.set("ordem", ordem);
  if (busca) q.set("busca", params.get("busca"));
  history.replaceState(null, "", `/fortnite${q.toString() ? "?" + q : ""}`);
  lista = itens;
  contar();
  mostrados = 0;
  if (!manter_posicao) animar_troca($("#loja-itens"), `${tipo}|${ordem}`);
  $("#loja-itens").replaceChildren();
  mais();
}

function mais() {
  const lote = lista.slice(mostrados, mostrados + POR_LOTE);
  mostrados += lote.length;
  $("#loja-itens").append(...lote.map(cartao));
  const resto = lista.length - mostrados;
  const botao = $("#loja-mais");
  botao.hidden = resto <= 0;
  botao.textContent = `Mostrar mais ${Math.min(resto, POR_LOTE)} de ${resto}`;
}

async function iniciar() {
  try {
    loja = await (await fetch("/data/fortnite.json", { cache: "no-cache" })).json();
  } catch {
    $("#loja-total").textContent = "Não consegui carregar a loja agora. Tente de novo daqui a pouco, ou use %lojafortnite no chat.";
    return;
  }
  $("#loja-ordem").addEventListener("change", (e) => {
    e.target.value ? params.set("ordem", e.target.value) : params.delete("ordem");
    desenhar();
  });
  const campo = $("#loja-busca");
  campo.value = params.get("busca") || "";
  let espera;
  campo.addEventListener("input", () => {
    clearTimeout(espera);
    espera = setTimeout(() => { campo.value ? params.set("busca", campo.value) : params.delete("busca"); desenhar(); }, 150);
  });
  $("#loja-mais").addEventListener("click", mais);
  const chip_esconder = $("#loja-esconder");
  chip_esconder.setAttribute("aria-pressed", String(esconder));
  chip_esconder.addEventListener("click", () => {
    esconder = !esconder;
    guardar(CHAVE_ESCONDER, esconder);
    chip_esconder.setAttribute("aria-pressed", String(esconder));
    desenhar(true);
  });
  $("#loja-selecionar").addEventListener("click", () => modo_selecao(!selecionando));
  $("#selecao-fechar").addEventListener("click", () => modo_selecao(false));
  $("#selecao-todos").addEventListener("click", () => {
    for (const i of lista) selecionados.add(i.id);
    contar_selecao();
    for (const li of document.querySelectorAll("#loja-itens .loja__item")) {
      li.classList.add("loja__item--selecionado");
      const i = lista.find((x) => x.id === li.dataset.id);
      if (i) atualizar_botao(li.querySelector(".loja__tenho"), i);
    }
  });
  for (const [botao, valor] of [["#selecao-tenho", true], ["#selecao-nao", false]]) {
    $(botao).addEventListener("click", () => {
      marcar(selecionados, valor);
      modo_selecao(false);
    });
  }
  if ("IntersectionObserver" in window) {
    // carrega o próximo lote antes de chegar ao fim, para a rolagem não parar
    observador = new IntersectionObserver((vistos) => {
      if (vistos.some((v) => v.isIntersecting) && mostrados < lista.length) mais();
    }, { rootMargin: "800px 0px" });
    observador.observe($("#loja-mais"));
  }
  desenhar();
}

iniciar();
