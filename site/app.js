// BrayBotinho: busca de comandos, rankings e apoio. Sem dependências.
const $ = (sel) => document.querySelector(sel);
const sem_acento = (t) => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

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

// ---------- comandos ----------
function linha_comando(c, mostrar_cat) {
  const li = el("li", "cmd");
  li.id = `cmd-${c.nome}`;
  li.append(el("span", "cmd__nome", `%${c.nome}`));
  if (mostrar_cat) li.append(el("span", "cmd__cat", c.cat));
  li.append(el("span", null, c.faz.charAt(0).toUpperCase() + c.faz.slice(1)));
  if (c.atalhos.length) {
    const linha = el("span", "cmd__atalhos", "atalhos ");
    linha.append(...c.atalhos.map((a) => el("code", "atalho", "%" + a)));
    li.append(linha);
  }
  if (c.uso) {
    const linha = el("span", "cmd__uso", "uso ");
    linha.append(el("code", "uso", c.uso));
    li.append(linha);
  }
  if (c.exemplos && c.exemplos.length) {
    // fechado por padrão, para a lista não crescer demais
    const caixa = el("details", "cmd__exemplos");
    caixa.append(el("summary", null, `Ver ${c.exemplos.length} exemplos`));
    const ul = el("ul");
    for (const ex of c.exemplos) {
      const item = el("li");
      item.append(el("code", "uso", ex.comando), el("span", null, ex.explica));
      ul.append(item);
    }
    caixa.append(ul);
    li.append(caixa);
  }
  return li;
}

async function comandos() {
  const lista = $("#lista"), busca = $("#busca"), total = $("#comandos-total");
  if (!lista) return;
  const chips = $("#chips"), pagina_toda = lista.dataset.modo === "todos";
  let dados;
  try {
    dados = await (await fetch("/data/comandos.json", { cache: "no-cache" })).json();
  } catch {
    lista.replaceChildren(el("li", "lista__vazia", "Não consegui carregar a lista agora. Use %help no chat."));
    return;
  }
  const todos = dados.flatMap((cat) => cat.comandos.map((c) => ({ ...c, cat: cat.nome,
    chave: sem_acento([c.nome, ...c.atalhos, c.faz, cat.nome, ...(c.exemplos || []).map((e) => e.explica)].join(" ")) })));
  total.textContent = `${todos.length} comandos em ${dados.length} categorias`;
  // sem categoria escolhida, a página inicial mostra alguns comandos para começar
  const PARA_COMECAR = ["cookie", "marry", "enterdungeon", "fight", "love", "afk", "remind", "followage"];
  let atual = "";

  function desenhar() {
    const termo = sem_acento(busca.value.trim().replace(/^%/, ""));
    if (pagina_toda && !termo) {
      // a página de comandos mostra tudo, separado por categoria
      lista.replaceChildren(...dados.map((cat) => {
        const bloco = el("li", "categoria");
        bloco.id = sem_acento(cat.nome).replace(/\W+/g, "-");
        bloco.append(el("h2", "categoria__nome", cat.nome), el("p", "categoria__desc", cat.descricao));
        const ul = el("ul", "lista");
        ul.append(...todos.filter((c) => c.cat === cat.nome).map((c) => linha_comando(c, false)));
        bloco.append(ul);
        return bloco;
      }));
      return;
    }
    const itens = termo ? todos.filter((c) => c.chave.includes(termo))
      : atual ? todos.filter((c) => c.cat === atual)
      : PARA_COMECAR.map((nome) => todos.find((c) => c.nome === nome)).filter(Boolean);
    if (chips) for (const b of chips.children) b.setAttribute("aria-pressed", String(!termo && b.dataset.cat === atual));
    if (!itens.length) {
      lista.replaceChildren(el("li", "lista__vazia", `Nenhum comando com “${busca.value.trim()}”. Tente outra palavra.`));
      return;
    }
    if (!termo) animar_troca(lista, atual || "inicio");
    const alvo = pagina_toda ? el("ul", "lista") : lista;
    alvo.replaceChildren(...itens.map((c) => linha_comando(c, Boolean(termo) || (!pagina_toda && !atual))));
    if (pagina_toda) {
      const bloco = el("li", "categoria");
      bloco.append(alvo);
      lista.replaceChildren(bloco);
    }
  }

  if (chips) {
    chips.replaceChildren(...dados.map((cat) => {
      const b = pagina_toda ? el("a", "chip", cat.nome) : el("button", "chip", cat.nome);
      if (pagina_toda) {
        b.href = "#" + sem_acento(cat.nome).replace(/\W+/g, "-");
        b.addEventListener("click", (e) => {
          e.preventDefault();
          if (busca.value) { busca.value = ""; desenhar(); }
          marcar(b);
          history.replaceState(null, "", b.getAttribute("href"));
          ir_para(b.getAttribute("href"));
        });
      } else {
        b.type = "button";
        b.dataset.cat = cat.nome;
        b.addEventListener("click", () => { atual = atual === cat.nome ? "" : cat.nome; busca.value = ""; desenhar(); });  // clicar de novo desmarca
      }
      return b;
    }));
  }
  function ir_para(hash) {
    const destino = document.querySelector(hash);
    if (!destino) return;
    const barra = document.querySelector(".barra")?.getBoundingClientRect().height || 0;
    const topo = destino.getBoundingClientRect().top + window.scrollY - barra - 16;
    window.scrollTo({ top: topo, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }

  // na página de comandos, a categoria escolhida fica marcada (também ao chegar com #categoria no link)
  function marcar(escolhido) {
    if (chips) for (const c of chips.children) c.toggleAttribute("aria-current", c === escolhido);
    if (escolhido) escolhido.setAttribute("aria-current", "true");
  }
  // na página inicial, "Ver todos os comandos" leva direto para a categoria aberta
  const ver_todos = $("#ver-todos");
  const atualizar_link = () => { if (ver_todos) ver_todos.href = "/comandos" + (atual ? "#" + sem_acento(atual).replace(/\W+/g, "-") : ""); };
  if (chips && !pagina_toda) chips.addEventListener("click", atualizar_link);
  atualizar_link();

  busca.disabled = false;
  busca.addEventListener("input", () => { desenhar(); if (pagina_toda && busca.value.trim()) marcar(null); });
  desenhar();
  if (pagina_toda && location.hash) {
    const alvo = chips && [...chips.children].find((c) => c.getAttribute("href") === location.hash);
    if (alvo) { marcar(alvo); ir_para(location.hash); }
    else if (location.hash.startsWith("#cmd-")) {
      // link do %help: abre os exemplos do comando e rola até ele
      document.querySelector(location.hash + " .cmd__exemplos")?.setAttribute("open", "");
      ir_para(location.hash);
    }
  }
}

// ---------- rankings ----------
async function rankings() {
  const hora = $("#rankings-hora");
  if (!hora) return;
  let r;
  try {
    r = await (await fetch("/data/rankings.json", { cache: "no-cache" })).json();
  } catch {
    hora.textContent = "Os rankings não carregaram agora. Use %top no chat.";
    return;
  }
  const vazio = { comidos: "Ninguém ainda. Seja o primeiro com %cookie", doados: "Ninguém doou ainda", recebidos: "Ninguém ganhou ainda", dungeon: "Ninguém entrou ainda" };
  for (const ol of document.querySelectorAll("[data-ranking]")) {
    const tipo = ol.dataset.ranking, linhas = r[tipo] || [];
    if (!linhas.length) { ol.replaceChildren(el("li", "vazio", vazio[tipo])); continue; }
    ol.replaceChildren(...linhas.map((l) => {
      const li = el("li");
      li.append(el("span", "nome", l[0]));
      const valor = tipo === "dungeon" ? `nível ${l[1]}` : `${l[1]} ${l[1] === 1 ? "cookie" : "cookies"}`;
      li.append(el("span", "valor", valor));
      return li;
    }));
  }
  if (r.atualizado) {
    const quando = new Date(r.atualizado).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
    hora.textContent = `O top 5 de todos os canais, atualizado às ${quando}.`;
  }
}

// ---------- apoio ----------
async function apoio() {
  if (!$("#pix-chave")) return;
  let a;
  try { a = await (await fetch("/data/apoio.json", { cache: "no-cache" })).json(); } catch { return; }
  if (a.link) $("#apoio-link").href = a.link;
  if (!a.pix) return;
  $("#pix-chave").textContent = a.pix;
  const botao = $("#pix-copiar"), ok = $("#pix-ok");
  botao.hidden = false;
  botao.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(a.pix);
      ok.textContent = "Chave copiada. Obrigado pela força!";
    } catch {
      ok.textContent = "Não consegui copiar: selecione a chave acima e copie.";
    }
  });
}

