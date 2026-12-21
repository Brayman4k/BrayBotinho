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
let categorias_desligadas = new Set();
let limites = {};
let usos = {};
let aberto = null;  // comando com os limites abertos
let filtro = "todos";
const grupos_abertos = new Set();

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
    mostrar_canal();
  } else {
    $("#sem-bot").hidden = false;
  }
  if (eu.dono) {
    $("#bloco-sugestoes").hidden = false;
    document.querySelector('[data-precisa="dono"]').hidden = false;
    carregar_sugestoes(false);
  }
  atualizar_menu();
  periodos();
  carregar_bits("all");
  carregar_presentes();
}

// ---------- menu lateral: uma seção por vez, guardada no endereço (#comandos, #rankings...) ----------
function disponivel(vista) {
  const link = document.querySelector(`.painel__menu a[data-vista="${vista}"]`);
  return Boolean(link) && !link.closest("li").hidden;
}
function mostrar_vista(rolar) {
  let vista = location.hash.slice(1);
  if (!disponivel(vista)) vista = "canal";
  for (const v of document.querySelectorAll(".painel__vista")) v.hidden = v.dataset.vista !== vista;
  for (const a of document.querySelectorAll(".painel__menu a")) {
    if (a.dataset.vista === vista) {
      a.setAttribute("aria-current", "page");
      const faixa = a.closest(".painel__menu-lista");  // no celular o menu é uma faixa que rola para o lado
      if (faixa.scrollWidth > faixa.clientWidth) faixa.scrollLeft = a.offsetLeft - faixa.offsetLeft - 16;
    }
    else a.removeAttribute("aria-current");
  }
  if (vista === "estatisticas" && !estat) carregar_estat(7);
  if (rolar) {
    const topo = $("#painel").getBoundingClientRect().top;
    if (topo < 0) window.scrollBy({ top: topo - 16 });
  }
}
function atualizar_menu() {
  for (const li of document.querySelectorAll('.painel__menu [data-precisa="canal"]')) {
    li.hidden = !eu.canal && !(eu.dono && li.querySelector('[data-vista="estatisticas"]'));
  }
  mostrar_vista(false);
}
window.addEventListener("hashchange", () => mostrar_vista(true));

function mostrar_canal() {
  const c = eu.canal;
  $("#sem-bot").hidden = true;
  mostrar_ligado(c.ligado);
  $("#bloco-ligado").hidden = false;
  desativados = new Set(c.desativados);
  categorias_desligadas = new Set(c.categorias.filter((k) => !k.ativa).map((k) => k.id));
  limites = c.limites;
  usos = c.usos_hoje;
  mostrar_idioma(c.idioma);
  mostrar_jogos(c.jogos_todos);
  $("#mc-servidor").value = c.minecraft.replace(/ bedrock$/, "");
  $("#mc-bedrock").checked = c.minecraft.endsWith(" bedrock");
  $("#bloco-canal").hidden = false;
  $("#bloco-comandos").hidden = false;
  desenhar_comandos();
  personalizados = c.personalizados;
  variaveis();
  desenhar_personalizados();
  $("#bloco-personalizados").hidden = false;
  automaticas = c.automaticas;
  intervalos();
  desenhar_automaticas();
  $("#bloco-automaticas").hidden = false;
  atualizar_menu();
}

// ---------- colocar o bot no canal ----------
$("#adicionar").addEventListener("click", async () => {
  const b = $("#adicionar");
  const status = $("#adicionar-status");
  b.disabled = true;
  status.textContent = "Entrando no seu chat…";
  try {
    const d = await enviar("/painel/api/adicionar", {});
    if (!d.ok && d.motivo === "seguidores") {
      status.textContent = `O bot só entra em canais com pelo menos ${d.minimo} seguidores, e o seu tem ${numero.format(d.seguidores)} agora.`;
      b.disabled = false;
      return;
    }
    const r = await fetch("/painel/api/eu", { cache: "no-store", credentials: "same-origin" });
    eu = await r.json();
    status.textContent = "";
    if (eu.canal) mostrar_canal();
    erro("");
  } catch {
    status.textContent = "A Twitch não deixou entrar agora. Tente de novo daqui a pouco, ou digite %join no chat do braybotinho.";
    b.disabled = false;
  }
});

// ---------- língua, jogos e Minecraft ----------
function mostrar_idioma(idioma) {
  for (const b of document.querySelectorAll("[data-idioma]")) b.setAttribute("aria-pressed", String(b.dataset.idioma === idioma));
}
for (const b of document.querySelectorAll("[data-idioma]")) {
  b.addEventListener("click", async () => {
    try {
      mostrar_idioma((await enviar("/painel/api/idioma", { idioma: b.dataset.idioma })).idioma);
      erro("");
    } catch {
      erro("Não consegui mudar a língua agora. Tente de novo.");
    }
  });
}
function mostrar_jogos(todos) {
  for (const b of document.querySelectorAll("[data-jogos]")) b.setAttribute("aria-pressed", String((b.dataset.jogos === "todos") === todos));
}
for (const b of document.querySelectorAll("[data-jogos]")) {
  b.addEventListener("click", async () => {
    try {
      mostrar_jogos((await enviar("/painel/api/jogos", { todos: b.dataset.jogos === "todos" })).todos);
      erro("");
    } catch {
      erro("Não consegui mudar quem pode começar jogos agora. Tente de novo.");
    }
  });
}

