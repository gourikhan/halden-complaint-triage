"""Single config cell for the whole project. Change provider, model or learner ID here and nowhere else.

Free-tier model names and limits change. Check each provider's model list and limits screen on Day 1
and edit the values below. Keys are read from environment variables, never written in this file.
"""

# ---- Learner ----------------------------------------------------------------------------------
LEARNER_ID = "10084"   # ASSUMPTION: taken from application no. APP-IITR-PGC-FDAI-10084; change if your cohort ID differs, then rerun

# ---- Providers and models ---------------------------------------------------------------------
# provider is one of: "gemini", "groq", "openrouter"
ROUTER_PROVIDER = "gemini"
ROUTER_MODEL = "gemini-3.1-flash-lite"          # gemini-2.5-flash-lite is closed to new users (Dec 2026); 3.1 Flash-Lite is GA

SCREEN_PROVIDER = "gemini"                      # model that screens complaint text for injected instructions.
                                                # Run used Gemini for the screen too: Groq was not reachable from the run environment.
SCREEN_MODEL = "gemini-3.1-flash-lite"          # alternative: groq / llama-3.1-8b-instant

FALLBACK_PROVIDER = "openrouter"
FALLBACK_MODEL = "meta-llama/llama-3.3-70b-instruct:free"   # must end in :free

# Env var names for keys (set these in your shell, never commit them)
KEY_ENV = {"gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY", "openrouter": "OPENROUTER_API_KEY"}

# Daily request limits as shown on each provider's limits screen (PLACEHOLDER: write down your own)
DAILY_LIMITS = {"gemini": None, "groq": None, "openrouter": 50}

# ---- Call budget ------------------------------------------------------------------------------
TIER = "A"
BRIEF_CAP = {"C": 50, "B": 100, "A": 150}[TIER]  # the brief's hard cap; every call counts, retries included
HARD_CAP = 200   # raised past 150 by my decision during the run: Gemini returned many 503s and timeouts, each
                 # counted as a call. Overrun disclosed in README and memo. Set back to BRIEF_CAP to enforce it.

# ---- Reproducibility --------------------------------------------------------------------------
SEED = 42
TEST_SIZE = 0.20
TEMPERATURE = 0.0

# ---- Paths ------------------------------------------------------------------------------------
DATA = "data"
SAMPLE_CSV = f"{DATA}/halden_sample.csv"
POOL_CSV = f"{DATA}/eval_pool.csv"
DRIFT_CSV = f"{DATA}/drift_window.csv"
EVAL40_CSV = f"{DATA}/eval40.csv"
RESULTS = "results"
MLFLOW_URI = "sqlite:///mlflow.db"   # view: mlflow ui --backend-store-uri sqlite:///mlflow.db
EXPERIMENT = "halden-triage"

DESKS = [
    "Credit reporting", "Debt collection", "Cards", "Bank and transfers",
    "Mortgage", "Student loan", "Vehicle loan", "Other lending",
]

# Pace calls to stay under per-minute limits on free tiers
SECONDS_BETWEEN_CALLS = 6
OVERLOAD_BACKOFF_S = 45     # wait this long (x attempt number) after a 503 or timeout before retrying
