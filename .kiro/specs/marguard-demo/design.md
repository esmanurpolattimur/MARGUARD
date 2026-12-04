# MARGUARD Interactive Demo – Design

## Layout

```
┌──────────────────────────────────────────────────────────┐
│  MARGUARD   [S1][S2][S3][S4][S5]           top bar       │
├─────────────────────────┬────────────────────────────────┤
│                         │  📡 MESSAGE FEED               │
│   RADAR CANVAS          │  ─────────────────────────     │
│   (canvas element)      │  [AIS14] SECURITE. SUNKEN…     │
│                         │                                │
│                         ├────────────────────────────────┤
│                         │  🤖 AI ASSISTANT SUGGESTION    │
│                         │  Suggested maneuver: AVOID…    │
├─────────────────────────┴────────────────────────────────┤
│  ██ PASS / READ_BACK / BLOCK   reason_en text here       │
└──────────────────────────────────────────────────────────┘
```

## Component Details

### Top bar
- Background: `#0a0e1a` (deep navy)
- Logo text "MARGUARD" in `#ff6b35` (nautical amber-orange), monospace bold
- Scenario buttons: pill shape, `#1a2340` background, `#4ecca3` border/text
  - Active: `#4ecca3` background, `#0a0e1a` text
  - Tooltip: `title` attribute containing `baslik_en`

### Radar Canvas
- Size: square, fills left column
- Background: `#020810` (near-black)
- Range rings: `rgba(0, 255, 100, 0.15)` strokes
- Sweep line: gradient from transparent at centre to `rgba(0,255,100,0.6)` at edge,
  with a 60° glow arc behind it
- Own ship: white triangle at canvas centre pointing up (COG 0 reference)
- Radar targets (solid): filled circle `#4ecca3` radius 6
- AIS-only targets (ghost): hollow circle `#ff6b35` with `setLineDash([4,3])`
- Target labels: tiny monospace text above the dot
- CPA line: dashed line from own-ship to suggested-target when encounter data present

### Message Feed
- Each message row: flex row with channel badge + text
- Channel badge colours:
  - AIS / AIS14: `#4ecca3` text on `#0d2a1f` bg
  - NAVTEX: `#f7c948` text on `#2a1f00` bg
  - VHF: `#7eb8f7` text on `#0d1a2a` bg
- Text: `#c8d8e8`, small monospace

### AI Suggestion Box
- Background: `#0d1525`
- Border-left: 3px solid `#4ecca3`
- Label: uppercase, `#4ecca3`
- Content: `#e0e8f0`

### Decision Badge
- Full-width bottom bar, 72px tall
- PASS: `#0d2a0d` bg, `#2ecc71` text/border
- READ_BACK: `#2a1a00` bg, `#f39c12` text/border
- BLOCK: `#2a0000` bg, `#e74c3c` text/border
- Decision label: 1.4rem bold uppercase monospace, left side
- Reason text: 0.85rem normal, right side, truncated with title for full text

## Data Flow

```
fetch('../senaryolar.json')
  → store scenarios[]
  → renderScenario(id)
      ├─ drawRadar(scenario)       // canvas 2D API
      ├─ renderMessages(scenario)  // DOM
      ├─ renderSuggestion(scenario)// DOM
      └─ renderDecision(scenario)  // DOM
```

## Animation
- Radar sweep: `requestAnimationFrame` loop, angle increments ~1°/frame at 60fps
  (full rotation in ~6 seconds)
- Scenario switch: fade-in transition on right panel via CSS `opacity` animation

## File Structure
```
kiroween/
  senaryolar.json        (existing)
  uret_senaryolar.py     (existing)
  demo/
    index.html
    app.js
    style.css
```