async function salvar_mc(servidor, bedrock) {
  const status = $("#mc-status");
  try {
    const r = await fetch("/painel/api/minecraft", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
      body: JSON.stringify({ servidor, bedrock }),
    });
    const d = await r.json().catch(() => ({}));
    if (r.status === 400 && d.motivo === "endereco") {
      status.textContent = "Esse endereço não parece de um servidor. Exemplo: mc.hypixel.net";
      $("#mc-servidor").focus();
      return;
    }
    if (!r.ok) throw new Error(r.status);
    $("#mc-servidor").value = d.minecraft.replace(/ bedrock$/, "");
    $("#mc-bedrock").checked = d.minecraft.endsWith(" bedrock");
    status.textContent = d.minecraft ? `Servidor salvo: ${d.minecraft}.` : "Servidor removido.";
  } catch {
    status.textContent = "Não consegui salvar agora. Tente de novo.";
  }
}
$("#mc-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const servidor = $("#mc-servidor").value.trim();
  if (!servidor) {
    $("#mc-status").textContent = "Digite o endereço do servidor, ou use Remover.";
    $("#mc-servidor").focus();
    return;
  }
  salvar_mc(servidor, $("#mc-bedrock").checked);
});
$("#mc-remover").addEventListener("click", () => salvar_mc("", false));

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
function vezes(n) {
  return `${numero.format(n)} ${n === 1 ? "vez" : "vezes"}`;
}
function resumo_limite(nome) {
  const l = limites[nome];
  if (!l) return "";
  const partes = [];
  if (l.espera) partes.push(`espera de ${l.espera}s`);
  if (l.maximo) partes.push(`até ${vezes(l.maximo)} por dia`);
  return partes.join(" e ");
}

function form_limite(c) {
  const f = el("form", "painel__limite");
  f.noValidate = true;
  const l = limites[c.nome] || { espera: 0, maximo: 0 };
  const campo = (texto, nome, valor, max) => {
    const label = el("label", null, texto);
    const input = el("input");
    input.type = "number";
    input.name = nome;
    input.min = "0";
    input.max = String(max);
    input.inputMode = "numeric";
    input.value = valor ? String(valor) : "";
    input.placeholder = "sem limite";
    label.append(input);
    return label;
  };
  const salvar = el("button", "btn btn--curto", "Salvar");
  salvar.type = "submit";
  const nota = el("p", null, `Usado ${vezes(usos[c.nome] || 0)} hoje no seu canal. Deixe em branco para não ter limite.`);
  f.append(campo("Espera entre usos (segundos)", "espera", l.espera, 3600), campo("Máximo de usos por dia", "maximo", l.maximo, 10000), salvar, nota);
  f.addEventListener("submit", async (e) => {
    e.preventDefault();
    const espera = Number(f.elements.espera.value || 0);
    const maximo = Number(f.elements.maximo.value || 0);
    if (!Number.isInteger(espera) || espera < 0 || espera > 3600 || !Number.isInteger(maximo) || maximo < 0 || maximo > 10000) {
      nota.textContent = "Use números inteiros: espera de 0 a 3600 segundos e até 10.000 usos por dia.";
      return;
    }
    salvar.disabled = true;
    try {
      const d = await enviar("/painel/api/limite", { comando: c.nome, espera, maximo });
      if (d.espera || d.maximo) limites[c.nome] = { espera: d.espera, maximo: d.maximo };
      else delete limites[c.nome];
      erro("");
      aberto = null;
      desenhar_comandos();
    } catch {
      nota.textContent = "Não consegui salvar agora. Tente de novo.";
      salvar.disabled = false;
    }
  });
  return f;
}

function interruptor(ligado, rotulo, desabilitado) {
  const b = el("button", "interruptor");
  b.type = "button";
  b.setAttribute("role", "switch");
  b.setAttribute("aria-checked", String(ligado));
  b.setAttribute("aria-label", rotulo);
  b.disabled = desabilitado;
  return b;
}

