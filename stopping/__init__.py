from otree.api import *
import ast
import json
import math
import random
from itertools import product
from urllib.parse import urlencode
from urllib.request import urlopen

doc = """
Stopping strategies: belief formation under path-dependent stopping rules.

Motivation: risk-preference / dynamic-(in)consistency papers assume participants understand the final
outcome distribution without bias. Here we ask whether BELIEFS about that final distribution are distorted
when the process uses a dynamic stopping strategy starting from different reference points.

Each round a participant is shown a one-period binomial branch (success with probability p, failure with
probability q = 1 - p), a starting point (reference point), and a stopping strategy, and states beliefs about
the final distribution across a large population that all follow the strategy:
    1.1  average number of successes (girls / wins)   per agent   -> slider 0.0-10.0
    1.2  average number of failures  (boys / losses)  per agent   -> slider 0.0-10.0
    2    average frequency of successes OR failures   per agent   -> slider 0%-100%
(2 is the average of each agent's own ratio, i.e. E[G/(G+B)]; see Distribution_*.xlsx. Only one of 2a/2b is
asked because 2b = 100% - 2a.)

Between-subject (40 cells = 2 x 5 x 2 x 2):
    framing          : family (family planning) | betting (win/lose £1 bet)
    probabilities p/q: 50/50 | 70/30 | 30/70 | 90/10 | 10/90   (p = prob of success)
    incentivization  : incentivized (one random belief from one random round paid) | none
    nudge            : nudge (detailed worked example shown) | no_nudge (brief "e.g." only)

Within-subject (6 rounds = 3 starting points x 2 strategies):
    starting point : none | success (one girl / one win already) | failure (one boy / one loss already)
    strategy       : stop_success (stop at first girl/win) | stop_failure (stop at first boy/loss)
Round order is randomized per participant: the order of the three starting-point BLOCKS first, then the
order of the two strategies within each block.

Per-participant (fixed across rounds) question order is also randomized: whether the count block (1.1/1.2)
or the frequency question (2) comes first, the order of 1.1 and 1.2 within the count block, and whether the
frequency question elicits successes (2a) or failures (2b).

Outside the 6 rounds: welcome + consent + AI-usage warning, reCAPTCHA bot screening, optical-illusion and
complicated-word AI/attention checks (recycled from the CS1 inheritance study), keystroke logging + tab/focus
tracking on the free-text "Why" questions, a strategy-preference elicitation, a short Berlin-numeracy test,
and basic demographics.
"""


class C(BaseConstants):
    NAME_IN_URL = 'stopping'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 6  # 3 starting points x 2 strategies

    # ---- within-subject dimensions ----
    STARTING_POINTS = ['none', 'success', 'failure']   # reference point: nothing / one success / one failure
    STRATEGIES = ['stop_success', 'stop_failure']       # stop at first success / stop at first failure

    # ---- between-subject dimensions (40 cells) ----
    FRAMES = ['family', 'betting']
    # probability label -> probability of a SUCCESS (girl / win)
    PROBS = {'50_50': 0.50, '70_30': 0.70, '30_70': 0.30, '90_10': 0.90, '10_90': 0.10}
    INCENTIVES = [True, False]      # incentivized vs nothing
    NUDGES = [True, False]          # detailed worked example vs brief

    MAX_TRIALS = 10                 # at most 10 (additional) children / bets, regardless of starting point

    # ---- sliders ----
    # The count sliders run with one decimal; the frequency slider 0..100 (whole %).
    # No endowment: 0.0..SLIDER_MAX_COUNT. With a starting endowment (the agent already has one
    # girl/boy), the count slider for THAT outcome is floored at 1.0 and reaches SLIDER_MAX_COUNT_ENDOWED
    # (1 endowment + up to 10 fresh); the other count slider still runs 0.0..SLIDER_MAX_COUNT.
    SLIDER_MAX_COUNT = 10.0
    SLIDER_MAX_COUNT_ENDOWED = 11.0

    # ---- incentivization tolerances ----
    TOL_COUNT = 0.3        # +/- 0.3 for count beliefs (number of successes / failures)
    TOL_FREQ_PP = 5.0      # +/- 5 percentage points for frequency beliefs

    # ---- free-text "Why" questions ----
    WHY_MIN_CHARS = 50
    KEYLOG_EVENT_CAP = 4000

    # ---- numeracy (Berlin Numeracy Test items) ----
    NUM_CHOIR = 25     # % probability a randomly drawn man is in the choir
    NUM_DICE5 = 30     # odd number on a 5-sided die over 50 throws
    NUM_LOADED = 20    # a 6 on a loaded die over 70 throws

    # ---- attention / AI checks ----
    COMPLICATED_WORDS = ['Schadenfreude', 'Bourgeoisie', 'Worcestershire']
    TESTING_SKIP_TOKEN = 'skipped-for-testing'


RECAPTCHA_VERIFY_URL = 'https://www.google.com/recaptcha/api/siteverify'
KEYLOG_TIMING_STATE_KEY = 'keylog_timing'


