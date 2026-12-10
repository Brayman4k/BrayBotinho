// BrayBotinho: busca de comandos, rankings e apoio. Sem dependências.
const $ = (sel) => document.querySelector(sel);
const sem_acento = (t) => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

// ---------- comandos ----------
async function comandos() {
  const lista = $("#lista"), chips = $("#chips"), busca = $("#busca"), total = $("#comandos-total");
  let dados;
  try {
    dados = await (await fetch("data/comandos.json", { cache: "no-cache" })).json();
  } catch {
    lista.replaceChildren(el("li", "lista__vazia", "Não consegui carregar a lista agora. Use %help no chat."));
    return;
  }
  const todos = dados.flatMap((cat) => cat.comandos.map((c) => ({ ...c, cat: cat.nome,
    chave: sem_acento([c.nome, ...c.atalhos, c.faz, cat.nome].join(" ")) })));
  total.textContent = `${todos.length} comandos em ${dados.length} categorias`;
  let atual = "Cookie";

  function desenhar() {
    const termo = sem_acento(busca.value.trim().replace(/^%/, ""));
    const itens = termo ? todos.filter((c) => c.chave.includes(termo)) : todos.filter((c) => c.cat === atual);
    for (const b of chips.children) b.setAttribute("aria-pressed", String(!termo && b.dataset.cat === atual));
    if (!itens.length) {
      lista.replaceChildren(el("li", "lista__vazia", `Nenhum comando com “${busca.value.trim()}”. Tente outra palavra.`));
      return;
    }
    lista.replaceChildren(...itens.map((c) => {
      const li = el("li", "cmd");
      li.append(el("span", "cmd__nome", `%${c.nome}`));
      if (termo) li.append(el("span", "cmd__cat", c.cat));
      li.append(el("span", null, c.faz.charAt(0).toUpperCase() + c.faz.slice(1)));
      if (c.uso && termo) li.append(el("span", "cmd__uso", `uso: ${c.uso}`));  // o uso aparece na busca, para a lista não pesar
      return li;
    }));
  }

  chips.replaceChildren(...dados.map((cat) => {
    const b = el("button", "chip", cat.nome);
    b.type = "button";
    b.dataset.cat = cat.nome;
    b.addEventListener("click", () => { atual = cat.nome; busca.value = ""; desenhar(); });
    return b;
  }));
  busca.disabled = false;
  busca.addEventListener("input", desenhar);
  desenhar();
}

// ---------- rankings ----------
async function rankings() {
  const hora = $("#rankings-hora");
  let r;
  try {
    r = await (await fetch("data/rankings.json", { cache: "no-cache" })).json();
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
  let a;
  try { a = await (await fetch("data/apoio.json", { cache: "no-cache" })).json(); } catch { return; }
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