function linha_comando(c, categoria_ligada) {
  const li = el("li", "cmd");
  const pela_categoria = !categoria_ligada;
  const ativo = !desativados.has(c.nome) && categoria_ligada;
  if (!ativo) li.classList.add("cmd--desligado");
  const texto = el("div", "cmd__texto");
  const nome = el("span", "cmd__nome", `%${c.nome}`);
  texto.append(nome, el("span", "cmd__ajuda", c.ajuda || c.categoria));
  const limite = resumo_limite(c.nome);
  if (limite) texto.append(el("span", "cmd__limite", `Limite: ${limite}`));
  const acoes = el("div", "cmd__acoes");
  if (!c.fixo) {
    const l = el("button", "cmd__link", aberto === c.nome ? "Fechar" : "Limites");
    l.type = "button";
    l.setAttribute("aria-expanded", String(aberto === c.nome));
    l.setAttribute("aria-label", `Limites do %${c.nome}`);
    l.addEventListener("click", () => {
      aberto = aberto === c.nome ? null : c.nome;
      desenhar_comandos();
      if (aberto) document.querySelector(`[data-limite="${CSS.escape(c.nome)}"] input`)?.focus();
    });
    acoes.append(l);
  }
  const rotulo = c.fixo ? `%${c.nome}: sempre ligado` : pela_categoria ? `%${c.nome}: desligado pela categoria` : `%${c.nome}`;
  const sw = interruptor(ativo, rotulo, c.fixo || pela_categoria);
  sw.addEventListener("click", async () => {
    sw.disabled = true;
    try {
      desativados = new Set((await enviar("/painel/api/comando", { comando: c.nome, ativo: !ativo })).desativados);
      erro("");
    } catch {
      erro("Não consegui mudar esse comando agora. Tente de novo.");
    }
    desenhar_comandos();
  });
  acoes.append(sw);
  li.append(texto, acoes);
  if (aberto === c.nome) {
    const f = form_limite(c);
    f.dataset.limite = c.nome;
    li.append(f);
  }
  return li;
}