# ============================================================================================================
# ------------------------------------------- FRAME VOCABULARY -----------------------------------------------
# ============================================================================================================
def frame_words(frame: str) -> dict:
    """All the frame-dependent wording used in templates, in one place."""
    if frame == 'family':
        w = dict(
            population='couples', agent='couple', agent_cap='Couple',
            success='girl', successes='girls', success_cap='Girl',
            failure='boy', failures='boys', failure_cap='Boy',
            trial='child', trials='children',
            each_trial='each time the couple has a child',
            they_success='they have a girl', they_failure='they have a boy',
            stop_action='stop having children',
            stop_cond_success='they have a girl', stop_cond_failure='they have a boy',
            stop_success_label='Stop once you have a girl',
            stop_failure_label='Stop once you have a boy',
            start_none='The couple has no children yet.',
            start_success='The couple already has one girl.',
            start_failure='The couple already has one boy.',
            describe_tail='determines when a couple stops having more children',
            max_verb='have',
            keep_phrase='having children',
            pref_play_question=('Comparing that strategy to the option of not having children, '
                                'starting from now, which would you choose?'),
            pref_play_yes='Have children', pref_play_no='Do not have children',
        )
    else:  # betting
        w = dict(
            population='players', agent='player', agent_cap='Player',
            success='win', successes='wins', success_cap='Win',
            failure='loss', failures='losses', failure_cap='Loss',
            trial='bet', trials='bets',
            each_trial='each time the player places a bet',
            they_success='they win the bet', they_failure='they lose the bet',
            stop_action='stop placing bets',
            stop_cond_success='they win a bet', stop_cond_failure='they lose a bet',
            stop_success_label='Stop once you win a bet',
            stop_failure_label='Stop once you lose a bet',
            start_none='The player has not placed any bets yet.',
            start_success='The player has already won one bet.',
            start_failure='The player has already lost one bet.',
            describe_tail='determines when a player stops placing more bets',
            max_verb='place',
            keep_phrase='placing bets',
            pref_play_question=('Comparing that strategy to the option of not placing bets, '
                                'starting from now, which would you choose?'),
            pref_play_yes='Place bets', pref_play_no='Do not place bets',
        )
    return w


# ============================================================================================================
# -------------------------------------- CORRECT-RESPONSE MATHEMATICS ----------------------------------------
# ============================================================================================================
# Reproduces Distribution_*.xlsx, generalized to a starting-point endowment. Each trial is a success with
# probability p and a failure with probability q = 1 - p. The process runs up to C.MAX_TRIALS additional
# trials under the stopping rule; the starting point adds a fixed endowment to the tallies.
START_ENDOWMENT = {'none': (0, 0), 'success': (1, 0), 'failure': (0, 1)}  # (successes, failures)


def _outcome_distribution(p: float, strategy: str):
    """List of (probability, successes_from_process, failures_from_process)."""
    q = 1.0 - p
    n = C.MAX_TRIALS
    dist = []
    if strategy == 'stop_success':
        # keep going until the first success, or until n trials are used up
        for k in range(1, n + 1):          # first success at trial k -> 1 success, k-1 failures
            dist.append(((q ** (k - 1)) * p, 1, k - 1))
        dist.append((q ** n, 0, n))        # never a success -> 0 successes, n failures
    else:  # stop_failure
        for k in range(1, n + 1):          # first failure at trial k -> k-1 successes, 1 failure
            dist.append(((p ** (k - 1)) * q, k - 1, 1))
        dist.append((p ** n, n, 0))        # never a failure -> n successes, 0 failures
    return dist


def true_values(p: float, strategy: str, start: str) -> dict:
    """Expected final counts and the average-of-ratios frequencies, including the starting endowment."""
    sg, sb = START_ENDOWMENT[start]
    e_succ = e_fail = e_succ_freq = 0.0
    for prob, ps, pf in _outcome_distribution(p, strategy):
        s, f = ps + sg, pf + sb
        total = s + f  # always >= 1, so no division by zero
        e_succ += prob * s
        e_fail += prob * f
        e_succ_freq += prob * (s / total)
    return dict(
        successes=e_succ,
        failures=e_fail,
        success_freq=100.0 * e_succ_freq,         # as a percentage
        failure_freq=100.0 * (1.0 - e_succ_freq),  # as a percentage
    )


# ============================================================================================================
# ------------------------------------------- SHARED HELPERS -------------------------------------------------
# ============================================================================================================
def _safe_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _verify_recaptcha_token(token, secret):
    payload = urlencode({'secret': secret, 'response': token}).encode('utf-8')
    try:
        with urlopen(RECAPTCHA_VERIFY_URL, data=payload, timeout=8) as response:
            body = response.read(8192).decode('utf-8')
    except Exception:
        return False, 'network'
    try:
        result = json.loads(body)
    except (TypeError, ValueError):
        return False, 'invalid_response'
    if not isinstance(result, dict):
        return False, 'invalid_response'
    if result.get('success'):
        return True, 'ok'
    error_codes = result.get('error-codes') or []
    if 'timeout-or-duplicate' in error_codes:
        return False, 'expired'
    return False, 'invalid'


# ---- compact keystroke-timing logger (recycled from CS1): per field store (min inter-key gap, total time) --
def _get_keylog_state(player):
    state = player.participant.vars.get(KEYLOG_TIMING_STATE_KEY)
    return state if isinstance(state, dict) else {}


