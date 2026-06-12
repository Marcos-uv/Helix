const API_BASE_URL = window.location.origin;

const POLLING_INTERVAL_MS = 2000;

const cpuHistory = [];
const gpuHistory = [];
const networkHistory = [];

const MAX_HISTORY = 42;

const state = {
  lastNetworkBytesSent: null,
  lastNetworkBytesRecv: null,
  lastNetworkTimestamp: null,
};

let currentView = "overview";
let latestDetailData = null;
let latestDiagnosticData = null;
let originalGridHTML = null;

function $(selector) {
  return document.querySelector(selector);
}

function setText(selector, value) {
  const element = $(selector);

  if (!element) return;

  element.textContent = value ?? "--";
}

function formatPercent(value) {
  const number = Number(value);

  if (!Number.isFinite(number)) return "--";

  return `${Math.round(number)}%`;
}

function formatGb(value) {
  const number = Number(value);

  if (!Number.isFinite(number)) return "--";

  return `${number.toFixed(1)} GB`;
}

function formatMb(value) {
  const number = Number(value);

  if (!Number.isFinite(number)) return "--";

  if (number >= 1024) {
    return `${(number / 1024).toFixed(1)} GB`;
  }

  return `${number.toFixed(0)} MB`;
}

function formatBytes(bytes) {
  const number = Number(bytes);

  if (!Number.isFinite(number)) return "--";

  const units = ["B", "KB", "MB", "GB", "TB"];
  let value = number;
  let unitIndex = 0;

  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }

  return `${value.toFixed(value >= 10 ? 1 : 2)} ${units[unitIndex]}`;
}

function getStatusFromPercent(percent) {
  const value = Number(percent);

  if (!Number.isFinite(value)) return "Indisponível";
  if (value >= 92) return "Crítico";
  if (value >= 80) return "Atenção";

  return "Normal";
}

function getStatusClassFromPercent(percent) {
  const value = Number(percent);

  if (!Number.isFinite(value)) return "ok";
  if (value >= 92) return "danger";
  if (value >= 80) return "warning";

  return "ok";
}

function pushHistory(history, value) {
  const number = Number(value);

  if (!Number.isFinite(number)) return;

  history.push(Math.max(0, Math.min(100, number)));

  if (history.length > MAX_HISTORY) {
    history.shift();
  }
}

function renderSparkline(selector, history) {
  const element = $(selector);

  if (!element) return;

  if (!history.length) {
    element.innerHTML = "";
    return;
  }

  const bars = history
    .map((value) => {
      const height = Math.max(6, Math.round(value));
      return `<span style="height:${height}%"></span>`;
    })
    .join("");

  element.innerHTML = `<div class="spark-bars">${bars}</div>`;
}

function renderMemoryBlocks(percent) {
  const container = $("#memoryBlocks");

  if (!container) return;

  const value = Number(percent);
  const safePercent = Number.isFinite(value) ? Math.max(0, Math.min(100, value)) : 0;
  const activeBlocks = Math.round((safePercent / 100) * 20);

  container.innerHTML = "";

  for (let i = 0; i < 20; i += 1) {
    const block = document.createElement("div");
    block.className = "memory-block";

    if (i < activeBlocks) {
      block.classList.add("active");
    }

    container.appendChild(block);
  }
}

function extractSystemData(data) {
  return {
    cpu: data.cpu || {},
    memory: data.memory || data.ram || {},
    disk: data.disk || {},
    storage: data.storage || data.disks || [],
    processes: data.processes || [],
    uptime: data.uptime || {},
    network: data.network || {},
    gpu: data.gpu || {},
    system: data.system || data.identity || {},
    readiness: data.readiness || {},
  };
}

function normalizeProcesses(processes) {
  if (Array.isArray(processes)) {
    return processes;
  }

  if (processes && typeof processes === "object") {
    return Object.entries(processes).map(([name, running]) => ({
      name,
      cpu_percent: running ? 0 : 0,
      memory_mb: 0,
      status: running ? "Online" : "Offline",
    }));
  }

  return [];
}

