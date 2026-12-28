// Página /perfil/<nick>: tudo o que a pessoa juntou no bot. Quem entra com a Twitch pode deixar o próprio perfil privado.
(() => {
  const $ = (s) => document.querySelector(s);
  const API = "/painel/api/perfil";
  const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  };
  const numero = (n) => new Intl.NumberFormat("pt-BR").format(n);
  const pontos = (n) => `${n < 0 ? "−" : "+"}${numero(Math.abs(n))}`;
  const contar = (n, um, varios) => `${numero(n)} ${n === 1 ? um : varios}`;
  const data = (iso) => iso.split("-").reverse().join("/");
  const nick = () => {
    try { return decodeURIComponent(location.pathname.split("/").filter(Boolean)[1] || "").replace(/^@/, "").toLowerCase(); } catch { return ""; }
  };

  // um cartão com título e linhas de [nome, valor]
  const cartao = (titulo, linhas) => {
    const sec = el("section", "perfil__cartao"), dl = el("dl", "perfil__linhas");
    for (const [nome, valor] of linhas) {
      const div = el("div", "perfil__linha");
      div.append(el("dt", "", nome), el("dd", "", valor));
      dl.append(div);
    }
    sec.append(el("h2", "", titulo), dl);
    return sec;
  };

  function cartoes(p) {
    const lista = [], falta = [];
    const medidas = Object.entries(p.medidas).filter(([, m]) => m);
    for (const [nome, m] of Object.entries(p.medidas)) if (!m) falta.push(`%${nome}`);
    if (medidas.length) lista.push(cartao("Medidas", medidas.map(([nome, m]) =>
      [`%${nome}`, `${m.cm}cm ${m.titulo}${m.loja ? ` (${m.loja > 0 ? "+" : "−"}${Math.abs(m.loja)}cm da loja)` : ""}`])));
    if (p.aura) lista.push(cartao("Aura", [["Saldo", pontos(p.aura.saldo)], ["Hoje", p.aura.hoje == null ? "ainda não farmou" : pontos(p.aura.hoje)]]));
    else falta.push("%aura");
    if (p.cookies) lista.push(cartao("Cookies", [["Guardados", numero(p.cookies.guardados)], ["Comidos", numero(p.cookies.comidos)],
      ["Doados", numero(p.cookies.doados)], ["Recebidos", numero(p.cookies.recebidos)], ["Sequência", contar(p.cookies.sequencia, "dia", "dias")]]));
    else falta.push("%cookie");
    if (p.dungeon) lista.push(cartao("Dungeon", [["Classe", p.dungeon.classe], ["Nível", numero(p.dungeon.nivel)], ["Experiência", `${numero(p.dungeon.xp)} XP`],
      ["Vitórias", numero(p.dungeon.vitorias)], ["Derrotas", numero(p.dungeon.derrotas)]]));
    else falta.push("%ed");
    const resto = [];
    if (p.casa) resto.push(["Casa de Hogwarts", p.casa]); else falta.push("%chapeu");
    if (p.pets.length) resto.push([p.pets.length === 1 ? "Pet" : "Pets", p.pets.map((x) => `${x.nome} ${x.emoji}`.trim()).join(", ")]); else falta.push("%petlist");
    for (const c of p.casamentos) resto.push(["Casamento", `${c.nome ? `com ${c.nome}, ` : ""}desde ${data(c.desde)}`]);
    if (p.comandos) resto.push(["Comandos usados", numero(p.comandos)]);
    if (resto.length) lista.push(cartao("Mais", resto));
    return [lista, falta];
  }

  const aviso = (titulo, texto) => {
    $("#perfil-ficha").hidden = true;
    $("#perfil-aviso").hidden = false;
    $("#perfil-aviso-titulo").textContent = titulo;
    $("#perfil-aviso-texto").textContent = texto;
  };

  function privacidade(privado) {
    $("#perfil-privado-estado").textContent = privado ? "Seu perfil está privado: só você vê esta página." : "Seu perfil está público: qualquer pessoa pode ver.";
    const botao = $("#perfil-privar");
    botao.textContent = privado ? "Abrir o perfil" : "Deixar privado";
    botao.dataset.privar = String(!privado);
  }

  function ficha(p) {
    $("#perfil-aviso").hidden = true;
    $("#perfil-ficha").hidden = false;
    const foto = $("#perfil-foto");
    foto.src = p.foto || "/img/favicon.png";
    foto.alt = p.foto ? `Foto de ${p.nome}` : "";
    $("#perfil-nome").textContent = p.badge ? `${p.nome} ${p.badge}` : p.nome;
    $("#perfil-desde").textContent = `No bot desde ${data(p.desde)}`;
    $("#perfil-twitch").href = `https://www.twitch.tv/${encodeURIComponent(p.nome)}`;
    const [lista, falta] = cartoes(p);
    $("#perfil-cartoes").replaceChildren(...lista);
    $("#perfil-vazio").hidden = lista.length > 0;
    $("#perfil-falta").hidden = !p.meu || !falta.length;
    $("#perfil-falta").textContent = `Para completar o seu perfil, use no chat: ${falta.join(", ")}`;
    $("#perfil-dono").hidden = !p.meu;
    if (p.meu) privacidade(p.privado);
  }

  async function iniciar() {
    const nome = nick();
    let p;
    try {
      const r = await fetch(`${API}?nome=${encodeURIComponent(nome)}`, { credentials: "same-origin" });
      if (!r.ok) throw new Error(r.status);
      p = await r.json();
    } catch {
      return aviso("Não consegui carregar agora", "Tente de novo daqui a pouco.");
    }
    $("#perfil-entrar").hidden = Boolean(p.logado);
    $("#perfil-meu").hidden = !p.logado || p.meu;
    if (p.logado) $("#perfil-meu").href = `/perfil/${encodeURIComponent(p.logado)}`;
    if (!nome) {
      const erro = new URLSearchParams(location.search).get("erro");
      return aviso(erro ? "O login não terminou" : "De quem é o perfil?", erro ? "Tente entrar com a Twitch de novo." : "Digite um nick da Twitch, ou entre para ver o seu.");
    }
    document.title = `${nome}: perfil no BrayBotinho`;
    if (p.situacao === "privado") return aviso("Este perfil é privado", `Se você é ${nome}, entre com a Twitch para ver.`);
    if (p.situacao !== "ok") {
      return aviso(p.meu ? "Você ainda não tem perfil" : `${nome} ainda não tem perfil`,
        "O perfil aparece depois do primeiro comando no chat de um canal com o bot. Um bom começo é o %cookie.");
    }
    ficha(p);
  }

  $("#perfil-busca").addEventListener("submit", (e) => {
    e.preventDefault();
    const nome = $("#perfil-nick").value.trim().replace(/^@/, "").toLowerCase();
    if (nome) location.href = `/perfil/${encodeURIComponent(nome)}`;
  });

  $("#perfil-privar").addEventListener("click", async () => {
    const botao = $("#perfil-privar"), erro = $("#perfil-erro");
    erro.textContent = "";
    botao.disabled = true;
    try {
      const r = await fetch(API, {
        method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ privado: botao.dataset.privar === "true" }),
      });
      if (!r.ok) throw new Error(r.status);
      privacidade((await r.json()).privado);
    } catch {
      erro.textContent = "Não consegui mudar agora. Recarregue a página e tente de novo.";
    } finally {
      botao.disabled = false;
    }
  });

  iniciar();
})();