def _serialize_keylog(state):
    tuples = []
    for field_name in sorted(state):
        fs = state.get(field_name)
        if not isinstance(fs, dict):
            continue
        first_t = _safe_float(fs.get('first_t'))
        prev_t = _safe_float(fs.get('prev_t'))
        min_gap = _safe_float(fs.get('min_gap'))
        try:
            count = int(fs.get('count', 0))
        except (TypeError, ValueError):
            count = 0
        if count <= 0 or first_t is None or prev_t is None:
            continue
        tuples.append((field_name, count, min_gap, prev_t - first_t, int(fs.get('pastes', 0))))
    return ', '.join(str(item) for item in tuples)


def _append_keylog_event(player, data):
    """data = {'field': str, 't': ms, 'type': inputType}. Paste events (type contains 'paste') are counted."""
    if not isinstance(data, dict):
        return
    field_name = str(data.get('field') or 'unknown')[:64]
    event_t = _safe_float(data.get('t'))
    if event_t is None:
        return
    is_paste = 'paste' in str(data.get('type') or '').lower()

    state = _get_keylog_state(player)
    fs = state.get(field_name)
    if not isinstance(fs, dict):
        fs = {'first_t': event_t, 'prev_t': event_t, 'min_gap': None, 'count': 0, 'pastes': 0}
    try:
        count = int(fs.get('count', 0))
    except (TypeError, ValueError):
        count = 0
    if count >= C.KEYLOG_EVENT_CAP:
        state[field_name] = fs
        player.participant.vars[KEYLOG_TIMING_STATE_KEY] = state
        return

    prev_t = _safe_float(fs.get('prev_t'))
    min_gap = _safe_float(fs.get('min_gap'))
    # Only measure a gap once there is a genuine previous keystroke (count > 0). On a field's very first
    # event prev_t is seeded to this event's own time, so measuring here would pin min_gap to 0 forever.
    if prev_t is not None and count > 0:
        gap = event_t - prev_t
        if gap >= 0:
            min_gap = gap if min_gap is None else min(min_gap, gap)
    if _safe_float(fs.get('first_t')) is None:
        fs['first_t'] = event_t
    fs['prev_t'] = event_t
    fs['min_gap'] = min_gap
    fs['count'] = count + 1
    if is_paste:
        fs['pastes'] = int(fs.get('pastes', 0)) + 1
    state[field_name] = fs
    player.participant.vars[KEYLOG_TIMING_STATE_KEY] = state
    player.keylog_timing_tuples = _serialize_keylog(state)
    player.pref_paste_count = sum(int(v.get('pastes', 0)) for v in state.values() if isinstance(v, dict))


