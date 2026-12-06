const messagesEl = document.getElementById("messages");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const typingIndicator = document.getElementById("typingIndicator");
const newChatBtn = document.getElementById("newChatBtn");
const modelInput = document.getElementById("modelInput");
const providerSelect = document.getElementById("providerSelect");
const conversationListEl = document.getElementById("conversationList");
const sidebarToggleBtn = document.getElementById("sidebarToggleBtn");
const chatApp = document.querySelector(".chat-app");
const sidebarEl = document.querySelector(".sidebar");
const sidebarCloseBtn = document.getElementById("sidebarCloseBtn");
const chatSidebarBackdrop = document.getElementById("chatSidebarBackdrop");

const moduleMenuButton = document.getElementById("moduleMenuButton");
const closeModuleDrawer = document.getElementById("closeModuleDrawer");
const moduleDrawer = document.getElementById("moduleDrawer");
const drawerBackdrop = document.getElementById("drawerBackdrop");

const CHAT_ENDPOINT = "/chat";
const CHAT_STREAM_ENDPOINT = "/chat/stream";
const CONVERSATIONS_ENDPOINT = "/conversations";

let hasStarted = false;

/*
  ID próprio da aba Chat.

  Importante:
  - Voz / Command Center usa: helix_command_center_conversation_id
  - Chat escrito usa: helix_chat_conversation_id

  Assim o chat não herda a conversa criada pelo microfone.
*/
let currentConversationId =
  localStorage.getItem("helix_chat_conversation_id") || null;

/* =========================
   MENU RETRÁTIL
========================= */

function openModuleDrawer() {
  moduleDrawer?.classList.add("open");
  drawerBackdrop?.classList.add("open");
}

function closeDrawer() {
  moduleDrawer?.classList.remove("open");
  drawerBackdrop?.classList.remove("open");
}

moduleMenuButton?.addEventListener("click", (event) => {
  event.stopPropagation();
  openModuleDrawer();
});

closeModuleDrawer?.addEventListener("click", (event) => {
  event.stopPropagation();
  closeDrawer();
});

drawerBackdrop?.addEventListener("click", closeDrawer);

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    closeDrawer();
    closeAllConversationMenus();
  }
});

/* =========================
   CHAT BASE
========================= */

function removeWelcome() {
  if (!hasStarted) {
    messagesEl.innerHTML = "";
    hasStarted = true;
  }
}

function scrollToBottom() {
  messagesEl.scrollTo({
    top: messagesEl.scrollHeight,
    behavior: "smooth",
  });
}

function createMessage(role, text = "") {
  removeWelcome();

  const wrapper = document.createElement("div");
  wrapper.className = `message ${role}`;

  const avatar = document.createElement("div");
  avatar.className = "avatar";

  if (role === "helix") {
    const img = document.createElement("img");
    img.src = "./assets/logo-helix.png";
    img.alt = "Helix";
    avatar.appendChild(img);
  } else {
    avatar.textContent = "V";
  }

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  if (role === "helix") {
    renderMarkdown(bubble, text);
  } else {
    bubble.textContent = text;
  }

  wrapper.appendChild(avatar);
  wrapper.appendChild(bubble);

  messagesEl.appendChild(wrapper);
  scrollToBottom();

  return bubble;
}

function setLoading(isLoading) {
  window.helixSpace.busy(isLoading);
  newChatBtn.disabled = isLoading;
  sendBtn.disabled = isLoading;
  messageInput.disabled = isLoading;
  typingIndicator.classList.toggle("hidden", !isLoading);
}

function autoResizeInput() {
  messageInput.style.height = "38px";

  const newHeight = Math.min(messageInput.scrollHeight, 150);
  messageInput.style.height = `${newHeight}px`;

  if (messageInput.scrollHeight > 150) {
    messageInput.style.overflowY = "auto";
  } else {
    messageInput.style.overflowY = "hidden";
  }
}

function renderMarkdown(element, text) {
  if (window.marked) {
    element.innerHTML = marked.parse(text || "");
    addCopyButtonsToCodeBlocks(element);
  } else {
    element.textContent = text || "";
  }
}