function normalizeStorage(system) {
  const storage = system.storage;

  if (Array.isArray(storage) && storage.length) {
    return storage;
  }

  const disk = system.disk || {};

  if (disk && Object.keys(disk).length) {
    return [
      {
        mount: disk.mount || disk.device || "Disco principal",
        label: disk.label || disk.name || "Armazenamento",
        total_gb: disk.total_gb,
        used_gb: disk.used_gb,
        free_gb: disk.free_gb,
        percent: disk.percent,
      },
    ];
  }

  return [];
}

function updateTopBar(system) {
  const uptime = system.uptime || {};

  setText("#uptimeValue", uptime.uptime || uptime.boot_time || "--");
  setText("#systemStatus", "Online");
}

function updateIdentity(system) {
  const identity = system.system || {};
  const cpu = system.cpu || {};
  const gpu = system.gpu || {};

  setText("#identityStatus", "Online");
  setText("#hostName", identity.hostname || identity.host_name || identity.computer_name || "--");
  setText("#osName", identity.os || identity.os_name || identity.platform || "--");
  setText("#architecture", identity.architecture || identity.arch || "--");
  setText("#bootTime", system.uptime?.boot_time || "--");

  setText(
    "#cpuName",
    cpu.name || cpu.model || identity.cpu_name || "Processador detectado"
  );

  setText(
    "#gpuName",
    gpu.name || gpu.model || identity.gpu_name || "GPU aguardando leitura avançada"
  );
}

function updateCpu(system) {
  const cpu = system.cpu || {};

  const percent = cpu.percent ?? cpu.usage_percent ?? 0;

  setText("#cpuPercent", formatPercent(percent));
  setText("#cpuState", getStatusFromPercent(percent));
  setText("#cpuCores", cpu.physical_cores ?? cpu.cores ?? "--");
  setText("#cpuThreads", cpu.logical_cores ?? cpu.threads ?? "--");

  const frequency =
    cpu.frequency_mhz ||
    cpu.current_frequency_mhz ||
    cpu.freq_mhz ||
    null;

  setText(
    "#cpuClock",
    frequency ? `${Number(frequency).toFixed(0)} MHz` : "--"
  );

  pushHistory(cpuHistory, percent);
  renderSparkline("#cpuGraph", cpuHistory);
}

function updateGpu(system) {
  const gpu = system.gpu || {};

  const percent = gpu.percent ?? gpu.usage_percent ?? null;

  setText("#gpuPercent", percent === null || percent === undefined ? "--" : formatPercent(percent));
  setText("#gpuState", gpu.name ? "Detectada" : "Fase 2");

  const gpuName = gpu.name || gpu.model || "";

  let vram = gpu.vram_gb ?? gpu.vram_total_gb ?? null;

  if (!vram && gpuName.toLowerCase().includes("rx 7600")) {
    vram = 8;
  }

  setText("#gpuVram", vram ? `${vram} GB` : "--");
  setText("#gpuDriver", gpu.driver || "Aguardando");
  setText("#gpuTemp", gpu.temperature_c ? `${gpu.temperature_c}°C` : "--");

  pushHistory(gpuHistory, percent ?? 0);
  renderSparkline("#gpuGraph", gpuHistory);
}

function updateMemory(system) {
  const memory = system.memory || {};

  const percent = memory.percent ?? 0;
  const total = memory.total_gb;
  const used = memory.used_gb;
  const free = memory.available_gb ?? memory.free_gb;

  setText("#memoryPercent", formatPercent(percent));
  setText("#memoryState", getStatusFromPercent(percent));
  setText("#memoryTotal", formatGb(total));
  setText("#memoryUsed", formatGb(used));
  setText("#memoryFree", formatGb(free));

  renderMemoryBlocks(percent);
}

function updateStorage(system) {
  const storageList = $("#storageList");

  if (!storageList) return;

  const storage = normalizeStorage(system);

  if (!storage.length) {
    storageList.innerHTML = `<div class="empty">Nenhum disco recebido do backend.</div>`;
    setText("#storageState", "Indisponível");
    return;
  }

  const highestUsage = storage.reduce((max, item) => {
    const percent = Number(item.percent || 0);
    return Math.max(max, percent);
  }, 0);

  setText("#storageState", getStatusFromPercent(highestUsage));

  storageList.innerHTML = storage
    .map((item) => {
      const mount = item.mount || item.device || item.name || item.label || "Disco";
      const label = item.label || item.fstype || item.type || "Volume";
      const percent = Number(item.percent || 0);
      const used = item.used_gb;
      const total = item.total_gb;

      return `
        <div class="storage-item">
          <div class="storage-icon">HD</div>

          <div class="storage-main">
            <div class="storage-title">
              <strong>${mount}</strong>
              <span>${label} · ${formatGb(used)} / ${formatGb(total)}</span>
            </div>

            <div class="storage-bar">
              <div style="width:${Math.max(0, Math.min(100, percent))}%"></div>
            </div>
          </div>

          <div class="storage-percent ${getStatusClassFromPercent(percent)}">
            ${formatPercent(percent)}
          </div>
        </div>
      `;
    })
    .join("");
}