# ============================================================================================================
# ----------------------------------------------- MODELS -----------------------------------------------------
# ============================================================================================================
class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    # ---- welcome / consent / screening (round 1) ----
    prolific_id = models.StringField(blank=True, label='Your Prolific ID')
    browser_first = models.StringField(blank=True)
    isLeaving = models.BooleanField(
        choices=((True, 'leaving'), (False, 'notleaving')), initial=False)
    recaptcha_response = models.LongStringField(blank=True)
    recaptcha_verified = models.BooleanField(initial=False)

    # optical-illusion + colour + complicated-word checks (recycled from CS1)
    lines = models.IntegerField(
        label="Which of the two lines above is longer?",
        choices=[[1, "Blue line"], [2, "Red line"], [3, "None (they are the same)"]],
        widget=widgets.RadioSelectHorizontal())
    cafewall = models.IntegerField(
        label="Are all the gray lines above perfectly straight/horizontal, or slanted/diagonal?",
        choices=[[1, "Straight/Horizontal"], [2, "Slanted/Diagonal"]],
        widget=widgets.RadioSelectHorizontal())
    can = models.StringField(label="What color is the can depicted above?", max_length=10, blank=True)
    words = models.StringField(blank=True)
    words_log = models.StringField(initial='[]')        # per-keystroke event log for the complicated words
    words_corrections = models.IntegerField(initial=0)   # number of deletes while typing the words
    attn_lines_ok = models.IntegerField(initial=0)
    attn_cafewall_ok = models.IntegerField(initial=0)
    attn_can_ok = models.IntegerField(initial=0)
    checks_passed = models.IntegerField(initial=0)       # 1 if the two illusion checks are both correct
    screened_out = models.BooleanField(initial=False)    # True if a mandatory opening check was failed
    screenout_reason = models.StringField(initial='')    # which opening check caused the screen-out

    # ---- between-subject treatment (copied into every round for clean export) ----
    frame = models.StringField()           # family / betting
    prob_label = models.StringField()       # 50_50 / 70_30 / 30_70 / 90_10 / 10_90
    prob_success = models.FloatField()      # probability of a success (girl / win)
    incentivized = models.BooleanField()
    nudge = models.BooleanField()
    # per-participant, fixed-across-rounds question order
    block_order = models.StringField()      # counts_first / freq_first
    counts_order = models.StringField()     # successes_first / failures_first
    freq_asked = models.StringField()       # success / failure (2a vs 2b)

    # ---- within-subject, this round ----
    start_point = models.StringField()      # none / success / failure
    strategy = models.StringField()         # stop_success / stop_failure
    block_index = models.IntegerField()     # 1..3: which starting-point block this round belongs to
    strategy_index = models.IntegerField()  # 1..2: which strategy within the block

    # ---- belief answers, this round (blank until the slider is clicked) ----
    # min/max here are the union across rounds (0..11); the per-round floor (1 with a matching
    # endowment) and ceiling (10 without) are set on the slider and re-checked in Round.error_message.
    belief_successes = models.FloatField(blank=True, min=0, max=C.SLIDER_MAX_COUNT_ENDOWED)   # 1.1
    belief_failures = models.FloatField(blank=True, min=0, max=C.SLIDER_MAX_COUNT_ENDOWED)    # 1.2
    belief_freq = models.IntegerField(blank=True, min=0, max=100)                     # 2a or 2b (percent)
    # correct answers for this round (stored for analysis)
    true_successes = models.FloatField(blank=True)
    true_failures = models.FloatField(blank=True)
    true_freq = models.FloatField(blank=True)   # true frequency (%) of whichever quantity freq_asked names
    # tab / focus tracking for this round's page
    round_focus_events = models.LongStringField(blank=True, initial='')
    round_blur_count = models.IntegerField(initial=0)
    round_time_ms = models.IntegerField(blank=True)

    # ---- incentivization result (set in round 6) ----
    inc_round = models.IntegerField(blank=True)
    inc_quantity = models.StringField(blank=True)   # successes / failures / freq
    inc_true = models.FloatField(blank=True)
    inc_guess = models.FloatField(blank=True)
    inc_correct = models.BooleanField(blank=True)
    inc_bonus = models.CurrencyField(initial=0)

    # ---- strategy preference (round 6) ----
    pref_box_start = models.StringField(blank=True)   # which starting point's box was shown (randomly chosen)
    pref_strategy = models.IntegerField(
        label="Assuming you can choose between the two strategies you were just asked to evaluate, "
              "which would you choose?",
        choices=[[1, 'Strategy 1'], [2, 'Strategy 2']], widget=widgets.RadioSelect())
    pref_strategy_why = models.LongStringField(blank=True, label='Why?')
    pref_play = models.IntegerField(
        label="Comparing that strategy to the option of not continuing, starting from now, "
              "which would you choose?",
        choices=[[1, 'Continue'], [2, 'Do not continue']], widget=widgets.RadioSelect())
    pref_play_why = models.LongStringField(blank=True, label='Why?')
    pref_focus_events = models.LongStringField(blank=True, initial='')
    keylog_timing_tuples = models.LongStringField(initial='')   # (field, count, min_gap_ms, total_ms, pastes)
    pref_paste_count = models.IntegerField(initial=0)

    # ---- Berlin numeracy test (round 6) ----
    num_choir = models.IntegerField(
        blank=True, min=0, max=100,
        label="Out of 1,000 people in a small town, 500 are members of a choir. Out of these 500 members, "
              "100 are men. Out of the 500 inhabitants who are not in the choir, 300 are men. What is the "
              "probability that a randomly drawn man is a member of the choir? Please give a whole number "
              "of percent (0–100).")
    num_dice5 = models.IntegerField(
        blank=True, min=0, max=50,
        label="Imagine we are throwing a five-sided die 50 times. On average, out of these 50 throws, how "
              "many times would this five-sided die show an odd number (1, 3 or 5)?")
    num_loaded = models.IntegerField(
        blank=True, min=0, max=70,
        label="Imagine we are throwing a loaded die (6 sides). The probability that the die shows a 6 is "
              "twice as high as the probability of each of the other numbers. On average, out of 70 throws, "
              "how many times would the die show the number 6?")
    num_score = models.IntegerField(blank=True)

    # ---- demographics (round 6) ----
    Demographics_Sex = models.IntegerField(
        initial=None, verbose_name='What is your gender?', widget=widgets.RadioSelect(),
        choices=[[1, 'Male'], [2, 'Female'], [3, 'Other'], [4, 'Prefer not to say']])
    Demographics_Age = models.IntegerField(label='What is your age?', min=18, max=100)
    stats_skill = models.IntegerField(
        label='How would you rate your own skills in statistics and probability?',
        widget=widgets.RadioSelectHorizontal(),
        choices=[[1, '1 – Very poor'], [2, '2'], [3, '3'], [4, '4 – Average'],
                 [5, '5'], [6, '6'], [7, '7 – Excellent']])

    # ---- feedback (round 6) ----
    OpenFeedback = models.LongStringField(
        blank=True, label='Please describe in short any feedback you might have on this survey.')


# ============================================================================================================
# -------------------------------------------- SESSION SETUP -------------------------------------------------
# ============================================================================================================
def _between_subject_cells():
    """The 40 between-subject cells, framing fastest-varying so a block of 40 covers every cell once."""
    return [
        dict(frame=frame, prob_label=prob_label, prob_success=C.PROBS[prob_label],
             incentivized=incentivized, nudge=nudge)
        for nudge in C.NUDGES
        for incentivized in C.INCENTIVES
        for prob_label in C.PROBS
        for frame in C.FRAMES
    ]