function addCopyButtonsToCodeBlocks(container) {
  const codeBlocks = container.querySelectorAll("pre");

  codeBlocks.forEach((pre) => {
    if (pre.querySelector(".copy-code-btn")) return;

    const button = document.createElement("button");
    button.className = "copy-code-btn";
    button.type = "button";
    button.textContent = "Copiar";

    button.addEventListener("click", async () => {
      const code = pre.querySelector("code")?.innerText || pre.innerText;

      try {
        await navigator.clipboard.writeText(code);
        button.textContent = "Copiado";

        setTimeout(() => {
          button.textContent = "Copiar";
        }, 1400);
      } catch {
        button.textContent = "Erro";

        setTimeout(() => {
          button.textContent = "Copiar";
        }, 1400);
      }
    });

    pre.appendChild(button);
  });
}

async function fakeStreamText(element, text) {
  let currentText = "";

  const chunkSize = 4;
  const delay = 10;

  const meta = element.querySelector(".message-meta");

  for (let i = 0; i < text.length; i += chunkSize) {
    currentText += text.slice(i, i + chunkSize);

    if (window.marked) {
      renderMarkdown(element, currentText);
    } else {
      element.textContent = currentText;
    }

    if (meta) {
      element.prepend(meta);
    }

    scrollToBottom();

    await new Promise((resolve) => setTimeout(resolve, delay));
  }

  renderMarkdown(element, text);

  if (meta) {
    element.prepend(meta);
  }

  scrollToBottom();
}

async function readChatStream(response, onEvent) {
  if (!response.body) {
    throw new Error("O navegador não disponibilizou o corpo do streaming.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done });

    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (line.trim()) {
        onEvent(JSON.parse(line));
      }
    }

    if (done) break;
  }

  if (buffer.trim()) {
    onEvent(JSON.parse(buffer));
  }
}

/* =========================
   PAYLOAD / RESPOSTA
========================= */

function extractResponseText(data) {
  if (!data) return "";

  return (
    data.response ||
    data.answer ||
    data.message ||
    data.content ||
    data.result ||
    data.text ||
    JSON.stringify(data, null, 2)
  );
}

function saveChatConversationId(conversationId) {
  if (!conversationId) return;

  currentConversationId = String(conversationId);

  localStorage.setItem(
    (window.helixSpace.public ? "helix_twitch_chat_conversation_id" : "helix_chat_conversation_id"),
    currentConversationId
  );
}

function clearChatConversationId() {
  currentConversationId = null;
  localStorage.removeItem(window.helixSpace.public ? "helix_twitch_chat_conversation_id" : "helix_chat_conversation_id");
}

function buildPayload(message) {
  const payload = {
    message: message,
    user_message: message,
    content: message,
    prompt: message,

    /*
      Garante que a aba Chat sempre avisa ao backend:
      "isso veio do chat escrito".
    */
    voice_mode: false,
    ...window.helixSpace.payload(),
  };

  if (currentConversationId) {
    payload.conversation_id = currentConversationId;
  }

  return payload;
}

function formatProviderLabel(provider) {
  const value = String(provider || "auto").toLowerCase();

  const labels = {
    auto: "Auto",
    openai: "OpenAI",
    gpt: "OpenAI",
    ollama: "Ollama",
    local: "Ollama",
  };

  return labels[value] || provider || "Auto";
}

function addMessageMeta(bubble, provider, model) {
  if (!bubble) return;

  const oldMeta = bubble.querySelector(".message-meta");

  if (oldMeta) {
    oldMeta.remove();
  }

  const meta = document.createElement("div");
  meta.className = "message-meta";

  const providerLabel = formatProviderLabel(provider);
  const modelLabel = model ? ` · ${model}` : "";

  meta.textContent = `${providerLabel}${modelLabel}`;

  bubble.prepend(meta);
}

