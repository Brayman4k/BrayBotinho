// "Adicionar ao meu canal": a Twitch não deixa abrir o chat com a mensagem já escrita,
// então o site copia o %join, abre o chat do bot e mostra o que fazer.
(() => {
  const CHAT = "https://www.twitch.tv/popout/braybotinho/chat";
  const dialog = document.createElement("dialog");
  dialog.className = "join";
  dialog.setAttribute("aria-labelledby", "join-titulo");
  dialog.innerHTML = `
    <form method="dialog" class="join__fechar-form"><button class="join__fechar" type="submit" aria-label="Fechar">×</button></form>
    <h2 id="join-titulo" class="join__titulo">Adicionar o bot ao seu canal</h2>
    <ol class="join__passos">
      <li><span>Entre na Twitch com a <b>conta do seu canal</b>. O bot entra no canal de quem digitar.</span></li>
      <li><span>Copie o comando: <code class="join__cmd">%join</code></span></li>
      <li><span>Abra o chat do bot, cole com <kbd>Ctrl</kbd>+<kbd>V</kbd> e aperte <kbd>Enter</kbd>.</span></li>
    </ol>
    <div class="join__acoes">
      <button class="btn btn--primario" type="button" data-acao="abrir">Copiar %join e abrir o chat</button>
    </div>
    <p class="join__ok" role="status"></p>
    <p class="join__painel">Prefere não digitar nada? <a href="/painel">Entre no painel com a Twitch</a> e coloque o bot com um clique.</p>`;
  document.body.append(dialog);
  const ok = dialog.querySelector(".join__ok");

  async function copiar() {
    try {
      await navigator.clipboard.writeText("%join");
      ok.textContent = "Copiado! No chat do bot, é só colar e apertar Enter.";
    } catch {
      ok.textContent = "Não consegui copiar sozinho: digite %join no chat do bot.";
    }
  }

  dialog.querySelector('[data-acao="abrir"]').addEventListener("click", async () => {
    await copiar();
    window.open(CHAT, "_blank", "noopener");
  });
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });

  for (const a of document.querySelectorAll(`a[href="${CHAT}"]`)) {
    a.addEventListener("click", (e) => {
      if (typeof dialog.showModal !== "function") return;  // navegador antigo: o link abre o chat normalmente
      e.preventDefault();
      ok.textContent = "";
      dialog.showModal();
    });
  }
})();