function desenhar_comandos() {
  const termo = sem_acento($("#comandos-busca").value.trim());
  const filtrando = Boolean(termo) || filtro !== "todos";
  const comandos = eu.canal.comandos.filter((c) => {
    if (termo && !sem_acento(`${c.nome} ${c.categoria} ${c.ajuda}`).includes(termo)) return false;
    if (filtro === "desligados") return desativados.has(c.nome) || categorias_desligadas.has(c.grupo);
    if (filtro === "limites") return Boolean(limites[c.nome]);
    return true;
  });
  const total_desligados = eu.canal.comandos.filter((c) => desativados.has(c.nome) || categorias_desligadas.has(c.grupo)).length;
  $("#comandos-total").textContent = filtrando
    ? `${comandos.length} ${comandos.length === 1 ? "comando encontrado" : "comandos encontrados"}`
    : `${eu.canal.comandos.length} comandos em ${eu.canal.categorias.length} categorias, ${total_desligados} ${total_desligados === 1 ? "desligado" : "desligados"}`;

  // as categorias fixas (administração e miscelânea) vão para o fim
  const categorias = [...eu.canal.categorias].sort((a, b) => Number(a.fixa) - Number(b.fixa) || a.nome.localeCompare(b.nome, "pt-BR"));
  const grupos = categorias.map((k) => {
    const lista = comandos.filter((c) => c.grupo === k.id);
    if (filtrando && !lista.length) return null;
    const ligada = !categorias_desligadas.has(k.id);
    const desligados = lista.filter((c) => !ligada || desativados.has(c.nome)).length;
    const aberta = filtrando || grupos_abertos.has(k.id);
    const grupo = el("section", "cmds__grupo");
    if (!ligada) grupo.classList.add("cmds__grupo--desligado");
    const cabeca = el("div", "cmds__cabeca");
    const abrir = el("button", "cmds__abrir");
    abrir.type = "button";
    abrir.setAttribute("aria-expanded", String(aberta));
    abrir.id = `grupo-${k.id}`;
    const resumo = !ligada ? "categoria desligada" : desligados ? `${lista.length} comandos, ${desligados} ${desligados === 1 ? "desligado" : "desligados"}` : `${lista.length} ${lista.length === 1 ? "comando" : "comandos"}`;
    abrir.append(el("span", "cmds__seta"), el("span", "cmds__nome", k.nome), el("span", "cmds__resumo", resumo));
    abrir.addEventListener("click", () => {
      if (filtrando) return;
      grupos_abertos.has(k.id) ? grupos_abertos.delete(k.id) : grupos_abertos.add(k.id);
      desenhar_comandos();
      document.getElementById(`grupo-${k.id}`)?.focus();
    });
    const sw = interruptor(ligada, k.fixa ? `Categoria ${k.nome}: sempre ligada` : `Categoria ${k.nome}`, k.fixa);
    sw.addEventListener("click", async () => {
      sw.disabled = true;
      try {
        categorias_desligadas = new Set((await enviar("/painel/api/categoria", { categoria: k.id, ativa: !ligada })).desligadas);
        erro("");
      } catch {
        erro("Não consegui mudar essa categoria agora. Tente de novo.");
      }
      desenhar_comandos();
    });
    cabeca.append(abrir, sw);
    grupo.append(cabeca);
    if (aberta) {
      const ul = el("ul", "cmds__lista");
      ul.append(...lista.map((c) => linha_comando(c, ligada)));
      grupo.append(ul);
    }
    return grupo;
  }).filter(Boolean);
  if (!grupos.length) {
    $("#comandos-grupos").replaceChildren(el("p", "aviso", filtro === "limites" ? "Nenhum comando com limite ainda." : filtro === "desligados" ? "Nenhum comando desligado." : "Nenhum comando com esse nome."));
    return;
  }
  $("#comandos-grupos").replaceChildren(...grupos);
}
for (const b of document.querySelectorAll("[data-filtro]")) {
  b.addEventListener("click", () => {
    filtro = b.dataset.filtro;
    for (const o of document.querySelectorAll("[data-filtro]")) o.setAttribute("aria-pressed", String(o === b));
    desenhar_comandos();
  });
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

// ---------- comandos personalizados ----------
let personalizados = [];
let editando = null;  // nome do comando em edição

function exemplo(resposta) {
  // prévia com o seu nome, alguém marcado e o contador seguinte
  const atual = personalizados.find((p) => p.nome === editando);
  return resposta.replace(/\{(usuario|alvo|texto|contador|canal|aleatorio)(?::(\d+)-(\d+))?\}/gi, (_, k, a, b) => {
    k = k.toLowerCase();
    if (k === "usuario") return eu.login;
    if (k === "alvo") return "alguem_do_chat";
    if (k === "texto") return "@alguem_do_chat olá";
    if (k === "contador") return String((atual ? atual.usos : 0) + 1);
    if (k === "canal") return eu.canal.nome;
    return a ? String(Math.min(+a, +b)) : "42";
  });
}

function variaveis() {
  $("#pers-variaveis").replaceChildren(...Object.entries(eu.canal.variaveis).map(([nome, ajuda]) => {
    const b = el("button", "chip", `{${nome}}`);
    b.type = "button";
    b.title = ajuda;
    b.setAttribute("aria-label", `Inserir {${nome}}: ${ajuda}`);
    b.addEventListener("click", () => {
      const t = $("#pers-resposta");
      const inicio = t.selectionStart ?? t.value.length;
      const fim = t.selectionEnd ?? t.value.length;
      const v = `{${nome}}`;
      t.value = t.value.slice(0, inicio) + v + t.value.slice(fim);
      t.focus();
      t.setSelectionRange(inicio + v.length, inicio + v.length);
      previa();
    });
    return b;
  }));
}

function previa() {
  const r = $("#pers-resposta").value.trim();
  $("#pers-previa").textContent = r ? `No chat: ${exemplo(r)}` : "";
}
$("#pers-resposta").addEventListener("input", previa);

function desenhar_personalizados() {
  const lista = $("#personalizados-lista");
  if (!personalizados.length) {
    lista.replaceChildren(el("li", "placar__vazio", "Nenhum comando personalizado ainda. Crie o primeiro abaixo."));
    return;
  }
  lista.replaceChildren(...personalizados.map((p) => {
    const li = el("li", "pers__item");
    const texto = el("div", "pers__texto");
    texto.append(el("span", "cmd__nome", `%${p.nome}`), el("span", "pers__resposta", p.resposta));
    const info = [];
    info.push(p.espera ? `espera de ${p.espera}s` : "sem espera");
    if (p.so_mods) info.push("só mods");
    info.push(`usado ${vezes(p.usos)}`);
    texto.append(el("span", "cmd__ajuda", info.join(", ")));
    const acoes = el("div", "cmd__acoes");
    const editar = el("button", "cmd__link", "Editar");
    editar.type = "button";
    editar.setAttribute("aria-label", `Editar o %${p.nome}`);
    editar.addEventListener("click", () => editar_personalizado(p));
    const apagar = el("button", "cmd__link", "Apagar");
    apagar.type = "button";
    apagar.setAttribute("aria-label", `Apagar o %${p.nome}`);
    apagar.addEventListener("click", async () => {
      if (!confirm(`Apagar o %${p.nome}? Não dá para desfazer.`)) return;
      try {
        await enviar("/painel/api/personalizado/apagar", { nome: p.nome });
        personalizados = personalizados.filter((o) => o.nome !== p.nome);
        if (editando === p.nome) limpar_form();
        desenhar_personalizados();
        erro("");
      } catch {
        erro("Não consegui apagar agora. Tente de novo.");
      }
    });
    acoes.append(editar, apagar);
    li.append(texto, acoes);
    return li;
  }));
}

function editar_personalizado(p) {
  editando = p.nome;
  $("#pers-form-titulo").textContent = `Editando o %${p.nome}`;
  $("#pers-nome").value = p.nome;
  $("#pers-nome").readOnly = true;
  $("#pers-resposta").value = p.resposta;
  $("#pers-espera").value = String(p.espera);
  $("#pers-mods").checked = p.so_mods;
  $("#pers-salvar").textContent = "Salvar mudanças";
  $("#pers-cancelar").hidden = false;
  $("#pers-status").textContent = "";
  previa();
  $("#pers-form").scrollIntoView({ block: "start" });
  $("#pers-resposta").focus();
}

function limpar_form() {
  editando = null;
  $("#pers-form").reset();
  $("#pers-nome").readOnly = false;
  $("#pers-form-titulo").textContent = "Novo comando";
  $("#pers-salvar").textContent = "Criar comando";
  $("#pers-cancelar").hidden = true;
  previa();
}
$("#pers-cancelar").addEventListener("click", () => {
  limpar_form();
  $("#pers-status").textContent = "";
});

$("#pers-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const status = $("#pers-status");
  const nome = $("#pers-nome").value.trim().toLowerCase().replace(/^[%!]/, "");
  const resposta = $("#pers-resposta").value.trim();
  if (!/^[a-z0-9_]{1,25}$/.test(nome)) {
    status.textContent = "O nome pode ter só letras sem acento, números e _ (até 25).";
    $("#pers-nome").focus();
    return;
  }
  if (!resposta) {
    status.textContent = "Escreva a resposta do comando.";
    $("#pers-resposta").focus();
    return;
  }
  const b = $("#pers-salvar");
  b.disabled = true;
  try {
    const r = await fetch("/painel/api/personalizado", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
      body: JSON.stringify({ nome, resposta, espera: $("#pers-espera").value, so_mods: $("#pers-mods").checked, novo: !editando }),
    });
    const d = await r.json().catch(() => ({}));
    if (!r.ok || !d.ok) {
      status.textContent = d.motivo ? d.motivo.charAt(0).toUpperCase() + d.motivo.slice(1) + "." : "Não consegui salvar agora. Tente de novo.";
      return;
    }
    const novo = !editando;
    personalizados = [...personalizados.filter((o) => o.nome !== d.comando.nome), d.comando].sort((a, b) => a.nome.localeCompare(b.nome));
    desenhar_personalizados();
    limpar_form();
    status.textContent = novo ? `Pronto! Digite %${d.comando.nome} no seu chat para testar.` : `O %${d.comando.nome} foi atualizado.`;
  } catch {
    status.textContent = "Não consegui salvar agora. Tente de novo.";
  } finally {
    b.disabled = false;
  }
});