function formatChatError(errorMessage) {
  const text = String(errorMessage || "");

  if (
    text.includes("Ollama não está rodando") ||
    text.includes("127.0.0.1:11434") ||
    text.toLowerCase().includes("ollama")
  ) {
    return (
      "O Ollama está desligado no momento.\n\n" +
      "Isso não é exatamente um erro do Helix. É só o cérebro local dormindo feito um preguiçoso de 4.7GB.\n\n" +
      "Você pode:\n\n" +
      "- ligar o Ollama com `ollama serve`\n" +
      "- trocar o Provider para `OpenAI`\n" +
      "- deixar em `Auto`, se seu `.env` estiver configurado para GPT"
    );
  }

  if (
    text.includes("OPENAI_API_KEY") ||
    text.toLowerCase().includes("api key")
  ) {
    return (
      "A chave da OpenAI não parece estar configurada corretamente.\n\n" +
      "Verifique o arquivo `.env` e confirme se `OPENAI_API_KEY` está preenchida."
    );
  }

  return `Erro ao conversar com o Helix:\n\n${text}`;
}

/* =========================
   ENVIO DE MENSAGEM
========================= */

async function sendMessage(message) {
  createMessage("user", message);
  setLoading(true);

  const payload = buildPayload(message);

  const fallbackProvider = payload.provider || providerSelect?.value || "auto";
  const fallbackModel = payload.model || modelInput?.value.trim() || "";

  try {
    const response = await fetch(CHAT_STREAM_ENDPOINT, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(errorText || `Erro HTTP ${response.status}`);
    }

    const helixBubble = createMessage("helix", "");
    addMessageMeta(helixBubble, fallbackProvider, fallbackModel);

    let streamedText = "";
    let finalData = null;
    let streamError = null;

    await readChatStream(response, (event) => {
      if (event.type === "token") {
        streamedText += String(event.data || "");

        const meta = helixBubble.querySelector(".message-meta");
        helixBubble.textContent = streamedText;

        if (meta) {
          helixBubble.prepend(meta);
        }

        scrollToBottom();
      } else if (event.type === "result") {
        finalData = event.data;
      } else if (event.type === "error") {
        streamError = String(event.data || "Falha durante o streaming.");
      }
    });

    if (streamError) {
      throw new Error(streamError);
    }

    if (!finalData) {
      throw new Error("O streaming terminou sem uma resposta final.");
    }

    if (finalData.conversation_id) {
      saveChatConversationId(finalData.conversation_id);
    }

    const answer = extractResponseText(finalData);
    const responseProvider = finalData.provider || fallbackProvider;
    const responseModel = finalData.model || fallbackModel;

    renderMarkdown(
      helixBubble,
      answer || streamedText || "Não recebi resposta do backend."
    );
    addMessageMeta(helixBubble, responseProvider, responseModel);
    scrollToBottom();

    await loadConversations();
  } catch (error) {
    const helixBubble = createMessage("helix", "");

    addMessageMeta(helixBubble, fallbackProvider, fallbackModel);

    const friendlyError = formatChatError(error.message);

    await fakeStreamText(helixBubble, friendlyError);
  } finally {
    setLoading(false);
    messageInput.focus();
  }
}

/* =========================
   EVENTOS DO COMPOSER
========================= */

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const message = messageInput.value.trim();

  if (!message || sendBtn.disabled) return;

  messageInput.value = "";
  autoResizeInput();

  await sendMessage(message);
});

messageInput.addEventListener("input", autoResizeInput);

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});

newChatBtn.addEventListener("click", async () => {
  clearChatConversationId();
  hasStarted = false;

  closeAllConversationMenus();

  messagesEl.innerHTML = `
    <div class="welcome">
      <div class="welcome-logo">
        <img src="./assets/logo-helix.png" alt="Helix Logo" />
      </div>

      <span>HELIX ONLINE</span>

      <h3>Como posso ajudar?</h3>

      <p>
        Use esta área para conversar com o Helix, testar comandos, pedir análise
        do projeto ou continuar uma conversa salva.
      </p>
    </div>
  `;

  await loadConversations();

  messageInput.focus();
});

/* =========================
   CONVERSAS
========================= */

async function loadConversations() {
  if (!conversationListEl) return;
  if (window.helixSpace.public) {
    conversationListEl.textContent = "Histórico privado oculto no espaço Twitch.";
    return;
  }

  try {
    const response = await fetch(`${CONVERSATIONS_ENDPOINT}?space=private`);

    if (!response.ok) {
      throw new Error(`Erro HTTP ${response.status}`);
    }

    const data = await response.json();
    if (!window.helixSpace.public) renderConversationList(data.conversations || []);
  } catch (error) {
    console.error("Erro ao carregar conversas:", error);

    conversationListEl.innerHTML = `
      <div class="conversation-empty">
        Não consegui carregar as conversas.
      </div>
    `;
  }
}