comandos();
rankings();
apoio();

// ---------- home: os três passos sobem em sequência quando chegam na tela ----------
// (sem script, ou com "reduzir movimento" no aparelho, eles já aparecem prontos)
(() => {
  const passos = document.querySelectorAll(".passos__lista .passo");
  if (!passos.length || !("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  document.documentElement.classList.add("js-revela");
  passos.forEach((p, i) => { p.style.setProperty("--i", i); p.classList.add("a-revelar"); });
  const olho = new IntersectionObserver((vistos) => {
    for (const v of vistos) if (v.isIntersecting) { v.target.classList.add("revelado"); olho.unobserve(v.target); }
  }, { threshold: 0.25 });
  passos.forEach((p) => olho.observe(p));
})();

// ---------- home: os canais que usam o bot, com foto e seguidores (o servidor atualiza a cada hora) ----------
(async () => {
  const secao = document.getElementById("canais");
  if (!secao) return;
  try {
    const r = await fetch("/data/canais.json", { cache: "no-cache" });
    if (!r.ok) return;
    const { canais = [] } = await r.json();
    if (!canais.length) return;
    const numero = new Intl.NumberFormat("pt-BR");
    const itens = canais.slice(0, 12).map((c) => { // os 12 maiores
      const li = document.createElement("li");
      li.className = "canal";
      const foto = document.createElement("img");
      foto.className = "canal__foto";
      foto.src = c.foto;
      foto.alt = "";
      foto.width = foto.height = 56;
      foto.loading = "lazy";
      foto.decoding = "async";
      const texto = document.createElement("div");
      texto.className = "canal__texto";
      const nome = document.createElement("a");
      nome.className = "canal__nome";
      nome.href = `https://www.twitch.tv/${encodeURIComponent(c.login)}`;
      nome.rel = "noopener";
      nome.textContent = c.nome;
      const seg = document.createElement("p");
      seg.className = "canal__seguidores";
      seg.textContent = `${numero.format(c.seguidores)} ${c.seguidores === 1 ? "seguidor" : "seguidores"}`;
      texto.append(nome, seg);
      li.append(foto, texto);
      return li;
    });
    document.getElementById("canais-lista").replaceChildren(...itens);
    secao.hidden = false;
  } catch {}
})();
