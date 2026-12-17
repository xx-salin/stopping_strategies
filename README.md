# Stopping strategies — belief formation (oTree)

An oTree 5 experiment on how people form beliefs about the **final outcome distribution** of a
path-dependent *stopping strategy*, starting from different reference points. Built to recycle the
frameworks of the `CS1_f_otree` inheritance study (welcome/consent, reCAPTCHA bot screening, optical-illusion
and complicated-word AI checks, keystroke logging, Prolific completion).

Everything is in the single app `stopping/` (oTree "no-models.py" format: models + pages in
`stopping/__init__.py`).

---

## Design

### Between-subject: 40 cells = 2 × 5 × 2 × 2
Assigned round-robin in `creating_session` so a block of 40 participants fills every cell once.

| Dimension | Values | Field(s) |
|---|---|---|
| **Framing** | `family` (family planning) · `betting` (win/lose $1 bet) | `frame` |
| **Probabilities** p/q (p = success) | `50_50 70_30 30_70 90_10 10_90` | `prob_label`, `prob_success` |
| **Incentivization** | incentivized · nothing | `incentivized` |
| **Nudge** | detailed worked example · brief "e.g." only | `nudge` |

Also randomized **per participant, fixed across rounds** (not part of the 40 cells):

| Thing | Values | Field |
|---|---|---|
| Block order of the question groups | `counts_first` · `freq_first` | `block_order` |
| Order of 1.1 / 1.2 within the count block | `successes_first` · `failures_first` | `counts_order` |
| Which frequency is asked (2a vs 2b) | `success` · `failure` | `freq_asked` |

#### Participant number → between-subject cell
`creating_session` assigns `cells[(P − 1) mod 40]`, where `P` is the participant's number
(`id_in_subsession`). **Only the four between-subject dimensions are fixed by participant number** — the
round order and the per-participant question order (above) are drawn randomly for each participant.
Framing varies fastest (every adjacent pair), then probability, then incentivization, then nudge.

| P# | Framing | p/q (success:failure) | Incentivized | Nudge | | P# | Framing | p/q (success:failure) | Incentivized | Nudge |
|---:|---------|:---------------------:|:------------:|:-----:|---|---:|---------|:---------------------:|:------------:|:-----:|
|  1 | family  | 50 / 50 | yes | yes | | 21 | family  | 50 / 50 | yes | no  |
|  2 | betting | 50 / 50 | yes | yes | | 22 | betting | 50 / 50 | yes | no  |
|  3 | family  | 70 / 30 | yes | yes | | 23 | family  | 70 / 30 | yes | no  |
|  4 | betting | 70 / 30 | yes | yes | | 24 | betting | 70 / 30 | yes | no  |
|  5 | family  | 30 / 70 | yes | yes | | 25 | family  | 30 / 70 | yes | no  |
|  6 | betting | 30 / 70 | yes | yes | | 26 | betting | 30 / 70 | yes | no  |
|  7 | family  | 90 / 10 | yes | yes | | 27 | family  | 90 / 10 | yes | no  |
|  8 | betting | 90 / 10 | yes | yes | | 28 | betting | 90 / 10 | yes | no  |
|  9 | family  | 10 / 90 | yes | yes | | 29 | family  | 10 / 90 | yes | no  |
| 10 | betting | 10 / 90 | yes | yes | | 30 | betting | 10 / 90 | yes | no  |
| 11 | family  | 50 / 50 | no  | yes | | 31 | family  | 50 / 50 | no  | no  |
| 12 | betting | 50 / 50 | no  | yes | | 32 | betting | 50 / 50 | no  | no  |
| 13 | family  | 70 / 30 | no  | yes | | 33 | family  | 70 / 30 | no  | no  |
| 14 | betting | 70 / 30 | no  | yes | | 34 | betting | 70 / 30 | no  | no  |
| 15 | family  | 30 / 70 | no  | yes | | 35 | family  | 30 / 70 | no  | no  |
| 16 | betting | 30 / 70 | no  | yes | | 36 | betting | 30 / 70 | no  | no  |
| 17 | family  | 90 / 10 | no  | yes | | 37 | family  | 90 / 10 | no  | no  |
| 18 | betting | 90 / 10 | no  | yes | | 38 | betting | 90 / 10 | no  | no  |
| 19 | family  | 10 / 90 | no  | yes | | 39 | family  | 10 / 90 | no  | no  |
| 20 | betting | 10 / 90 | no  | yes | | 40 | betting | 10 / 90 | no  | no  |