// ---------- mensagens automáticas ----------
let automaticas = [];
let editando_auto = null;  // id da mensagem em edição

function minutos(n) {
  return n % 60 === 0 && n >= 60 ? `${n / 60} ${n === 60 ? "hora" : "horas"}` : `${n} minutos`;
}
function intervalos() {
  $("#auto-intervalo").replaceChildren(...eu.canal.intervalos.map((n) => {
    const o = el("option", null, minutos(n));
    o.value = String(n);
    o.selected = n === 15;
    return o;
  }));
}

function desenhar_automaticas() {
  const lista = $("#automaticas-lista");
  if (!automaticas.length) {
    lista.replaceChildren(el("li", "placar__vazio", "Nenhuma mensagem automática ainda. Crie a primeira abaixo."));
    return;
  }
  lista.replaceChildren(...automaticas.map((a) => {
    const li = el("li", "pers__item");
    if (!a.ativa) li.classList.add("cmd--desligado");
    const texto = el("div", "pers__texto");
    const regra = [`a cada ${minutos(a.intervalo)}`];
    if (a.linhas) regra.push(`depois de ${a.linhas} ${a.linhas === 1 ? "mensagem" : "mensagens"} no chat`);
    regra.push(a.so_ao_vivo ? "só com a live no ar" : "mesmo com a live fora do ar");
    texto.append(el("span", "pers__resposta", a.mensagem), el("span", "cmd__ajuda", regra.join(", ")));
    const acoes = el("div", "cmd__acoes");
    const editar = el("button", "cmd__link", "Editar");
    editar.type = "button";
    editar.setAttribute("aria-label", `Editar a mensagem: ${a.mensagem.slice(0, 40)}`);
    editar.addEventListener("click", () => editar_automatica(a));
    const apagar = el("button", "cmd__link", "Apagar");
    apagar.type = "button";
    apagar.setAttribute("aria-label", `Apagar a mensagem: ${a.mensagem.slice(0, 40)}`);
    apagar.addEventListener("click", async () => {
      if (!confirm("Apagar essa mensagem automática? Não dá para desfazer.")) return;
      try {
        await enviar("/painel/api/automatica/apagar", { id: a.id });
        automaticas = automaticas.filter((o) => o.id !== a.id);
        if (editando_auto === a.id) limpar_auto();
        desenhar_automaticas();
        erro("");
      } catch {
        erro("Não consegui apagar agora. Tente de novo.");
      }
    });
    const sw = interruptor(a.ativa, `Mensagem automática: ${a.mensagem.slice(0, 40)}`, false);
    sw.addEventListener("click", async () => {
      sw.disabled = true;
      try {
        const d = await enviar("/painel/api/automatica", { ...a, ativa: !a.ativa });
        automaticas = automaticas.map((o) => (o.id === a.id ? d.automatica : o));
        erro("");
      } catch {
        erro("Não consegui mudar essa mensagem agora. Tente de novo.");
      }
      desenhar_automaticas();
    });
    acoes.append(editar, apagar, sw);
    li.append(texto, acoes);
    return li;
  }));
}

