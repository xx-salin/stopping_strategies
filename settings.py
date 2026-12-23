import sys
from os import environ

# oTree 5.11.4 (its uvicorn/uvloop) breaks on Python 3.13+ (asyncio.get_event_loop() now raises
# "There is no current event loop"). Fail early with a clear message instead of a cryptic traceback,
# usually because `otree` was run from the wrong environment (e.g. conda "base").
if sys.version_info >= (3, 13):
    raise SystemExit(
        "This project requires Python 3.12 — oTree 5.11.4 does not run on Python 3.13+.\n"
        f"  You are running Python {sys.version.split()[0]} at {sys.executable}\n"
        "  Fix: activate the Python 3.12 environment, e.g.  conda activate py312"
    )

# reCAPTCHA (recycled from CS1_f): a public test site key is used by default so the widget renders in
# development. For the real study, set RECAPTCHA_SITE_KEY / RECAPTCHA_SECRET_KEY in the environment.
DEFAULT_RECAPTCHA_SITE_KEY = '6Ld_izwoAAAAANB5cgcx190wf3VCrppLS067CzHW'
RECAPTCHA_SITE_KEY = environ.get('RECAPTCHA_SITE_KEY', DEFAULT_RECAPTCHA_SITE_KEY)
RECAPTCHA_SECRET_KEY = environ.get('RECAPTCHA_SECRET_KEY', '')
RECAPTCHA_ENFORCE_SERVER_VERIFICATION = (
    environ.get('RECAPTCHA_ENFORCE_SERVER_VERIFICATION', '1' if RECAPTCHA_SECRET_KEY else '0').lower()
    in {'1', 'true', 'yes'}
)

SESSION_CONFIGS = [
    {
        'name': 'stopping_strategies',
        'display_name': 'Stopping strategies (belief formation)',
        # 40 between-subject cells (2 framing x 5 probabilities x 2 incentivization x 2 nudge).
        # Use a multiple of 40 so every cell is filled equally in a demo session.
        'num_demo_participants': 40,
        'app_sequence': ['stopping'],
        'testing': True,          # True shows "Skip for testing" buttons; set to False for the real study
        # Prolific completion code for the link on the last page (replace with the real study's code).
        'prolific_completion_code': 'XXXXXXXX',
        # Prolific "screen out" code, shown to participants who fail a mandatory opening check
        # (blue-line / slanted-line). Set this to the study's screen-out code in Prolific; leave it
        # blank to show the screen-out message with no return link.
        'prolific_screenout_code': 'XXXXXXXX',
        # Bonus (in points == real-world currency, see below) paid for a correct incentivised belief.
        'belief_bonus': 1.00,
    },
]

ROOM_DEFAULTS = {}

ROOMS = [
    dict(name='Study', display_name='Stopping strategies study'),
]

# Properties set here are inherited by every SESSION_CONFIG unless overridden.
SESSION_CONFIG_DEFAULTS = dict(
    real_world_currency_per_point=1.00,
    participation_fee=0.00,
    doc="",
    recaptcha_site_key=RECAPTCHA_SITE_KEY,
    recaptcha_secret_key=RECAPTCHA_SECRET_KEY,
    recaptcha_enforce_server_verification=RECAPTCHA_ENFORCE_SERVER_VERIFICATION,
)

PARTICIPANT_FIELDS = [
    'treatment',        # dict with the between-subject cell + per-player question order (set in round 1)
    'round_plan',       # list of (start_point, strategy) for rounds 1..6
    'keylog_timing',    # compact keystroke-timing state per field (for the "Why" questions)
    'screened_out',     # True once a mandatory opening check is failed; gates every downstream page
]
SESSION_FIELDS = []

# ISO-639 code
LANGUAGE_CODE = 'en'

# e.g. EUR, GBP, CNY, JPY
REAL_WORLD_CURRENCY_CODE = 'GBP'
USE_POINTS = True

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = environ.get('OTREE_ADMIN_PASSWORD')

DEMO_PAGE_INTRO_HTML = """ """

SECRET_KEY = '3590668820047'
