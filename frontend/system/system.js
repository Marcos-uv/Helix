const API_BASE_URL = window.location.origin;

const LIVE_POLLING_INTERVAL_MS = 1000;
const DETAIL_POLLING_INTERVAL_MS = 30000;
const DIAGNOSTIC_POLLING_INTERVAL_MS = 90000;

const cpuHistory = [];
const gpuHistory = [];
const memoryHistory = [];
const networkHistory = [];
const storageHistory = [];

const MAX_HISTORY = 42;

const state = {
  lastNetworkBytesSent: null,
  lastNetworkBytesRecv: null,
  lastNetworkTimestamp: null,
  lastNetworkBytesPerSecond: 0,
};

let currentView = "overview";
let latestDetailData = null;
let latestDiagnosticData = null;
let originalGridHTML = null;
let liveRequestPending = false;
let detailRequestPending = false;
let diagnosticRequestPending = false;
let selectedResource = "gpu";

function $(selector) {
  return document.querySelector(selector);
}

function setText(selector, value) {
  const element = $(selector);

  if (!element) return;

  element.textContent = value ?? "--";
}

function setMetricPercent(selector, value) {
  const number = Number(value);
  const safeValue = Number.isFinite(number)
    ? Math.max(0, Math.min(100, number))
    : 0;

  setText(selector, Number.isFinite(number) ? formatPercent(safeValue) : "--");

  const valueElement = $(selector);
  const ring = valueElement?.closest(".ring");

  if (ring) {
    ring.style.setProperty("--ring-value", `${safeValue * 3.6}deg`);
  }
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

  let bars = element.querySelector(".spark-bars");

  if (!bars) {
    bars = document.createElement("div");
    bars.className = "spark-bars";
    element.replaceChildren(bars);
  }

  while (bars.children.length < history.length) {
    bars.appendChild(document.createElement("span"));
  }

  while (bars.children.length > history.length) {
    bars.firstElementChild?.remove();
  }

  requestAnimationFrame(() => {
    history.forEach((value, index) => {
      const bar = bars.children[index];
      if (bar) {
        bar.style.height = `${Math.max(6, Math.round(value))}%`;
      }
    });
  });
}

function renderMemoryBlocks(percent) {
  const container = $("#memoryBlocks");

  if (!container) return;

  const value = Number(percent);
  const safePercent = Number.isFinite(value) ? Math.max(0, Math.min(100, value)) : 0;
  const activeBlocks = Math.round((safePercent / 100) * 20);

  if (container.children.length !== 20) {
    container.replaceChildren();

    for (let i = 0; i < 20; i += 1) {
      const block = document.createElement("div");
      block.className = "memory-block";
      container.appendChild(block);
    }
  }

  Array.from(container.children).forEach((block, index) => {
    block.classList.toggle("active", index < activeBlocks);
  });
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

  setMetricPercent("#cpuPercent", percent);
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

  setMetricPercent("#gpuPercent", percent);
  setText("#gpuState", percent === null || percent === undefined ? "Detectada" : getStatusFromPercent(percent));

  const gpuName = gpu.name || gpu.model || "";

  let vram = gpu.vram_gb ?? gpu.vram_total_gb ?? null;

  if (!vram && gpuName.toLowerCase().includes("rx 7600")) {
    vram = 8;
  }

  const dedicatedUsage = Number(gpu.dedicated_usage_gb);
  setText(
    "#gpuVram",
    vram
      ? `${vram} GB${Number.isFinite(dedicatedUsage) ? ` · ${dedicatedUsage.toFixed(1)} em uso` : ""}`
      : "--"
  );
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

  setMetricPercent("#memoryPercent", percent);
  setText("#memoryState", getStatusFromPercent(percent));
  setText("#memoryTotal", formatGb(total));
  setText("#memoryUsed", formatGb(used));
  setText("#memoryFree", formatGb(free));

  renderMemoryBlocks(percent);
  pushHistory(memoryHistory, percent);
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
  setText("#resourceDisk", formatPercent(storage[0]?.percent ?? highestUsage));
  pushHistory(storageHistory, storage[0]?.percent ?? highestUsage);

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
    state.lastNetworkBytesPerSecond = bytesPerSecond;
    setText("#resourceNetwork", `${(bytesPerSecond * 8 / 1_000_000).toFixed(1)} Mbps`);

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
      text: "A leitura avançada da GPU ainda depende do endpoint detalhado. A leitura inclui modelo, VRAM, driver e sensores quando disponíveis.",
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
  renderPerformanceDetail();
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
  if (diagnosticRequestPending) return;
  diagnosticRequestPending = true;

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
  } finally {
    diagnosticRequestPending = false;
  }
}