function editar_automatica(a) {
  editando_auto = a.id;
  $("#auto-form-titulo").textContent = "Editando a mensagem";
  $("#auto-mensagem").value = a.mensagem;
  $("#auto-intervalo").value = String(a.intervalo);
  $("#auto-linhas").value = String(a.linhas);
  $("#auto-vivo").checked = a.so_ao_vivo;
  $("#auto-salvar").textContent = "Salvar mudanças";
  $("#auto-cancelar").hidden = false;
  $("#auto-status").textContent = "";
  $("#auto-form").scrollIntoView({ block: "start" });
  $("#auto-mensagem").focus();
}
function limpar_auto() {
  editando_auto = null;
  $("#auto-form").reset();
  $("#auto-intervalo").value = "15";
  $("#auto-form-titulo").textContent = "Nova mensagem";
  $("#auto-salvar").textContent = "Criar mensagem";
  $("#auto-cancelar").hidden = true;
}
$("#auto-cancelar").addEventListener("click", () => {
  limpar_auto();
  $("#auto-status").textContent = "";
});

$("#auto-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const status = $("#auto-status");
  const mensagem = $("#auto-mensagem").value.trim();
  const linhas = Number($("#auto-linhas").value || 0);
  if (!mensagem) {
    status.textContent = "Escreva a mensagem.";
    $("#auto-mensagem").focus();
    return;
  }
  if (!Number.isInteger(linhas) || linhas < 0 || linhas > 100) {
    status.textContent = "As mensagens no chat vão de 0 a 100.";
    $("#auto-linhas").focus();
    return;
  }
  const atual = automaticas.find((o) => o.id === editando_auto);
  const b = $("#auto-salvar");
  b.disabled = true;
  try {
    const r = await fetch("/painel/api/automatica", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
      body: JSON.stringify({ id: editando_auto, mensagem, intervalo: Number($("#auto-intervalo").value), linhas,
        so_ao_vivo: $("#auto-vivo").checked, ativa: atual ? atual.ativa : true }),
    });
    const d = await r.json().catch(() => ({}));
    if (!r.ok || !d.ok) {
      status.textContent = d.motivo ? d.motivo.charAt(0).toUpperCase() + d.motivo.slice(1) + "." : "Não consegui salvar agora. Tente de novo.";
      return;
    }
    const nova = !editando_auto;
    automaticas = [...automaticas.filter((o) => o.id !== d.automatica.id), d.automatica].sort((x, y) => x.id - y.id);
    desenhar_automaticas();
    limpar_auto();
    status.textContent = nova ? `Pronto! A primeira sai daqui a ${minutos(d.automatica.intervalo)}, se o chat estiver movimentado.` : "Mensagem atualizada.";
  } catch {
    status.textContent = "Não consegui salvar agora. Tente de novo.";
  } finally {
    b.disabled = false;
  }
});

// ---------- estatísticas ----------
let estat = null;
let medida = "usos";
let dias_estat = 7;
let canal_estat = "";  // "" = o próprio canal; o dono pode escolher outro ou "todos"
const dia_curto = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", timeZone: "UTC" });
const dia_longo = new Intl.DateTimeFormat("pt-BR", { weekday: "short", day: "2-digit", month: "2-digit", timeZone: "UTC" });
const data_de = (iso) => new Date(`${iso}T12:00:00Z`);
const NOMES_MEDIDA = { usos: ["comando", "comandos"], mensagens: ["mensagem", "mensagens"] };
const plural = (n, [um, varios]) => `${numero.format(n)} ${n === 1 ? um : varios}`;

for (const b of document.querySelectorAll("[data-dias]")) b.addEventListener("click", () => carregar_estat(Number(b.dataset.dias)));
$("#estat-canal").addEventListener("change", (e) => { canal_estat = e.target.value; carregar_estat(dias_estat); });
for (const b of document.querySelectorAll("[data-medida]")) {
  b.addEventListener("click", () => {
    medida = b.dataset.medida;
    for (const o of document.querySelectorAll("[data-medida]")) o.setAttribute("aria-pressed", String(o === b));
    if (estat) { desenhar_grafico(); desenhar_por_canal(); }
  });
}

