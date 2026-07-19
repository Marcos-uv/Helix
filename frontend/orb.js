const canvas = document.getElementById("helixOrb");
const ctx = canvas.getContext("2d");

const ORB_SIZE = 760;

canvas.width = ORB_SIZE;
canvas.height = ORB_SIZE;

window.HELIX_ORB_MODE = window.HELIX_ORB_MODE || "idle";
window.HELIX_AUDIO_LEVEL = window.HELIX_AUDIO_LEVEL || 0;

const center = {
  x: canvas.width / 2,
  y: canvas.height / 2,
};

const POINTS = 270;
const RADIUS = 178;

const points = [];

for (let i = 0; i < POINTS; i += 1) {
  const theta = Math.random() * Math.PI * 2;
  const phi = Math.acos(2 * Math.random() - 1);

  points.push({
    x: RADIUS * Math.sin(phi) * Math.cos(theta),
    y: RADIUS * Math.sin(phi) * Math.sin(theta),
    z: RADIUS * Math.cos(phi),
    size: 0.9 + Math.random() * 1.8,
    glow: Math.random(),
    offset: Math.random() * Math.PI * 2,
    type: Math.random() > 0.88 ? "hub" : "node",
  });
}

const particles = [];

for (let i = 0; i < 60; i += 1) {
  particles.push({
    angle: Math.random() * Math.PI * 2,
    radius: 185 + Math.random() * 170,
    speed: 0.001 + Math.random() * 0.003,
    size: 0.8 + Math.random() * 1.5,
    alpha: 0.12 + Math.random() * 0.32,
  });
}

const flowFilaments = Array.from({ length: 38 }, (_, index) => ({
  side: index % 2 === 0 ? 1 : -1,
  spread: 72 + (index % 19) * 8.4,
  phase: index * 0.73,
  speed: 0.16 + (index % 7) * 0.018,
  alpha: 0.12 + (index % 5) * 0.025,
  width: index % 6 === 0 ? 1.55 : 0.82,
}));

const state = {
  speed: 0.0038,
  radiusPulse: 1,
  lineAlpha: 0.28,
  pointGlow: 0.58,
  coreGlow: 0.52,
  ringAlpha: 0.35,
  scanAlpha: 0.22,
  audio: 0,
};

let rotation = 0;
let scanAngle = 0;

