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
  const img = el("img", "loja__img");
  img.src = i.imagem; img.alt = ""; img.loading = "lazy"; img.decoding = "async"; img.width = 256; img.height = 256;
  img.addEventListener("error", () => img.remove(), { once: true });
  const preco = el("p", "loja__preco");
  preco.append(el("span", "loja__valor", vbucks(i.preco)));
  if (i.preco_normal > i.preco) preco.append(" ", el("s", "loja__antigo", i.preco_normal.toLocaleString("pt-BR")));
  li.append(img, el("h2", "loja__nome", i.nome), el("p", "loja__tipo", i.raridade ? `${i.tipo}, ${i.raridade}` : i.tipo), preco);
  if (i.sai) li.append(el("p", "loja__sai", `Fica até ${dia(i.sai)}`));
  return li;
}

function desenhar() {
  const tipo = filtros();
  const busca = sem_acento(params.get("busca") || "");
  let itens = loja.itens;
  if (tipo === "novos") itens = itens.filter((i) => i.entrou === loja.dia);
  // "grupos" põe um pacote também na categoria do que vem dentro (ex.: pacote com carro em "Carros")
  else if (tipo !== "todos") itens = itens.filter((i) => i.grupo === tipo || (i.grupos || []).includes(tipo));
  if (busca) itens = itens.filter((i) => sem_acento(`${i.nome} ${i.secao} ${i.tipo} ${i.raridade}`).includes(busca));
  const ordem = ORDENS[params.get("ordem")] ? params.get("ordem") : "";
  if (ordem) itens = [...itens].sort(ORDENS[ordem]);
  $("#loja-ordem").value = ordem;
  const q = new URLSearchParams();
  if (tipo !== "todos") q.set("tipo", tipo);
  if (ordem) q.set("ordem", ordem);
  if (busca) q.set("busca", params.get("busca"));
  history.replaceState(null, "", `/fortnite${q.toString() ? "?" + q : ""}`);
  $("#loja-total").textContent = itens.length ? `${itens.length} ${itens.length === 1 ? "item" : "itens"}` : "Nenhum item com esse nome na loja de hoje.";
  lista = itens;
  mostrados = 0;
  animar_troca($("#loja-itens"), `${tipo}|${ordem}`);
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