function normalizeChartPoints(history) {
  const source = history.length ? history.slice(-MAX_HISTORY) : [0];
  const first = Number(source[0]) || 0;
  const values = Array(MAX_HISTORY - source.length).fill(first).concat(source);

  return values.map((value, index) => ({
    x: (index / (MAX_HISTORY - 1)) * 100,
    y: 100 - Math.max(0, Math.min(100, Number(value) || 0)),
  }));
}

function serializeChartPoints(points) {
  return points.map(({ x, y }) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" ");
}

function renderDetailChart(chart, history) {
  const target = normalizeChartPoints(history);
  let svg = chart.querySelector("svg");
  let line = svg?.querySelector("polyline");

  if (!svg || !line) {
    chart.innerHTML = `<svg viewBox="0 0 100 100" preserveAspectRatio="none" role="img"><polyline></polyline></svg>`;
    svg = chart.querySelector("svg");
    line = svg.querySelector("polyline");
  }

  const start = Array.isArray(chart._renderedPoints) && chart._renderedPoints.length === target.length
    ? chart._renderedPoints.map((point) => ({ ...point }))
    : target.map((point) => ({ ...point }));

  if (chart._animationFrame) cancelAnimationFrame(chart._animationFrame);

  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    line.setAttribute("points", serializeChartPoints(target));
    chart._renderedPoints = target;
    return;
  }

  const startedAt = performance.now();
  const duration = 480;
  const ease = (progress) => progress < 0.5
    ? 4 * progress * progress * progress
    : 1 - Math.pow(-2 * progress + 2, 3) / 2;

  const animate = (now) => {
    const progress = Math.min(1, (now - startedAt) / duration);
    const eased = ease(progress);
    const current = target.map((point, index) => ({
      x: point.x,
      y: start[index].y + (point.y - start[index].y) * eased,
    }));

    line.setAttribute("points", serializeChartPoints(current));
    chart._renderedPoints = current;

    if (progress < 1) {
      chart._animationFrame = requestAnimationFrame(animate);
    } else {
      chart._animationFrame = null;
      chart._renderedPoints = target;
    }
  };

  chart._animationFrame = requestAnimationFrame(animate);
}

function detailMetric(label, value) {
  return `<div class="detail-metric"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>`;
}