function updateNetwork(system) {
  const network = system.network || {};

  setText("#networkState", network.status || "Online");
  setText("#networkInterface", network.interface || network.active_interface || "--");
  setText("#networkIp", network.ip || network.ipv4 || network.local_ip || "--");

  const sent =
    network.bytes_sent ??
    network.sent_bytes ??
    network.total_sent ??
    null;

  const received =
    network.bytes_recv ??
    network.bytes_received ??
    network.received_bytes ??
    network.total_received ??
    null;

  setText("#networkSent", sent !== null ? formatBytes(sent) : "--");
  setText("#networkReceived", received !== null ? formatBytes(received) : "--");

  const now = Date.now();

  if (
    state.lastNetworkBytesRecv !== null &&
    received !== null &&
    state.lastNetworkTimestamp !== null
  ) {
    const diffBytes = Math.max(0, received - state.lastNetworkBytesRecv);
    const diffSeconds = Math.max(1, (now - state.lastNetworkTimestamp) / 1000);
    const bytesPerSecond = diffBytes / diffSeconds;

    const pseudoPercent = Math.min(100, (bytesPerSecond / (10 * 1024 * 1024)) * 100);

    pushHistory(networkHistory, pseudoPercent);
    renderSparkline("#networkGraph", networkHistory);
  }

  if (sent !== null) state.lastNetworkBytesSent = sent;
  if (received !== null) state.lastNetworkBytesRecv = received;

  state.lastNetworkTimestamp = now;
}

function updateProcesses(system) {
  const processList = $("#processList");

  if (!processList) return;

  const processes = normalizeProcesses(system.processes)
    .map((process) => ({
      name: process.name || process.exe || process.process || "processo",
      cpu: Number(process.cpu_percent ?? process.cpu ?? 0),
      memoryMb: Number(process.memory_mb ?? process.ram_mb ?? process.memory ?? 0),
      status: process.status || "Executando",
    }))
    .sort((a, b) => {
      const scoreA = a.cpu * 3 + a.memoryMb / 512;
      const scoreB = b.cpu * 3 + b.memoryMb / 512;

      return scoreB - scoreA;
    })
    .slice(0, 12);

  if (!processes.length) {
    processList.innerHTML = `<div class="empty">Nenhum processo recebido do backend.</div>`;
    return;
  }

  processList.innerHTML = processes
    .map((process) => {
      const statusClass =
        process.cpu >= 40 || process.memoryMb >= 2500
          ? "danger"
          : process.cpu >= 15 || process.memoryMb >= 1200
            ? "warning"
            : "ok";

      return `
        <div class="process-row">
          <span>${process.name}</span>
          <span>${process.cpu.toFixed(1)}%</span>
          <span>${formatMb(process.memoryMb)}</span>
          <span class="${statusClass}">${process.status}</span>
        </div>
      `;
    })
    .join("");
}

function updateReadiness(system) {
  const readiness = system.readiness || {};

  const backend = readiness.backend ?? true;
  const database = readiness.database ?? readiness.postgresql ?? null;
  const ollama = readiness.ollama ?? null;
  const tts = readiness.tts ?? null;

  setText("#readinessState", "Parcial");

  setText("#backendReady", backend ? "✓" : "×");
  setText("#databaseReady", database === null ? "--" : database ? "✓" : "×");
  setText("#ollamaReady", ollama === null ? "--" : ollama ? "✓" : "×");
  setText("#ttsReady", tts === null ? "--" : tts ? "✓" : "×");
}

