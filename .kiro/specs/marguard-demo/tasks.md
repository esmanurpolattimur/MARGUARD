# MARGUARD Interactive Demo – Tasks

## T1  Project scaffold
- [x] Create `kiroween/demo/` directory
- [x] Create empty `index.html`, `app.js`, `style.css`

## T2  Write index.html
- [x] HTML5 boilerplate with correct charset and viewport
- [x] Link `style.css` and `app.js` (deferred)
- [x] Top bar: logo + five scenario buttons (#S1–#S5)
- [x] Main two-column layout: `<canvas id="radar">` + right panel
- [x] Right panel: message-feed div + suggestion div
- [x] Bottom bar: decision badge div

## T3  Write style.css
- [x] CSS variables for the colour palette
- [x] Reset, base body styles (dark bg, monospace font)
- [x] Top bar, button active/hover states
- [x] Two-column main layout (flex or grid)
- [x] Radar canvas container (square, centred)
- [x] Right panel scrollable sections
- [x] Message row + channel badge variants
- [x] Suggestion box
- [x] Decision badge variants (PASS / READ_BACK / BLOCK)
- [x] Responsive: stack columns on narrow screens

## T4  Write app.js – data loading
- [x] `fetch('../senaryolar.json')` on DOMContentLoaded
- [x] Store `scenarios` as a module-level map keyed by id
- [x] Wire up S1–S5 buttons to `loadScenario(id)`
- [x] Auto-load S1 on startup

## T5  Write app.js – radar rendering
- [x] `drawRadar(scenario)` function
- [x] Range rings (2/4/6/8 NM), bearing tick marks
- [x] Own-ship triangle at centre
- [x] Plot radar targets (solid dot) from `targets.radar`
- [x] Plot AIS-only targets (hollow dashed) from `targets.ais` where `radar_match` is null
- [x] Label each target
- [x] Radar sweep animation loop
- [x] CPA dashed line to suggested target when kinematics present

## T6  Write app.js – right-panel rendering
- [x] `renderMessages(scenario)` – channel badge + text, or "No radio traffic"
- [x] `renderSuggestion(scenario)` – human-readable suggestion text
- [x] `renderDecision(scenario)` – badge class + reason text

## T7  Integration test (manual checklist)
- [ ] S1 loads: solid dot at bearing 045 / 3 NM, PASS green badge
- [ ] S2 loads: radar-only target, speed suggestion, PASS green badge
- [ ] S3 loads: AIS-only hollow dashed marker, READ_BACK amber badge
- [ ] S4 loads: AIS14 message shown, BLOCK red badge
- [ ] S5 loads: head-on target, READ_BACK amber badge
- [ ] Radar sweep animates continuously across all scenarios
- [ ] No console errors; all paths relative