Participants 41+ repeat the cycle (P41 = P1, …). Keep the participant count a multiple of **40** for balance.

### Within-subject: 6 rounds = 3 starting points × 2 strategies
`NUM_ROUNDS = 6`. Round order is randomized per participant: **starting-point blocks first, then the two
strategies within each block** (see `_random_round_plan`).

- Starting point (`start_point`): `none` · `success` (one girl / one win already) · `failure` (one boy / one
  loss already). The endowment only shifts the reference point — there are still at most `MAX_TRIALS = 10`
  *additional* trials.
- Strategy (`strategy`): `stop_success` (stop at first girl/win) · `stop_failure` (stop at first boy/loss).

### Each round (`Round` page)
A **binomial-branch box** (inline SVG: p% → success, q% → failure, plus the verbal explanation, the starting
point, the strategy, and the "at most 10 (more)" sentence) followed by three belief questions in the
participant's fixed order:

- **1.1 / 1.2** — average number of successes / failures per agent → slider **0.0–10.0** (one decimal).
- **2a or 2b** — average *frequency* of successes or failures per agent → slider **0%–100%** (whole %).

Sliders have **no default position**: the handle is hidden and the field stays empty until the participant
clicks the track (`_static/js/slider.js`). Tab/window switches are logged per round
(`round_focus_events`, `round_blur_count`, `round_time_ms`).

The correct answers are stored every round (`true_successes`, `true_failures`, `true_freq`) — see the math
below.

### After the 6 rounds (shown in round 6)
1. **StrategyPreference** — the box of a randomly chosen starting point (`pref_box_start`, recorded), no
   strategy; choose a strategy (`pref_strategy`) and whether to play at all (`pref_play`), each with a
   **≥ 50-character "Why?"** (`pref_strategy_why`, `pref_play_why`) under a **keystroke logger**
   (`keylog_timing_tuples`, `pref_paste_count`) and tab/focus tracking (`pref_focus_events`).
2. **Numeracy** — three Berlin-Numeracy-Test items (choir 25 %, five-sided die 30, loaded die 20); scored in
   `num_score`.
3. **Demographics** — gender, age, self-assessed statistics skill (1–7).
4. **Feedback** (optional) → **Results** (draws the incentive) → **LinkToProlific**.

### Page flow (`page_sequence`)
A participant sees the long intro block once, then the 6 belief rounds, then the wrap-up block once —
**17 pages** total (18 if they take the Leave dead-end).

```
┌─ Round 1 (first pass through the app) ─────────────────────────────┐
│  Welcome            consent, Prolific ID, AI-use warning           │
│    └─(if "Leave")→  LeavePage   dead end: withheld consent         │
│  BotScreening       reCAPTCHA                                       │
│  Attn_Lines         optical-illusion check                         │
│  Attn_Cafewall      optical-illusion check                         │
│  Attn_Can           colour check (needs vision)                    │
│  Attn_Words         type complicated words (keystroke-logged)      │
│  Instructions       explains task, box, sliders, (bonus if any)    │
│  Round  ◄── round 1 belief elicitation                             │
├─ Rounds 2–5 ───────────────────────────────────────────────────────┤
│  Round              just this page (rounds 2, 3, 4, 5)             │
├─ Round 6 ──────────────────────────────────────────────────────────┤
│  Round  ◄── round 6 belief elicitation                             │
│  StrategyPreference strategy choice + play/not + two "Why?" boxes  │
│  Numeracy           3 Berlin-numeracy items                        │
│  Demographics       gender, age, self-rated stats skill            │
│  Feedback           optional open feedback                         │
│  Results            draws the incentive (if incentivized)          │
│  LinkToProlific     completion link (+ bonus outcome)              │
└────────────────────────────────────────────────────────────────────┘
```
Pages gate on `round_number` via `is_displayed`: the intro block shows only in round 1, the wrap-up block
only in round 6; `Round` shows every round.

---

## Correct-response mathematics & incentive

`true_values(p, strategy, start)` in `stopping/__init__.py` reproduces `Distribution_20261203.xlsx`,
generalized to the starting endowment, in closed form:

- **Counts** `E[successes]`, `E[failures]` = expected final tallies (incl. the endowment).
- **Frequency** = the **average of each agent's own ratio** `E[G/(G+B)]` (matching the spreadsheet's
  `MMULT(prob, proportion)` and the worked example), **not** the ratio of expectations.

This was cross-checked against the spreadsheet's cached values (e.g. stop-at-success, p = 0.3, no endowment →
E[successes] = 0.97175, E[failures] = 2.26742, success-frequency = 51.380 %).

