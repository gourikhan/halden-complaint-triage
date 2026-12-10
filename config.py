"""Single config cell for the whole project. Change provider, model or learner ID here and nowhere else.

Free-tier model names and limits change. Check each provider's model list and limits screen on Day 1
and edit the values below. Keys are read from environment variables, never written in this file.
"""

# ---- Learner ----------------------------------------------------------------------------------
import os
# My learner ID is my registered course email. It is kept out of this public repo: set HALDEN_LEARNER_ID to it
# to redraw the eval-40. Without it, the committed data/eval40.csv (drawn with that ID) is used.
LEARNER_ID = os.environ.get("HALDEN_LEARNER_ID", "").strip()
LEARNER_LABEL = "registered course email (not published in this repo)"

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

# ---- LLM task gate ----------------------------------------------------------------------------
GATE_COMPLAINT_ID = 7647547   # my pick among the 8 LLM misroutes on my eval-40
GATE_WHY = ("misrouted by the LLM router inside the Cards / Bank and transfers pair, and the cause is something a prompt can fix. "
            "The first misroute in a confused pair, 7959928, is labelled Debt collection but only asks for a public record "
            "to be removed from a credit report, so its label looks wrong and no prompt should 'fix' it")

GATE_POINT5 = ("the customer is locked out of a PayPal account and never disputes a card. v1 latched onto\n"
               "   \"charged to my credit card\" and read it as a card complaint, because nothing told it that payment apps\n"
               "   like PayPal belong to Bank and transfers. The classical router made the same mistake on the same words.")

# ---- Call budget ------------------------------------------------------------------------------
TIER = "A"
BRIEF_CAP = {"C": 50, "B": 100, "A": 150}[TIER]  # the brief's hard cap; every call counts, retries included
HARD_CAP = 320   # raised past 150 by my decision: 161 calls were first spent on an eval-40 drawn with the wrong
                 # learner ID, then every LLM step was rerun on the correct one. Disclosed in README and memo.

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