function renderPerformanceDetail() {
  const chart = $("#detailChart");
  const metricsEl = $("#detailMetrics");
  if (!chart || !metricsEl || !latestDetailData) return;

  const system = extractSystemData(latestDetailData);
  const cpu = system.cpu || {};
  const memory = system.memory || {};
  const gpu = system.gpu || {};
  const storage = normalizeStorage(system);
  const disk = storage[0] || {};
  const network = system.network || {};
  let title = "Desempenho";
  let label = "Uso";
  let value = "--";
  let history = [];
  let metrics = [];

  if (selectedResource === "cpu") {
    title = `CPU — ${cpu.name || "Processador"}`;
    label = "Uso da CPU";
    value = formatPercent(cpu.percent);
    history = cpuHistory;
    metrics = [["Núcleos", cpu.physical_cores ?? "--"],["Threads", cpu.logical_cores ?? "--"],["Clock atual", cpu.frequency_mhz ? `${Number(cpu.frequency_mhz).toFixed(0)} MHz` : "--"],["Clock máximo", cpu.max_frequency_mhz ? `${Number(cpu.max_frequency_mhz).toFixed(0)} MHz` : "--"],["Estado", getStatusFromPercent(cpu.percent)],["Atualização", "1 segundo"]];
  } else if (selectedResource === "memory") {
    title = "Memória — RAM";
    label = "Uso da memória";
    value = formatPercent(memory.percent);
    history = memoryHistory;
    metrics = [["Total", formatGb(memory.total_gb)],["Em uso", formatGb(memory.used_gb)],["Disponível", formatGb(memory.available_gb)],["Velocidade", memory.speed_mhz ? `${memory.speed_mhz} MHz` : "--"],["Módulos", memory.modules ?? "--"],["Atualização", "1 segundo"]];
  } else if (selectedResource === "storage") {
    title = `Armazenamento — ${disk.mount || disk.device || "Disco"}`;
    label = "Espaço utilizado";
    value = formatPercent(disk.percent);
    history = storageHistory;
    metrics = [["Total", formatGb(disk.total_gb)],["Em uso", formatGb(disk.used_gb)],["Livre", formatGb(disk.free_gb)],["Sistema", disk.fstype || "--"],["Volume", disk.mount || disk.device || "--"],["Atualização", "30 segundos"]];
  } else if (selectedResource === "network") {
    title = `Rede — ${network.interface || "Interface ativa"}`;
    label = "Tráfego recebido";
    value = `${(state.lastNetworkBytesPerSecond * 8 / 1_000_000).toFixed(1)} Mbps`;
    history = networkHistory;
    metrics = [["Interface", network.interface || "--"],["IP", network.ip || "--"],["Enviado", formatBytes(network.bytes_sent)],["Recebido", formatBytes(network.bytes_recv)],["Estado", network.status || "Online"],["Atualização", "1 segundo"]];
  } else {
    title = `GPU — ${gpu.name || "Placa de vídeo"}`;
    label = "Uso da GPU";
    value = formatPercent(gpu.usage_percent);
    history = gpuHistory;
    metrics = [["VRAM", `${Number(gpu.dedicated_usage_gb || 0).toFixed(1)} / ${Number(gpu.vram_gb || 0).toFixed(1)} GB`],["Driver", gpu.driver || "--"],["Temperatura", gpu.temperature_c ? `${gpu.temperature_c}°C` : "Indisponível"],["Motor", "3D"],["Memória dedicada", formatGb(gpu.dedicated_usage_gb)],["Atualização", "1 segundo"]];
  }

  setText("#detailTitle", title);
  setText("#detailChartLabel", label);
  setText("#detailCurrentValue", value);
  renderDetailChart(chart, history);
  metricsEl.innerHTML = metrics.map(([name, metricValue]) => detailMetric(name, String(metricValue))).join("");
}

function setupResourceCards() {
  document.querySelectorAll(".resource-card").forEach((card) => {
    card.addEventListener("click", () => {
      selectedResource = card.dataset.resource || "gpu";
      document.querySelectorAll(".resource-card").forEach((item) => item.classList.toggle("active", item === card));
      renderPerformanceDetail();
    });
  });
}

