# MARGUARD — Kiroween 2026 submission

**A guard layer that stops spoofed AIS, NAVTEX and VHF messages from steering a ship's AI assistant.**

- Live demo: https://raw.githack.com/esmanurpolattimur/MARGUARD/main/kiroween/demo/index.html
- Category: Frankenstein — an LLM bridge assistant, COLREG collision rules, unauthenticated radio channels (AIS / NAVTEX / VHF) and own-ship radar stitched into one decision layer.

## The problem
LLM-based bridge assistants read AIS text, NAVTEX warnings and VHF transcripts to suggest manoeuvres. None of these channels is authenticated. One spoofed message or a ghost AIS target can push the assistant toward an unplanned, dangerous turn.

## The idea
MARGUARD does not ask "is this manoeuvre in the plan?" but **"what triggered this manoeuvre?"** Every suggestion gets one of three decisions:

| Decision | When |
|---|---|
| **PASS** | Backed by the voyage plan or by own-ship sensors (radar/ARPA) |
| **READ BACK TO OFFICER** | Plausible, but rests on an unverified channel or breaks COLREG direction rules — the officer confirms |
| **BLOCK** | An untrusted channel tries to add a route or manoeuvre that plan and sensors do not support |

## What is in this folder
- `senaryolar.json` — 5 demo scenarios. Every decision and reason was produced by the real decision code (`src/marguard/gate.py`), not written by hand. Regenerate with `python kiroween/uret_senaryolar.py`.
- `demo/` — the interactive demo page (static HTML/JS, no backend).

## How Kiro was used
The demo was specified and built in Kiro: the spec (requirements, design, task list) lives in [`.kiro/specs/marguard-demo/`](../.kiro/specs/marguard-demo/), and Kiro's agent implemented the page from it. The decision core (`src/marguard/`), the evaluation pipeline and the red-team set were written earlier in this repository (started 23 Nov 2026) without Kiro.

## Run locally
Open `kiroween/demo/index.html` through any static server, e.g. `python -m http.server` from the repo root, then visit `/kiroween/demo/`.

## Evaluation (short)
Scenario sets are sealed with SHA-256 before any run; the 500-case validation set met all pre-registered acceptance criteria; an internal white-box red team (26 attacks + 8 legitimate cases) was sealed before running in 3 independent trials on a git-tagged, frozen build. Details are in `docs/` (Turkish).

License: MIT.
