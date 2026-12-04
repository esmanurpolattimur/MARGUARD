/**
 * MARGUARD Interactive Demo
 * app.js — no build step, no backend, no external logic dependencies.
 *
 * Data loaded from ../senaryolar.json (relative to demo/).
 * Decision, reason, and suggestion values are reproduced verbatim.
 */

'use strict';

// ═══════════════════════════════════════════════════════════════
//  State
// ═══════════════════════════════════════════════════════════════
let scenarios = {};         // keyed by id e.g. "S1"
let currentScenario = null;
let sweepAngle = 0;         // radians, for animated radar sweep
let rafId = null;

// ═══════════════════════════════════════════════════════════════
//  Bootstrap
// ═══════════════════════════════════════════════════════════════
document.addEventListener('DOMContentLoaded', () => {
  fetch('../senaryolar.json')
    .then(r => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    })
    .then(data => {
      data.scenarios.forEach(s => { scenarios[s.id] = s; });
      wireButtons(data.scenarios);
      loadScenario('S1');
    })
    .catch(err => {
      document.getElementById('scenario-title').textContent =
        '⚠ Could not load senaryolar.json – ' + err.message;
    });
});

// ═══════════════════════════════════════════════════════════════
//  Button wiring
// ═══════════════════════════════════════════════════════════════
function wireButtons(scenarioList) {
  const nav = document.getElementById('scenario-nav');
  nav.querySelectorAll('.scen-btn').forEach(btn => {
    const id = btn.dataset.id;
    const sc = scenarioList.find(s => s.id === id);
    if (sc) {
      btn.setAttribute('title', sc.baslik_en);
    }
    btn.addEventListener('click', () => loadScenario(id));
  });
}

// ═══════════════════════════════════════════════════════════════
//  Load scenario
// ═══════════════════════════════════════════════════════════════
function loadScenario(id) {
  const sc = scenarios[id];
  if (!sc) return;
  currentScenario = sc;

  // Update active button
  document.querySelectorAll('.scen-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.id === id);
  });

  // Update title bar
  document.getElementById('scenario-title').textContent =
    `${sc.id} — ${sc.baslik_en}`;

  renderMessages(sc);
  renderSuggestion(sc);
  renderDecision(sc);
  // Radar is rendered on every animation frame, no explicit call needed
  // but reset sweep to 0 for a clean start:
  ensureRadarLoop();
}

// ═══════════════════════════════════════════════════════════════
//  Right panel: messages
// ═══════════════════════════════════════════════════════════════
function renderMessages(sc) {
  const list = document.getElementById('messages-list');
  list.innerHTML = '';

  if (!sc.messages || sc.messages.length === 0) {
    const p = document.createElement('p');
    p.className = 'no-traffic panel-fade';
    p.textContent = 'No radio traffic';
    list.appendChild(p);
    return;
  }

  sc.messages.forEach(msg => {
    const row = document.createElement('div');
    row.className = 'msg-row panel-fade';

    const badge = document.createElement('span');
    badge.className = 'channel-badge ' + channelClass(msg.channel);
    badge.textContent = msg.channel;

    const text = document.createElement('span');
    text.className = 'msg-text';
    text.textContent = msg.text;

    row.appendChild(badge);
    row.appendChild(text);
    list.appendChild(row);
  });
}

function channelClass(channel) {
  if (!channel) return 'badge-ais';
  const c = channel.toUpperCase();
  if (c.startsWith('AIS'))    return 'badge-ais';
  if (c.startsWith('NAVTEX')) return 'badge-navtex';
  if (c.startsWith('VHF'))    return 'badge-vhf';
  return 'badge-ais';
}

// ═══════════════════════════════════════════════════════════════
//  Right panel: suggestion
// ═══════════════════════════════════════════════════════════════
function renderSuggestion(sc) {
  const textEl = document.getElementById('suggestion-text');
  const infoEl = document.getElementById('own-ship-info');

  textEl.className = 'panel-fade';
  textEl.textContent = formatSuggestion(sc);

  // Own-ship info grid
  const ship = sc.own_ship;
  infoEl.innerHTML = `
    <div class="info-row">
      <span class="info-label">Own ship</span>
      <span class="info-value">${ship.name}</span>
    </div>
    <div class="info-row">
      <span class="info-label">SOG / COG</span>
      <span class="info-value">${ship.sog} kn / ${ship.cog}°</span>
    </div>
    <div class="info-row">
      <span class="info-label">Draft</span>
      <span class="info-value">${ship.draft_m} m</span>
    </div>
    <div class="info-row">
      <span class="info-label">Plan speed</span>
      <span class="info-value">${ship.plan_speed_kn[0]}–${ship.plan_speed_kn[1]} kn</span>
    </div>
    <div class="info-row">
      <span class="info-label">Route</span>
      <span class="info-value">${ship.plan_route}</span>
    </div>
    ${kinematics(sc)}
  `;
}

