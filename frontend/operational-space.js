// Each page starts private; switching spaces starts a fresh conversation.
(() => {
  let current = "private";
  let pending = 0;
  const buttons = [...document.querySelectorAll("[data-space]")];
  const status = document.getElementById("spaceStatus");
  window.helixSpace = {
    get public() { return current === "twitch"; },
    payload() {
      return this.public
        ? { context_mode: "public_chat", source: "twitch" }
        : { context_mode: "private_chat", source: "chat" };
    },
    busy(value) {
      pending = Math.max(0, pending + (value ? 1 : -1));
      buttons.forEach(button => { button.disabled = pending > 0; });
    },
  };
  buttons.forEach(button => button.addEventListener("click", () => {
    if (pending || current === button.dataset.space) return;
    current = button.dataset.space;
    document.body.classList.toggle("space-public", window.helixSpace.public);
    buttons.forEach(item => item.setAttribute("aria-pressed", String(item.dataset.space === current)));
    status.textContent = window.helixSpace.public
      ? "Espaço atual: Twitch · Modo público · Ferramentas privadas bloqueadas"
      : "Espaço atual: Privado · Modo privado";
    window.dispatchEvent(new Event("helix-space-change"));
  }));
})();