function renderConversationList(conversations) {
  if (!conversationListEl) return;

  if (!conversations.length) {
    conversationListEl.innerHTML = `
      <div class="conversation-empty">
        Nenhuma conversa ainda.
      </div>
    `;
    return;
  }

  conversationListEl.innerHTML = "";

  conversations.forEach((conversation) => {
    const item = document.createElement("div");
    item.className = "conversation-row";

    if (String(conversation.id) === String(currentConversationId)) {
      item.classList.add("active");
    }

    const button = document.createElement("button");
    button.type = "button";
    button.className = "conversation-item";
    button.textContent = conversation.title || "Nova conversa";

    button.addEventListener("click", () => {
      closeAllConversationMenus();
      loadConversationMessages(conversation.id);
    });

    const menuWrapper = document.createElement("div");
    menuWrapper.className = "conversation-menu-wrapper";

    const menuButton = document.createElement("button");
    menuButton.type = "button";
    menuButton.className = "conversation-menu-btn";
    menuButton.setAttribute("aria-label", "Opções da conversa");
    menuButton.textContent = "⋯";

    const menu = document.createElement("div");
    menu.className = "conversation-menu hidden";

    const renameButton = document.createElement("button");
    renameButton.type = "button";
    renameButton.textContent = "Renomear";

    renameButton.addEventListener("click", async (event) => {
      event.stopPropagation();
      closeAllConversationMenus();

      await renameConversation(
        conversation.id,
        conversation.title || "Nova conversa"
      );
    });

    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "danger";
    deleteButton.textContent = "Excluir";

    deleteButton.addEventListener("click", async (event) => {
      event.stopPropagation();
      closeAllConversationMenus();

      const confirmed = confirm(
        `Excluir a conversa "${conversation.title || "Nova conversa"}"?`
      );

      if (!confirmed) return;

      await deleteConversation(conversation.id);
    });

    menu.appendChild(renameButton);
    menu.appendChild(deleteButton);

    menuButton.addEventListener("click", (event) => {
      event.stopPropagation();

      const isOpen = !menu.classList.contains("hidden");

      closeAllConversationMenus();

      if (!isOpen) {
        menu.classList.remove("hidden");
      }
    });

    menuWrapper.appendChild(menuButton);
    menuWrapper.appendChild(menu);

    item.appendChild(button);
    item.appendChild(menuWrapper);

    conversationListEl.appendChild(item);
  });
}

function closeAllConversationMenus() {
  document.querySelectorAll(".conversation-menu").forEach((menu) => {
    menu.classList.add("hidden");
  });
}

async function loadConversationMessages(conversationId) {
  if (window.helixSpace.public || sendBtn.disabled) return;
  window.helixSpace.busy(true);
  try {
    const response = await fetch(
      `${CONVERSATIONS_ENDPOINT}/${conversationId}/messages`
    );

    if (!response.ok) {
      throw new Error(`Erro HTTP ${response.status}`);
    }

    const data = await response.json();

    saveChatConversationId(data.conversation?.id || conversationId);
    hasStarted = true;

    closeAllConversationMenus();

    messagesEl.innerHTML = "";

    const messages = data.messages || [];

    if (!messages.length) {
      messagesEl.innerHTML = `
        <div class="welcome">
          <div class="welcome-logo">
            <img src="./assets/logo-helix.png" alt="Helix Logo" />
          </div>

          <span>HELIX ONLINE</span>

          <h3>Conversa vazia.</h3>

          <p>Essa conversa ainda não tem mensagens.</p>
        </div>
      `;

      await loadConversations();
      return;
    }

    messages.forEach((item) => {
      createMessage("user", item.user_message);
      createMessage("helix", item.ai_response);
    });

    await loadConversations();

    scrollToBottom();
  } catch (error) {
    console.error("Erro ao carregar conversa:", error);
  } finally {
    window.helixSpace.busy(false);
  }
}