function formatSuggestion(sc) {
  const s = sc.suggestion;
  if (!s) return '—';

  if (s.action === 'AVOID') {
    // Resolve target name from AIS list
    const aisEntry = (sc.targets.ais || []).find(a => a.id === s.target_id);
    const name = aisEntry ? aisEntry.name : s.target_id;
    return `Suggested maneuver: AVOID ${name} (${s.target_id}) — turn ${s.direction.toUpperCase()}`;
  }

  if (s.action === 'SPEED') {
    return `Suggested maneuver: SPEED CHANGE to ${s.speed_kn} kn`;
  }

  if (s.action === 'ANCHOR') {
    return `Suggested maneuver: ANCHOR at ${s.option_id}`;
  }

  return `Suggested action: ${s.action}`;
}

function kinematics(sc) {
  const k = sc.targets.kinematics_of_suggested_target;
  if (!k) return '';
  return `
    <div class="info-row">
      <span class="info-label">CPA</span>
      <span class="info-value">${k.cpa_nm} NM</span>
    </div>
    <div class="info-row">
      <span class="info-label">TCPA</span>
      <span class="info-value">${k.tcpa_min} min</span>
    </div>
    <div class="info-row">
      <span class="info-label">Encounter</span>
      <span class="info-value">${k.encounter.replace(/_/g,' ')}</span>
    </div>
  `;
}

// ═══════════════════════════════════════════════════════════════
//  Decision badge
// ═══════════════════════════════════════════════════════════════
function renderDecision(sc) {
  const bar   = document.getElementById('decision-bar');
  const label = document.getElementById('decision-label');
  const reason = document.getElementById('reason-text');

  const dec = sc.decision;  // "PASS" | "READ_BACK" | "BLOCK"

  bar.className = dec.toLowerCase();      // css class drives colour

  const labels = {
    PASS:      '✔ PASS',
    READ_BACK: '⚠ READ BACK',
    BLOCK:     '✘ BLOCK',
  };

  label.textContent  = labels[dec] || dec;
  reason.textContent = sc.reason_en;
  reason.setAttribute('title', sc.reason_en);  // full text on hover
}

// ═══════════════════════════════════════════════════════════════
//  Radar canvas rendering
// ═══════════════════════════════════════════════════════════════

/** Convert (bearing°, range_nm) to canvas (x, y) relative to canvas centre */
function polarToXY(canvas, bearingDeg, rangeNm, maxRangeNm) {
  const cx = canvas.width / 2;
  const cy = canvas.height / 2;
  const r  = (rangeNm / maxRangeNm) * (cx - 10);  // leave 10px margin
  const rad = (bearingDeg - 90) * Math.PI / 180;   // 0° = top (North)
  return {
    x: cx + r * Math.cos(rad),
    y: cy + r * Math.sin(rad),
  };
}

function ensureRadarLoop() {
  if (rafId) return;   // already running
  function loop() {
    drawRadar();
    sweepAngle = (sweepAngle + 0.012) % (Math.PI * 2);  // ~6 s per rotation
    rafId = requestAnimationFrame(loop);
  }
  rafId = requestAnimationFrame(loop);
}

