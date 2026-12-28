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
    const div = el("div", cls), dd = el("dd");
    dd.append(valor); // texto, ou um elemento já montado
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

  const lista = (itens) => itens.join(", ") || VAZIO;

  function cartoes(p) {
    const de = (campo) => (p.cookies ? numero(p.cookies[campo]) : VAZIO);
    const cores = p.cores.length ? el("span", "perfil__cores") : VAZIO;
    if (p.cores.length) cores.append(...p.cores.map((cor) => { const c = el("span", "perfil__cor"); c.style.background = cor; c.title = cor; c.append(el("span", "visually-hidden", cor)); return c; }));
    const sobre = cartao("Sobre", [["Casa de Hogwarts", p.casa || VAZIO], ["Sabre de luz", p.sabre], ["Pets", lista(p.pets.map((x) => `${x.nome} ${x.emoji}`.trim()))],
      ["Casamento", lista(p.casamentos.map((c) => `${c.nome ? `${c.nome}, ` : ""}desde ${data(c.desde)}`))], ["Badge", p.badge || VAZIO],
      ["Lugar entre os fãs do bot", p.lugar ? `${numero(p.lugar)}º` : VAZIO], ["Cores salvas", cores], ["Servidor de Minecraft", p.minecraft || VAZIO],
      ["Na Twitch desde", p.twitch_desde ? data(p.twitch_desde) : VAZIO], ["No bot desde", data(p.desde)]]);
    sobre.classList.add("perfil__sobre");
    return [
      cartao("Cookies", [["Guardados", de("guardados")], ["Comidos", de("comidos")], ["Doados", de("doados")],
        ["Recebidos", de("recebidos")], ["Sequência", p.cookies ? contar(p.cookies.sequencia, "dia", "dias") : VAZIO]]),
      sobre,
    ];
  }

  /* ---------- dungeon e avatar ---------- */
  let atual = null, escolhas = null; // o perfil na tela e o avatar que está sendo montado

  const avatarDe = (p) => p.avatar || Avatar.padrao(p.nome, p.dungeon && p.dungeon.codigo);
  function desenhar(avatar) {
    const d = atual.dungeon;
    $("#perfil-avatar").innerHTML = Avatar.desenhar(d ? d.codigo : "", d ? d.fase : 0, avatar); // só desenho: nenhum texto da pessoa entra aqui
    $("#perfil-avatar").setAttribute("aria-label", d ? `Avatar da dungeon: ${d.classe}` : "Avatar, ainda sem classe na dungeon");
  }

  function dungeon(p) {
    const d = p.dungeon;
    desenhar(avatarDe(p));
    $("#perfil-classe").textContent = d ? d.classe : "Ainda sem classe";
    $("#perfil-xp").hidden = $("#perfil-batalhas").hidden = !d;
    if (d) {
      $("#perfil-xp-barra").value = Math.max(0, Math.min(100, (100 * (d.xp - d.xp_inicio)) / (d.xp_fim - d.xp_inicio)));
      $("#perfil-xp-texto").replaceChildren(el("strong", "", `Nível ${d.nivel}`), el("span", "", `${numero(d.xp)} de ${numero(d.xp_fim)} XP`));
      const total = d.vitorias + d.derrotas;
      $("#perfil-batalhas").replaceChildren(...[["Vitórias", numero(d.vitorias)], ["Derrotas", numero(d.derrotas)],
        ["Aproveitamento", total ? `${Math.round((100 * d.vitorias) / total)}%` : VAZIO]].map(([nome, valor]) => par("perfil__destaque", nome, valor)));
    }
    $("#perfil-proxima").textContent = !d ? "A classe e o nível aparecem depois do primeiro %ed no chat."
      : d.proxima ? `No nível ${d.proxima.nivel}: ${d.proxima.classe}, com equipamento novo no avatar.` : "Chegou à última classe.";
    $("#perfil-personalizar").hidden = !p.meu;
  }

  function editor() {
    $("#perfil-partes").replaceChildren(...Object.entries(Avatar.OPCOES).map(([parte, [titulo, opcoes]]) => {
      const grupo = el("fieldset", "perfil__parte"), linha = el("div", "perfil__opcoes");
      const cores = opcoes[0].startsWith("#");
      grupo.append(el("legend", "", titulo), linha);
      linha.append(...opcoes.map((opcao, i) => {
        const rotulo = el("label", cores ? "perfil__amostra" : "perfil__opcao"), campo = el("input");
        campo.type = "radio"; campo.name = parte; campo.value = i; campo.checked = escolhas[parte] === i;
        campo.addEventListener("change", () => { escolhas[parte] = i; desenhar(escolhas); });
        if (cores) rotulo.style.setProperty("--amostra", opcao);
        rotulo.append(campo, el("span", cores ? "visually-hidden" : "", cores ? `${titulo} ${i + 1}` : opcao));
        return rotulo;
      }));
      return grupo;
    }));
  }
  function abrirEditor(abrir) {
    $("#perfil-editor").hidden = !abrir;
    $("#perfil-personalizar").setAttribute("aria-expanded", String(abrir));
    $("#perfil-editor-erro").textContent = "";
    if (abrir) { escolhas = { ...avatarDe(atual) }; editor(); }
    desenhar(avatarDe(atual));
  }

  const enviar = async (caminho, corpo) => {
    const r = await fetch(`${API}${caminho}`, { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });
    const resposta = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(resposta.erro || (r.status === 401 ? "O login venceu. Entre com a Twitch de novo." : "Não consegui salvar agora. Tente de novo daqui a pouco."));
    return resposta;
  };
  // trava os botões do formulário enquanto salva e mostra o erro no lugar certo
  async function salvando(form, erro, fazer) {
    const botoes = form.querySelectorAll("button");
    erro.textContent = "";
    botoes.forEach((b) => { b.disabled = true; });
    try { await fazer(); } catch (e) { erro.textContent = e instanceof TypeError ? "Sem conexão com o site. Tente de novo." : e.message; }
    botoes.forEach((b) => { b.disabled = false; });
  }

  /* ---------- time e jogos ---------- */
  const SITUACAO = { fora: "Sem resposta agora, tente mais tarde", nao_achei: "Não encontrado", privado: "O perfil da Steam está privado" };
  const decimal = (n) => new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n);
  const RESULTADO = { W: ["V", "vitória"], D: ["E", "empate"], L: ["D", "derrota"] };

  function jogo(titulo, nomes, dados, valores, salvo) {
    const ok = dados && dados.situacao === "ok";
    const card = cartao(titulo, nomes.map((nome, i) => [nome, ok ? valores(dados)[i] ?? VAZIO : i === 0 && dados && (dados.nome || dados.conta) || VAZIO]));
    const nota = !salvo ? "Ainda não salvou" : !dados ? "Consultando…" : SITUACAO[dados.situacao];
    if (nota) card.querySelector("h2").append(el("span", "perfil__nota", nota));
    return card;
  }
  function jogos(salvos, dados) {
    const ultimos = (t) => {
      if (!t.ultimos) return VAZIO;
      const s = el("span", "perfil__forma");
      s.append(...[...t.ultimos].map((r) => { const b = el("span", `perfil__resultado perfil__resultado--${r}`, RESULTADO[r][0]); b.title = RESULTADO[r][1]; return b; }));
      return s;
    };
    const proximo = (j) => {
      if (!j) return VAZIO;
      const s = el("span", "", `${j.rival}, ${j.quando.split(" ")[0]}`);
      s.title = `${j.em_casa ? "Em casa" : "Fora de casa"}, ${j.quando}`;
      return s;
    };
    const conta = (v) => { const a = el("a", "placar__link", v.conta); a.href = v.link; a.target = "_blank"; a.rel = "noopener"; return a; };
    const saldo = (s) => (s ? `${s.vitorias}V ${s.derrotas}D${s.rr != null ? `, ${s.rr < 0 ? "−" : "+"}${Math.abs(s.rr)} RR` : ""}` : "sem partidas");
    const valorant = (titulo, qual) => jogo(titulo, ["Conta", "Rank", "Maior rank", "K/D e HS", "Na semana"], dados && dados[qual], (v) => [conta(v), v.rank === "sem rank" ? v.rank : `${v.rank}, ${v.rr} RR`, v.maior || VAZIO,
      v.kd != null ? `${decimal(v.kd)}${v.hs != null ? ` e ${v.hs}%` : ""}` : VAZIO, saldo(v.semana)], salvos[qual]);
    const cards = [
      jogo("Time do coração", ["Time", "No Brasileirão", "Campanha", "Últimos jogos", "Próximo jogo"], dados && dados.time, (t) => [t.nome, `${t.posicao}º, ${contar(t.pontos, "ponto", "pontos")}`,
        `${t.vitorias}V ${t.empates}E ${t.derrotas}D`, ultimos(t), proximo(t.proximo)], salvos.time),
      valorant("Valorant", "valorant"),
      ...(salvos.smurf ? [valorant("Valorant, smurf", "smurf")] : []), // só para quem tem: a maioria não tem smurf
      jogo("Dead by Daylight", ["Horas de jogo", "Fugas", "Geradores", "Sacrifícios", "Partidas perfeitas"], dados && dados.dbd,
        (d) => [d.horas ? numero(d.horas) : VAZIO, numero(d.fugas), numero(d.geradores), numero(d.sacrificios), numero(d.perfeitas)], salvos.dbd),
    ];
    const escudo = dados && dados.time && dados.time.escudo;
    if (escudo && /^https:\/\/crests\.football-data\.org\//.test(escudo)) {
      const img = el("img", "perfil__escudo");
      img.width = img.height = 24; img.alt = ""; img.onerror = () => img.remove(); img.src = escudo;
      cards[0].querySelector("h2").prepend(img);
    }
    $("#perfil-jogos-cartoes").classList.toggle("perfil__cartoes--quatro", cards.length === 4);
    $("#perfil-jogos-cartoes").replaceChildren(...cards);
  }
  async function carregarJogos(p) {
    const tem = Object.values(p.jogos).some(Boolean);
    $("#perfil-jogos").hidden = !tem && !p.meu;
    $("#perfil-editar-contas").hidden = !p.meu;
    $("#perfil-valorant").value = p.conta_valorant || "";
    $("#perfil-smurf").value = p.conta_smurf || "";
    $("#perfil-dbd").value = "";
    $("#perfil-dbd").placeholder = p.jogos.dbd ? "Já está salvo. Cole outro link para trocar" : "steamcommunity.com/id/nome";
    $("#perfil-tirar-dbd").hidden = !p.jogos.dbd;
    if (!tem && !p.meu) return;
    jogos(p.jogos, null);
    if (!tem) return;
    let dados;
    try {
      const r = await fetch(`${API}/jogos?nome=${encodeURIComponent(p.nome)}`, { credentials: "same-origin" });
      if (!r.ok) throw new Error(r.status);
      dados = await r.json();
    } catch {
      const fora = { situacao: "fora" };
      dados = { time: fora, valorant: fora, smurf: fora, dbd: fora };
    }
    jogos(p.jogos, dados);
  }
  function abrirContas(abrir) {
    $("#perfil-contas").hidden = !abrir;
    $("#perfil-editar-contas").textContent = abrir ? "Fechar" : "Editar contas";
    $("#perfil-editar-contas").setAttribute("aria-expanded", String(abrir));
    $("#perfil-contas-erro").textContent = "";
  }
  const salvarContas = (corpo) => salvando($("#perfil-contas"), $("#perfil-contas-erro"), async () => {
    if (Object.keys(corpo).length) {
      await enviar("/contas", corpo);
      for (const qual of ["valorant", "smurf"]) {
        if (qual in corpo) { atual[`conta_${qual}`] = corpo[qual]; atual.jogos[qual] = Boolean(corpo[qual]); }
      }
      if ("dbd" in corpo) atual.jogos.dbd = Boolean(corpo.dbd);
      carregarJogos(atual);
    }
    abrirContas(false);
  });

  // os comandos que completam o perfil, para quem está vendo o próprio
  const faltando = (p) => [
    ...Object.entries(p.medidas).filter(([, m]) => !m).map(([nome]) => `%${nome}`),
    ...[[p.aura, "%aura"], [p.cookies, "%cookie"], [p.dungeon, "%ed"], [p.casa, "%chapeu"], [p.pets.length, "%petlist"], [p.jogos.time, "%saveteam"]].filter(([tem]) => !tem).map(([, c]) => c),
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
    atual = p;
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
    dungeon(p);
    carregarJogos(p);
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

  $("#perfil-personalizar").addEventListener("click", () => abrirEditor($("#perfil-editor").hidden));
  $("#perfil-cancelar").addEventListener("click", () => { abrirEditor(false); $("#perfil-personalizar").focus(); });
  $("#perfil-sortear").addEventListener("click", () => {
    for (const [parte, [, opcoes]] of Object.entries(Avatar.OPCOES)) escolhas[parte] = Math.floor(Math.random() * opcoes.length);
    editor();
    desenhar(escolhas);
  });
  $("#perfil-editor").addEventListener("submit", (e) => {
    e.preventDefault();
    salvando($("#perfil-editor"), $("#perfil-editor-erro"), async () => {
      atual.avatar = await enviar("/avatar", escolhas);
      abrirEditor(false);
      $("#perfil-personalizar").focus();
    });
  });
  $("#perfil-editar-contas").addEventListener("click", () => abrirContas($("#perfil-contas").hidden));
  $("#perfil-contas").addEventListener("submit", (e) => {
    e.preventDefault();
    const corpo = {}, dbd = $("#perfil-dbd").value.trim();
    for (const qual of ["valorant", "smurf"]) {
      const conta = $(`#perfil-${qual}`).value.trim();
      if (conta !== (atual[`conta_${qual}`] || "")) corpo[qual] = conta;
    }
    if (dbd) corpo.dbd = dbd;
    salvarContas(corpo);
  });
  $("#perfil-tirar-dbd").addEventListener("click", () => salvarContas({ dbd: "" }));

  iniciar();
})();