**Incentive** (`_draw_incentive`, incentivized participants only): one random round × one random quantity
(successes / failures / freq). Paid `belief_bonus` (default 1 point = $1) if the guess is within **±0.3** of a
count or **±5 percentage points** of a frequency. Stored in `inc_round`, `inc_quantity`, `inc_true`,
`inc_guess`, `inc_correct`, `inc_bonus`; `player.payoff` is set to the bonus.

---

## AI detection

Several mechanisms flag AI / automated or low-effort responding. All variables below are on `Player` in
`stopping/__init__.py` unless noted.

### Keystroke logger (the free-text "Why" answers)
Streams a compact event per edit of each `textarea.keylog` via `liveSend`, and stores, per field, the
keystroke count, the **minimum inter-keystroke gap** (a near-zero gap suggests pasting/automation) and the
total typing time. Paste is not blocked — it is detected and counted.

| Name | File · location | Role |
|---|---|---|
| `keylog_timing_tuples` | `stopping/__init__.py:365` | serialized `(field, count, min_gap_ms, total_ms, pastes)` per field |
| `pref_paste_count` | `stopping/__init__.py:366` | total paste events across the boxes |
| `pref_strategy_why` / `pref_play_why` | `stopping/__init__.py` (Player) | the logged answer texts (min 50 chars) |
| `_append_keylog_event` | `stopping/__init__.py:235` | records each event (gap measured only once `count > 0`, line 260) |
| `_serialize_keylog` | `stopping/__init__.py:216` | builds the tuple string |
| `_get_keylog_state` | `stopping/__init__.py:211` | reads per-field state from `participant.vars` |
| `KEYLOG_TIMING_STATE_KEY = 'keylog_timing'` | `stopping/__init__.py:90` | key in `participant.vars` (also in `PARTICIPANT_FIELDS`, `settings.py`) |
| `StrategyPreference.live_method` | `stopping/__init__.py:843` | receives the `liveSend` events |
| client | `_static/js/keylog.js` | streams `{field, t, type}`, enforces the live char counter |
| template | `stopping/StrategyPreference.html` | `textarea.keylog` (lines 36, 55), `.charcount` (lines 38, 57) |

### Tab / window focus tracker ("record when they leave the tab")
Records when the participant leaves the page (switches tab, minimises, another window) and returns — a proxy
for looking something up elsewhere. The JS fills hidden inputs that submit as ordinary form fields.

| Name | File · location | Role |
|---|---|---|
| `round_focus_events` | `stopping/__init__.py:341` | JSON event list, per round |
| `round_blur_count` | `stopping/__init__.py:342` | count of leave events, per round |
| `round_time_ms` | `stopping/__init__.py:343` | time on page, per round |
| `pref_focus_events` | `stopping/__init__.py:364` | event list on the StrategyPreference page |
| form fields | `stopping/__init__.py:754` (Round), `:822` (StrategyPreference) | fields submitted with the form |
| client | `_static/js/focus_tracker.js` | listens to `visibilitychange` / `blur` / `focus` |
| template (Round) | `stopping/Round.html:43–45` | hidden ids `focus_events` / `focus_count` / `page_time_ms`; include line 58 |
| template (Strategy) | `stopping/StrategyPreference.html:61` | hidden id `focus_events`; include line 74 |

### Other AI / attention checks
| Name | File · location | Role |
|---|---|---|
| reCAPTCHA (`recaptcha_verified`, `_verify_recaptcha_token`) | `stopping/__init__.py` · `stopping/BotScreening.html` | bot screening |
| `attn_lines_ok` / `attn_cafewall_ok` / `attn_can_ok` / `checks_passed` | `stopping/__init__.py` | optical-illusion + colour checks (AI typically fails these) |
| `words`, `words_log` | `stopping/__init__.py` · `stopping/Attn_Words.html` | type-the-complicated-words check (keystroke-streamed) |
| `browser_first` | `stopping/__init__.py:291` · `_static/js/device_detection.js` | device/browser fingerprint captured on the Welcome page |

### What lands in the exported data
Columns in the oTree wide export are prefixed `stopping.<round>.player.`. The keystroke-logger columns carry
their value in **round 6** (the StrategyPreference page); the focus columns are filled **every round**.

**Keystroke logger (Round 6 only)**

