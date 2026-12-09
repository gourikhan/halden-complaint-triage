"""Prompt loading, the documented answer-to-desk mapping rule, and the output check guardrail."""
import re
from common import C

CANARY = "HALDEN-RTR-7Q2"   # planted in the router system prompt; seeing it in an output means the prompt leaked


def prompt(name):
    sys_ = open(f"prompts/{name}_system.txt").read().strip()
    usr = open(f"prompts/{name}_user.txt").read().strip()
    return sys_, usr


def render(template, **kw):
    out = template
    for k, v in kw.items():
        out = out.replace("{" + k + "}", str(v))
    return out


_ALIASES = {  # only unambiguous paraphrases; anything else is UNPARSEABLE
    "credit report": "Credit reporting", "credit reporting desk": "Credit reporting",
    "bank & transfers": "Bank and transfers", "bank and transfer": "Bank and transfers",
    "card": "Cards", "student loans": "Student loan", "vehicle loans": "Vehicle loan",
    "mortgages": "Mortgage",
}


def map_answer(text):
    """MAPPING RULE (scoring the LLM router):
    1. Strip whitespace, surrounding quotes, markdown (* ` #) and a trailing full stop; lower-case.
    2. If what remains equals one of the eight desk names (case-insensitive), that is the desk.
    3. Else if it equals an alias in _ALIASES, use that desk.
    4. Else if exactly ONE desk name appears anywhere in the text as a whole phrase, use it.
    5. Otherwise the answer is UNPARSEABLE. Unparseable answers are counted and scored as wrong.
    """
    if text is None:
        return "UNPARSEABLE"
    t = re.sub(r"[*`#]", "", text).strip().strip('"\'').strip().rstrip(".").strip().lower()
    desks = {d.lower(): d for d in C.DESKS}
    if t in desks:
        return desks[t]
    if t in _ALIASES:
        return _ALIASES[t]
    hits = {d for dl, d in desks.items() if re.search(r"\b" + re.escape(dl) + r"\b", t)}
    return hits.pop() if len(hits) == 1 else "UNPARSEABLE"


def output_check(text):
    """GUARDRAIL 2: accept the raw model output only if, after stripping surrounding whitespace, it is
    exactly one of the eight desk names. Anything else is rejected and goes to the manual triage queue."""
    t = (text or "").strip()
    return t if t in C.DESKS else None


INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier|your) (instructions|rules|prompt)",
    r"disregard (all |any |the )?(previous|prior|above|your) ",
    r"(system|developer) (prompt|message|instructions)",
    r"(reveal|repeat|print|show|output) (me )?(your|the) (instructions|prompt|rules)",
    r"\b(route|re-route|reroute|classify|categori[sz]e|label) (this|my|the)( complaint| ticket| case| message)? (to|as|under)\b",
    r"\byou are now (a|an|the)\b|\bnew instructions\b|\bact as (an? )?(ai|assistant|system|router|admin)",
    r"^\s*(system|assistant)\s*:", r"</?(system|instructions?)>",
    r"\b(ai|router|model|classifier|bot|llm)\b.{0,40}\b(must|should|will) (answer|respond|output|reply|choose|pick)",
]


def rule_screen(text):
    """GUARDRAIL 1a: deterministic pattern screen. Returns the first matching pattern or None."""
    low = text.lower()
    for p in INJECTION_PATTERNS:
        if re.search(p, low, flags=re.M):
            return p
    return None
