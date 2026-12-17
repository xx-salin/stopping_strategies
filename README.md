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
```
round 1 only : Welcome → LeavePage → BotScreening → Attn_Lines → Attn_Cafewall
               → Attn_Can → Attn_Words → Instructions
every round  : Round
round 6 only : StrategyPreference → Numeracy → Demographics → Feedback → Results → LinkToProlific
```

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
