// Página /apoiar: escolhe o valor, gera o Pix pelo Mercado Pago (via servidor do bot) e espera o pagamento.
(() => {
  const $ = (s) => document.querySelector(s);
  const API = "/painel/api/apoio";
  let porReal = 10, espera = null;

  const mostrar = (id) => {
    for (const el of ["#apoiar-carregando", "#apoiar-desligado", "#apoiar-entrar", "#apoiar-form", "#apoiar-pix"]) $(el).hidden = el !== id;
  };

  // "15,50", "15.5", "R$ 15" -> 15.5 (ou NaN)
  const reais = (texto) => {
    let t = String(texto).replace(/r\$|\s/gi, "");
    if (t.includes(",")) t = t.replace(/\./g, "").replace(",", ".");
    return /^\d+(\.\d{1,2})?$/.test(t) ? Number(t) : NaN;
  };

  const previa = () => {
    const v = reais($("#apoiar-valor").value);
    $("#apoiar-previa").textContent = v >= 1 ? `R$ ${v.toFixed(2).replace(".", ",")} = ${Math.floor(v * porReal)} cookies de presente` : "";
    for (const chip of document.querySelectorAll("[data-valor]")) chip.setAttribute("aria-pressed", String(Number(chip.dataset.valor) === v));
  };

  const esperar = (ref) => {
    clearInterval(espera);
    const fim = Date.now() + 31 * 60 * 1000;
    espera = setInterval(async () => {
      if (Date.now() > fim) {
        clearInterval(espera);
        $("#apoiar-situacao").textContent = "O código expirou. Se você já pagou, os cookies chegam sozinhos em alguns minutos.";
        $("#apoiar-outro").hidden = false;
        return;
      }
      try {
        const r = await fetch(`${API}/pix/${encodeURIComponent(ref)}`, { credentials: "same-origin" });
        if (!r.ok) return;
        const d = await r.json();
        if (d.situacao === "pago") {
          clearInterval(espera);
          const s = $("#apoiar-situacao");
          s.textContent = `Pago! Você ganhou ${d.cookies} cookies. Obrigado pelo apoio.`;
          s.dataset.pago = "";
          $("#apoiar-outro").hidden = false;
        } else if (d.situacao === "cancelado") {
          clearInterval(espera);
          $("#apoiar-situacao").textContent = "Este Pix foi cancelado. Gere outro se quiser apoiar.";
          $("#apoiar-outro").hidden = false;
        }
      } catch (e) { /* tenta de novo no próximo ciclo */ }
    }, 5000);
  };

  async function iniciar() {
    let info;
    try {
      info = await (await fetch(API, { credentials: "same-origin" })).json();
    } catch (e) {
      $("#apoiar-carregando").textContent = "Não consegui carregar agora. Tente de novo daqui a pouco.";
      return;
    }
    porReal = info.cookies_por_real;
    if (!info.ativo) return mostrar("#apoiar-desligado");
    if (!info.logado) return mostrar("#apoiar-entrar");
    $("#apoiar-login").textContent = `@${info.login}`;
    mostrar("#apoiar-form");
  }

  for (const chip of document.querySelectorAll("[data-valor]")) {
    chip.addEventListener("click", () => { $("#apoiar-valor").value = chip.dataset.valor; previa(); });
  }
  $("#apoiar-valor").addEventListener("input", previa);

  $("#apoiar-form").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const erro = $("#apoiar-erro"), botao = $("#apoiar-gerar");
    erro.textContent = "";
    botao.disabled = true;
    try {
      const r = await fetch(`${API}/pix`, {
        method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ valor: $("#apoiar-valor").value }),
      });
      const d = await r.json().catch(() => ({}));
      if (r.status === 401) return mostrar("#apoiar-entrar");
      if (!r.ok) { erro.textContent = d.erro || "Não consegui gerar o Pix agora. Tente de novo daqui a pouco."; return; }
      $("#apoiar-pix-valor").textContent = d.valor;
      $("#apoiar-copia").value = d.copia_e_cola;
      const caixa = $("#apoiar-qr-caixa");
      caixa.replaceChildren();
      if (d.qr) {
        const qr = new Image(240, 240);
        qr.className = "apoiar__qr";
        qr.alt = "QR Code do Pix";
        qr.src = `data:image/png;base64,${d.qr}`;
        caixa.append(qr);
      }
      const s = $("#apoiar-situacao");
      s.textContent = `Esperando o pagamento de ${d.valor} (${d.cookies} cookies). Esta página avisa quando cair.`;
      delete s.dataset.pago;
      $("#apoiar-outro").hidden = true;
      mostrar("#apoiar-pix");
      esperar(d.ref);
    } catch (e) {
      erro.textContent = "Não consegui gerar o Pix agora. Tente de novo daqui a pouco.";
    } finally {
      botao.disabled = false;
    }
  });

  $("#apoiar-copiar").addEventListener("click", async () => {
    const campo = $("#apoiar-copia");
    try {
      await navigator.clipboard.writeText(campo.value);
      $("#apoiar-copiar").textContent = "Código copiado";
    } catch (e) {
      campo.select();
    }
  });

  $("#apoiar-novo").addEventListener("click", () => {
    clearInterval(espera);
    $("#apoiar-copiar").textContent = "Copiar o código";
    mostrar("#apoiar-form");
  });

  iniciar();
})();