async function carregar_estat(dias) {
  dias_estat = dias;
  for (const b of document.querySelectorAll("[data-dias]")) b.setAttribute("aria-pressed", String(Number(b.dataset.dias) === dias));
  $("#estat-grafico").replaceChildren(el("p", "aviso", "Carregando…"));
  try {
    const canal = canal_estat ? `&canal=${encodeURIComponent(canal_estat)}` : "";
    const r = await fetch(`/painel/api/estatisticas?dias=${dias}${canal}`, { cache: "no-store", credentials: "same-origin" });
    if (!r.ok) throw new Error(r.status);
    estat = await r.json();
    if (estat.canais) opcoes_canal();
  } catch {
    $("#estat-grafico").replaceChildren(el("p", "aviso", "Não consegui carregar as estatísticas agora. Tente de novo daqui a pouco."));
    return;
  }
  const t = estat.totais;
  const numeros = [["Comandos usados", t.usos], ["Mensagens no chat", t.mensagens], ["Pessoas que conversaram", t.pessoas]];
  $("#estat-numeros").replaceChildren(...numeros.map(([rotulo, valor]) => {
    const d = el("div", "estat__numero");
    d.append(el("dt", null, rotulo), el("dd", null, numero.format(valor)));
    return d;
  }));
  $("#estat-desde").textContent = estat.desde
    ? `O bot conta os comandos desde ${dia_curto.format(data_de(estat.desde))} e as mensagens desde a versão 0.41. Dias antes disso aparecem zerados.`
    : "O bot ainda não contou nada neste canal. Os números aparecem conforme o chat usa os comandos.";
  $("#estat-tabela").replaceChildren(...[...estat.dias].reverse().map((d) => {
    const tr = el("tr");
    tr.append(el("td", null, dia_longo.format(data_de(d.dia))), el("td", null, numero.format(d.usos)), el("td", null, numero.format(d.mensagens)));
    return tr;
  }));
  ranking($("#estat-comandos"), estat.comandos.map(([n, v]) => [`%${n}`, v]), NOMES_MEDIDA.usos.map((x) => x.replace("comando", "uso")), "Nenhum comando usado nesse período.");
  ranking($("#estat-chat"), estat.chat, NOMES_MEDIDA.mensagens, "Ninguém conversou nesse período (as mensagens são contadas desde a versão 0.41).");
  desenhar_grafico();
  desenhar_por_canal();
}

function opcoes_canal() {
  // só o dono do bot recebe a lista de canais
  const sel = $("#estat-canal");
  const proprio = eu.canal ? String(eu.id) : null;
  const opcoes = [];
  if (proprio) opcoes.push(["", "Meu canal"]);
  opcoes.push(["todos", "Todos os canais"]);
  for (const [id, nome] of estat.canais) if (id !== proprio) opcoes.push([id, nome]);
  sel.replaceChildren(...opcoes.map(([valor, rotulo]) => {
    const o = el("option", null, rotulo);
    o.value = valor;
    return o;
  }));
  sel.value = canal_estat || (proprio ? "" : "todos");
  $("#estat-canal-campo").hidden = false;
  const nome = estat.canal === "todos" ? null : (estat.canais.find(([id]) => id === estat.canal) || [])[1];
  $("#estat-titulo").textContent = estat.canal === "todos" ? "Estatísticas de todos os canais"
    : nome && estat.canal !== proprio ? `Estatísticas de ${nome}` : "Estatísticas do canal";
}

function desenhar_por_canal() {
  const bloco = $("#bloco-por-canal");
  bloco.hidden = !estat.por_canal;
  if (!estat.por_canal) return;
  const i = medida === "usos" ? 1 : 2;
  const itens = estat.por_canal.map((c) => [c[0], c[i]]).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  $("#estat-canais-titulo").textContent = medida === "usos" ? "Comandos por canal" : "Mensagens por canal";
  ranking($("#estat-por-canal"), itens, medida === "usos" ? ["uso", "usos"] : NOMES_MEDIDA.mensagens, "Nenhum canal teve registros nesse período.");
}

function ranking(lista, itens, nomes, vazio_texto) {
  if (!itens.length) return lista.replaceChildren(el("li", "placar__vazio", vazio_texto));
  const maior = itens[0][1] || 1;
  lista.replaceChildren(...itens.map(([nome, valor]) => {
    const li = el("li", "estat__item");
    const barra = el("span", "estat__trilho");
    const cheio = el("span", "estat__cheio");
    cheio.style.inlineSize = `${Math.max(2, (valor / maior) * 100)}%`;
    barra.append(cheio);
    li.append(el("span", "estat__nome", nome), el("span", "estat__valor", plural(valor, nomes)), barra);
    return li;
  }));
}

function teto(n) {
  // um número redondo logo acima do maior valor, para a linha de referência do gráfico
  if (n <= 5) return 5;
  const p = 10 ** Math.floor(Math.log10(n));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((v) => v >= n);
}