def _random_round_plan():
    """A randomized order of the 6 (starting point, strategy) rounds.
    Starting-point blocks are ordered first, then the two strategies within each block."""
    starts = list(C.STARTING_POINTS)
    random.shuffle(starts)
    plan = []
    for b_idx, start in enumerate(starts, start=1):
        strategies = list(C.STRATEGIES)
        random.shuffle(strategies)
        for s_idx, strat in enumerate(strategies, start=1):
            plan.append([start, strat, b_idx, s_idx])
    return plan


def creating_session(subsession: Subsession):
    cells = _between_subject_cells()
    if subsession.round_number == 1:
        for i, player in enumerate(subsession.get_players()):
            cell = cells[i % len(cells)]
            treatment = dict(cell)
            # per-participant, fixed-across-rounds question order (random, not part of the 40 cells)
            treatment['block_order'] = random.choice(['counts_first', 'freq_first'])
            treatment['counts_order'] = random.choice(['successes_first', 'failures_first'])
            treatment['freq_asked'] = random.choice(['success', 'failure'])
            player.participant.vars['treatment'] = treatment
            player.participant.vars['round_plan'] = _random_round_plan()
            # Initialise so downstream is_displayed gates can read it before any check sets it.
            player.participant.screened_out = False

    # every round: copy the treatment + this round's within-subject assignment onto the player row
    for player in subsession.get_players():
        t = player.participant.vars['treatment']
        plan = player.participant.vars['round_plan']
        start, strat, b_idx, s_idx = plan[subsession.round_number - 1]
        player.frame = t['frame']
        player.prob_label = t['prob_label']
        player.prob_success = t['prob_success']
        player.incentivized = t['incentivized']
        player.nudge = t['nudge']
        player.block_order = t['block_order']
        player.counts_order = t['counts_order']
        player.freq_asked = t['freq_asked']
        player.start_point = start
        player.strategy = strat
        player.block_index = b_idx
        player.strategy_index = s_idx


# ============================================================================================================
# ------------------------------------------- TEMPLATE HELPERS -----------------------------------------------
# ============================================================================================================
def _pct(x):
    """Probability (0..1) as a tidy whole-number percent string."""
    return f'{round(x * 100)}'


def box_context(player: Player, start: str, strategy, show_strategy: bool) -> dict:
    """Everything the binomial-branch box needs, for a given starting point and (optional) strategy."""
    w = frame_words(player.frame)
    p, q = player.prob_success, 1.0 - player.prob_success
    start_sentence = {'none': w['start_none'], 'success': w['start_success'],
                      'failure': w['start_failure']}[start]
    # MAX_TRIALS is always the number of ADDITIONAL trials from now on; the starting endowment (if any)
    # does not count towards it. "more" makes that explicit regardless of starting point.
    max_sentence = (f"Starting now, the {w['agent']} will {w['max_verb']} "
                    f"at most {C.MAX_TRIALS} more {w['trials']}.")
    strategy_sentence = ''
    if show_strategy and strategy:
        stop_cond = w['stop_cond_success'] if strategy == 'stop_success' else w['stop_cond_failure']
        strategy_sentence = (f"Starting now, the {w['agent']} will follow the strategy to "
                             f"{w['stop_action']} as soon as {stop_cond}.")
    verbal = (f"This means that {w['each_trial']}, there is a {_pct(p)}% chance {w['they_success']} "
              f"and a {_pct(q)}% chance {w['they_failure']}.")
    return dict(
        w=w, p_pct=_pct(p), q_pct=_pct(q),
        success_cap=w['success_cap'], failure_cap=w['failure_cap'],
        verbal=verbal, start_sentence=start_sentence,
        strategy_sentence=strategy_sentence, max_sentence=max_sentence,
        show_strategy=show_strategy,
    )


def _count_note():
    return (f"Responses can be any number between 0.0 and {C.SLIDER_MAX_COUNT:.1f}, e.g., 1.5."
            if True else '')


def _count_bounds(player: Player, key: str):
    """(min, max) for a count slider. The slider for the outcome the agent already has (the starting
    endowment) is floored at 1.0 and reaches 11.0; every other count slider runs 0.0..10.0."""
    sg, sb = START_ENDOWMENT[player.start_point]
    endow = sg if key == 'belief_successes' else sb      # 1 if this count matches the round's endowment
    return float(endow), C.SLIDER_MAX_COUNT + endow


# Small note shown directly under each slider. The numeric range is conveyed by the slider's end
# labels (left_label / right_label), not stated in words.
SLIDER_CLICK_NOTE = "Click on the slider to place the marker and select your estimate."


