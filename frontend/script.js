const API_BASE_URL = window.location.origin;

const formEl =
  document.querySelector("#coreCommandForm") ||
  document.querySelector("#chatForm");

const inputEl =
  document.querySelector("#coreCommandInput") ||
  document.querySelector("#messageInput");

const messagesEl = document.querySelector("#messages");
const clearButtonEl = document.querySelector("#clearChat");
const micButton = document.querySelector("#micButton");
const commandMicButton = document.querySelector("#commandMicButton");
const voiceVolumeEl = document.querySelector("#voiceVolume");
const voiceVolumeValueEl = document.querySelector("#voiceVolumeValue");

const voiceStatusEl =
  document.querySelector("#listening-status") ||
  document.querySelector(".listening-status");

const clockEl = document.querySelector("#clock");

const moduleMenuButton = document.querySelector("#moduleMenuButton");
const closeModuleDrawer = document.querySelector("#closeModuleDrawer");
const moduleDrawer = document.querySelector("#moduleDrawer");
const drawerBackdrop = document.querySelector("#drawerBackdrop");

let recognition = null;
let liveMode = false;
let isListening = false;
let recorderFallbackActive = false;
let restartingRecognition = false;
let isSpeaking = false;
let interactionState = "idle";
let pendingTranscript = "";
let commandCount = 0;
let systemInterval = null;
let liveMetricsInterval = null;
let previousNetworkSample = null;
let adaptiveNetworkPeak = 128 * 1024;
let restartTimer = null;
let activeRecorder = null;
let activeRecorderStream = null;
let recorderSafetyTimer = null;
let activeTtsAudio = null;

const storedVoiceVolume = localStorage.getItem("helix_voice_volume");
const parsedVoiceVolume = storedVoiceVolume === null ? Number.NaN : Number(storedVoiceVolume);
let voiceVolume = Number.isFinite(parsedVoiceVolume)
  ? Math.min(1, Math.max(0, parsedVoiceVolume))
  : 0.95;

const FORCE_RECORDER_FALLBACK = false;

/*
  Conversas separadas:
  - Command Center / voz usa helix_command_center_conversation_id
  - Aba Chat / texto usa helix_chat_conversation_id

  Isso evita a bagunça de uma fala no microfone virar conversa nova
  ou aparecer misturada no chat escrito.
*/
let commandCenterConversationId =
  localStorage.getItem("helix_command_center_conversation_id") || null;

let chatConversationId =
  localStorage.getItem("helix_chat_conversation_id") || null;

window.addEventListener("helix-space-change", () => {
  commandCenterConversationId = null;
  chatConversationId = null;
  if (messagesEl) messagesEl.textContent = "";
});

window.HELIX_ORB_MODE = "idle";
window.HELIX_AUDIO_LEVEL = 0;

function renderVoiceVolume() {
  const percent = Math.round(voiceVolume * 100);

  if (voiceVolumeEl) {
    voiceVolumeEl.value = String(percent);
    voiceVolumeEl.style.setProperty("--volume-fill", `${percent}%`);
  }

  if (voiceVolumeValueEl) {
    voiceVolumeValueEl.value = `${percent}%`;
    voiceVolumeValueEl.textContent = `${percent}%`;
  }
}

function setVoiceVolume(value) {
  voiceVolume = Math.min(1, Math.max(0, Number(value) || 0));
  localStorage.setItem("helix_voice_volume", String(voiceVolume));

  if (activeTtsAudio) {
    activeTtsAudio.volume = voiceVolume;
  }

  renderVoiceVolume();
}

voiceVolumeEl?.addEventListener("input", (event) => {
  setVoiceVolume(Number(event.target.value) / 100);
});

renderVoiceVolume();

/* =========================
   DRAWER / MENU
========================= */

function openModuleDrawer() {
  moduleDrawer?.classList.add("open");
  drawerBackdrop?.classList.add("open");
}

function closeDrawer() {
  moduleDrawer?.classList.remove("open");
  drawerBackdrop?.classList.remove("open");
}

moduleMenuButton?.addEventListener("click", openModuleDrawer);
closeModuleDrawer?.addEventListener("click", closeDrawer);
drawerBackdrop?.addEventListener("click", closeDrawer);
commandMicButton?.addEventListener("click", () => micButton?.click());

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    closeDrawer();
  }
});

/* =========================
   ORB / STATE
========================= */

function setOrbMode(mode) {
  window.HELIX_ORB_MODE = mode;
}

function setInteractionState(state, label) {
  interactionState = state;

  const modes = {
    idle: "idle",
    listening: "listening",
    processing: "processing",
    speaking: "speaking",
    error: "error",
  };

  setOrbMode(modes[state] || "idle");
  document.body.dataset.helixState = state;

  const orbStateLabel = document.querySelector("#orbStateLabel");
  if (orbStateLabel) {
    const stateLabels = {
      idle: "Helix pronta",
      listening: "Ouvindo",
      processing: "Pensando",
      speaking: "Falando",
      error: "Atenção necessária",
    };
    orbStateLabel.textContent = stateLabels[state] || "Pronta";
  }

  if (!voiceStatusEl) return;

  if (voiceStatusEl.id === "listening-status") {
    voiceStatusEl.textContent = label;
    return;
  }

  voiceStatusEl.innerHTML = `<span></span>${label}`;
}

