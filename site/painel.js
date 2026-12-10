// Painel do streamer: fala com o bot em /painel/api/* (a sessão é um cookie do próprio site)
const $ = (sel) => document.querySelector(sel);
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}
const numero = new Intl.NumberFormat("pt-BR");
const sem_acento = (t) => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

const ERROS = {
  negado: "Você cancelou a autorização na Twitch. Tudo bem: o bot continua funcionando no seu chat.",
  sessao: "O login demorou demais ou foi aberto em outra aba. Tente entrar de novo.",
  twitch: "A Twitch não completou o login agora. Tente de novo daqui a pouco.",
};

function erro(texto) {
  const p = $("#painel-erro");
  p.textContent = texto;
  p.hidden = !texto;
}

async function enviar(caminho, corpo) {
  const r = await fetch(caminho, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo), credentials: "same-origin" });
  if (!r.ok) throw new Error(r.status);
  return r.json();
}

let eu = null;
let desativados = new Set();

async function iniciar() {
  const motivo = new URLSearchParams(location.search).get("erro");
  if (motivo) {
    erro(ERROS[motivo] || ERROS.twitch);
    history.replaceState(null, "", "/painel");
  }
  try {
    const r = await fetch("/painel/api/eu", { cache: "no-store", credentials: "same-origin" });
    if (!r.ok) throw new Error(r.status);
    eu = await r.json();
  } catch {
    erro("O painel está fora do ar agora. O bot continua funcionando no chat; tente de novo daqui a pouco.");
    return;
  }
  if (!eu.logado) {
    $("#painel-entrar").hidden = false;
    return;
  }
  $("#painel").hidden = false;
  $("#painel-login").textContent = eu.login;
  if (eu.canal) {
    mostrar_ligado(eu.canal.ligado);
    $("#bloco-ligado").hidden = false;
    desativados = new Set(eu.canal.desativados);
    $("#bloco-comandos").hidden = false;
    desenhar_comandos();
  } else {
    $("#sem-bot").hidden = false;
  }
  periodos();
  carregar_bits("all");
  carregar_presentes();
}

// ---------- bot ligado / pausado ----------
function mostrar_ligado(ligado) {
  const b = $("#ligado");
  b.setAttribute("aria-pressed", String(ligado));
  b.textContent = ligado ? "Bot ligado" : "Bot pausado";
  $("#ligado-texto").textContent = ligado
    ? "O bot responde aos comandos no seu chat. Pausar é o mesmo que %stop."
    : "O bot está pausado e só responde ao %start. Clique para ligar de novo.";
}
$("#ligado").addEventListener("click", async () => {
  const b = $("#ligado");
  b.disabled = true;
  try {
    mostrar_ligado((await enviar("/painel/api/ligado", { ligado: b.getAttribute("aria-pressed") !== "true" })).ligado);
    erro("");
  } catch {
    erro("Não consegui mudar agora. Tente de novo.");
  } finally {
    b.disabled = false;
  }
});

// ---------- comandos ----------
function desenhar_comandos() {
  const termo = sem_acento($("#comandos-busca").value.trim());
  const todos = eu.canal.comandos;
  const achados = termo ? todos.filter((c) => sem_acento(`${c.nome} ${c.categoria} ${c.ajuda}`).includes(termo)) : todos;
  $("#comandos-total").textContent = `${achados.length} ${achados.length === 1 ? "comando" : "comandos"}, ${desativados.size} ${desativados.size === 1 ? "desligado" : "desligados"}`;
  $("#comandos-lista").replaceChildren(...achados.map((c) => {
    const li = el("li", "painel__comando");
    const texto = el("div", "painel__comando-texto");
    texto.append(el("span", "painel__comando-nome", `%${c.nome}`), el("span", "painel__comando-ajuda", c.ajuda || c.categoria));
    const b = el("button", "chip");
    b.type = "button";
    const ativo = !desativados.has(c.nome);
    b.setAttribute("aria-pressed", String(ativo));
    b.setAttribute("aria-label", `%${c.nome}: ${ativo ? "ligado (clique para desligar)" : "desligado (clique para ligar)"}`);
    b.textContent = c.fixo ? "Sempre ligado" : ativo ? "Ligado" : "Desligado";
    b.disabled = c.fixo;
    b.addEventListener("click", async () => {
      b.disabled = true;
      try {
        desativados = new Set((await enviar("/painel/api/comando", { comando: c.nome, ativo: !ativo })).desativados);
        erro("");
      } catch {
        erro("Não consegui mudar esse comando agora. Tente de novo.");
      }
      desenhar_comandos();
    });
    li.append(texto, b);
    return li;
  }));
}
$("#comandos-busca").addEventListener("input", desenhar_comandos);