def question_list(player: Player) -> list:
    """The three belief questions, in this participant's fixed order, as dicts the template loops over."""
    w = frame_words(player.frame)
    agents = w['population']
    agent = w['agent']

    def count_q(key, nouns, noun_single):
        cmin, cmax = _count_bounds(player, key)
        prompt = (f"How many {nouns} will an average {agent} end up with? Put differently, what is the "
                  f"average number of {nouns} per {agent} across all {agents} in this population?")
        if player.nudge:
            example = (f"E.g., for two {agents}, where {agent} 1 has one {w['success']} and one "
                       f"{w['failure']}, and {agent} 2 has one {w['success']} and two {w['failures']}, the "
                       f"average number of {w['successes']} is 1.0 (= (1+1)/2) and the average number of "
                       f"{w['failures']} is 1.5 (= (1+2)/2).")
        else:
            example = ""
        return dict(key=key, kind='count', prompt=prompt,
                    note=SLIDER_CLICK_NOTE,
                    example=example, min=cmin, max=cmax, step=0.1, decimals=1, suffix='',
                    left_label=f'{cmin:.1f}', right_label=f'{cmax:.1f}',
                    start_value=f'{(cmin + cmax) / 2:.1f}')

    def freq_q():
        which = w['successes'] if player.freq_asked == 'success' else w['failures']
        key = 'belief_freq'
        prompt = (f"What is the average frequency of {which} per {agent} across all {agents} in this "
                  f"population?")
        if player.nudge:
            example = (f"E.g., for two {agents}, where {agent} 1 has one {w['success']} and one "
                       f"{w['failure']} (50% frequency for both {w['successes']} and {w['failures']}), and "
                       f"{agent} 2 has one {w['success']} and four {w['failures']} (20% frequency for "
                       f"{w['successes']} and 80% frequency for {w['failures']}), the average frequency of "
                       f"{w['successes']} is 35% (= (50%+20%)/2) and the average frequency of {w['failures']} "
                       f"is 65% (= (50%+80%)/2).")
        else:
            example = ""
        return dict(key=key, kind='freq', prompt=prompt,
                    note=SLIDER_CLICK_NOTE,
                    example=example, min=0, max=100, step=1, decimals=0, suffix='%',
                    left_label='0%', right_label='100%', start_value='50')

    successes_q = count_q('belief_successes', w['successes'], w['success'])
    failures_q = count_q('belief_failures', w['failures'], w['failure'])
    count_block = [successes_q, failures_q] if player.counts_order == 'successes_first' \
        else [failures_q, successes_q]
    if player.block_order == 'counts_first':
        return count_block + [freq_q()]
    return [freq_q()] + count_block


def _true_freq_for_asked(player: Player, tv: dict) -> float:
    return tv['success_freq'] if player.freq_asked == 'success' else tv['failure_freq']


# ============================================================================================================
# ------------------------------------------------- PAGES ----------------------------------------------------
# ============================================================================================================
def _screen_out(player: Player, reason: str):
    """Fail a mandatory opening check: record it on the player and set the participant-level flag.
    Every downstream page is gated on ``not player.participant.screened_out``, so the participant
    is routed straight to the ScreenedOut page and out of the rest of the study."""
    player.screened_out = True
    player.screenout_reason = reason
    player.participant.screened_out = True


class Welcome(Page):
    template_name = 'stopping/Welcome.html'
    form_model = 'player'
    form_fields = ['browser_first', 'prolific_id', 'isLeaving']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

    @staticmethod
    def vars_for_template(player: Player):
        return {'testing': player.session.config['testing']}

    @staticmethod
    def error_message(player: Player, value):
        if value.get('isLeaving'):
            return
        prolific_id = (value.get('prolific_id') or '').strip()
        if not prolific_id:
            return {'prolific_id': 'Please enter your Prolific ID. The ID field is currently empty.'}
        if len(prolific_id) != 24:
            return {'prolific_id': (
                'Your Prolific ID does not look correct: it has {} characters, but a Prolific ID is '
                '24 characters long.').format(len(prolific_id))}


class LeavePage(Page):
    template_name = 'stopping/LeavePage.html'

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1 and player.isLeaving


class BotScreening(Page):
    template_name = 'stopping/BotScreening.html'
    form_model = 'player'
    form_fields = ['recaptcha_response']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

    @staticmethod
    def vars_for_template(player: Player):
        return {
            'testing': player.session.config['testing'],
            'recaptcha_site_key': player.session.config.get('recaptcha_site_key', ''),
        }

    @staticmethod
    def error_message(player: Player, values):
        token = (values.get('recaptcha_response') or '').strip()
        if not token:
            player.recaptcha_verified = False
            return 'Please complete the CAPTCHA before continuing.'
        if player.session.config.get('testing') and token == C.TESTING_SKIP_TOKEN:
            player.recaptcha_verified = False
            return
        require = bool(player.session.config.get('recaptcha_enforce_server_verification', True))
        if not require:
            player.recaptcha_verified = True
            return
        secret = str(player.session.config.get('recaptcha_secret_key') or '').strip()
        if not secret:
            if player.session.config.get('testing'):
                player.recaptcha_verified = True
                return
            player.recaptcha_verified = False
            return 'CAPTCHA verification is temporarily unavailable. Please contact the researcher.'
        verified, reason = _verify_recaptcha_token(token, secret)
        if not verified:
            player.recaptcha_verified = False
            if reason == 'expired':
                return 'Your CAPTCHA has expired. Please complete it again.'
            if reason in {'network', 'invalid_response'}:
                return 'CAPTCHA verification service is unavailable right now. Please try again.'
            return 'CAPTCHA verification failed. Please complete the CAPTCHA and try again.'
        player.recaptcha_verified = True

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        player.recaptcha_response = ''


class Attn_Lines(Page):
    template_name = 'stopping/Attn_Lines.html'
    form_model = 'player'
    form_fields = ['lines']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

    @staticmethod
    def vars_for_template(player: Player):
        return {'testing': player.session.config['testing']}

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        player.attn_lines_ok = 1 if player.lines == 1 else 0
        # Mandatory opening check: a wrong answer screens the participant out of the study.
        if player.attn_lines_ok == 0:
            _screen_out(player, 'lines')