function scheduleListening(delay = 500) {
  clearTimeout(restartTimer);

  if (
    !liveMode ||
    isSpeaking ||
    isListening ||
    recorderFallbackActive ||
    interactionState === "processing" ||
    interactionState === "speaking"
  ) {
    return;
  }

  restartTimer = setTimeout(() => {
    startListening();
  }, delay);
}

/* =========================
   MESSAGES / ACTIVITY
========================= */

function addMessage(role, content) {
  if (messagesEl) {
    const article = document.createElement("article");
    article.className = `message ${role}`;

    const p = document.createElement("p");
    p.textContent = content;

    const small = document.createElement("small");
    small.textContent = role === "user" ? "Você" : "HELIX";

    article.appendChild(p);
    article.appendChild(small);

    messagesEl.appendChild(article);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  addActivity(role === "user" ? "Comando enviado" : "Resposta recebida");
}

function addActivity(text) {
  const processList = document.querySelector("#processList");

  if (!processList) return;

  const now = new Date().toLocaleTimeString("pt-BR", {
    hour12: false,
  });

  const div = document.createElement("div");
  div.innerHTML = `
    <span>${now}</span>
    <p>${escapeHtml(text)}</p>
  `;

  processList.prepend(div);

  while (processList.children.length > 6) {
    processList.removeChild(processList.lastElementChild);
  }
}

function escapeHtml(value) {
  return String(value || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

/* =========================
   NATURAL SPEECH
========================= */

function normalizeText(text) {
  return String(text || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

function commandFromNaturalSpeech(text) {
  const original = String(text || "").trim();
  const normalized = normalizeText(original);

  if (/^(helix|relix|elix|alex|hey helix|ei helix)[,\s-]+/.test(normalized)) {
    return original
      .replace(/^(helix|relix|elix|alex|hey helix|ei helix)[,\s-]+/i, "")
      .trim();
  }

  if (/^(abre|abrir|abra) (o )?(obs|obsidian|obsidina|obisidian)$/.test(normalized)) {
    return "abrir obsidian";
  }

  if (/^(lista|listar|mostra|mostrar|me mostra|me lista).*(notas|obsidian)/.test(normalized)) {
    return "listar notas no obsidian";
  }

  if (/^(salva|salvar|guarda|guardar).*(resumo|conversa)/.test(normalized)) {
    return "salvar resumo no obsidian";
  }

  if (/^(anota|anotar|guarda isso|salva isso|cria uma nota|criar nota)\b/.test(normalized)) {
    const content = original
      .replace(/^(anota|anotar|guarda isso|salva isso|cria uma nota|criar nota)[,:]?\s*/i, "")
      .trim();

    return `salvar no obsidian Nota de voz: ${content}`;
  }

  if (/^(busca|buscar|procura|procurar)\b/.test(normalized)) {
    const content = original
      .replace(/^(busca|buscar|procura|procurar)\s*/i, "")
      .trim();

    return `buscar ${content} no obsidian`;
  }

  return original;
}

function shouldStopVoice(text) {
  const normalized = normalizeText(text);

  return /^(parar|cancelar|desligar voz|para de ouvir|modo texto|chega)$/.test(normalized);
}

/* =========================
   TTS
========================= */

function finishSpeaking() {
  isSpeaking = false;
  startSystemMonitor();

  if (liveMode) {
    setInteractionState("listening", "Modo vivo ativo. Ouvindo...");
    scheduleListening();
    return;
  }

  setInteractionState("idle", "Clique no microfone para falar");
}

// One request owns its audio queue; synthesis overlaps playback, in order.
let activeSpeechSession = null;

async function prepareOpeningAudio(blob) {
  const AudioContext = window.AudioContext || window.webkitAudioContext;
  if (!AudioContext) return { blob, leadingMs: 0 };
  let context;
  try {
    context = new AudioContext();
    const decoded = await context.decodeAudioData(await blob.arrayBuffer());
    // Silence belongs to the SAME file as the voice, so output activation
    // cannot consume the first syllable between two separate players.
    const leadingMs = 1200;
    const padding = Math.ceil(decoded.sampleRate * leadingMs / 1000);
    const frames = padding + decoded.length;
    const channels = decoded.numberOfChannels;
    const bytes = new ArrayBuffer(44 + frames * channels * 2);
    const view = new DataView(bytes);
    const label = (offset, text) => {
      for (let i = 0; i < text.length; i++) view.setUint8(offset + i, text.charCodeAt(i));
    };
    label(0, "RIFF"); view.setUint32(4, bytes.byteLength - 8, true);
    label(8, "WAVE"); label(12, "fmt "); view.setUint32(16, 16, true);
    view.setUint16(20, 1, true); view.setUint16(22, channels, true);
    view.setUint32(24, decoded.sampleRate, true);
    view.setUint32(28, decoded.sampleRate * channels * 2, true);
    view.setUint16(32, channels * 2, true); view.setUint16(34, 16, true);
    label(36, "data"); view.setUint32(40, frames * channels * 2, true);
    let peak = 0;
    for (let channel = 0; channel < channels; channel++) {
      const samples = decoded.getChannelData(channel);
      for (let frame = 0; frame < samples.length; frame++) {
        const value = Math.max(-1, Math.min(1, samples[frame]));
        peak = Math.max(peak, Math.abs(value));
        view.setInt16(44 + ((frame + padding) * channels + channel) * 2,
          Math.round(value * (value < 0 ? 32768 : 32767)), true);
      }
    }
    return { blob: new Blob([bytes], { type: "audio/wav" }), leadingMs,
      sourceDurationMs: Math.round(decoded.length / decoded.sampleRate * 1000), peak };
  } catch (error) {
    console.warn("Não foi possível preparar a margem inicial do áudio", error);
    return { blob, leadingMs: 0 };
  } finally {
    if (context) await context.close().catch(() => {});
  }
}

function createSpeechSession(started, requestId = null) {
  activeSpeechSession?.cancel();
  const controller = new AbortController();
  let buffer = "";
  const generation = [Promise.resolve(), Promise.resolve()];
  let completedChunks = 0;
  let windowWaiters = [];
  let lastAudioEnd = null;
  let terminalReported = false;
  let playback = Promise.resolve();
  let cancelled = false;
  let firstAudio = false;
  let chunkIndex = 0;
  let stopPlayback = null;
  let controlTimer = null;
  let controlPolling = false;
  let initialStopEpoch = null;
  const metrics = { request_id: requestId, tts_ms: [], first_audio_ms: null, gaps_ms: [] };
  isSpeaking = true;

  function report(event, index = null, gap = null, audio = null) {
    if (!requestId) return;
    // Report numbers only: no message, transcript or generated text.
    fetch(`${API_BASE_URL}/voice/metrics`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ request_id: requestId, event,
        elapsed_ms: Math.round(performance.now() - started), chunk_index: index, gap_ms: gap,
        audio_duration_ms: audio?.sourceDurationMs ?? null, audio_peak: audio?.peak ?? null }),
    }).catch(() => {});
  }
  function wakeWindow() {
    windowWaiters.splice(0).forEach(resolve => resolve());
  }
  function splitLongText(text) {
    const parts = [];
    let rest = text.trim();
    while (true) {
      const opening = chunkIndex === 0 && parts.length === 0;
      const limit = opening ? 90 : 180;
      const pauseMinimum = opening ? 35 : 70;
      if (rest.length <= limit) break;
      const prefix = rest.slice(0, limit + 1);
      let end = Math.max(prefix.lastIndexOf(", "), prefix.lastIndexOf("; "), prefix.lastIndexOf(": "));
      if (end >= pauseMinimum) end += 1;
      else end = prefix.lastIndexOf(" ");
      if (end <= 0) break; // Never cut inside a word.
      parts.push(rest.slice(0, end));
      rest = rest.slice(end).trimStart();
    }
    if (rest) parts.push(rest);
    return parts;
  }
  function enqueue(text) {
    const clean = text.replace(/```[\s\S]*?```/g, " ")
      .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
      .replace(/[*_`#]/g, "").trim();
    for (const part of splitLongText(clean)) enqueueChunk(part);
  }
  function enqueueChunk(clean) {
    if (!clean) return;
    const index = chunkIndex++;
    // Catch immediately, including prefetched requests waiting for playback.
    const lane = index % 2;
    const prepared = generation[lane].then(async () => {
      // At most two syntheses in flight and three chunks ahead of playback.
      while (!cancelled && index >= completedChunks + 3) {
        await new Promise(resolve => windowWaiters.push(resolve));
      }
      if (cancelled) return null;
      const t0 = performance.now();
      const response = await fetch(`${API_BASE_URL}/tts`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: clean, request_id: requestId, chunk_index: index }), signal: controller.signal,
      });
      if (response.status === 409) {
        session.configure({ voice_muted: true });
        return null;
      }
      if (!response.ok || !(response.headers.get("content-type") || "").includes("audio")) {
        throw new Error("TTS indisponível");
      }
      const blob = await response.blob();
      metrics.tts_ms.push(Math.round(performance.now() - t0));
      return index === 0 ? await prepareOpeningAudio(blob) : { blob, leadingMs: 0 };
    }).catch(error => ({ error }));
    generation[lane] = prepared.then(() => undefined);
    playback = playback.then(async () => {
      const result = await prepared;
      if (cancelled || !result) return;
      if (result.sourceDurationMs !== undefined) report("audio_prepared", index, null, result);
      setInteractionState("speaking", "Falando...");
      let chunkStarted = false;
      function onStart() {
        if (chunkStarted || cancelled) return;
        chunkStarted = true;
        const gap = lastAudioEnd === null ? null : Math.round(performance.now() - lastAudioEnd);
        if (gap !== null) metrics.gaps_ms.push(gap);
        report(firstAudio ? "chunk_started" : "first_audio", index, gap);
        if (!firstAudio) {
          firstAudio = true;
          metrics.first_audio_ms = Math.round(performance.now() - started);
        }
        window.HELIX_AUDIO_LEVEL = 0.75;
      }
      if (!result.error) {
        const url = URL.createObjectURL(result.blob);
        const audio = new Audio(url);
        audio.volume = voiceVolume;
        activeTtsAudio = audio;
        let onsetTimer = null;
        try {
          await new Promise((resolve, reject) => {
            stopPlayback = resolve;
            audio.onplaying = () => {
              if (result.leadingMs) {
                // Account for the known silent lead-in in the voice timing.
                if (onsetTimer === null) onsetTimer = setTimeout(onStart, result.leadingMs);
              } else onStart();
            };
            audio.onended = () => { lastAudioEnd = performance.now(); resolve(); };
            audio.onerror = reject;
            audio.play().catch(reject);
          });
          return;
        } catch (error) {
          console.warn("Falha no áudio; usando voz do navegador", error);
        } finally {
          if (onsetTimer !== null) clearTimeout(onsetTimer);
          audio.pause();
          URL.revokeObjectURL(url);
          if (activeTtsAudio === audio) activeTtsAudio = null;
          stopPlayback = null;
        }
      }
      if (!cancelled && "speechSynthesis" in window) {
        await new Promise(resolve => {
          const utterance = new SpeechSynthesisUtterance(clean);
          utterance.lang = "pt-BR";
          utterance.volume = voiceVolume;
          utterance.onstart = onStart;
          utterance.onend = () => { lastAudioEnd = performance.now(); resolve(); };
          utterance.onerror = resolve;
          stopPlayback = resolve;
          speechSynthesis.speak(utterance);
        });
        stopPlayback = null;
      }
    }).finally(() => {
      completedChunks = index + 1;
      wakeWindow();
    });
  }

  const session = {
    metrics,
    configure(control) {
      if (cancelled) return;
      if (initialStopEpoch === null) initialStopEpoch = control.stop_epoch;
      if (control.voice_muted || (initialStopEpoch != null && control.stop_epoch !== initialStopEpoch)) {
        session.cancel();
        return;
      }
      if (Number.isFinite(control.voice_volume)) {
        voiceVolume = Math.min(1, Math.max(0, control.voice_volume));
        if (activeTtsAudio) activeTtsAudio.volume = voiceVolume;
        if (typeof renderVoiceVolume === "function") renderVoiceVolume();
      }
    },
    push(text) {
      if (cancelled) return;
      buffer += text;
      // Keep the trailing sentence until punctuation is followed by whitespace.
      // Code blocks are retained until the final flush, then removed.
      if (buffer.includes("```")) return;
      // Release the opening phrase before the full sentence is available.
      // Prefer an existing pause; otherwise use a complete word around 90 chars.
      if (chunkIndex === 0 && !buffer.includes("[")) {
        const prefix = buffer.slice(0, 91);
        const pause = /[,;:]\s+/g;
        let candidate;
        let openingEnd = 0;
        while ((candidate = pause.exec(prefix))) {
          if (candidate.index >= 35) {
            openingEnd = candidate.index + 1;
            break;
          }
        }
        // A complete earlier sentence is a better opening than a later comma.
        const sentence = /[.!?…]+["”')]*\s+|\n+/u.exec(prefix);
        if (sentence && (!openingEnd || sentence.index < openingEnd)) {
          openingEnd = sentence.index + sentence[0].length;
        }
        if (!openingEnd && buffer.length > 90) openingEnd = prefix.lastIndexOf(" ");
        if (openingEnd > 0) {
          enqueue(buffer.slice(0, openingEnd));
          buffer = buffer.slice(openingEnd).trimStart();
        }
      }
      let match;
      while ((match = /[.!?…]+["”')]*\s+|\n+/u.exec(buffer))) {
        const end = match.index + match[0].length;
        enqueue(buffer.slice(0, end));
        buffer = buffer.slice(end);
      }
      // Flush long, unfinished sentences at word boundaries.
      if (buffer.length > 180 && !buffer.includes("```")) {
        const parts = splitLongText(buffer);
        while (parts.length > 1) enqueue(parts.shift());
        buffer = parts[0] || "";
      }
    },
    async finish() {
      enqueue(buffer);
      buffer = "";
      await playback;
      if (controlTimer !== null) clearInterval(controlTimer);
      metrics.audio_done_ms = Math.round(performance.now() - started);
      if (!terminalReported) {
        terminalReported = true;
        report("completed");
      }
      if (activeSpeechSession === session) {
        activeSpeechSession = null;
        finishSpeaking();
      }
      return !cancelled;
    },
    cancel() {
      cancelled = true;
      if (controlTimer !== null) clearInterval(controlTimer);
      wakeWindow();
      if (!terminalReported) {
        terminalReported = true;
        report("cancelled");
      }
      if (activeSpeechSession === session) activeSpeechSession = null;
      controller.abort();
      activeTtsAudio?.pause();
      activeTtsAudio = null;
      if ("speechSynthesis" in window) speechSynthesis.cancel();
      stopPlayback?.();
      window.HELIX_AUDIO_LEVEL = 0;
    },
  };
  activeSpeechSession = session;
  if (requestId && typeof setInterval === "function") {
    controlTimer = setInterval(async () => {
      if (controlPolling || cancelled) return;
      controlPolling = true;
      try {
        const response = await fetch(`${API_BASE_URL}/admin/settings/voice-state`,
          { signal: AbortSignal.timeout(3000) });
        if (response.ok && !cancelled) {
          session.configure(await response.json());
        }
      } catch { }
      finally { controlPolling = false; }
    }, 750);
  }
  return session;
}

async function speak(text) {
  const session = createSpeechSession(performance.now());
  session.push(text || "");
  if (await session.finish() === false && activeSpeechSession === null) finishSpeaking();
}

async function readVoiceChat(response, onToken, onSettings = () => {}) {
  if (!response.ok) throw new Error(`Chat HTTP ${response.status}`);
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let result = null;
  function consume(line) {
    if (!line.trim()) return;
    const event = JSON.parse(line);
    if (event.type === "settings") onSettings(event.data);
    if (event.type === "token") onToken(String(event.data || ""));
    if (event.type === "result") result = event.data;
    if (event.type === "error") throw new Error(event.data);
  }
  try {
    while (true) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
      let end;
      while ((end = buffer.indexOf("\n")) >= 0) {
        consume(buffer.slice(0, end));
        buffer = buffer.slice(end + 1);
      }
      if (done) break;
    }
    consume(buffer);
    if (!result) throw new Error("Resposta incompleta");
    return result;
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

/* =========================
   CHAT / COMMAND
========================= */

function getCurrentConversationId(voiceMode) {
  return voiceMode ? commandCenterConversationId : chatConversationId;
}

function saveCurrentConversationId(voiceMode, conversationId) {
  if (!conversationId) return;

  const cleanId = String(conversationId);

  if (voiceMode) {
    commandCenterConversationId = cleanId;

    localStorage.setItem(
      (window.helixSpace.public ? "helix_twitch_command_center_conversation_id" : "helix_command_center_conversation_id"),
      cleanId
    );

    return;
  }

  chatConversationId = cleanId;

  localStorage.setItem(
    (window.helixSpace.public ? "helix_twitch_chat_conversation_id" : "helix_chat_conversation_id"),
    cleanId
  );
}

async function sendMessage(message, voiceMode = false) {
  const cleanMessage = String(message || "").trim();

  if (!cleanMessage) {
    scheduleListening();
    return;
  }

  commandCount += 1;
  updateCommandCount();

  addMessage("user", cleanMessage);

  if (inputEl) {
    inputEl.value = "";
  }

  stopSystemMonitor();
  setInteractionState("processing", "Pensando...");

  const conversationId = getCurrentConversationId(voiceMode);
  window.helixSpace.busy(true);

  const started = performance.now();
  const requestId = crypto.randomUUID();
  const speech = createSpeechSession(started, requestId);
  let receivedTokens = false;
  let firstTokenMs = null;
  try {
    const response = await fetch(`${API_BASE_URL}/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message: cleanMessage,
        request_id: requestId,
        voice_mode: voiceMode,
        ...window.helixSpace.payload(),
        conversation_id: conversationId,
      }),
    });

    const data = await readVoiceChat(response, token => {
      receivedTokens = true;
      if (firstTokenMs === null) firstTokenMs = Math.round(performance.now() - started);
      speech.push(token);
    }, control => speech.configure(control));
    const textDoneMs = Math.round(performance.now() - started);

    if (data.conversation_id) {
      saveCurrentConversationId(voiceMode, data.conversation_id);
    }

    const helixResponse =
      data.response ||
      data.message ||
      data.reply ||
      data.error ||
      "Resposta recebida.";

    const helixSpeechResponse = data.speech_response || helixResponse;

    addMessage("helix", helixResponse);

    if (data.error) {
      speech.cancel();
      isSpeaking = false;
      setInteractionState("error", "Erro na resposta");
      startSystemMonitor();
      scheduleListening(1000);
      return;
    }

    if (data.muted || data.voice_muted) {
      speech.cancel();
      isSpeaking = false;
      finishSpeaking();
    } else {
      if (!receivedTokens) speech.push(helixSpeechResponse);
      if (await speech.finish() === false && activeSpeechSession === null) finishSpeaking();
    }
    window.HELIX_LAST_LATENCY = {
      server: data.timings, first_token_ms: firstTokenMs,
      text_done_ms: textDoneMs, ...speech.metrics,
    };
    console.info("Helix latência (ms)", window.HELIX_LAST_LATENCY);
    if (!window.helixSpace.public) {
      const firstAudio = speech.metrics.first_audio_ms;
      addActivity(`Texto: ${(textDoneMs / 1000).toFixed(1)} s · Início da voz: ${
        firstAudio === null ? "indisponível" : `${(firstAudio / 1000).toFixed(1)} s`
      }`);
    }
  } catch (error) {
    speech.cancel();
    isSpeaking = false;
    console.error(error);
    addMessage("helix", "Erro ao conectar com o backend do Helix.");
    setInteractionState("error", "Backend offline");
    startSystemMonitor();
    scheduleListening(1200);
  } finally {
    window.helixSpace.busy(false);
  }
}

/* =========================
   MICROPHONE
========================= */

async function ensureMicrophoneReady() {
  if (
    !window.isSecureContext &&
    location.hostname !== "127.0.0.1" &&
    location.hostname !== "localhost"
  ) {
    setInteractionState("error", "Microfone exige localhost ou HTTPS");
    addMessage(
      "helix",
      "Abra pelo endereço local do Helix, por exemplo http://127.0.0.1:8000/app/."
    );

    return false;
  }

  if (!navigator.mediaDevices?.getUserMedia) {
    setInteractionState("error", "Microfone indisponível");
    addMessage("helix", "Este navegador não liberou acesso ao microfone para esta página.");
    return false;
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((track) => track.stop());
    return true;
  } catch (error) {
    console.warn(error);
    setInteractionState("error", "Permita o microfone");
    addMessage("helix", "Não consegui acessar o microfone. Confira a permissão do navegador.");
    return false;
  }
}

async function listenWithRecorderFallback() {
  if (
    isSpeaking ||
    isListening ||
    recorderFallbackActive ||
    interactionState === "processing" ||
    interactionState === "speaking"
  ) {
    return;
  }

  recorderFallbackActive = true;
  isListening = true;
  setInteractionState("listening", "Gravando áudio... Clique novamente para enviar.");
  micButton?.classList.add("active");

  let stream = null;

  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });

    const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ? "audio/webm;codecs=opus"
      : "audio/webm";

    const recorder = new MediaRecorder(stream, { mimeType });
    activeRecorder = recorder;
    activeRecorderStream = stream;
    const chunks = [];

    recorder.addEventListener("dataavailable", (event) => {
      if (event.data.size > 0) {
        chunks.push(event.data);
      }
    });

    const stopped = new Promise((resolve) => {
      recorder.addEventListener("stop", resolve, { once: true });
    });

    recorder.start(250);

    recorderSafetyTimer = setTimeout(() => {
      if (recorder.state === "recording") {
        setInteractionState("processing", "Tempo máximo atingido. Transcrevendo...");
        recorder.stop();
      }
    }, 15000);

    await stopped;

    clearTimeout(recorderSafetyTimer);
    recorderSafetyTimer = null;

    stream.getTracks().forEach((track) => track.stop());
    stream = null;
    activeRecorder = null;
    activeRecorderStream = null;

    setInteractionState("processing", "Transcrevendo...");

    const audioBlob = new Blob(chunks, { type: mimeType });
    const formData = new FormData();

    formData.append("audio", audioBlob, "helix-voice.webm");

    const response = await fetch(`${API_BASE_URL}/voice/transcribe-file`, {
      method: "POST",
      body: formData,
    });

    const data = await response.json();
    const text = String(data.text || "").trim();

    if (!text) {
      setInteractionState("error", data.error || "Não ouvi nada");
      scheduleListening(1200);
      return;
    }

    /*
      Só preenche o input visual se estivermos no Command Center.
      Se estivermos na aba Chat, não joga fala de microfone no #messageInput.
    */
    if (inputEl && inputEl.id === "coreCommandInput") {
      inputEl.value = text;
    }

    const command = commandFromNaturalSpeech(text);
    await sendMessage(command, true);
  } catch (error) {
    console.error(error);
    setInteractionState("error", "Falha ao gravar/transcrever");
    addMessage("helix", "Não consegui gravar ou transcrever o áudio.");
    scheduleListening(1200);
  } finally {
    clearTimeout(recorderSafetyTimer);
    recorderSafetyTimer = null;
    activeRecorder = null;
    activeRecorderStream = null;
    recorderFallbackActive = false;
    isListening = false;
    micButton?.classList.remove("active");

    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
    }
  }
}

function stopRecorderFallback() {
  if (activeRecorder?.state === "recording") {
    setInteractionState("processing", "Transcrevendo...");
    activeRecorder.stop();
  }
}

function submitRecognizedSpeech() {
  const transcript = pendingTranscript.trim();
  pendingTranscript = "";

  if (!transcript) return false;

  if (shouldStopVoice(transcript)) {
    liveMode = false;
    stopListening();

    if ("speechSynthesis" in window) {
      speechSynthesis.cancel();
    }

    isSpeaking = false;
    setInteractionState("idle", "Modo vivo desativado");
    return true;
  }

  const command = commandFromNaturalSpeech(transcript);
  sendMessage(command, true);

  return true;
}

function initSpeechRecognition() {
  if (FORCE_RECORDER_FALLBACK) {
    recognition = null;
    setInteractionState("idle", "Clique no microfone para falar");
    return;
  }

  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  if (!SpeechRecognition) {
    recognition = null;
    setInteractionState("idle", "Clique no microfone para falar");
    return;
  }

  recognition = new SpeechRecognition();
  recognition.lang = "pt-BR";
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;

  recognition.addEventListener("start", () => {
    if ("speechSynthesis" in window) {
      speechSynthesis.cancel();
    }

    isSpeaking = false;
    isListening = true;
    micButton?.classList.add("active");

    setInteractionState(
      "listening",
      liveMode ? "Modo vivo ativo. Ouvindo..." : "Ouvindo..."
    );
  });

  recognition.addEventListener("result", (event) => {
    let transcript = "";
    let finalResult = false;

    for (let i = event.resultIndex; i < event.results.length; i += 1) {
      transcript += event.results[i][0].transcript;
      finalResult = event.results[i].isFinal;
    }

    transcript = transcript.trim();

    if (!transcript) return;

    pendingTranscript = transcript;

    /*
      Só mostra a transcrição no input do Command Center.
      Isso impede o microfone de escrever no campo do Chat.
    */
    if (inputEl && inputEl.id === "coreCommandInput") {
      inputEl.value = transcript;
    }

    setInteractionState(
      "listening",
      finalResult ? "Enviando..." : `Te ouvindo: ${transcript}`
    );

    if (finalResult) {
      stopListening();
    }
  });

  recognition.addEventListener("end", () => {
    isListening = false;
    micButton?.classList.remove("active");

    if (restartingRecognition) {
      return;
    }

    const sent = submitRecognizedSpeech();

    if (sent) return;

    if (liveMode && !isSpeaking) {
      scheduleListening(700);
      return;
    }

    if (!isSpeaking) {
      setInteractionState("idle", "Clique no microfone para falar");
    }
  });

  recognition.addEventListener("error", (event) => {
    console.warn("SpeechRecognition error:", event.error);

    isListening = false;
    micButton?.classList.remove("active");

    if (event.error === "not-allowed" || event.error === "service-not-allowed") {
      liveMode = false;
      setInteractionState("error", "Permita o microfone");
      return;
    }

    if (event.error === "aborted") return;

    setInteractionState(
      "error",
      event.error === "no-speech" ? "Não ouvi nada" : "Erro de voz"
    );

    if (liveMode) {
      scheduleListening(1000);
    }
  });
}

async function startListening() {
  if (
    isListening ||
    recorderFallbackActive ||
    isSpeaking ||
    interactionState === "processing" ||
    interactionState === "speaking"
  ) {
    return;
  }

  /*
    Como FORCE_RECORDER_FALLBACK está true,
    este caminho é o principal: grava áudio e manda para o backend transcrever.
  */
  if (!recognition) {
    const micReady = await ensureMicrophoneReady();

    if (!micReady) {
      if (interactionState !== "error") {
        setInteractionState("idle", "Clique no microfone para falar");
      }
      return;
    }

    await listenWithRecorderFallback();
    return;
  }

  setInteractionState("listening", "Preparando microfone...");

  const micReady = await ensureMicrophoneReady();

  if (!micReady) {
    if (interactionState !== "error") {
      setInteractionState("idle", "Clique no microfone para falar");
    }
    return;
  }

  try {
    pendingTranscript = "";
    recognition.start();
  } catch (error) {
    const alreadyStarted =
      error?.name === "InvalidStateError" ||
      String(error?.message || "").includes("already started");

    if (alreadyStarted) {
      console.warn("[VOICE] SpeechRecognition preso/ativo. Reiniciando limpo.");

      restartingRecognition = true;
      isListening = false;

      try {
        recognition.abort();
      } catch (abortError) {
        console.warn("[VOICE] Erro ao abortar reconhecimento:", abortError);
      }

      clearTimeout(restartTimer);

      restartTimer = setTimeout(() => {
        restartingRecognition = false;

        if (liveMode) {
          startListening();
        } else {
          setInteractionState("idle", "Clique no microfone para falar");
        }
      }, 500);

      return;
    }

    console.warn("Não consegui iniciar o reconhecimento de voz:", error);

    if (liveMode) {
      scheduleListening(1200);
    } else {
      setInteractionState("idle", "Clique no microfone para falar");
    }
  }
}

function stopListening() {
  if (recorderFallbackActive) {
    stopRecorderFallback();
    return;
  }

  if (!recognition || !isListening) return;

  try {
    recognition.stop();
  } catch (error) {
    console.warn("Erro ao parar reconhecimento:", error);
  }
}

function toggleLiveMode() {
  if (recorderFallbackActive) {
    liveMode = false;
    stopRecorderFallback();
    return;
  }

  liveMode = !liveMode;

  if (liveMode) {
    clearTimeout(restartTimer);

    if ("speechSynthesis" in window) {
      speechSynthesis.cancel();
    }

    isSpeaking = false;
    setInteractionState("listening", "Modo vivo ativo. Ouvindo...");
    startListening();
    return;
  }

  clearTimeout(restartTimer);
  stopListening();
  activeSpeechSession?.cancel();

  if ("speechSynthesis" in window) {
    speechSynthesis.cancel();
  }

  isSpeaking = false;
  window.HELIX_AUDIO_LEVEL = 0;
  setInteractionState("idle", "Modo vivo desativado");
}

/* =========================
   SYSTEM METRICS
========================= */

function updateClock() {
  if (!clockEl) return;

  clockEl.textContent = new Date().toLocaleTimeString("pt-BR", {
    hour12: false,
  });
}

function updateCommandCount() {
  const commandCountEl = document.querySelector("#commandCount");

  if (commandCountEl) {
    commandCountEl.textContent = commandCount;
  }
}

function startSystemMonitor() {
  if (systemInterval || liveMetricsInterval) return;

  fetchSystemMetrics();
  fetchLiveCommandMetrics();
  systemInterval = setInterval(fetchSystemMetrics, 5000);
  liveMetricsInterval = setInterval(fetchLiveCommandMetrics, 1200);
}

function stopSystemMonitor() {
  if (systemInterval) clearInterval(systemInterval);
  if (liveMetricsInterval) clearInterval(liveMetricsInterval);
  systemInterval = null;
  liveMetricsInterval = null;
  previousNetworkSample = null;
}

async function fetchLiveCommandMetrics() {
  try {
    const response = await fetch(`${API_BASE_URL}/system/metrics/live`, {
      cache: "no-store",
    });

    if (!response.ok) throw new Error("Erro ao buscar métricas ao vivo");

    const data = await response.json();
    const cpuPercent = Number(data.cpu?.percent || 0);
    const memoryPercent = Number(data.memory?.percent || 0);

    updateText("#cpuMini", `${cpuPercent.toFixed(0)}%`);
    updateText("#memoryMini", `${memoryPercent.toFixed(0)}%`);
    updateBar("#cpuBar", cpuPercent);
    updateBar("#ramBar", memoryPercent);
    updateLiveNetwork(data.network);
  } catch (error) {
    console.warn("Métricas rápidas temporariamente indisponíveis:", error);
  }
}

function updateLiveNetwork(network) {
  const now = Date.now();
  const sent = Number(network?.bytes_sent || 0);
  const received = Number(network?.bytes_recv || 0);

  if (previousNetworkSample) {
    const elapsedSeconds = Math.max((now - previousNetworkSample.time) / 1000, 0.1);
    const sentPerSecond = Math.max(0, sent - previousNetworkSample.sent) / elapsedSeconds;
    const receivedPerSecond = Math.max(0, received - previousNetworkSample.received) / elapsedSeconds;
    const totalPerSecond = sentPerSecond + receivedPerSecond;

    adaptiveNetworkPeak = Math.max(
      128 * 1024,
      totalPerSecond,
      adaptiveNetworkPeak * 0.94
    );

    const rawActivityPercent = Math.min(100, (totalPerSecond / adaptiveNetworkPeak) * 100);
    const activityPercent = totalPerSecond > 0 ? Math.max(4, rawActivityPercent) : 0;
    updateBar("#networkMini", activityPercent);
    updateText("#networkUsage", formatTransferRate(totalPerSecond));
  }

  previousNetworkSample = { sent, received, time: now };
}

function formatTransferRate(bytesPerSecond) {
  if (bytesPerSecond >= 1024 * 1024) {
    return `${(bytesPerSecond / (1024 * 1024)).toFixed(1)} MB/s`;
  }

  if (bytesPerSecond >= 1024) {
    return `${(bytesPerSecond / 1024).toFixed(0)} KB/s`;
  }

  return `${Math.round(bytesPerSecond)} B/s`;
}

async function fetchSystemMetrics() {
  try {
    const response = await fetch(`${API_BASE_URL}/system`, {
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error("Erro ao buscar /system");
    }

    const data = await response.json();
    updateSystemUI(data);
  } catch (error) {
    console.error("Erro ao buscar métricas:", error);
    updateText("#systemLoad", "Offline");
    updateText("#systemLoadText", "Offline");
  }
}

function updateSystemUI(data) {
  const cpuPercent = Number(data.cpu?.percent || 0);
  const memoryPercent = Number(data.memory?.percent || 0);
  const diskPercent = Number(data.disk?.percent || 0);

  updateText("#cpuPercent", `${cpuPercent.toFixed(0)}%`);

  updateText(
    "#ramUsage",
    `${data.memory?.used_gb ?? "--"} / ${data.memory?.total_gb ?? "--"} GB`
  );

  updateText(
    "#diskUsage",
    `${data.disk?.used_gb ?? "--"} / ${data.disk?.total_gb ?? "--"} GB`
  );

  updateText("#cpuMini", `${cpuPercent.toFixed(0)}%`);
  updateText("#memoryMini", `${memoryPercent.toFixed(0)}%`);
  updateText("#diskMini", `${diskPercent.toFixed(0)}%`);

  updateText(
    "#lastUpdate",
    new Date().toLocaleTimeString("pt-BR", {
      hour12: false,
    })
  );

  updateBar("#cpuBar", cpuPercent);
  updateBar("#ramBar", memoryPercent);
  updateBar("#diskBar", diskPercent);

  if (data.uptime?.boot_time) {
    updateText("#uptime", data.uptime.boot_time);
  }

  updateSystemLoad(cpuPercent, memoryPercent, diskPercent);
}

function updateText(selector, value) {
  const el = document.querySelector(selector);

  if (el) {
    el.textContent = value;
  }
}

function updateBar(selector, percent) {
  const el = document.querySelector(selector);

  if (!el) return;

  const safePercent = Math.min(Math.max(Number(percent) || 0, 0), 100);
  el.style.width = `${safePercent}%`;
}

function updateSystemLoad(cpuPercent, memoryPercent, diskPercent) {
  const averageLoad = Math.round((cpuPercent + memoryPercent) / 2);

  let label = "Nominal";

  if (diskPercent >= 92) {
    label = "Crítico";
  } else if (averageLoad >= 75) {
    label = "Alto";
  } else if (averageLoad >= 40) {
    label = "Moderado";
  } else {
    label = "Baixo";
  }

  updateText("#systemLoad", label);
  updateText("#systemLoadText", label);
  updateBar("#systemLoadBar", averageLoad);

  if (!isSpeaking && !liveMode && interactionState !== "processing") {
    setOrbMode(label === "Crítico" ? "processing" : "idle");
  }
}

/* =========================
   EVENTS
========================= */

if (formEl) {
  formEl.addEventListener("submit", (event) => {
    event.preventDefault();

    /*
      Se o formulário for o chatForm, é chat escrito.
      Se for coreCommandForm, é Command Center.
      Porém, como o coreCommandForm é texto digitado no Command Center,
      aqui deixamos voiceMode false para não misturar com voz.
    */
    sendMessage(inputEl?.value || "", false);
  });
}

if (clearButtonEl) {
  clearButtonEl.addEventListener("click", () => {
    if (messagesEl) {
      messagesEl.innerHTML = "";
    }
  });
}

micButton?.addEventListener("click", toggleLiveMode);

document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    stopSystemMonitor();
    return;
  }

  startSystemMonitor();

  if (liveMode && !isSpeaking) {
    scheduleListening();
  }
});

/* =========================
   BOOT
========================= */

initSpeechRecognition();
setInteractionState("idle", "Clique no microfone para falar");

updateClock();
setInterval(updateClock, 1000);

updateCommandCount();
startSystemMonitor();
