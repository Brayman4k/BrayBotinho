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

  const VAZIO = "—"; // o que a pessoa ainda não tem: todo perfil mostra os mesmos campos, nos mesmos lugares

  // um par nome/valor; o que falta fica apagado e os leitores de tela ouvem "ainda não tem"
  const par = (cls, nome, valor, extra) => {
    const div = el("div", cls), dd = el("dd", "", valor);
    if (valor === VAZIO) { dd.className = "perfil__nada"; dd.replaceChildren(el("span", "visually-hidden", "ainda não tem")); dd.dataset.vazio = VAZIO; }
    div.append(el("dt", "", nome), dd);
    if (extra) div.append(el("dd", "perfil__detalhe", extra));
    return div;
  };

  const cartao = (titulo, linhas) => {
    const sec = el("section", "perfil__cartao"), dl = el("dl", "perfil__linhas");
    dl.append(...linhas.map(([nome, valor]) => par("perfil__linha", nome, valor)));
    sec.append(el("h2", "", titulo), dl);
    return sec;
  };

  const destaques = (p) => [
    ["Aura", p.aura ? pontos(p.aura.saldo) : VAZIO],
    ["Aura de hoje", p.aura && p.aura.hoje != null ? pontos(p.aura.hoje) : VAZIO],
    ["Comandos usados", p.comandos ? numero(p.comandos) : VAZIO],
  ].map(([nome, valor]) => par("perfil__destaque", nome, valor));

  const medidas = (p) => Object.entries(p.medidas).map(([nome, m]) => (m
    ? par("perfil__medida", `%${nome}`, `${m.cm}cm`, `${m.titulo}${m.loja ? ` (${m.loja > 0 ? "+" : "−"}${Math.abs(m.loja)}cm da loja)` : ""}`)
    : par("perfil__medida", `%${nome}`, VAZIO, "ainda não usou")));

  function cartoes(p) {
    const de = (grupo, campo) => (p[grupo] ? numero(p[grupo][campo]) : VAZIO);
    const lista = (itens) => itens.join(", ") || VAZIO;
    return [
      cartao("Cookies", [["Guardados", de("cookies", "guardados")], ["Comidos", de("cookies", "comidos")], ["Doados", de("cookies", "doados")],
        ["Recebidos", de("cookies", "recebidos")], ["Sequência", p.cookies ? contar(p.cookies.sequencia, "dia", "dias") : VAZIO]]),
      cartao("Dungeon", [["Classe", p.dungeon ? p.dungeon.classe : VAZIO], ["Nível", de("dungeon", "nivel")],
        ["Experiência", p.dungeon ? `${numero(p.dungeon.xp)} XP` : VAZIO], ["Vitórias", de("dungeon", "vitorias")], ["Derrotas", de("dungeon", "derrotas")]]),
      cartao("Sobre", [["Casa de Hogwarts", p.casa || VAZIO], ["Pets", lista(p.pets.map((x) => `${x.nome} ${x.emoji}`.trim()))],
        ["Casamento", lista(p.casamentos.map((c) => `${c.nome ? `${c.nome}, ` : ""}desde ${data(c.desde)}`))], ["Badge", p.badge || VAZIO], ["No bot desde", data(p.desde)]]),
    ];
  }

  // os comandos que completam o perfil, para quem está vendo o próprio
  const faltando = (p) => [
    ...Object.entries(p.medidas).filter(([, m]) => !m).map(([nome]) => `%${nome}`),
    ...[[p.aura, "%aura"], [p.cookies, "%cookie"], [p.dungeon, "%ed"], [p.casa, "%chapeu"], [p.pets.length, "%petlist"]].filter(([tem]) => !tem).map(([, c]) => c),
  ];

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
    foto.alt = "";
    // sem foto não há o que ampliar
    $("#perfil-ampliar").disabled = !p.foto;
    $("#perfil-ver-foto").hidden = !p.foto;
    $("#perfil-zoom-foto").alt = `Foto de ${p.nome}`;
    $("#perfil-nome").textContent = p.badge ? `${p.nome} ${p.badge}` : p.nome;
    $("#perfil-twitch").href = `https://www.twitch.tv/${encodeURIComponent(p.nome)}`;
    const falta = faltando(p);
    $("#perfil-destaques").replaceChildren(...destaques(p));
    $("#perfil-medidas").replaceChildren(...medidas(p));
    $("#perfil-cartoes").replaceChildren(...cartoes(p));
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

  const zoom = $("#perfil-zoom");
  function ampliar() {
    const grande = $("#perfil-zoom-foto"), normal = $("#perfil-foto").src;
    // a Twitch manda o endereço da foto de 300 px e costuma ter também a de 600; se não tiver, fica a de 300
    grande.onerror = () => { grande.onerror = null; grande.src = normal; };
    grande.src = normal.replace("300x300", "600x600");
    zoom.showModal();
  }
  $("#perfil-ampliar").addEventListener("click", ampliar);
  $("#perfil-ver-foto").addEventListener("click", ampliar);
  $("#perfil-zoom-fechar").addEventListener("click", () => zoom.close());
  zoom.addEventListener("click", (e) => { if (e.target === zoom) zoom.close(); }); // clicar fora também fecha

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