function buildRecommendations(system) {
  const recommendations = [];

  const cpuPercent = Number(system.cpu?.percent ?? 0);
  const memoryPercent = Number(system.memory?.percent ?? 0);
  const storage = normalizeStorage(system);

  const criticalDisks = storage.filter((disk) => Number(disk.percent || 0) >= 92);
  const warningDisks = storage.filter((disk) => {
    const percent = Number(disk.percent || 0);
    return percent >= 85 && percent < 92;
  });

  if (cpuPercent >= 85) {
    recommendations.push({
      title: "CPU alta",
      text: "O uso do processador está alto. Verifique processos pesados antes de abrir jogos ou tarefas exigentes.",
    });
  }

  if (memoryPercent >= 85) {
    recommendations.push({
      title: "RAM em atenção",
      text: "A memória está muito usada. Se o Ollama estiver ligado, ele pode estar contribuindo bastante para esse consumo.",
    });
  } else if (memoryPercent >= 70) {
    recommendations.push({
      title: "RAM moderada",
      text: "A memória está em uso considerável. Ainda está aceitável, mas pode pesar se abrir jogo, navegador e modelo local juntos.",
    });
  }

  criticalDisks.forEach((disk) => {
    recommendations.push({
      title: "Armazenamento crítico",
      text: `${disk.mount || disk.device || "Um disco"} está acima de 92% de uso. Isso pode afetar desempenho, cache e atualizações.`,
    });
  });

  warningDisks.forEach((disk) => {
    recommendations.push({
      title: "Armazenamento quase cheio",
      text: `${disk.mount || disk.device || "Um disco"} está acima de 85% de uso. Vale revisar antes de virar incêndio digital.`,
    });
  });

  if (!system.gpu?.name) {
    recommendations.push({
      title: "GPU em fase 2",
      text: "A leitura avançada da GPU ainda depende do endpoint detalhado. Depois vamos detectar RX 7600, VRAM, driver e sensores.",
    });
  }

  if (!recommendations.length) {
    recommendations.push({
      title: "Sistema nominal",
      text: "Nenhum problema relevante foi detectado na leitura atual.",
    });
  }

  return recommendations;
}

function updateRecommendations(system) {
  const list = $("#recommendationList");

  if (!list) return;

  const recommendations = buildRecommendations(system);

  setText("#recommendationState", "Análise");

  list.innerHTML = recommendations
    .map((item) => {
      return `
        <div class="recommendation-item">
          <strong>${item.title}:</strong> ${item.text}
        </div>
      `;
    })
    .join("");
}

function updateSystemStatus(system) {
  const cpuPercent = Number(system.cpu?.percent ?? 0);
  const memoryPercent = Number(system.memory?.percent ?? 0);
  const storage = normalizeStorage(system);

  const maxDisk = storage.reduce((max, item) => {
    return Math.max(max, Number(item.percent || 0));
  }, 0);

  const worst = Math.max(cpuPercent, memoryPercent, maxDisk);

  if (worst >= 92) {
    setText("#systemStatus", "Crítico");
    return;
  }

  if (worst >= 80) {
    setText("#systemStatus", "Atenção");
    return;
  }

  setText("#systemStatus", "Normal");
}

function updateUI(rawData) {
  const system = extractSystemData(rawData);

  updateTopBar(system);
  updateIdentity(system);
  updateCpu(system);
  updateGpu(system);
  updateMemory(system);
  updateStorage(system);
  updateNetwork(system);
  updateProcesses(system);
  updateReadiness(system);
  updateRecommendations(system);
  updateSystemStatus(system);
}

function setOfflineState(error) {
  console.error("Erro ao buscar dados do sistema:", error);

  setText("#systemStatus", "Offline");
  setText("#identityStatus", "Offline");
  setText("#cpuState", "Offline");
  setText("#gpuState", "Offline");
  setText("#memoryState", "Offline");
  setText("#storageState", "Offline");
  setText("#networkState", "Offline");
  setText("#readinessState", "Offline");

  setText("#backendReady", "×");

  const list = $("#recommendationList");

  if (list) {
    list.innerHTML = `
      <div class="recommendation-item">
        <strong>Backend offline:</strong> não consegui buscar dados em /system/detail.
        Verifique se o FastAPI está rodando.
      </div>
    `;
  }
}