class Attn_Cafewall(Page):
    template_name = 'stopping/Attn_Cafewall.html'
    form_model = 'player'
    form_fields = ['cafewall']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1 and not player.participant.screened_out

    @staticmethod
    def vars_for_template(player: Player):
        return {'testing': player.session.config['testing']}

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        player.attn_cafewall_ok = 1 if player.cafewall == 2 else 0
        player.checks_passed = 1 if (player.attn_lines_ok == 1 and player.attn_cafewall_ok == 1) else 0
        # Mandatory opening check: a wrong answer screens the participant out of the study.
        if player.attn_cafewall_ok == 0:
            _screen_out(player, 'cafewall')


class Attn_Can(Page):
    """Record-only colour check, moved to after the strategy choice that follows the last round."""
    template_name = 'stopping/Attn_Can.html'
    form_model = 'player'
    form_fields = ['can']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS and not player.participant.screened_out

    @staticmethod
    def vars_for_template(player: Player):
        return {'testing': player.session.config['testing']}

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        answer = (player.field_maybe_none('can') or '').strip().upper()
        player.attn_can_ok = 1 if answer == 'RED' else 0


class Attn_Words(Page):
    """Complicated-words typing test with a per-keystroke live logger (recycled from CS1)."""
    template_name = 'stopping/Attn_Words.html'
    form_model = 'player'
    form_fields = ['words']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS and not player.participant.screened_out

    @staticmethod
    def vars_for_template(player: Player):
        return {'insertWord': ', '.join(C.COMPLICATED_WORDS),
                'testing': player.session.config['testing']}

    @staticmethod
    def live_method(player: Player, data):
        if not isinstance(data, list) or len(data) < 2:
            return
        try:
            log = ast.literal_eval(player.words_log)
            if not isinstance(log, list):
                log = []
        except (ValueError, SyntaxError):
            log = []
        log.append(data[0])
        player.words_log = str(log)
        if isinstance(data[1], str) and data[1].startswith('delete'):
            player.words_corrections += 1


class ScreenedOut(Page):
    """Terminal page for participants who failed a mandatory opening check (blue-line / slanted-line).
    Shown once, right after the opening checks; every other page is gated off for these participants."""
    template_name = 'stopping/ScreenedOut.html'

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1 and bool(player.participant.screened_out)


class Instructions(Page):
    template_name = 'stopping/Instructions.html'

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1 and not player.participant.screened_out

    @staticmethod
    def vars_for_template(player: Player):
        w = frame_words(player.frame)
        return dict(
            w=w, p_pct=_pct(player.prob_success), q_pct=_pct(1 - player.prob_success),
            testing=player.session.config['testing'],
            incentivized=player.incentivized,
            bonus_amount=f"£{player.session.config['belief_bonus']:.2f}",
            max_trials=C.MAX_TRIALS,
            # a neutral example box (no starting endowment, success-stopping) to orient the participant
            box=box_context(player, 'none', 'stop_success', show_strategy=True),
        )


class Round(Page):
    template_name = 'stopping/Round.html'
    form_model = 'player'
    form_fields = ['belief_successes', 'belief_failures', 'belief_freq',
                   'round_focus_events', 'round_blur_count', 'round_time_ms']

    @staticmethod
    def is_displayed(player: Player):
        return not player.participant.screened_out

    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            w=frame_words(player.frame),
            box=box_context(player, player.start_point, player.strategy, show_strategy=True),
            questions=question_list(player),
            incentivized=player.incentivized,
            testing=player.session.config['testing'],
            progress=f'{player.round_number} / {C.NUM_ROUNDS}',
        )

    @staticmethod
    def js_vars(player: Player):
        return dict(
            slider_max_count=C.SLIDER_MAX_COUNT,
            keys=[q['key'] for q in question_list(player)],
        )

    @staticmethod
    def error_message(player: Player, values):
        errors = {}
        for key in ('belief_successes', 'belief_failures'):
            v = values.get(key)
            if v is None:
                errors[key] = 'Please click the slider to give an answer.'
            else:
                cmin, cmax = _count_bounds(player, key)
                if v < cmin or v > cmax:
                    errors[key] = f'Please give a number between {cmin:.1f} and {cmax:.1f}.'
        if values.get('belief_freq') is None:
            errors['belief_freq'] = 'Please click the slider to give an answer.'
        return errors or None

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        tv = true_values(player.prob_success, player.strategy, player.start_point)
        player.true_successes = tv['successes']
        player.true_failures = tv['failures']
        player.true_freq = _true_freq_for_asked(player, tv)