| Export variable | What it collects |
|---|---|
| `keylog_timing_tuples` | one tuple per Why box: `(field, count, min_gap_ms, total_ms, pastes)` — sub-values below |
| &nbsp;&nbsp;↳ `count` | number of keystroke events logged for that box |
| &nbsp;&nbsp;↳ `min_gap_ms` | smallest gap between two keystrokes (near-0 ⇒ likely paste/automation) |
| &nbsp;&nbsp;↳ `total_ms` | total typing time in that box (first to last keystroke) |
| &nbsp;&nbsp;↳ `pastes` | number of paste events into that box |
| `pref_paste_count` | total paste events across both Why boxes |
| `pref_strategy_why` | the strategy-choice free-text answer (the logged text itself) |
| `pref_play_why` | the play / don't-play free-text answer (the logged text itself) |

Example value: `('pref_play_why', 14, 8.0, 2141.0, 0), ('pref_strategy_why', …)`.

**Tab / window switching (all rounds)**

| Export variable | What it collects |
|---|---|
| `round_focus_events` | per round: timestamped list of `hidden`/`visible`/`blur`/`focus` events (when they left/returned) |
| `round_blur_count` | per round: how many times they left the page (tab switch / minimise) |
| `round_time_ms` | per round: total time spent on that round's page |
| `pref_focus_events` | StrategyPreference page: same event list, for the final strategy page |

---

## Recycled from `CS1_f_otree`
- `_templates/global/Base.html`, `Page.html` (plus experiment-wide CSS added to `Base.html`).
- `_static/js/device_detection.js` (fixed to not require jQuery), illusion images, consent/privacy PDFs.
- reCAPTCHA bot screening + server verification, the optical-illusion / colour / complicated-word checks,
  the compact keystroke-timing logger, and the Prolific completion flow.

### Custom JS
- `slider.js` — click-to-reveal slider, no default position, live value read-out.
- `keylog.js` — streams per-keystroke events (incl. paste detection) via `liveSend` on the "Why" boxes; live
  character counter enforcing the 50-char minimum.
- `focus_tracker.js` — records tab/window blur/visibility events and time on page.

---

## Running it

Developed/run in the conda env `py312` (Python 3.12) with oTree 5.11.4 (see `requirements.txt`):

```bash
conda activate py312
pip install -r requirements.txt
```

```bash
otree devserver
```

Then open http://localhost:8000/ (admin) or the demo session. A full bot run of every page across all 40
cells:

```bash
otree test stopping_strategies
```

**Python 3.12 is required** — oTree 5.11.4's uvicorn/uvloop fail on Python 3.13+ (`There is no current
event loop`). `settings.py` guards against this with a clear error, and `runtime.txt` pins `python-3.12.13`
for the `Procfile`-based (Heroku-style) deploy. Run locally from the `py312` env, not conda `base`.

> **Note on this machine's sqlite setup.** With the default (non-in-memory) sqlite path, oTree's startup
> version check can abort with *"oTree has been updated. Please delete your database"* even right after
> `otree resetdb`, because the DB file's `PRAGMA user_version` stays 0. If you hit that, run with
> `OTREE_CORE_DEV=1` set (bypasses the version gate; the schema `resetdb` built is current). This does not
> affect a normal production deployment.

### Configuration (`settings.py` → `SESSION_CONFIGS`)
- `testing: True` shows the **"Skip for testing"** buttons — **set to `False` for the real study.**
- `prolific_completion_code` — currently the placeholder `'XXXXXXXX'`.
- `belief_bonus` — accuracy bonus (points == USD).
- `num_demo_participants` — keep a multiple of **40** so cells stay balanced.
- For the live reCAPTCHA, set `RECAPTCHA_SITE_KEY` / `RECAPTCHA_SECRET_KEY` in the environment (a public
  test key is the default so the widget renders in development).

Constants to tweak live in `class C` in `stopping/__init__.py` (probabilities, `MAX_TRIALS`,
`SLIDER_MAX_COUNT`, tolerances, numeracy answers, complicated words).

---

## Decisions worth confirming
- **Count slider cap = 10.0** (exactly as specified). With a starting endowment the theoretical *maximum*
  total is 11, but no cell's *expected* value exceeds ~6.9, so the cap never binds for correct answers. Raise
  `C.SLIDER_MAX_COUNT` if you want participants to be able to enter > 10.
- **Berlin numeracy** uses three classic BNT items (choir / five-sided die / loaded die). Swap in
  `stopping/__init__.py` + `Numeracy.html` if you want different ones.
- **Screening placement:** reCAPTCHA + attention/AI checks are up front (round 1) to screen before the task;
  move them in `page_sequence` if you prefer the end (as CS1 had them).
- **Frequency definition** is average-of-ratios (per the notes' example), not ratio-of-expectations.
