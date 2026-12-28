// O avatar da dungeon: um boneco desenhado em SVG a partir da classe, da fase (de 0 a 6, uma a cada 10 níveis) e do
// que a pessoa escolheu. Tudo o que entra no desenho sai das listas daqui: o servidor só guarda a posição de cada escolha.
window.Avatar = (() => {
  // a quantidade de cada lista precisa bater com AVATAR_OPTIONS em braybotinho/models/profile.py (um teste confere)
  const OPCOES = {
    pele: ["Pele", ["#ffe0c7", "#f3c19d", "#d99a6c", "#b0724a", "#7d4a30", "#b7e08a"]],
    cabelo: ["Cabelo", ["Curto", "Longo", "Espetado", "Cacheado", "Rabo de cavalo", "Moicano", "Careca"]],
    cor_cabelo: ["Cor do cabelo", ["#3a2a3f", "#6b4226", "#b5672f", "#f2c14e", "#d9483b", "#e9e4f5", "#8e6bff", "#38b6a5"]],
    olhos: ["Olhos", ["Normais", "Felizes", "Bravos", "Fechados", "Brilhando"]],
    rosto: ["Rosto", ["Nada", "Óculos", "Óculos escuros", "Barba", "Tapa-olho", "Sardas"]],
    cabeca: ["Na cabeça", ["Da classe", "Nada", "Coroa", "Gorro", "Fones"]],
    roupa: ["Cor da roupa", ["#7a5cff", "#e8505b", "#2f9e6e", "#2f7fd6", "#f08a3c", "#e06bb0", "#4a4560", "#e9e4f5"]],
    fundo: ["Fundo", ["#d9ceff", "#ffd9cc", "#fff0b8", "#c9efd9", "#c8e4ff", "#3b2d5c"]],
  };
  const TRACO = "#1d1233";
  // o metal de cada fase: couro, bronze, prata, ouro, cristal, ametista e luz
  const METAL = ["#a9764a", "#d08d55", "#c9d0e2", "#ffcb45", "#86ddf2", "#c48cff", "#fff2ad"];

  const misturar = (cor, com, quanto) => {
    const n = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
    const [a, b] = [n(cor), n(com)];
    return "#" + a.map((v, i) => Math.round(v + (b[i] - v) * quanto).toString(16).padStart(2, "0")).join("");
  };
  const escuro = (cor, q = 0.28) => misturar(cor, TRACO, q);
  const claro = (cor, q = 0.35) => misturar(cor, "#ffffff", q);

  const p = (d, cor, extra = "") => `<path d="${d}" fill="${cor}" ${extra}/>`;
  const c = (x, y, r, cor, extra = "") => `<circle cx="${x}" cy="${y}" r="${r}" fill="${cor}" ${extra}/>`;
  const el = (x, y, rx, ry, cor, extra = "") => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${cor}" ${extra}/>`;
  const linha = (d, cor, largura) => `<path d="${d}" fill="none" stroke="${cor}" stroke-width="${largura}"/>`;
  const vara = (d, cor, largura) => linha(d, TRACO, largura + 9) + linha(d, cor, largura);
  const SEM = 'stroke="none"';
  const estrela = (x, y, r, cor, extra = "") => p(`M${x} ${y - r}Q${x + r * 0.18} ${y - r * 0.18} ${x + r} ${y}Q${x + r * 0.18} ${y + r * 0.18} ${x} ${y + r}Q${x - r * 0.18} ${y + r * 0.18} ${x - r} ${y}Q${x - r * 0.18} ${y - r * 0.18} ${x} ${y - r}Z`, cor, extra || SEM);

  /* ---------- cabelo ---------- */
  const FRANJA = "M69 104Q62 50 120 49Q178 50 171 104Q166 84 148 77Q138 88 116 80Q98 92 84 80Q74 88 69 104Z";
  function cabeloAtras(i, cor) {
    if (i === 1) return p("M66 96Q62 46 120 46Q178 46 174 96L182 166Q168 178 154 168L86 168Q72 178 58 166Z", escuro(cor, 0.14));
    if (i === 3) return [[66, 84], [60, 106], [68, 128], [174, 84], [180, 106], [172, 128]].map(([x, y]) => c(x, y, 17, escuro(cor, 0.14))).join("");
    if (i === 4) return p("M158 62Q206 56 206 104Q206 140 190 160Q186 138 180 128Q176 100 152 84Z", escuro(cor, 0.14));
    return "";
  }
  function cabeloFrente(i, cor, coberto) {
    const brilho = linha("M88 68Q98 58 112 57", claro(cor), 5);
    if (i === 6) return coberto ? "" : linha("M92 68Q100 61 110 60", "#ffffff", 5);
    // debaixo do chapéu, capuz ou elmo: a franja e as laterais descem um pouco, para aparecer cabelo
    if (coberto) return i === 5 ? "" : p("M69 112Q60 66 120 62Q180 66 171 112Q160 108 158 94Q138 102 120 92Q102 102 82 94Q80 108 69 112Z", cor);
    if (i === 2) return p("M68 104L52 78L74 74L66 46L94 54L106 26L126 48L152 30L154 56L184 58L172 104Q164 82 146 78Q134 90 116 80Q98 92 84 80Q74 86 68 104Z", cor) + brilho;
    if (i === 3) return p(FRANJA, cor, SEM) + [[76, 78], [90, 60], [112, 50], [134, 52], [154, 64], [166, 82]].map(([x, y]) => c(x, y, 16, cor)).join("")
      + p("M78 88Q84 58 120 54Q156 58 164 88Q150 76 120 78Q92 76 78 88Z", cor, SEM) + brilho;
    if (i === 5) return p("M100 66Q92 26 108 12Q112 20 118 8Q124 18 134 10Q148 28 140 66Q120 58 100 66Z", cor);
    return p(FRANJA, cor) + brilho;
  }

  /* ---------- rosto ---------- */
  function olhos(i) {
    const par = (f) => f(101) + f(139);
    if (i === 1) return par((x) => linha(`M${x - 8} 110Q${x} 98 ${x + 8} 110`, TRACO, 5));
    if (i === 3) return par((x) => linha(`M${x - 8} 106Q${x} 114 ${x + 8} 106`, TRACO, 5));
    if (i === 4) return par((x) => el(x, 107, 9, 11, TRACO, SEM) + estrela(x, 106, 8, "#ffffff"));
    const normal = par((x) => el(x, 107, 7, 10, TRACO, SEM) + c(x + 2.5, 103, 2.8, "#ffffff", SEM));
    return i === 2 ? normal + linha("M90 90L110 97", TRACO, 5) + linha("M150 90L130 97", TRACO, 5) : normal;
  }
  function rosto(i, corCabelo) {
    if (i === 1) return `<g fill="#ffffff" fill-opacity="0.35" stroke-width="4">${c(101, 107, 15, "#ffffff")}${c(139, 107, 15, "#ffffff")}</g>` + linha("M116 106Q120 103 124 106", TRACO, 4);
    if (i === 2) return p("M82 98L158 98Q160 120 142 120Q126 120 122 104L118 104Q114 120 98 120Q80 120 82 98Z", "#2b2340") + linha("M92 104L100 104M132 104L140 104", "#8f86b8", 4);
    if (i === 3) return p("M76 116Q84 126 100 122Q120 114 140 122Q156 126 164 116Q162 152 120 154Q78 152 76 116Z", corCabelo) + linha("M110 131Q120 138 130 131", TRACO, 5);
    if (i === 4) return linha("M72 84L166 112", TRACO, 5) + p("M126 96L154 100Q154 122 140 122Q126 120 126 96Z", "#2b2340");
    if (i === 5) return [[86, 120], [92, 125], [98, 120], [142, 120], [148, 125], [154, 120]].map(([x, y]) => c(x, y, 2, "#a4583a", SEM)).join("");
    return "";
  }

  /* ---------- o que vai na cabeça ---------- */
  function cabecaClasse(classe, ramo, fase, cor, metal) {
    if (classe === "G") {
      if (fase === 0) return p("M68 88Q120 66 172 88L171 100Q120 78 69 100Z", cor) + p("M170 90L190 84L184 98L194 108L170 102Z", cor);
      let s = "";
      if (fase >= 3) s += ramo === 2 ? p("M72 66Q44 58 42 24Q62 34 86 46Z", "#f1e7d0") + p("M168 66Q196 58 198 24Q178 34 154 46Z", "#f1e7d0")
        : p("M112 42Q104 2 140 -8Q176 -8 184 26Q164 14 150 24Q136 30 130 44Z", cor);
      s += p("M64 112Q56 38 120 36Q184 38 176 112L160 112Q162 84 146 80L128 80L120 92L112 80L94 80Q78 84 80 112Z", metal);
      s += linha("M120 40L120 78", escuro(metal, 0.35), 5) + linha("M80 68Q88 54 102 50", "#ffffff", 5);
      if (fase >= 5) s += p("M66 82Q36 84 26 58Q48 62 70 62Z", claro(metal)) + p("M174 82Q204 84 214 58Q192 62 170 62Z", claro(metal));
      return s;
    }
    if (classe === "A") {
      const pena = (x) => p(`M${x} 62Q${x + 6} 26 ${x + 34} 14Q${x + 36} 44 ${x + 10} 68Z`, fase >= 3 ? metal : "#f6f1ff") + linha(`M${x + 6} 60L${x + 26} 28`, TRACO, 3);
      if (fase === 0) return pena(148) + p("M68 88Q120 66 172 88L171 99Q120 77 69 99Z", cor);
      let s = p("M56 118Q46 34 120 30Q194 34 184 118Q182 142 166 150Q176 118 164 92Q144 72 120 72Q96 72 76 92Q64 118 74 150Q58 142 56 118Z", escuro(cor, 0.12));
      s += linha("M80 88Q98 72 120 72Q142 72 160 88", metal, 5);
      if (fase >= 2) s += pena(146);
      if (fase >= 4) s += c(120, 60, 8, metal);
      return s;
    }
    if (classe === "M") {
      let s = p("M78 68Q94 22 152 -10Q146 14 166 68Z", cor) + p("M80 62Q120 74 164 62L167 74Q120 88 76 74Z", metal);
      s = el(120, 72, 78, 15, escuro(cor, 0.12)) + s + linha("M108 34Q118 18 130 10", claro(cor), 5);
      if (fase >= 1) s += estrela(128, 42, 9, metal);
      if (fase >= 3) s += estrela(108, 54, 5, metal) + estrela(148, 52, 5, metal) + c(152, -10, 8, metal);
      return s;
    }
    return "";
  }
  function cabeca(i, metal, cor) {
    if (i === 2) return p("M80 62L74 18L98 38L120 8L142 38L166 18L160 62Q120 74 80 62Z", "#ffcb45") + c(120, 48, 6, "#e8505b") + c(96, 50, 4, "#86ddf2") + c(144, 50, 4, "#86ddf2");
    if (i === 3) return c(120, 24, 13, "#ffffff") + p("M68 84Q64 30 120 30Q176 30 172 84Z", cor) + p("M64 78Q120 60 176 78L176 96Q120 78 64 96Z", claro(cor, 0.55));
    if (i === 4) return linha("M66 100Q60 34 120 34Q180 34 174 100", TRACO, 17) + linha("M66 100Q60 34 120 34Q180 34 174 100", cor, 8) + `<rect x="54" y="88" width="22" height="36" rx="10" fill="${claro(cor)}"/><rect x="164" y="88" width="22" height="36" rx="10" fill="${claro(cor)}"/>`;
    return "";
  }

  /* ---------- corpo, armas e efeitos ---------- */
  function asas(ramo, metal) {
    const lado = ramo === 2 && metal.escura
      ? p("M96 172Q60 120 8 116Q22 134 18 150Q32 150 32 168Q46 166 50 182Q70 176 96 190Z", "#5b3f8f")
      : p("M96 170Q64 112 10 104Q10 126 24 138Q14 142 22 156Q30 166 42 166Q38 174 50 180Q70 186 96 188Z", "#ffffff") + linha("M30 122Q54 132 74 156M34 146Q52 148 70 166", "#cfc6ea", 4);
    return lado + `<g transform="translate(240 0) scale(-1 1)">${lado}</g>`;
  }
  function espada(fase, metal) {
    const lamina = fase === 0 ? "#c79a63" : fase >= 4 ? claro(metal, 0.4) : "#e6eaf5";
    return (fase >= 4 ? p("M190 60Q214 120 206 180L174 180Q166 120 190 60Z", metal, 'stroke="none" opacity="0.4"') : "")
      + p("M181 182L181 94L190 76L199 94L199 182Z", lamina) + linha("M190 98L190 172", escuro(lamina, 0.2), 4)
      + vara("M190 190L190 212", "#7b4a2b", 6) + p("M170 180L210 180L210 191L170 191Z", metal);
  }
  function escudo(fase, metal, cor) {
    return p("M30 172Q54 170 60 162Q68 170 90 172Q92 216 60 234Q28 216 30 172Z", metal) + p("M41 181Q54 179 60 174Q66 179 79 181Q79 208 60 221Q41 208 41 181Z", cor, 'stroke-width="3"')
      + (fase >= 2 ? estrela(60, 197, 12, claro(metal, 0.5)) : "");
  }
  function arco(fase, metal) {
    return linha("M58 122L58 246", "#f6f1ff", 3) + vara("M58 120Q14 152 34 184Q14 216 58 248", fase === 0 ? "#a9764a" : metal, 6)
      + (fase >= 4 ? estrela(30, 184, 13, "#ffffff") : "");
  }
  function aljava(metal) {
    return vara("M166 168L188 118M174 172L200 126M160 164L174 114", "#d9b48a", 3) + p("M184 110L196 108L192 124ZM196 118L208 118L202 134ZM170 106L182 106L178 120Z", metal)
      + p("M144 158L176 146L188 176L160 196Z", "#8a5a36");
  }
  function cajado(fase, metal, ramo) {
    const orbe = ramo === 2 ? "#fff2ad" : fase >= 3 ? "#86f0b5" : claro(metal);
    return vara("M192 100L192 246", "#8a5a36", 7) + (fase >= 4 ? c(192, 84, 30, orbe, 'stroke="none" opacity="0.4"') : "")
      + (fase >= 2 ? linha("M192 108Q168 100 172 74M192 108Q216 100 212 74", TRACO, 15) + linha("M192 108Q168 100 172 74M192 108Q216 100 212 74", metal, 6) : "")
      + c(192, 84, fase >= 1 ? 15 : 11, orbe) + c(187, 79, 4, "#ffffff", SEM);
  }

  function desenhar(codigo, fase, escolhas) {
    const e = {};
    for (const k of Object.keys(OPCOES)) e[k] = OPCOES[k][1][escolhas[k]] === undefined ? 0 : escolhas[k];
    const cor = (k) => OPCOES[k][1][e[k]];
    const classe = codigo ? codigo[0] : "", ramo = codigo && codigo[2] === "2" ? 2 : 1;
    fase = classe ? Math.max(0, Math.min(6, fase | 0)) : 0;
    const metal = METAL[fase], pele = cor("pele"), cabelo = cor("cor_cabelo"), roupa = cor("roupa");
    const coberto = e.cabeca === 3 || (e.cabeca === 0 && classe && (classe === "M" || fase >= 1));
    // guerreiros e magos do ramo sombrio ganham asas de morcego; os outros, de penas
    const sombrio = (classe === "G" && ramo === 2) || (classe === "M" && ramo === 1) || (classe === "A" && ramo === 2);

    let s = c(120, 124, 116, cor("fundo"), SEM);
    if (fase >= 6) s += [0, 30, 60, 90, 120, 150].map((g) => `<rect x="114" y="10" width="12" height="228" rx="6" fill="#ffffff" stroke="none" opacity="0.55" transform="rotate(${g} 120 124)"/>`).join("");
    if (fase >= 4) s += [[34, 60], [206, 44], [22, 210], [216, 224]].map(([x, y], i) => estrela(x, y, 9 + (i % 2) * 3, sombrio ? "#8e5cf0" : "#ffb52e")).join("");
    s += el(120, 250, 66, 8, TRACO, 'stroke="none" opacity="0.25"');
    if (fase >= 5) s += asas(sombrio ? 2 : 1, { escura: sombrio });
    if (fase >= 2) s += p("M92 158Q54 196 52 242Q86 250 120 246Q154 250 188 242Q186 196 148 158Z", escuro(roupa, 0.42));
    if (classe === "A") s += aljava(metal);
    s += cabeloAtras(e.cabelo, cabelo);

    // pernas e tronco
    if (classe === "M") {
      s += el(102, 246, 17, 9, "#5a3b2a") + el(138, 246, 17, 9, "#5a3b2a");
      s += p("M90 158Q120 146 150 158L172 240Q120 254 68 240Z", roupa) + p("M112 154L128 154L136 246Q120 249 104 246Z", claro(roupa, 0.25), 'stroke-width="3"') + linha("M70 236Q120 250 170 236", metal, 6);
    } else {
      s += vara("M106 210L104 238", escuro(classe ? "#6d6382" : "#7b5a44", 0.1), 15) + vara("M134 210L136 238", escuro(classe ? "#6d6382" : "#7b5a44", 0.1), 15);
      s += p("M86 238L112 238L112 252L80 252Q80 242 86 238Z", classe === "G" && fase >= 1 ? metal : "#5a3b2a") + p("M154 238L128 238L128 252L160 252Q160 242 154 238Z", classe === "G" && fase >= 1 ? metal : "#5a3b2a");
      s += p("M90 158Q120 146 150 158L158 218Q120 230 82 218Z", roupa);
      if (classe === "G" && fase >= 1) s += p("M94 162Q120 152 146 162L144 194Q120 208 96 194Z", metal) + linha("M120 158L120 200", escuro(metal, 0.3), 4);
      if (classe === "A") s += linha("M94 162L148 204", TRACO, 13) + linha("M94 162L148 204", "#8a5a36", 6);
      s += p("M84 202Q120 214 156 202L157 214Q120 226 83 214Z", "#6b4226") + `<rect x="111" y="204" width="18" height="17" rx="4" fill="${metal}"/>`;
    }

    // o braço e a mão de cada lado, com o que ele segura
    const manga = classe === "M" ? roupa : fase >= 1 && classe === "G" ? escuro(roupa, 0.1) : roupa;
    if (classe === "A") s += arco(fase, metal);
    s += vara("M92 168L64 194", manga, 15) + (classe === "G" && fase >= 1 ? escudo(fase, metal, roupa) : c(60, 198, 11, pele));
    if (classe === "G") s += espada(fase, metal);
    if (classe === "M") s += cajado(fase, metal, ramo);
    s += vara("M148 168L182 194", manga, 15);
    if (!classe) s += c(190, 186, 21, "#d9984f") + [[182, 180], [194, 176], [198, 190], [184, 194]].map(([x, y]) => c(x, y, 3.6, "#5a3322", SEM)).join("");
    s += c(classe ? 189 : 180, classe ? 198 : 200, 11, pele);
    if (classe && fase >= (classe === "G" ? 1 : 3)) s += el(88, 164, 18, 13, metal, 'transform="rotate(-24 88 164)"') + el(152, 164, 18, 13, metal, 'transform="rotate(24 152 164)"');

    // cabeça
    s += c(70, 110, 10, pele) + c(170, 110, 10, pele) + p("M69 102Q68 56 120 56Q172 56 171 102Q170 150 120 150Q70 150 69 102Z", pele);
    s += el(86, 122, 9, 5, "#ff7d7d", 'stroke="none" opacity="0.45"') + el(154, 122, 9, 5, "#ff7d7d", 'stroke="none" opacity="0.45"');
    s += olhos(e.olhos) + (e.rosto === 3 ? "" : linha("M111 128Q120 137 129 128", TRACO, 5)) + rosto(e.rosto, cabelo);
    s += cabeloFrente(e.cabelo, cabelo, coberto);
    s += e.cabeca === 0 ? cabecaClasse(classe, ramo, fase, roupa, metal) : cabeca(e.cabeca, metal, roupa);
    if (classe === "M" && ramo === 2 && fase >= 4) s += el(120, -22, 40, 9, "none", 'stroke-width="13"') + `<ellipse cx="120" cy="-22" rx="40" ry="9" fill="none" stroke="#ffcb45" stroke-width="6"/>`;
    return `<svg viewBox="0 -36 240 296" aria-hidden="true" focusable="false"><g stroke="${TRACO}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round">${s}</g></svg>`;
  }

  // quem ainda não personalizou recebe um boneco próprio, sempre o mesmo, tirado do nick
  function padrao(nick, codigo) {
    let n = 7;
    for (const letra of nick) n = (n * 31 + letra.codePointAt(0)) >>> 0;
    const tirar = (total) => { const v = n % total; n = Math.floor(n / total) + 13; return v; };
    // quem escolheu guerreira, arqueira ou maga começa com um cabelo comprido
    return { pele: tirar(5), cabelo: codigo && codigo[1] === "X" ? [1, 3, 4][tirar(3)] : tirar(6), cor_cabelo: tirar(6), olhos: tirar(2), rosto: 0, cabeca: 0, roupa: tirar(7), fundo: tirar(5) };
  }

  return { OPCOES, desenhar, padrao };
})();
