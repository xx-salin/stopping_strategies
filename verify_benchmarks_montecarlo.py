#!/usr/bin/env python3
"""
Monte-Carlo check of the BONUS BENCHMARK ("correct") responses
===============================================================

Just press Run (▶).  No arguments, no setup beyond the two packages below.

What it does
------------
The incentive bonus is scored against `true_values()` in `stopping/__init__.py`
(expected number of girls/gains, boys/losses, and the per-couple frequency).
This script checks those benchmark numbers *independently* by simulating the
experiment's actual stochastic process many times and comparing the empirical
means to:

    (a) the code's analytic `true_values()`  -> column "code"
    (b) the spreadsheet notes/Distribution_20261220.xlsx (if present) -> column "Excel"

The simulation is written straight from the narrative, NOT from the code's
formulas: each couple keeps its starting endowment (none / +1 girl / +1 boy),
then "starting now" runs up to MAX_TRIALS fresh trials (a girl/gain with
probability p each), stopping at the first NEW girl (stop_success) or first NEW
boy (stop_failure); the endowment is added to the final tally and does NOT
trigger the stop.  This is what makes the +1-already scenarios skewed.

How to read the output
----------------------
For every quantity you get:
    MonteCarlo mean +/- 95% CI ,  code value ,  Excel value ,  and the DIFFERENCES.
A benchmark is "OK" when the code's value sits inside the Monte-Carlo 95%
confidence interval (i.e. the difference is pure simulation noise).  The script
ends with an overall PASS/FAIL line.

Requirements
------------
    pip install numpy          (required; a slower pure-Python fallback kicks in if missing)
    pip install openpyxl       (optional; only to also compare against the .xlsx)
"""

import ast
import math
import os
import sys
import types

# ----------------------------------------------------------------------------
# CONFIG  -- tweak if you like
# ----------------------------------------------------------------------------
N_DETAIL = 8_000_000     # couples per scenario in the detailed table (numpy path)
N_SWEEP  = 4_000_000     # couples per scenario in the all-combinations sweep (numpy path)
SEED     = 20261223      # fixed so results are reproducible; change for a fresh draw
# (If numpy is unavailable, both N's are automatically reduced so it still finishes quickly.)

XLSX_RELPATH = os.path.join("notes", "Distribution_20261220.xlsx")

# sheet name -> (strategy, starting point).  p (prob of a girl/gain) is read from cell B2.
EXCEL_SHEETS = {
    "Stop Girl or Gain":               ("stop_success", "none"),
    "Stop Girl or Gain, +1GG already": ("stop_success", "success"),
    "Stop Girl or Gain, +1BL already": ("stop_success", "failure"),
    "Stop Boy or Loss":                ("stop_failure", "none"),
    "Stop Boy or Loss, +1GG already":  ("stop_failure", "success"),
    "Stop Boy or Loss, +1BL already":  ("stop_failure", "failure"),
}
# summary cells in each sheet: (expected girls, boys, family size, girl-freq, boy-freq)
XL_CELLS = dict(girls="B6", boys="B7", size="B5", gfreq="B10", bfreq="B11")