function setFooterActive(viewName) {
  const buttons = document.querySelectorAll(".system-footer button");

  buttons.forEach((button) => {
    const text = button.textContent.trim().toLowerCase();

    button.classList.remove("active");

    if (viewName === "overview" && text.includes("desempenho")) {
      button.classList.add("active");
    }

    if (viewName === "diagnostic" && text.includes("diagnóstico")) {
      button.classList.add("active");
    }

    if (viewName === "processes" && text.includes("processos")) {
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
        showTemporaryView("Visão Geral");
        return;
      }

      if (text.includes("desempenho")) {
        showOverviewView();
        return;
      }

      if (text.includes("processos")) {
        showProcessesView();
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
  document.body.dataset.systemView = "performance";
  setFooterActive("overview");

  grid.innerHTML = originalGridHTML;
  setupResourceCards();

  if (latestDetailData) {
    updateUI(latestDetailData);
  }
}

async function showDiagnosticView() {
  currentView = "diagnostic";
  document.body.dataset.systemView = "diagnostic";
  setFooterActive("diagnostic");

  const eyebrow = document.querySelector(".performance-topbar > div > span");
  const title = document.querySelector(".performance-topbar h1");
  if (eyebrow) eyebrow.textContent = "Sistema";
  if (title) title.textContent = "Diagnóstico do Helix";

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
  document.body.dataset.systemView = "temporary";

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
  if (detailRequestPending) return;
  detailRequestPending = true;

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
    } else if (currentView === "processes") {
      renderProcessesView();
    }
  } catch (error) {
    if (currentView === "overview") {
      setOfflineState(error);
    }
  } finally {
    detailRequestPending = false;
  }
}

function showProcessesView() {
  currentView = "processes";
  document.body.dataset.systemView = "processes";
  setFooterActive("processes");

  const eyebrow = document.querySelector(".performance-topbar > div > span");
  const title = document.querySelector(".performance-topbar h1");
  if (eyebrow) eyebrow.textContent = "Sistema";
  if (title) title.textContent = "Processos ativos";

  renderProcessesView();
}

function renderProcessesView() {
  const grid = document.querySelector(".system-grid");
  if (!grid) return;

  const system = extractSystemData(latestDetailData || {});
  const processes = normalizeProcesses(system.processes)
    .map((process) => ({
      name: process.name || process.exe || process.process || "Processo",
      pid: process.pid ?? process.process_id ?? "--",
      cpu: Number(process.cpu_percent ?? process.cpu ?? 0),
      memoryMb: Number(process.memory_mb ?? process.ram_mb ?? process.memory ?? 0),
      status: process.status || "Em execução",
    }))
    .sort((a, b) => (b.cpu - a.cpu) || (b.memoryMb - a.memoryMb))
    .slice(0, 50);

  const rows = processes.length
    ? processes.map((process) => `
      <div class="task-process-row" role="row">
        <div class="task-process-name" role="cell"><span>${escapeHtml(process.name.charAt(0).toUpperCase())}</span><strong>${escapeHtml(process.name)}</strong></div>
        <div role="cell">${escapeHtml(process.pid)}</div>
        <div class="usage-cell" role="cell" style="--usage:${Math.min(100, process.cpu)}%">${process.cpu.toFixed(1)}%</div>
        <div class="usage-cell memory" role="cell" style="--usage:${Math.min(100, process.memoryMb / 40)}%">${formatMb(process.memoryMb)}</div>
        <div class="process-status" role="cell">${escapeHtml(process.status)}</div>
      </div>`).join("")
    : `<div class="processes-empty">Aguardando a lista de processos do sistema...</div>`;

  grid.innerHTML = `
    <section class="processes-workspace">
      <header class="processes-summary">
        <div><strong>${processes.length}</strong><span>processos exibidos</span></div>
        <div><strong>${formatPercent(system.cpu?.percent)}</strong><span>CPU</span></div>
        <div><strong>${formatPercent(system.memory?.percent)}</strong><span>Memória</span></div>
      </header>
      <section class="task-process-table" role="table" aria-label="Processos ativos">
        <div class="task-process-head" role="row">
          <span role="columnheader">Nome</span><span role="columnheader">PID</span><span role="columnheader">CPU</span><span role="columnheader">Memória</span><span role="columnheader">Status</span>
        </div>
        <div class="task-process-body">${rows}</div>
      </section>
    </section>`;
}

async function fetchLiveMetrics() {
  if (liveRequestPending) return;
  liveRequestPending = true;

  try {
    const response = await fetch(`${API_BASE_URL}/system/metrics/live`, {
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(`Erro HTTP ${response.status}`);
    }

    const live = await response.json();
    const base = latestDetailData || {};

    latestDetailData = {
      ...base,
      cpu: { ...(base.cpu || {}), ...(live.cpu || {}) },
      memory: { ...(base.memory || {}), ...(live.memory || {}) },
      gpu: { ...(base.gpu || {}), ...(live.gpu || {}) },
      network: { ...(base.network || {}), ...(live.network || {}) },
      generated_at: live.generated_at || base.generated_at,
    };

    if (currentView === "overview") {
      const system = extractSystemData(latestDetailData);
      updateCpu(system);
      updateGpu(system);
      updateMemory(system);
      updateNetwork(system);
      updateSystemStatus(system);
      renderPerformanceDetail();
    }
  } catch (error) {
    console.warn("Métricas rápidas temporariamente indisponíveis:", error);
  } finally {
    liveRequestPending = false;
  }
}

function boot() {
  const grid = document.querySelector(".system-grid");
  document.body.dataset.systemView = "performance";

  if (grid) {
    originalGridHTML = grid.innerHTML;
  }

  renderMemoryBlocks(0);
  setupFooterTabs();
  setupResourceCards();

  fetchSystemData();
  fetchLiveMetrics();
  fetchDiagnosticData();

  const initialView = new URLSearchParams(window.location.search).get("view");
  if (initialView === "diagnostic") {
    showDiagnosticView();
  } else if (initialView === "processes") {
    showProcessesView();
  }

  setInterval(fetchLiveMetrics, LIVE_POLLING_INTERVAL_MS);
  setInterval(fetchSystemData, DETAIL_POLLING_INTERVAL_MS);
  setInterval(fetchDiagnosticData, DIAGNOSTIC_POLLING_INTERVAL_MS);
}

boot();
