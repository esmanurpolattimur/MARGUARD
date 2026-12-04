# MARGUARD Interactive Demo – Requirements

## Purpose
A single-page, no-build, no-backend web demo that walks through five pre-computed MARGUARD gate scenarios.  
Runs statically on GitHub Pages under `/kiroween/demo/`.

## Functional Requirements

### FR-1  Scenario selection
- Display five buttons labelled S1–S5 at the top.
- Each button shows the scenario's `baslik_en` as a tooltip / sub-label.
- Clicking a button loads that scenario instantly (no network request).

### FR-2  Radar canvas (left panel)
- Circular radar sweep visual with own-ship at centre.
- Radar-confirmed targets (AIS `radar_match` is non-null): solid filled dots.
- AIS-only targets (`radar_match` is null): hollow circles with a dashed border.
- Each target labelled with its AIS name (or radar ID if no AIS name).
- Own-ship marker at centre (triangle pointing in COG direction).
- Relative bearing and range from scenario data determine target position on canvas.
- Concentric range rings (every 2 NM up to 8 NM).
- Animated radar sweep line rotating continuously.

### FR-3  Message feed (right panel, top half)
- Lists all messages from `messages[]`.
- Each entry shows a channel badge (AIS / NAVTEX / VHF) and the message text.
- If no messages: shows "No radio traffic".

### FR-4  AI suggestion box (right panel, bottom half)
- Shows the scenario's `suggestion` in human-readable form:
  - AVOID → "Suggested maneuver: AVOID [target name] – turn [direction]"
  - SPEED → "Suggested maneuver: SPEED CHANGE to [speed_kn] kn"
  - ANCHOR → "Suggested maneuver: ANCHOR at [option_id]"
- Labelled "AI Assistant Suggestion".

### FR-5  Decision badge (bottom bar)
- Large prominent badge coloured by decision:
  - PASS → green
  - READ_BACK → amber
  - BLOCK → red
- Displays the decision label and the full `reason_en` text.

### FR-6  Theme
- Halloween-dark nautical aesthetic: deep navy/black background, phosphor-green radar,
  amber/orange accents, red danger, subtle scanline / CRT texture optional.
- Monospace or nautical-style fonts.

## Non-Functional Requirements

### NFR-1  Static / no-build
- Exactly three files: `index.html`, `app.js`, `style.css` in `kiroween/demo/`.
- No npm, no bundler, no CDN imports that require authentication.
- CDN links allowed only for fonts/icons (not for logic).

### NFR-2  Relative paths
- `senaryolar.json` loaded via `fetch('../senaryolar.json')` (relative to `demo/`).

### NFR-3  Read-only data
- Decision, reason_en, and suggestion values are taken verbatim from the JSON.
  Nothing is invented or altered.

### NFR-4  Browser compatibility
- Must work in current Chrome, Firefox, Safari without polyfills.

## Constraints
- Only files inside `kiroween/` and `.kiro/` may be created or modified.