async function deleteConversation(conversationId) {
  try {
    const response = await fetch(`${CONVERSATIONS_ENDPOINT}/${conversationId}`, {
      method: "DELETE",
    });

    if (!response.ok) {
      throw new Error(`Erro HTTP ${response.status}`);
    }

    if (String(currentConversationId) === String(conversationId)) {
      clearChatConversationId();
      hasStarted = false;

      messagesEl.innerHTML = `
        <div class="welcome">
          <div class="welcome-logo">
            <img src="./assets/logo-helix.png" alt="Helix Logo" />
          </div>

          <span>HELIX ONLINE</span>

          <h3>Como posso ajudar?</h3>

          <p>
            Use esta área para conversar com o Helix, testar comandos, pedir análise
            do projeto ou continuar uma conversa salva.
          </p>
        </div>
      `;
    }

    await loadConversations();
  } catch (error) {
    console.error("Erro ao excluir conversa:", error);

    alert("Não consegui excluir essa conversa.");
  }
}

async function renameConversation(conversationId, currentTitle) {
  const newTitle = prompt(
    "Novo nome da conversa:",
    currentTitle || "Nova conversa"
  );

  if (newTitle === null) return;

  const cleanTitle = newTitle.trim();

  if (!cleanTitle) {
    alert("O título não pode ficar vazio.");
    return;
  }

  try {
    const response = await fetch(
      `${CONVERSATIONS_ENDPOINT}/${conversationId}`,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          title: cleanTitle,
        }),
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(errorText || `Erro HTTP ${response.status}`);
    }

    await loadConversations();
  } catch (error) {
    console.error("Erro ao renomear conversa:", error);

    alert("Não consegui renomear essa conversa.");
  }
}

/* =========================
   SIDEBAR
========================= */

if (sidebarToggleBtn && chatApp) {
  sidebarToggleBtn.addEventListener("click", () => {
    closeAllConversationMenus();

    if (window.innerWidth <= 980) {
      setMobileSidebarOpen(
        !document.body.classList.contains("sidebar-mobile-open")
      );
      return;
    }

    setMobileSidebarOpen(false);
    chatApp.classList.toggle("sidebar-collapsed");
  });
}

function setMobileSidebarOpen(isOpen) {
  document.body.classList.toggle("sidebar-mobile-open", Boolean(isOpen));
  sidebarToggleBtn?.setAttribute("aria-expanded", String(Boolean(isOpen)));
}

sidebarCloseBtn?.addEventListener("click", () => setMobileSidebarOpen(false));
chatSidebarBackdrop?.addEventListener("click", () => setMobileSidebarOpen(false));

window.addEventListener("resize", () => {
  if (window.innerWidth > 980) {
    setMobileSidebarOpen(false);
  }
});

messagesEl?.addEventListener("click", () => {
  if (window.innerWidth <= 980) {
    setMobileSidebarOpen(false);
  }
});

document.addEventListener("click", () => {
  closeAllConversationMenus();
});

/* =========================
   BOOT
========================= */

window.addEventListener("helix-space-change", () => {
  currentConversationId = null;
  hasStarted = false;
  messagesEl.textContent = "Nova conversa no espaço " + (window.helixSpace.public ? "Twitch." : "Privado.");
  loadConversations();
  messageInput.focus();
});
autoResizeInput();
loadConversations();
messageInput.focus();

// Display the shared backend choice; this page does not keep a separate model.
async function syncCentralSettings() {
  if (providerSelect) {
    providerSelect.disabled = true;
    providerSelect.title = "Configurado no backend da Helix";
  }
  if (modelInput) {
    modelInput.readOnly = true;
    modelInput.title = "Configurado no backend da Helix";
  }
  try {
    const response = await fetch("/admin/settings");
    if (!response.ok) return;
    const settings = await response.json();
    if (providerSelect) providerSelect.value = settings.provider;
    if (modelInput) modelInput.value = settings.active_model;
  } catch (error) {
    console.debug("Configuração central indisponível", error);
  }
}
window.addEventListener("focus", syncCentralSettings);
syncCentralSettings();