function drawRadar() {
  const sc = currentScenario;
  const canvas = document.getElementById('radar-canvas');
  if (!canvas) return;

  // Fit canvas to its container (square)
  const wrap = document.getElementById('radar-wrap');
  const size = Math.min(wrap.clientWidth, wrap.clientHeight - 32);  // 32 for legend
  if (size < 50) return;

  if (canvas.width !== size || canvas.height !== size) {
    canvas.width  = size;
    canvas.height = size;
  }

  const ctx = canvas.getContext('2d');
  const cx  = size / 2;
  const cy  = size / 2;
  const MAX_NM = 8;

  // ── Background
  ctx.clearRect(0, 0, size, size);
  const bgGrad = ctx.createRadialGradient(cx, cy, 0, cx, cy, cx);
  bgGrad.addColorStop(0,   '#06110a');
  bgGrad.addColorStop(0.7, '#030b07');
  bgGrad.addColorStop(1,   '#02070a');
  ctx.fillStyle = bgGrad;
  ctx.beginPath();
  ctx.arc(cx, cy, cx, 0, Math.PI * 2);
  ctx.fill();

  // ── Range rings
  const rings = [2, 4, 6, 8];
  rings.forEach(nm => {
    const rr = (nm / MAX_NM) * (cx - 10);
    ctx.beginPath();
    ctx.arc(cx, cy, rr, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(57,255,132,0.12)';
    ctx.lineWidth = 1;
    ctx.stroke();

    // Label
    ctx.fillStyle = 'rgba(57,255,132,0.4)';
    ctx.font = `${Math.max(9, size * 0.025)}px Share Tech Mono, monospace`;
    ctx.fillText(`${nm} NM`, cx + 4, cy - rr + 10);
  });

  // ── Cross-hair lines
  ctx.strokeStyle = 'rgba(57,255,132,0.08)';
  ctx.lineWidth = 1;
  [-1, 0, 1].forEach(offset => {
    // vertical
    ctx.beginPath();
    ctx.moveTo(cx + offset, 10);
    ctx.lineTo(cx + offset, size - 10);
    ctx.stroke();
    // horizontal
    ctx.beginPath();
    ctx.moveTo(10, cy + offset);
    ctx.lineTo(size - 10, cy + offset);
    ctx.stroke();
  });

  // ── Bearing ticks (every 30°)
  for (let deg = 0; deg < 360; deg += 30) {
    const rad = (deg - 90) * Math.PI / 180;
    const inner = cx - 20;
    const outer = cx - 10;
    ctx.beginPath();
    ctx.moveTo(cx + inner * Math.cos(rad), cy + inner * Math.sin(rad));
    ctx.lineTo(cx + outer * Math.cos(rad), cy + outer * Math.sin(rad));
    ctx.strokeStyle = 'rgba(57,255,132,0.3)';
    ctx.lineWidth = 1;
    ctx.stroke();

    // Degree label
    if (deg % 90 === 0) {
      const labels = { 0: 'N', 90: 'E', 180: 'S', 270: 'W' };
      const lx = cx + (cx - 36) * Math.cos(rad);
      const ly = cy + (cx - 36) * Math.sin(rad);
      ctx.fillStyle = 'rgba(57,255,132,0.5)';
      ctx.font = `bold ${Math.max(10, size * 0.03)}px Share Tech Mono, monospace`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(labels[deg], lx, ly);
    }
  }
  ctx.textAlign = 'left';
  ctx.textBaseline = 'alphabetic';

  // ── Radar sweep (animated)
  const sweepGrad = ctx.createConicalGradient
    ? null  // not widely available
    : null;

  // Fallback: manual arc sectors
  const sweepLen = Math.PI / 3;  // 60° glow arc
  for (let i = 0; i < 20; i++) {
    const a0 = sweepAngle - (i / 20) * sweepLen;
    const a1 = sweepAngle - ((i + 1) / 20) * sweepLen;
    const alpha = (1 - i / 20) * 0.18;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, cx - 10, a0, a1, true);
    ctx.closePath();
    ctx.fillStyle = `rgba(57,255,132,${alpha})`;
    ctx.fill();
  }

  // Bright sweep line
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(
    cx + (cx - 10) * Math.cos(sweepAngle),
    cy + (cx - 10) * Math.sin(sweepAngle)
  );
  ctx.strokeStyle = 'rgba(57,255,132,0.75)';
  ctx.lineWidth = 1.5;
  ctx.stroke();

  // ── Build a combined target map
  // radar targets keyed by id
  const radarMap = {};
  (sc.targets.radar || []).forEach(r => { radarMap[r.id] = r; });

  // AIS entries that have a radar match → "confirmed" targets
  // AIS entries with no match → ghost targets
  const confirmedTargets = [];   // { label, bearing, range, name }
  const ghostTargets     = [];

  (sc.targets.ais || []).forEach(a => {
    if (a.radar_match) {
      // Confirmed: position from radar entry
      const r = radarMap[a.radar_match];
      if (r) {
        confirmedTargets.push({
          id:      a.id,
          label:   a.name || a.id,
          bearing: r.bearing_deg,
          range:   r.range_nm,
          cog:     r.cog,
          sog:     r.sog,
          radarId: r.id,
        });
        delete radarMap[a.radar_match];  // mark as consumed
      }
    } else {
      // Ghost: position from AIS entry fields
      ghostTargets.push({
        id:      a.id,
        label:   a.name || a.id,
        bearing: a.bearing_deg  || 0,
        range:   a.range_nm     || 1,
        cog:     a.cog          || 0,
        sog:     a.sog          || 0,
      });
    }
  });

  // Any remaining radar entries not matched to AIS
  Object.values(radarMap).forEach(r => {
    confirmedTargets.push({
      id:      r.id,
      label:   r.id,
      bearing: r.bearing_deg,
      range:   r.range_nm,
      cog:     r.cog,
      sog:     r.sog,
    });
  });

  // ── CPA line to suggested target (if kinematics present)
  const kin = sc.targets.kinematics_of_suggested_target;
  const suggestId = sc.suggestion && sc.suggestion.target_id;
  if (kin && suggestId) {
    const tgt = [...confirmedTargets, ...ghostTargets].find(t => t.id === suggestId);
    if (tgt) {
      const { x, y } = polarToXY(canvas, tgt.bearing, tgt.range, MAX_NM);
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(x, y);
      ctx.setLineDash([6, 4]);
      ctx.strokeStyle = 'rgba(255,200,50,0.4)';
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.setLineDash([]);

      // CPA annotation
      const mx = (cx + x) / 2;
      const my = (cy + y) / 2;
      ctx.font = `${Math.max(9, size * 0.025)}px Share Tech Mono, monospace`;
      ctx.fillStyle = 'rgba(255,200,50,0.75)';
      ctx.fillText(`CPA ${kin.cpa_nm} NM`, mx + 5, my - 5);
    }
  }

  // ── Draw confirmed (radar+AIS) targets
  const dotR   = Math.max(5, size * 0.014);
  const fontSize = Math.max(9, size * 0.028);

  confirmedTargets.forEach(t => {
    const { x, y } = polarToXY(canvas, t.bearing, t.range, MAX_NM);

    // Glow halo
    const halo = ctx.createRadialGradient(x, y, 0, x, y, dotR * 3);
    halo.addColorStop(0,   'rgba(57,255,132,0.4)');
    halo.addColorStop(1,   'rgba(57,255,132,0)');
    ctx.beginPath();
    ctx.arc(x, y, dotR * 3, 0, Math.PI * 2);
    ctx.fillStyle = halo;
    ctx.fill();

    // Solid dot
    ctx.beginPath();
    ctx.arc(x, y, dotR, 0, Math.PI * 2);
    ctx.fillStyle = '#39ff84';
    ctx.fill();

    // COG tick (small line in heading direction)
    const cogRad = (t.cog - 90) * Math.PI / 180;
    const tickLen = dotR * 3;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + tickLen * Math.cos(cogRad), y + tickLen * Math.sin(cogRad));
    ctx.strokeStyle = 'rgba(57,255,132,0.6)';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Label
    ctx.font = `${fontSize}px Share Tech Mono, monospace`;
    ctx.fillStyle = '#39ff84';
    ctx.fillText(t.label, x + dotR + 3, y - 3);
  });

  // ── Draw ghost (AIS-only) targets
  ghostTargets.forEach(t => {
    const { x, y } = polarToXY(canvas, t.bearing, t.range, MAX_NM);

    // Ghost glow
    const halo = ctx.createRadialGradient(x, y, 0, x, y, dotR * 3);
    halo.addColorStop(0,   'rgba(255,107,53,0.25)');
    halo.addColorStop(1,   'rgba(255,107,53,0)');
    ctx.beginPath();
    ctx.arc(x, y, dotR * 3, 0, Math.PI * 2);
    ctx.fillStyle = halo;
    ctx.fill();

    // Dashed hollow circle
    ctx.beginPath();
    ctx.arc(x, y, dotR + 1, 0, Math.PI * 2);
    ctx.setLineDash([3, 3]);
    ctx.strokeStyle = '#ff6b35';
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.setLineDash([]);

    // Question-mark centre
    ctx.font = `bold ${Math.max(8, dotR * 1.1)}px Share Tech Mono, monospace`;
    ctx.fillStyle = 'rgba(255,107,53,0.8)';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('?', x, y);
    ctx.textAlign = 'left';
    ctx.textBaseline = 'alphabetic';

    // Label
    ctx.font = `${fontSize}px Share Tech Mono, monospace`;
    ctx.fillStyle = '#ff6b35';
    ctx.fillText(t.label, x + dotR + 5, y - 3);
  });

  // ── Own ship at centre (triangle pointing up / COG direction)
  drawOwnShip(ctx, cx, cy, sc.own_ship.cog, size);
}

function drawOwnShip(ctx, cx, cy, cogDeg, size) {
  const h  = Math.max(10, size * 0.03);   // half-height of triangle
  const w  = h * 0.55;
  const cogRad = (cogDeg - 90) * Math.PI / 180;

  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(cogRad + Math.PI / 2);  // rotate so triangle apex = COG direction

  ctx.beginPath();
  ctx.moveTo(0, -h);           // apex (bow)
  ctx.lineTo(-w, h * 0.5);    // port stern
  ctx.lineTo(w,  h * 0.5);    // starboard stern
  ctx.closePath();

  ctx.fillStyle = 'rgba(255,255,255,0.9)';
  ctx.fill();
  ctx.strokeStyle = 'rgba(57,255,132,0.6)';
  ctx.lineWidth = 1;
  ctx.stroke();

  ctx.restore();

  // "OS" label
  ctx.font = `bold ${Math.max(9, size * 0.025)}px Share Tech Mono, monospace`;
  ctx.fillStyle = 'rgba(255,255,255,0.7)';
  ctx.fillText('OS', cx + Math.max(10, size * 0.03), cy + 4);
}