// ---------- rankings ----------
function linha(nome, valor) {
  const li = el("li", "placar__linha");
  li.append(el("span", "placar__nome", nome), el("span", "placar__valor", valor));
  return li;
}
function vazio(lista, texto) {
  lista.replaceChildren(el("li", "placar__vazio", texto));
}
const SEM_AUTORIZACAO = "Falta a autorização da Twitch: use “Sair” e entre de novo para liberar.";

function periodos() {
  const nav = $("#bits-periodos");
  const nomes = { all: "Desde sempre", year: "Ano", month: "Mês", week: "Semana", day: "Hoje" };
  nav.replaceChildren(...Object.entries(nomes).map(([p, nome]) => {
    const b = el("button", "chip", nome);
    b.type = "button";
    b.dataset.periodo = p;
    b.addEventListener("click", () => carregar_bits(p));
    return b;
  }));
}

async function carregar_bits(periodo) {
  for (const b of document.querySelectorAll("#bits-periodos .chip")) b.setAttribute("aria-pressed", String(b.dataset.periodo === periodo));
  const lista = $("#bits-lista");
  vazio(lista, "Carregando…");
  try {
    const r = await fetch(`/painel/api/bits?periodo=${periodo}`, { credentials: "same-origin" });
    if (!r.ok) throw new Error(r.status);
    const d = await r.json();
    if (!d.autorizado) return vazio(lista, SEM_AUTORIZACAO);
    if (!d.lista.length) return vazio(lista, "Ninguém deu bits nesse período.");
    lista.replaceChildren(...d.lista.map(([nome, bits]) => linha(nome, `${numero.format(bits)} bits`)));
  } catch {
    vazio(lista, "A Twitch não respondeu agora. Tente de novo daqui a pouco.");
  }
}

async function carregar_presentes() {
  const lista = $("#presentes-lista");
  vazio(lista, "Carregando…");
  try {
    const r = await fetch("/painel/api/presentes", { credentials: "same-origin" });
    if (!r.ok) throw new Error(r.status);
    const d = await r.json();
    if (!d.autorizado) return vazio(lista, SEM_AUTORIZACAO);
    $("#presentes-total").textContent = d.total ? `${d.total} ${d.total === 1 ? "sub de presente ativo" : "subs de presente ativos"} agora.` : "";
    if (!d.lista.length) return vazio(lista, "Nenhum sub de presente ativo agora.");
    lista.replaceChildren(...d.lista.map(([nome, n]) => linha(nome, `${n} ${n === 1 ? "sub" : "subs"}`)));
  } catch {
    vazio(lista, "A Twitch não respondeu agora. Tente de novo daqui a pouco.");
  }
}

// ---------- sair ----------
$("#painel-sair").addEventListener("click", async () => {
  try { await enviar("/painel/sair", {}); } catch {}
  location.href = "/painel";
});
$("#painel-desconectar").addEventListener("click", async () => {
  if (!confirm("Desconectar a conta apaga a autorização da Twitch: o %topbits e o %topsubgifts param de funcionar no seu canal até você entrar de novo. O bot continua no chat. Continuar?")) return;
  try { await enviar("/painel/sair", { desconectar: true }); } catch {}
  location.href = "/painel";
});

iniciar();