def _draw_incentive(player: Player):
    """In round 6, pick one random round and one random belief, and score it against the truth."""
    quantity = random.choice(['successes', 'failures', 'freq'])
    rnd = random.randint(1, C.NUM_ROUNDS)
    source = player.in_round(rnd)
    tv = true_values(source.prob_success, source.strategy, source.start_point)
    if quantity == 'successes':
        guess = source.field_maybe_none('belief_successes')
        truth = tv['successes']
        correct = guess is not None and abs(guess - truth) <= C.TOL_COUNT
    elif quantity == 'failures':
        guess = source.field_maybe_none('belief_failures')
        truth = tv['failures']
        correct = guess is not None and abs(guess - truth) <= C.TOL_COUNT
    else:  # freq
        guess = source.field_maybe_none('belief_freq')
        truth = _true_freq_for_asked(source, tv)
        correct = guess is not None and abs(guess - truth) <= C.TOL_FREQ_PP
    player.inc_round = rnd
    player.inc_quantity = quantity
    player.inc_true = float(truth)
    player.inc_guess = float(guess) if guess is not None else None
    player.inc_correct = bool(correct)
    bonus = cu(player.session.config['belief_bonus']) if correct else cu(0)
    player.inc_bonus = bonus
    player.payoff = bonus


class StrategyPreference(Page):
    template_name = 'stopping/StrategyPreference.html'
    form_model = 'player'
    form_fields = ['pref_strategy', 'pref_strategy_why', 'pref_play', 'pref_play_why',
                   'pref_focus_events']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS and not player.participant.screened_out

    @staticmethod
    def vars_for_template(player: Player):
        if not player.field_maybe_none('pref_box_start'):
            player.pref_box_start = random.choice(C.STARTING_POINTS)
        w = frame_words(player.frame)
        return dict(
            w=w,
            box=box_context(player, player.pref_box_start, None, show_strategy=False),
            strategy1_label=w['stop_success_label'],
            strategy2_label=w['stop_failure_label'],
            pref_play_question=w['pref_play_question'],
            pref_play_yes=w['pref_play_yes'], pref_play_no=w['pref_play_no'],
            why_min=C.WHY_MIN_CHARS,
            testing=player.session.config['testing'],
            # betting frame needs explicit stakes before a strategy choice makes sense
            is_betting=(player.frame == 'betting'),
        )

    @staticmethod
    def live_method(player: Player, data):
        _append_keylog_event(player, data)

    @staticmethod
    def error_message(player: Player, values):
        # Fallback only: the client-side guard normally blocks submission (so the entered responses are
        # never lost to a re-render). Return ONE informative string rather than per-field errors, which
        # would otherwise surface as the generic "Please fix the errors." with these hand-written inputs.
        msgs = []
        if values.get('pref_strategy') is None or values.get('pref_play') is None:
            msgs.append('Please select an option for each question.')
        if any(len((values.get(k) or '').strip()) < C.WHY_MIN_CHARS
               for k in ('pref_strategy_why', 'pref_play_why')):
            msgs.append(f'Make sure your responses are both at least {C.WHY_MIN_CHARS} characters long.')
        return ' '.join(msgs) if msgs else None


class Numeracy(Page):
    template_name = 'stopping/Numeracy.html'
    form_model = 'player'
    form_fields = ['num_choir', 'num_dice5', 'num_loaded']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS and not player.participant.screened_out

    @staticmethod
    def vars_for_template(player: Player):
        return {'testing': player.session.config['testing']}

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        score = 0
        if player.field_maybe_none('num_choir') == C.NUM_CHOIR:
            score += 1
        if player.field_maybe_none('num_dice5') == C.NUM_DICE5:
            score += 1
        if player.field_maybe_none('num_loaded') == C.NUM_LOADED:
            score += 1
        player.num_score = score


class Demographics(Page):
    template_name = 'stopping/Demographics.html'
    form_model = 'player'
    form_fields = ['Demographics_Sex', 'Demographics_Age', 'stats_skill']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS and not player.participant.screened_out

    @staticmethod
    def vars_for_template(player: Player):
        return {'testing': player.session.config['testing']}


class Feedback(Page):
    template_name = 'stopping/Feedback.html'
    form_model = 'player'
    form_fields = ['OpenFeedback']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS and not player.participant.screened_out


class Results(Page):
    template_name = 'stopping/Results.html'

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS and not player.participant.screened_out

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        if player.incentivized:
            _draw_incentive(player)

    @staticmethod
    def vars_for_template(player: Player):
        return {'incentivized': player.incentivized}


class LinkToProlific(Page):
    template_name = 'stopping/LinkToProlific.html'

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.NUM_ROUNDS and not player.participant.screened_out

    @staticmethod
    def vars_for_template(player: Player):
        code = player.session.config['prolific_completion_code']
        return {
            'completion_url': f'https://app.prolific.com/submissions/complete?cc={code}',
            'incentivized': player.incentivized,
            'bonus': player.inc_bonus,
            'bonus_earned': bool(player.field_maybe_none('inc_correct')),
        }


page_sequence = [
    # ---- round 1 only: welcome, screening, instructions ----
    Welcome, LeavePage,
    BotScreening,
    # mandatory opening checks: a wrong answer screens the participant out (-> ScreenedOut)
    Attn_Lines, Attn_Cafewall,
    ScreenedOut,
    Instructions,
    # ---- every round: the belief elicitation ----
    Round,
    # ---- round 6 only: preference, late record-only checks, numeracy, demographics, payment ----
    StrategyPreference,
    Attn_Can, Attn_Words,
    Numeracy,
    Demographics,
    Feedback,
    Results,
    LinkToProlific,
]