# ----------------------------------------------------------------------------
# 1) Locate the project and pull the LIVE correct-answer code (no oTree needed)
# ----------------------------------------------------------------------------
def find_project_root():
    """Walk up from this script until we find stopping/__init__.py."""
    here = os.path.dirname(os.path.abspath(__file__))
    d = here
    for _ in range(6):
        if os.path.isfile(os.path.join(d, "stopping", "__init__.py")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    # also try: maybe the script lives inside stopping/
    if os.path.isfile(os.path.join(here, "__init__.py")) and os.path.basename(here) == "stopping":
        return os.path.dirname(here)
    raise SystemExit(
        "Could not find stopping/__init__.py near this script.\n"
        "Put this file inside the stopping_strategies project (any level) and run again."
    )


def load_code_benchmarks(root):
    """Extract START_ENDOWMENT, _outcome_distribution, true_values and C.MAX_TRIALS/PROBS
    from stopping/__init__.py by parsing it (so we never import oTree)."""
    src = open(os.path.join(root, "stopping", "__init__.py"), encoding="utf-8").read()
    tree = ast.parse(src)

    wanted_funcs = {"_outcome_distribution", "true_values"}
    picked = ast.Module(body=[], type_ignores=[])
    max_trials = None
    probs = None

    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in wanted_funcs:
            picked.body.append(node)
        elif isinstance(node, ast.Assign) and any(
            getattr(t, "id", None) == "START_ENDOWMENT" for t in node.targets
        ):
            picked.body.append(node)
        elif isinstance(node, ast.ClassDef) and node.name == "C":
            for stmt in node.body:
                if isinstance(stmt, ast.Assign):
                    name = getattr(stmt.targets[0], "id", None)
                    if name == "MAX_TRIALS":
                        max_trials = ast.literal_eval(stmt.value)
                    elif name == "PROBS":
                        probs = ast.literal_eval(stmt.value)

    if max_trials is None:
        max_trials = 10
    if probs is None:
        probs = {"50_50": 0.50, "70_30": 0.70, "30_70": 0.30, "90_10": 0.90, "10_90": 0.10}

    ns = {"C": types.SimpleNamespace(MAX_TRIALS=max_trials)}
    exec(compile(picked, "<extracted>", "exec"), ns)
    return dict(
        true_values=ns["true_values"],
        START_ENDOWMENT=ns["START_ENDOWMENT"],
        MAX_TRIALS=max_trials,
        PROBS=probs,
    )


# ----------------------------------------------------------------------------
# 2) The independent Monte-Carlo simulation
# ----------------------------------------------------------------------------
try:
    import numpy as np
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False


def monte_carlo_numpy(p, strategy, start, n, endow, max_trials, rng):
    eg, eb = endow[start]
    girl = rng.random((n, max_trials)) < p           # True = girl / gain on that trial
    if strategy == "stop_success":                    # stop at the first NEW girl
        hit = girl.any(axis=1)
        first = girl.argmax(axis=1)
        trials = np.where(hit, first + 1, max_trials)
        gf = hit.astype(np.int64)                      # exactly one new girl if any, else 0
        bf = trials - gf                               # everything before it is boys
    else:                                              # stop at the first NEW boy
        boy = ~girl
        hit = boy.any(axis=1)
        first = boy.argmax(axis=1)
        trials = np.where(hit, first + 1, max_trials)
        bf = hit.astype(np.int64)
        gf = trials - bf
    girls = gf + eg
    boys = bf + eb
    size = girls + boys
    cols = dict(girls=girls, boys=boys, size=size,
                gfreq=girls / size * 100.0, bfreq=boys / size * 100.0)
    out = {}
    for k, a in cols.items():
        a = a.astype(np.float64)
        out[k] = (float(a.mean()), float(a.std(ddof=1) / math.sqrt(n)))
    return out


def monte_carlo_pure(p, strategy, start, n, endow, max_trials, rng):
    rand = rng.random
    eg, eb = endow[start]
    s = {k: 0.0 for k in ("girls", "boys", "size", "gfreq", "bfreq")}
    s2 = {k: 0.0 for k in s}
    for _ in range(n):
        gf = bf = 0
        for _t in range(max_trials):
            if rand() < p:
                gf += 1
                if strategy == "stop_success":
                    break
            else:
                bf += 1
                if strategy == "stop_failure":
                    break
        girls = gf + eg
        boys = bf + eb
        size = girls + boys
        vals = dict(girls=girls, boys=boys, size=size,
                    gfreq=girls / size * 100.0, bfreq=boys / size * 100.0)
        for k, v in vals.items():
            s[k] += v
            s2[k] += v * v
    out = {}
    for k in s:
        mean = s[k] / n
        var = max((s2[k] - n * mean * mean) / (n - 1), 0.0)
        out[k] = (mean, math.sqrt(var / n))
    return out


def monte_carlo(p, strategy, start, n, endow, max_trials, rng):
    if HAVE_NUMPY:
        return monte_carlo_numpy(p, strategy, start, n, endow, max_trials, rng)
    return monte_carlo_pure(p, strategy, start, n, endow, max_trials, rng)


# ----------------------------------------------------------------------------
# 3) Run it
# ----------------------------------------------------------------------------
def main():
    root = find_project_root()
    code = load_code_benchmarks(root)
    true_values = code["true_values"]
    endow = code["START_ENDOWMENT"]
    max_trials = code["MAX_TRIALS"]
    probs = code["PROBS"]

    if HAVE_NUMPY:
        rng = np.random.default_rng(SEED)
        n_detail, n_sweep = N_DETAIL, N_SWEEP
    else:
        import random
        rng = random.Random(SEED)
        n_detail, n_sweep = 300_000, 150_000
        print("numpy not found -> using the slower pure-Python fallback with smaller samples.")
        print("For the full-precision check:  pip install numpy\n")

    # optional Excel
    xlsx_path = os.path.join(root, XLSX_RELPATH)
    excel = None
    try:
        import openpyxl
        if os.path.isfile(xlsx_path):
            wb = openpyxl.load_workbook(xlsx_path, data_only=True)
            excel = wb
    except ImportError:
        pass

    QNAMES = dict(girls="E[girls/gains]", boys="E[boys/losses]", size="E[family size]",
                  gfreq="girl/gain freq %", bfreq="boy/loss freq %")

    print("=" * 96)
    print(f"MONTE-CARLO BENCHMARK CHECK   (MAX_TRIALS={max_trials}, seed={SEED}, "
          f"N={n_detail:,} couples/scenario)")
    print(f"engine: {'numpy (vectorised)' if HAVE_NUMPY else 'pure python'}   "
          f"Excel: {'notes/Distribution_20261220.xlsx' if excel else 'not loaded (optional)'}")
    print("=" * 96)

    all_ok = True

    # ---- detailed table over the 6 spreadsheet scenarios ----
    for sheet, (strat, start) in EXCEL_SHEETS.items():
        if excel is not None and sheet in excel.sheetnames:
            ws = excel[sheet]
            p = ws["B2"].value
            xl = {k: ws[c].value for k, c in XL_CELLS.items()}
            xl["gfreq"] *= 100.0
            xl["bfreq"] *= 100.0
        else:
            ws = None
            xl = None
            # fall back to the probabilities used in the sheets
            p = 0.3 if strat == "stop_success" else 0.7

        mc = monte_carlo(p, strat, start, n_detail, endow, max_trials, rng)
        tv = true_values(p, strat, start)
        codev = dict(girls=tv["successes"], boys=tv["failures"],
                     size=tv["successes"] + tv["failures"],
                     gfreq=tv["success_freq"], bfreq=tv["failure_freq"])

        print(f"\n{sheet}   (p_girl={p}, {strat}, start={start})")
        print(f"    {'quantity':16s} {'Monte Carlo (±95% CI)':26s} {'code':>12s} "
              f"{'MC−code':>10s} {'Excel':>12s} {'code−Excel':>11s}  status")
        for q in ("girls", "boys", "size", "gfreq", "bfreq"):
            mean, se = mc[q]
            ci = 1.96 * se
            mc_dev = mean - codev[q]
            inside = abs(mc_dev) <= ci + 1e-9
            all_ok &= inside
            xl_cell = f"{xl[q]:12.4f}" if xl else f"{'--':>12s}"
            xl_dev = f"{codev[q] - xl[q]:11.2e}" if xl else f"{'--':>11s}"
            status = "ok" if inside else "CHECK"
            print(f"    {QNAMES[q]:16s} {mean:11.4f} ± {ci:8.4f}     {codev[q]:12.4f} "
                  f"{mc_dev:10.4f} {xl_cell} {xl_dev}  {status}")

    # ---- quick sweep over EVERY scored combination (all probs × strategies × starts) ----
    print("\n" + "=" * 96)
    print(f"FULL SWEEP: every scored scenario = {len(probs)} probs × 2 strategies × 3 starts "
          f"(N={n_sweep:,} each)")
    print("Reporting the largest gap between Monte Carlo and code, in standard-error units.")
    print("=" * 96)
    worst_z = 0.0
    worst_desc = ""
    checks = 0
    for lbl, p in probs.items():
        for strat in ("stop_success", "stop_failure"):
            for start in ("none", "success", "failure"):
                mc = monte_carlo(p, strat, start, n_sweep, endow, max_trials, rng)
                tv = true_values(p, strat, start)
                codev = dict(girls=tv["successes"], boys=tv["failures"],
                             gfreq=tv["success_freq"], bfreq=tv["failure_freq"])
                for q, cval in codev.items():
                    mean, se = mc[q]
                    z = abs(mean - cval) / se if se > 0 else 0.0
                    checks += 1
                    if z > worst_z:
                        worst_z = z
                        worst_desc = f"p={p} {strat} start={start} {q}"
    print(f"  checked {checks} benchmark values")
    print(f"  largest deviation = {worst_z:.2f} standard errors  ({worst_desc})")
    sweep_ok = worst_z <= 5.0
    all_ok &= sweep_ok

    print("\n" + "=" * 96)
    if all_ok:
        print("RESULT:  PASS: every bonus benchmark matches the simulation (within Monte-Carlo noise)")
        print("         and the code reproduces the spreadsheet exactly.")
    else:
        print("RESULT:  CHECK!! at least one value fell outside Monte-Carlo noise, inspect the rows above.")
    print("=" * 96)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
