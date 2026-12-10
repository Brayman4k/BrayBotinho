// Botão de tema (claro/escuro). O tema inicial já foi aplicado no <head>, antes de a página aparecer:
// a escolha gravada, ou o tema do aparelho. Sem escolha gravada, a página acompanha o aparelho.
(() => {
  const raiz = document.documentElement;
  const botao = document.getElementById("tema");
  const escuro = matchMedia("(prefers-color-scheme: dark)");
  const gravado = () => { try { return localStorage.getItem("tema"); } catch { return null; } };

  function aplicar(modo) {
    raiz.dataset.mode = modo;
    if (!botao) return;
    const outro = modo === "dark" ? "claro" : "escuro";
    botao.setAttribute("aria-label", `Usar tema ${outro}`);
    botao.title = `Tema ${outro}`;
  }

  aplicar(raiz.dataset.mode || (escuro.matches ? "dark" : "light"));
  escuro.addEventListener("change", (e) => { if (!gravado()) aplicar(e.matches ? "dark" : "light"); });
  botao?.addEventListener("click", () => {
    const modo = raiz.dataset.mode === "dark" ? "light" : "dark";
    aplicar(modo);
    try { localStorage.setItem("tema", modo); } catch {}
  });
})();