function desenhar_grafico() {
  const caixa = $("#estat-grafico");
  const dias = estat.dias;
  const nomes = NOMES_MEDIDA[medida];
  const maior = Math.max(0, ...dias.map((d) => d[medida]));
  $("#estat-grafico-titulo").textContent = medida === "usos" ? "Comandos por dia" : "Mensagens por dia";
  if (!maior) {
    caixa.replaceChildren(el("p", "aviso", `Nenhum registro de ${nomes[1]} nesse período.`));
    return;
  }
  const topo = teto(maior);
  const area = el("div", "estat__area");
  area.style.setProperty("--colunas", String(dias.length));
  const guia = el("span", "estat__guia", numero.format(topo));
  const dica = el("div", "estat__dica");
  dica.setAttribute("aria-hidden", "true");  // a coluna já diz o mesmo para leitores de tela
  dica.hidden = true;
  const barras = el("div", "estat__barras");
  for (const d of dias) {
    const col = el("div", "estat__coluna");
    col.tabIndex = 0;
    const texto = `${dia_longo.format(data_de(d.dia))}: ${plural(d[medida], nomes)}`;
    col.setAttribute("aria-label", texto);
    const barra = el("span", "estat__barra");
    barra.style.blockSize = d[medida] ? `max(2px, ${(d[medida] / topo) * 100}%)` : "0";
    col.append(barra);
    const mostrar = () => {
      dica.textContent = texto;
      dica.hidden = false;
      const c = col.getBoundingClientRect();
      const a = area.getBoundingClientRect();
      const meio = c.left - a.left + c.width / 2;
      dica.style.insetInlineStart = `${Math.min(Math.max(meio, 80), a.width - 80)}px`;
    };
    const esconder = () => { dica.hidden = true; };
    col.addEventListener("pointerenter", mostrar);
    col.addEventListener("focus", mostrar);
    col.addEventListener("pointerleave", esconder);
    col.addEventListener("blur", esconder);
    barras.append(col);
  }
  const eixo = el("div", "estat__eixo");
  const marcas = [0, Math.floor((dias.length - 1) / 2), dias.length - 1];
  for (const i of [...new Set(marcas)]) eixo.append(el("span", null, dia_curto.format(data_de(dias[i].dia))));
  area.setAttribute("role", "group");
  area.setAttribute("aria-label", `${$("#estat-grafico-titulo").textContent}, de ${dia_curto.format(data_de(dias[0].dia))} a ${dia_curto.format(data_de(dias[dias.length - 1].dia))}. Maior valor: ${plural(maior, nomes)}.`);
  area.append(guia, barras, dica);
  caixa.replaceChildren(area, eixo);
}

// ---------- sugestões (só o dono do bot) ----------
const quando = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short", timeZone: "America/Sao_Paulo" });
let todas_sugestoes = false;
for (const b of document.querySelectorAll("[data-sugestoes]")) {
  b.addEventListener("click", () => carregar_sugestoes(b.dataset.sugestoes === "todas"));
}
async function carregar_sugestoes(todas) {
  todas_sugestoes = todas;
  for (const b of document.querySelectorAll("[data-sugestoes]")) b.setAttribute("aria-pressed", String((b.dataset.sugestoes === "todas") === todas));
  const lista = $("#sugestoes-lista");
  try {
    const r = await fetch(`/painel/api/sugestoes${todas ? "?todas=1" : ""}`, { cache: "no-store", credentials: "same-origin" });
    if (!r.ok) throw new Error(r.status);
    const d = await r.json();
    if (!d.lista.length) {
      lista.replaceChildren(el("li", "placar__vazio", todas ? "Ninguém mandou nada ainda." : "Nenhuma sugestão nova."));
      return;
    }
    lista.replaceChildren(...d.lista.map((s) => {
      const li = el("li", "painel__sugestao");
      const data = new Date(`${s.quando}Z`);
      const tipo = s.tipo === "bug" ? "Bug" : "Sugestão";
      li.append(
        el("span", "painel__sugestao-quem", `${tipo} de ${s.nome} no canal ${s.canal || "?"}, ${isNaN(data) ? "" : quando.format(data)}`),
        el("p", "painel__sugestao-texto", s.texto),
      );
      const b = el("button", "chip", s.lida ? "Marcar como nova" : "Marcar como lida");
      b.type = "button";
      b.addEventListener("click", async () => {
        b.disabled = true;
        try {
          await enviar("/painel/api/sugestao", { id: s.id, lida: !s.lida });
          carregar_sugestoes(todas_sugestoes);
        } catch {
          b.disabled = false;
          erro("Não consegui marcar agora. Tente de novo.");
        }
      });
      li.append(b);
      return li;
    }));
  } catch {
    lista.replaceChildren(el("li", "placar__vazio", "Não consegui carregar as sugestões agora."));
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