function lerp(current, target, amount) {
  return current + (target - current) * amount;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function getTargetState() {
  const mode = window.HELIX_ORB_MODE;

  if (mode === "listening") {
    return {
      speed: 0.0062,
      radiusPulse: 1.07,
      lineAlpha: 0.42,
      pointGlow: 0.78,
      coreGlow: 0.75,
      ringAlpha: 0.5,
      scanAlpha: 0.42,
    };
  }

  if (mode === "processing") {
    return {
      speed: 0.011,
      radiusPulse: 1.12,
      lineAlpha: 0.52,
      pointGlow: 0.96,
      coreGlow: 0.92,
      ringAlpha: 0.64,
      scanAlpha: 0.62,
    };
  }

  if (mode === "speaking") {
    return {
      speed: 0.015,
      radiusPulse: 1.2,
      lineAlpha: 0.68,
      pointGlow: 1.18,
      coreGlow: 1.25,
      ringAlpha: 0.78,
      scanAlpha: 0.76,
    };
  }

  if (mode === "error") {
    return {
      speed: 0.005,
      radiusPulse: 1.05,
      lineAlpha: 0.38,
      pointGlow: 0.85,
      coreGlow: 0.9,
      ringAlpha: 0.6,
      scanAlpha: 0.5,
    };
  }

  return {
    speed: 0.0038,
    radiusPulse: 1.035,
    lineAlpha: 0.3,
    pointGlow: 0.62,
    coreGlow: 0.55,
    ringAlpha: 0.36,
    scanAlpha: 0.24,
  };
}

function updateState() {
  const target = getTargetState();
  const audioTarget = clamp(window.HELIX_AUDIO_LEVEL || 0, 0, 1);

  state.speed = lerp(state.speed, target.speed, 0.05);
  state.radiusPulse = lerp(state.radiusPulse, target.radiusPulse, 0.05);
  state.lineAlpha = lerp(state.lineAlpha, target.lineAlpha, 0.05);
  state.pointGlow = lerp(state.pointGlow, target.pointGlow, 0.05);
  state.coreGlow = lerp(state.coreGlow, target.coreGlow, 0.05);
  state.ringAlpha = lerp(state.ringAlpha, target.ringAlpha, 0.05);
  state.scanAlpha = lerp(state.scanAlpha, target.scanAlpha, 0.05);
  state.audio = lerp(state.audio, audioTarget, 0.16);
}

function rotateY(point, angle) {
  return {
    ...point,
    x: point.x * Math.cos(angle) - point.z * Math.sin(angle),
    z: point.x * Math.sin(angle) + point.z * Math.cos(angle),
  };
}

function rotateX(point, angle) {
  return {
    ...point,
    y: point.y * Math.cos(angle) - point.z * Math.sin(angle),
    z: point.y * Math.sin(angle) + point.z * Math.cos(angle),
  };
}

function rotateZ(point, angle) {
  return {
    ...point,
    x: point.x * Math.cos(angle) - point.y * Math.sin(angle),
    y: point.x * Math.sin(angle) + point.y * Math.cos(angle),
  };
}

function getModeColor() {
  const mode = window.HELIX_ORB_MODE;

  if (mode === "processing") {
    return {
      primary: "0, 217, 255",
      secondary: "87, 238, 255",
      core: "235, 255, 255",
    };
  }

  if (mode === "speaking") {
    return {
      primary: "87, 238, 255",
      secondary: "0, 217, 255",
      core: "235, 255, 255",
    };
  }

  if (mode === "listening") {
    return {
      primary: "32, 255, 154",
      secondary: "0, 217, 255",
      core: "225, 255, 245",
    };
  }

  if (mode === "error") {
    return {
      primary: "255, 93, 115",
      secondary: "255, 93, 115",
      core: "255, 225, 230",
    };
  }

  return {
    primary: "0, 217, 255",
    secondary: "87, 238, 255",
    core: "235, 255, 255",
  };
}

function drawCircle(radius, alpha, lineWidth = 1, dashed = false) {
  const colors = getModeColor();

  ctx.save();

  if (dashed) {
    ctx.setLineDash([14, 12]);
    ctx.lineDashOffset = -rotation * 450;
  }

  ctx.beginPath();
  ctx.arc(center.x, center.y, radius, 0, Math.PI * 2);
  ctx.strokeStyle = `rgba(${colors.primary}, ${alpha})`;
  ctx.lineWidth = lineWidth;
  ctx.stroke();

  ctx.restore();
}

function drawArcRing(radius, time, speed, alpha, width = 2) {
  const colors = getModeColor();

  ctx.save();
  ctx.translate(center.x, center.y);
  ctx.rotate(time * speed);

  for (let i = 0; i < 5; i += 1) {
    const start = i * 1.24;
    const end = start + 0.34 + Math.sin(time + i) * 0.08;

    ctx.beginPath();
    ctx.arc(0, 0, radius, start, end);
    ctx.strokeStyle = `rgba(${colors.primary}, ${alpha})`;
    ctx.lineWidth = width;
    ctx.shadowBlur = 12;
    ctx.shadowColor = `rgba(${colors.primary}, 0.6)`;
    ctx.stroke();
  }

  ctx.restore();
}

function drawBackgroundGlow(time, pulse) {
  const colors = getModeColor();

  const glow = ctx.createRadialGradient(
    center.x,
    center.y,
    8,
    center.x,
    center.y,
    355
  );

  const alpha = 0.14 + state.coreGlow * 0.22 + state.audio * 0.28;

  glow.addColorStop(0, `rgba(${colors.core}, ${alpha})`);
  glow.addColorStop(0.28, `rgba(${colors.primary}, ${alpha * 0.58})`);
  glow.addColorStop(0.58, `rgba(${colors.secondary}, ${alpha * 0.22})`);
  glow.addColorStop(1, "rgba(0, 0, 0, 0)");

  ctx.beginPath();
  ctx.fillStyle = glow;
  ctx.arc(center.x, center.y, 340 * pulse, 0, Math.PI * 2);
  ctx.fill();

  drawCircle(164 * pulse, 0.12 + state.ringAlpha * 0.12, 1);
  drawCircle(230 * pulse, 0.08 + state.ringAlpha * 0.18, 1.2, true);
  drawCircle(292 * pulse, 0.06 + state.ringAlpha * 0.14, 1);
  drawCircle(335 * pulse, 0.035 + state.ringAlpha * 0.08, 1, true);

  drawArcRing(250 * pulse, time, 0.22, 0.16 + state.ringAlpha * 0.22, 2);
  drawArcRing(315 * pulse, time, -0.17, 0.1 + state.ringAlpha * 0.18, 1.5);
}

function drawHudTicks(time, pulse) {
  const colors = getModeColor();
  const tickRadius = 322 * pulse;

  ctx.save();
  ctx.translate(center.x, center.y);
  ctx.rotate(-time * 0.05);

  for (let i = 0; i < 96; i += 1) {
    const angle = (Math.PI * 2 * i) / 96;
    const major = i % 8 === 0;
    const minor = i % 4 === 0;

    const inner = tickRadius - (major ? 18 : minor ? 11 : 6);
    const outer = tickRadius;

    const alpha = major ? 0.28 : minor ? 0.18 : 0.1;

    ctx.beginPath();
    ctx.moveTo(Math.cos(angle) * inner, Math.sin(angle) * inner);
    ctx.lineTo(Math.cos(angle) * outer, Math.sin(angle) * outer);
    ctx.strokeStyle = `rgba(${colors.primary}, ${alpha * state.ringAlpha})`;
    ctx.lineWidth = major ? 1.4 : 0.8;
    ctx.stroke();
  }

  ctx.restore();
}

function drawScanningBeam(time, pulse) {
  const colors = getModeColor();

  scanAngle += 0.008 + state.speed * 0.6;

  const radius = 315 * pulse;
  const beamWidth = Math.PI / 5.5;

  ctx.save();
  ctx.translate(center.x, center.y);

  const gradient = ctx.createRadialGradient(0, 0, 0, 0, 0, radius);
  gradient.addColorStop(0, `rgba(${colors.primary}, ${0.03 * state.scanAlpha})`);
  gradient.addColorStop(0.62, `rgba(${colors.primary}, ${0.16 * state.scanAlpha})`);
  gradient.addColorStop(1, `rgba(${colors.primary}, 0)`);

  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.arc(0, 0, radius, scanAngle, scanAngle + beamWidth);
  ctx.closePath();
  ctx.fillStyle = gradient;
  ctx.fill();

  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(Math.cos(scanAngle) * radius, Math.sin(scanAngle) * radius);
  ctx.strokeStyle = `rgba(${colors.primary}, ${0.24 * state.scanAlpha})`;
  ctx.lineWidth = 1;
  ctx.stroke();

  ctx.restore();
}

function drawOrbitParticles(time, pulse) {
  const colors = getModeColor();

  particles.forEach((particle) => {
    particle.angle += particle.speed * (1 + state.audio * 2);

    const wave = Math.sin(time * 0.7 + particle.radius * 0.01) * 5;
    const radius = (particle.radius + wave) * pulse;

    const x = center.x + Math.cos(particle.angle) * radius;
    const y = center.y + Math.sin(particle.angle) * radius * 0.72;

    ctx.beginPath();
    ctx.arc(x, y, particle.size + state.audio * 1.2, 0, Math.PI * 2);
    ctx.fillStyle = `rgba(${colors.secondary}, ${particle.alpha * (0.7 + state.ringAlpha)})`;
    ctx.shadowBlur = 8 + state.audio * 12;
    ctx.shadowColor = `rgba(${colors.secondary}, 0.8)`;
    ctx.fill();
  });

  ctx.shadowBlur = 0;
}

function drawFlowFilaments(time, pulse) {
  const colors = getModeColor();
  const activity = 1 + state.audio * 1.8 + (window.HELIX_ORB_MODE === "processing" ? 0.45 : 0);

  ctx.save();
  ctx.lineCap = "round";
  ctx.globalCompositeOperation = "screen";

  flowFilaments.forEach((filament, index) => {
    const drift = Math.sin(time * filament.speed + filament.phase) * 18 * activity;
    const edgeY = center.y + filament.side * (filament.spread + drift * 0.3);
    const innerY = center.y + filament.side * (96 + Math.sin(time * 0.22 + filament.phase) * 28);
    const sweep = Math.sin(time * 0.12 + filament.phase) * 44;
    const startX = center.x - 365;
    const endX = center.x + 365;

    const gradient = ctx.createLinearGradient(startX, 0, endX, 0);
    gradient.addColorStop(0, `rgba(${colors.primary}, 0)`);
    gradient.addColorStop(0.18, `rgba(${colors.primary}, ${filament.alpha * (0.55 + state.ringAlpha)})`);
    gradient.addColorStop(0.5, `rgba(${colors.secondary}, ${filament.alpha * 1.35 * (0.55 + state.ringAlpha)})`);
    gradient.addColorStop(0.82, `rgba(${colors.primary}, ${filament.alpha * (0.55 + state.ringAlpha)})`);
    gradient.addColorStop(1, `rgba(${colors.primary}, 0)`);

    ctx.beginPath();
    ctx.moveTo(startX, edgeY + sweep * 0.45);
    ctx.bezierCurveTo(
      center.x - 250,
      edgeY - sweep,
      center.x - 150,
      innerY + drift,
      center.x,
      innerY
    );
    ctx.bezierCurveTo(
      center.x + 150,
      innerY - drift,
      center.x + 250,
      edgeY + sweep,
      endX,
      edgeY - sweep * 0.45
    );
    ctx.strokeStyle = gradient;
    ctx.lineWidth = filament.width + state.audio * 0.55;
    ctx.shadowBlur = index % 6 === 0 ? 16 : 6;
    ctx.shadowColor = `rgba(${colors.primary}, 0.42)`;
    ctx.stroke();
  });

  ctx.restore();
  ctx.shadowBlur = 0;
}

function drawOrganicHalo(time, pulse) {
  const colors = getModeColor();
  const baseRadius = 208 * pulse;

  ctx.save();
  ctx.translate(center.x, center.y);
  ctx.globalCompositeOperation = "screen";

  for (let layer = 0; layer < 3; layer += 1) {
    ctx.beginPath();
    for (let step = 0; step <= 180; step += 1) {
      const angle = (step / 180) * Math.PI * 2;
      const ripple =
        Math.sin(angle * (3 + layer) + time * (0.18 + layer * 0.03)) * (8 + layer * 3) +
        Math.cos(angle * 7 - time * 0.14 + layer) * 4;
      const radius = baseRadius + layer * 22 + ripple;
      const x = Math.cos(angle) * radius;
      const y = Math.sin(angle) * radius * 0.88;
      if (step === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.closePath();
    ctx.strokeStyle = `rgba(${colors.primary}, ${0.15 - layer * 0.025})`;
    ctx.lineWidth = 0.8;
    ctx.stroke();
  }

  ctx.restore();
}

function projectPoints(time, pulse) {
  return points.map((point) => {
    const activity = state.audio * 0.9 + (window.HELIX_ORB_MODE === "processing" ? 0.35 : 0);
    const waveX = Math.sin(time * 0.72 + point.y * 0.018 + point.offset) * (5 + activity * 12);
    const waveY = Math.cos(time * 0.58 + point.z * 0.016 + point.offset) * (4 + activity * 10);
    const waveZ = Math.sin(time * 0.64 + point.x * 0.015) * (7 + activity * 14);

    let rotated = rotateY({
      ...point,
      x: point.x + waveX,
      y: point.y + waveY,
      z: point.z + waveZ,
    }, rotation);
    rotated = rotateX(rotated, Math.sin(rotation * 0.42) * 0.24);
    rotated = rotateZ(rotated, Math.cos(rotation * 0.24) * 0.08);

    const perspective = 520 / (520 + rotated.z);
    const nodeBreath = 1 + Math.sin(time * 1.16 + point.offset) * (0.045 + activity * 0.04);

    return {
      x: center.x + rotated.x * perspective * pulse * nodeBreath,
      y: center.y + rotated.y * perspective * pulse * nodeBreath,
      z: rotated.z,
      size: point.size * perspective,
      alpha: Math.max(0.22, perspective),
      glow: point.glow,
      type: point.type,
    };
  });
}

function drawConnections(projected) {
  const colors = getModeColor();

  for (let i = 0; i < projected.length; i += 1) {
    for (let j = i + 1; j < projected.length; j += 1) {
      const dx = projected[i].x - projected[j].x;
      const dy = projected[i].y - projected[j].y;
      const dist = Math.sqrt(dx * dx + dy * dy);

      if (dist < 78) {
        const zBoost = (projected[i].alpha + projected[j].alpha) / 2;
        const alpha = state.lineAlpha * (1 - dist / 78) * zBoost;

        ctx.beginPath();
        ctx.moveTo(projected[i].x, projected[i].y);
        ctx.lineTo(projected[j].x, projected[j].y);
        ctx.strokeStyle = `rgba(${colors.secondary}, ${alpha})`;
        ctx.lineWidth = 0.55 + state.audio * 0.85;
        ctx.stroke();
      }
    }
  }
}

function drawNodes(projected, time) {
  const colors = getModeColor();

  projected.forEach((point) => {
    const flicker = 0.76 + Math.sin(time * 2.3 + point.glow * 10) * 0.34;
    const isHub = point.type === "hub";

    const pointSize = isHub
      ? Math.max(2.4, point.size * (3.4 + state.audio * 2.4))
      : Math.max(1.2, point.size * (1.9 + state.audio * 1.6));

    ctx.beginPath();
    ctx.arc(point.x, point.y, pointSize, 0, Math.PI * 2);

    ctx.fillStyle = isHub
      ? `rgba(${colors.core}, ${point.alpha})`
      : `rgba(205, 250, 255, ${point.alpha * 0.9})`;

    ctx.shadowBlur = isHub
      ? 18 + state.pointGlow * 18 + state.audio * 26
      : 7 + state.pointGlow * 13 * flicker + state.audio * 18;

    ctx.shadowColor = isHub
      ? `rgba(${colors.primary}, 0.95)`
      : `rgba(${colors.secondary}, 0.8)`;

    ctx.fill();
  });

  ctx.shadowBlur = 0;
}

function drawCore(time) {
  const colors = getModeColor();

  const corePulse =
    1 +
    Math.sin(time * 3) * 0.12 +
    state.audio * 0.55 +
    (window.HELIX_ORB_MODE === "speaking" ? Math.sin(time * 10) * 0.12 : 0);

  const coreGradient = ctx.createRadialGradient(
    center.x,
    center.y,
    0,
    center.x,
    center.y,
    50 * corePulse
  );

  coreGradient.addColorStop(0, `rgba(${colors.core}, ${0.94})`);
  coreGradient.addColorStop(0.25, `rgba(${colors.primary}, ${0.62})`);
  coreGradient.addColorStop(1, "rgba(0, 0, 0, 0)");

  ctx.beginPath();
  ctx.arc(center.x, center.y, 54 * corePulse, 0, Math.PI * 2);
  ctx.fillStyle = coreGradient;
  ctx.fill();

  ctx.beginPath();
  ctx.arc(center.x, center.y, 11 * corePulse, 0, Math.PI * 2);
  ctx.fillStyle = `rgba(${colors.core}, ${0.88 + state.coreGlow * 0.1})`;
  ctx.shadowBlur = 34 + state.coreGlow * 36 + state.audio * 52;
  ctx.shadowColor = `rgba(${colors.primary}, 0.95)`;
  ctx.fill();

  ctx.shadowBlur = 0;
}

function drawStatusGlyphs(time, pulse) {
  const colors = getModeColor();

  const radius = 356 * pulse;
  const labels = ["CORE", "VOICE", "MEM", "SYS"];

  ctx.save();
  ctx.translate(center.x, center.y);
  ctx.font = "12px Consolas, monospace";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillStyle = `rgba(${colors.primary}, ${0.42 * state.ringAlpha})`;

  labels.forEach((label, index) => {
    const angle = time * 0.04 + index * (Math.PI / 2);
    const x = Math.cos(angle) * radius;
    const y = Math.sin(angle) * radius;

    ctx.fillText(label, x, y);
  });

  ctx.restore();
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  updateState();

  const time = Date.now() * 0.003;

  const idleBreathing = Math.sin(time * 1.3) * 0.035;
  const speakWave =
    window.HELIX_ORB_MODE === "speaking"
      ? Math.sin(time * 8.5) * 0.055
      : 0;

  const audioPulse = state.audio * 0.24;

  const pulse = state.radiusPulse + idleBreathing + speakWave + audioPulse;

  rotation += state.speed;

  drawFlowFilaments(time, pulse);
  drawOrganicHalo(time, pulse);
  drawOrbitParticles(time, pulse * 0.72);

  const projected = projectPoints(time, pulse);

  drawConnections(projected);
  drawNodes(projected, time);
  drawCore(time);

  requestAnimationFrame(draw);
}

draw();
