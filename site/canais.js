// Os canais que usam o bot, com foto e seguidores (o servidor atualiza a lista a cada hora).
// Na home, mostra os maiores (data-limite); na página /canais, todos, com busca pelo nome.
(async () => {
  const lista = document.getElementById("canais-lista");
  if (!lista) return;
  const secao = document.getElementById("canais"); // só existe na home, escondida até a lista chegar
  const total = document.getElementById("canais-total");
  const busca = document.getElementById("canais-busca");
  const limite = Number(lista.dataset.limite) || Infinity;
  const numero = new Intl.NumberFormat("pt-BR");
  const sem_acento = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

  let canais = [];
  try {
    const r = await fetch("/data/canais.json", { cache: "no-cache" });
    if (!r.ok) throw new Error(r.status);
    canais = (await r.json()).canais || [];
  } catch {
    if (total) total.textContent = "Não consegui carregar a lista agora. Tente de novo daqui a pouco.";
    return;
  }

  function cartao(c) {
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
  }

  function desenhar() {
    const termo = busca ? sem_acento(busca.value.trim()) : "";
    const achados = termo ? canais.filter((c) => sem_acento(`${c.nome} ${c.login}`).includes(termo)) : canais;
    lista.replaceChildren(...achados.slice(0, limite).map(cartao));
    if (total) {
      const n = achados.length;
      total.textContent = termo
        ? (n ? `${n} ${n === 1 ? "canal encontrado" : "canais encontrados"}` : "Nenhum canal com esse nome.")
        : `${n} ${n === 1 ? "canal usa" : "canais usam"} o BrayBotinho`;
    }
  }

  if (!canais.length) {
    if (total) total.textContent = "Nenhum canal na lista ainda.";
    return;
  }
  desenhar();
  if (busca) busca.addEventListener("input", desenhar);
  if (secao) secao.hidden = false;
})();
