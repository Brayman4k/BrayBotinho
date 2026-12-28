// A imagem do perfil para compartilhar (1200 x 630, o tamanho que Discord, Twitter e WhatsApp mostram inteiro).
// É desenhada no navegador, com o avatar no lugar da foto: a foto vem da Twitch e o navegador não deixa exportá-la.
window.PerfilImagem = (() => {
  const L = 1200, A = 630;
  const COR = { fundo: "#14101f", cartao: "#231c36", quadro: "#30284a", texto: "#fdf1df", apagado: "#b9aed6", lilas: "#ab92f0" };

  const carregar = (svg) => new Promise((ok, erro) => {
    const img = new Image();
    img.onload = () => ok(img);
    img.onerror = erro;
    img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  });
  function caber(c, texto, fonte, tamanho, largura) { // diminui a letra até caber; se ainda sobrar, corta
    for (let t = tamanho; t >= 18; t -= 2) {
      c.font = fonte(t);
      if (c.measureText(texto).width <= largura) return texto;
    }
    while (texto.length > 1 && c.measureText(`${texto}…`).width > largura) texto = texto.slice(0, -1);
    return `${texto}…`;
  }

  async function gerar({ nome, titulo, classe, nivel, svg, numeros }) {
    const display = (t) => `600 ${t}px Fredoka, sans-serif`, corpo = (t) => `700 ${t}px Nunito, sans-serif`;
    await Promise.all([document.fonts.load(display(40)), document.fonts.load(corpo(24))]).catch(() => {});
    const avatar = await carregar(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" width="480" height="592" '));
    const tela = document.createElement("canvas");
    tela.width = L; tela.height = A;
    const c = tela.getContext("2d");
    const caixa = (x, y, l, a, r, cor) => { c.fillStyle = cor; c.beginPath(); c.roundRect(x, y, l, a, r); c.fill(); };
    const escrever = (texto, x, y, fonte, tamanho, cor, largura) => {
      const cabe = caber(c, texto, fonte, tamanho, largura);
      c.fillStyle = cor;
      c.fillText(cabe, x, y);
    };
    c.fillStyle = COR.fundo; c.fillRect(0, 0, L, A);
    caixa(36, 36, L - 72, A - 72, 32, COR.cartao);
    c.drawImage(avatar, 66, 88, 370, 456);
    const x = 480, largura = L - 72 - x;
    escrever(nome, x, 142, display, 68, COR.texto, largura);
    escrever(titulo || "Perfil no BrayBotinho", x, 188, corpo, 28, COR.lilas, largura);
    escrever(classe ? `${classe}, nível ${nivel}` : "Ainda sem classe na dungeon", x, 246, display, 36, COR.texto, largura);
    const l = (largura - 40) / 3, a = 116;
    numeros.slice(0, 6).forEach(([rotulo, valor], i) => {
      const qx = x + (i % 3) * (l + 20), qy = 282 + Math.floor(i / 3) * (a + 18);
      caixa(qx, qy, l, a, 18, COR.quadro);
      escrever(rotulo, qx + 18, qy + 38, corpo, 22, COR.apagado, l - 36);
      escrever(valor, qx + 18, qy + 88, display, 42, COR.texto, l - 36);
    });
    escrever(`braybotinho.com.br/perfil/${nome}`, x, 568, corpo, 24, COR.apagado, largura);
    return tela;
  }
  return { gerar };
})();