async function fetchDiagnosticData() {
  try {
    const response = await fetch(`${API_BASE_URL}/system/diagnostic/deep`, {
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(`Erro HTTP ${response.status}`);
    }

    latestDiagnosticData = await response.json();

    if (currentView === "diagnostic") {
      renderDiagnosticView(latestDiagnosticData);
    }
  } catch (error) {
    console.error("Erro ao buscar diagnóstico:", error);

    if (currentView === "diagnostic") {
      renderDiagnosticError(error);
    }
  }
}

function setFooterActive(viewName) {
  const buttons = document.querySelectorAll(".system-footer button");

  buttons.forEach((button) => {
    const text = button.textContent.trim().toLowerCase();

    button.classList.remove("active");

    if (viewName === "overview" && text.includes("visão")) {
      button.classList.add("active");
    }

    if (viewName === "diagnostic" && text.includes("diagnóstico")) {
      button.classList.add("active");
    }
  });
}

function setupFooterTabs() {
  const buttons = document.querySelectorAll(".system-footer button");

  buttons.forEach((button) => {
    const text = button.textContent.trim().toLowerCase();

    button.addEventListener("click", () => {
      if (text.includes("visão")) {
        showOverviewView();
        return;
      }

      if (text.includes("diagnóstico")) {
        showDiagnosticView();
        return;
      }

      showTemporaryView(button.textContent.trim());
    });
  });
}

function showOverviewView() {
  const grid = document.querySelector(".system-grid");

  if (!grid || !originalGridHTML) return;

  currentView = "overview";
  setFooterActive("overview");

  grid.innerHTML = originalGridHTML;

  if (latestDetailData) {
    updateUI(latestDetailData);
  }
}

async function showDiagnosticView() {
  currentView = "diagnostic";
  setFooterActive("diagnostic");

  if (latestDiagnosticData) {
    renderDiagnosticView(latestDiagnosticData);
  } else {
    renderDiagnosticLoading();
    await fetchDiagnosticData();
  }
}

function showTemporaryView(title) {
  const grid = document.querySelector(".system-grid");

  if (!grid) return;

  currentView = "temporary";

  document.querySelectorAll(".system-footer button").forEach((button) => {
    button.classList.toggle(
      "active",
      button.textContent.trim().toLowerCase() === title.toLowerCase()
    );
  });

  grid.innerHTML = `
    <section class="panel temporary-panel">
      <div class="panel-header">
        <h2>${escapeHtml(title)}</h2>
        <span>Em breve</span>
      </div>

      <div class="temporary-content">
        <strong>Módulo ainda não conectado.</strong>
        <p>
          Essa aba já existe na interface, mas ainda não tem lógica própria.
          Primeiro estamos fechando Visão Geral e Diagnóstico.
        </p>
      </div>
    </section>
  `;
}

function renderDiagnosticLoading() {
  const grid = document.querySelector(".system-grid");

  if (!grid) return;

  grid.innerHTML = `
    <section class="panel diagnostic-panel">
      <div class="panel-header">
        <h2>Diagnóstico do Helix</h2>
        <span>Analisando</span>
      </div>

      <div class="diagnostic-loading">
        Gerando diagnóstico do sistema...
      </div>
    </section>
  `;
}

function renderDiagnosticError(error) {
  const grid = document.querySelector(".system-grid");

  if (!grid) return;

  grid.innerHTML = `
    <section class="panel diagnostic-panel">
      <div class="panel-header">
        <h2>Diagnóstico do Helix</h2>
        <span>Erro</span>
      </div>

      <div class="diagnostic-loading">
        Não consegui buscar <strong>/system/diagnostic</strong>.
        <br />
        ${escapeHtml(error.message || "Erro desconhecido")}
      </div>
    </section>
  `;
}

function renderDiagnosticView(data) {
  const grid = document.querySelector(".system-grid");

  if (!grid) return;

  const bottleneck = data.main_bottleneck || {};
  const gaming = data.gaming_readiness || {};
  const helix = data.helix_readiness || {};
  const risks = Array.isArray(data.risks) ? data.risks : [];
  const actions = Array.isArray(data.recommended_actions)
    ? data.recommended_actions
    : [];

  grid.innerHTML = `
    <section class="panel diagnostic-panel">
      <div class="panel-header">
        <h2>Diagnóstico do Helix</h2>
        <span>${escapeHtml(data.source_status || "Análise")}</span>
      </div>

      <div class="diagnostic-hero">
        <span>Resumo operacional</span>
        <strong>${escapeHtml(data.summary || "Diagnóstico indisponível.")}</strong>
      </div>
    </section>

    <section class="panel diagnostic-card bottleneck-card">
      <div class="panel-header">
        <h2>Gargalo principal</h2>
        <span>${escapeHtml(bottleneck.level || "--")}</span>
      </div>

      <div class="diagnostic-card-body">
        <strong>${escapeHtml(bottleneck.name || "--")}</strong>
        <p>${escapeHtml(bottleneck.summary || "--")}</p>

        <div>
          <span>Impacto</span>
          <p>${escapeHtml(bottleneck.impact || "--")}</p>
        </div>

        <div>
          <span>Ação</span>
          <p>${escapeHtml(bottleneck.action || "--")}</p>
        </div>
      </div>
    </section>

    <section class="panel diagnostic-card gaming-card">
      <div class="panel-header">
        <h2>Pronto para jogar?</h2>
        <span>${escapeHtml(gaming.status || "--")}</span>
      </div>

      <div class="diagnostic-card-body">
        <strong>${escapeHtml(gaming.summary || "--")}</strong>
        <p>${escapeHtml(gaming.reason || "--")}</p>
      </div>
    </section>

    <section class="panel diagnostic-card helix-card">
      <div class="panel-header">
        <h2>Estado do Helix</h2>
        <span>${escapeHtml(helix.status || "--")}</span>
      </div>

      <div class="diagnostic-card-body">
        <strong>${escapeHtml(helix.summary || "--")}</strong>
        <p>${escapeHtml(helix.reason || "--")}</p>
      </div>
    </section>

    <section class="panel diagnostic-list-panel risks-panel">
      <div class="panel-header">
        <h2>Riscos detectados</h2>
        <span>${risks.length}</span>
      </div>

      <div class="diagnostic-list">
        ${renderDiagnosticList(risks, "Nenhum risco relevante detectado.")}
      </div>
    </section>

    <section class="panel diagnostic-list-panel actions-panel">
      <div class="panel-header">
        <h2>Ações recomendadas</h2>
        <span>${actions.length}</span>
      </div>

      <div class="diagnostic-list">
        ${renderActionList(actions)}
      </div>
    </section>
  `;
}

function renderDiagnosticList(items, emptyText) {
  if (!items.length) {
    return `<div class="empty">${escapeHtml(emptyText)}</div>`;
  }

  return items
    .map((item) => {
      return `
        <div class="diagnostic-item ${escapeHtml(item.level || "info")}">
          <strong>${escapeHtml(item.title || "--")}</strong>
          <p>${escapeHtml(item.description || item.text || "--")}</p>
        </div>
      `;
    })
    .join("");
}

function renderActionList(actions) {
  if (!actions.length) {
    return `<div class="empty">Nenhuma ação recomendada agora.</div>`;
  }

  return actions
    .map((action, index) => {
      return `
        <div class="diagnostic-item ${escapeHtml(action.priority || "low")}">
          <strong>${index + 1}. ${escapeHtml(action.title || "--")}</strong>
          <p>${escapeHtml(action.description || "--")}</p>
        </div>
      `;
    })
    .join("");
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function fetchSystemData() {
  try {
    const response = await fetch(`${API_BASE_URL}/system/detail`, {
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(`Erro HTTP ${response.status}`);
    }

    const data = await response.json();

    latestDetailData = data;

    const system = extractSystemData(data);
    updateTopBar(system);
    updateSystemStatus(system);

    if (currentView === "overview") {
    updateUI(data);
    }
  } catch (error) {
    if (currentView === "overview") {
      setOfflineState(error);
    }
  }
}

function boot() {
  const grid = document.querySelector(".system-grid");

  if (grid) {
    originalGridHTML = grid.innerHTML;
  }

  renderMemoryBlocks(0);
  setupFooterTabs();

  fetchSystemData();
  fetchDiagnosticData();

  setInterval(fetchSystemData, POLLING_INTERVAL_MS);
  setInterval(fetchDiagnosticData, POLLING_INTERVAL_MS * 3);
}

boot();