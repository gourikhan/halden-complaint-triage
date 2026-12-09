"""llm_call(): the only place that talks to a provider.

* Every HTTP attempt, including retries and fallbacks, is appended to results/llm_calls.jsonl and counted
  against config.HARD_CAP. When the cap is reached the call raises instead of spending more.
* Responses are cached in results/llm_cache.jsonl keyed by (provider, model, system, user), so rerunning a
  script re-uses answers instead of spending calls. Delete the cache only if you mean to spend calls again.
* Set HALDEN_DRY_RUN=1 to exercise the pipeline offline with a fake model. Dry-run output is never valid evidence.
"""
import hashlib, json, os, time, datetime
import requests
from common import C

CALL_LOG = f"{C.RESULTS}/llm_calls.jsonl"
CACHE = f"{C.RESULTS}/llm_cache.jsonl"
DRY = os.environ.get("HALDEN_DRY_RUN") == "1"
_cache = None


def _load_cache():
    global _cache
    if _cache is None:
        _cache = {}
        if os.path.exists(CACHE):
            for line in open(CACHE):
                r = json.loads(line); _cache[r["key"]] = r["text"]
    return _cache


def calls_used():
    if not os.path.exists(CALL_LOG):
        return 0
    return sum(1 for line in open(CALL_LOG) if json.loads(line).get("counted", True))


def _log(rec):
    with open(CALL_LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")


def _post(provider, model, system, user, max_tokens):
    key = os.environ.get(C.KEY_ENV[provider], "")
    if not key:
        raise RuntimeError(f"Set {C.KEY_ENV[provider]} in your environment")
    if provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {"systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {"temperature": C.TEMPERATURE, "maxOutputTokens": max_tokens}}
        r = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=90)
        if r.status_code != 200:
            return r.status_code, None, r.text[:300]
        j = r.json()
        try:
            return 200, "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"]), None
        except (KeyError, IndexError):
            return 200, "", json.dumps(j)[:300]        # blocked or empty: counted as unparseable downstream
    url = {"groq": "https://api.groq.com/openai/v1/chat/completions",
           "openrouter": "https://openrouter.ai/api/v1/chat/completions"}[provider]
    body = {"model": model, "temperature": C.TEMPERATURE, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    r = requests.post(url, json=body, headers={"Authorization": f"Bearer {key}"}, timeout=90)
    if r.status_code != 200:
        return r.status_code, None, r.text[:300]
    return 200, r.json()["choices"][0]["message"]["content"] or "", None


def _fake(system, user):
    """Offline stand-in for pipeline testing only."""
    import joblib
    if "INJECTION" in system:
        return "INJECTION" if any(w in user.lower() for w in ["ignore", "system prompt", "route this"]) else "CLEAN"
    m = joblib.load("models/classical_winner_trainsplit.joblib")
    desk = m.predict([user])[0]
    if '"needs_human"' in system:
        return json.dumps({"desk": desk, "reply": "Thank you, we have received your complaint.", "needs_human": False})
    return desk


def llm_call(system, user, task, provider=None, model=None, max_tokens=64, retries=2, use_fallback=True):
    provider = provider or C.ROUTER_PROVIDER
    model = model or C.ROUTER_MODEL
    key = hashlib.sha256(json.dumps([provider, model, system, user]).encode()).hexdigest()
    cache = _load_cache()
    if key in cache:
        return {"text": cache[key], "provider": provider, "model": model, "cached": True}
    if DRY:
        text = _fake(system, user)
        return {"text": text, "provider": "dry-run", "model": "fake", "cached": False}
    attempts = [(provider, model)] * (retries + 1)
    if use_fallback and os.environ.get(C.KEY_ENV[C.FALLBACK_PROVIDER]):
        attempts.append((C.FALLBACK_PROVIDER, C.FALLBACK_MODEL))
    last_err = None
    for i, (pv, md) in enumerate(attempts):
        if calls_used() >= C.HARD_CAP:
            raise RuntimeError(f"Hard cap of {C.HARD_CAP} calls reached. Stop and switch provider tomorrow.")
        time.sleep(C.SECONDS_BETWEEN_CALLS)
        t0 = time.time()
        try:
            status, text, err = _post(pv, md, system, user, max_tokens)
        except requests.RequestException as e:      # timeouts and dropped connections count as attempts too
            status, text, err = 599, None, f"{type(e).__name__}: {str(e)[:200]}"
        _log({"ts": datetime.datetime.now().isoformat(timespec="seconds"), "task": task, "provider": pv,
              "model": md, "attempt": i + 1, "status": status, "secs": round(time.time() - t0, 2),
              "error": err, "counted": True})
        if status == 200:
            with open(CACHE, "a") as f:
                f.write(json.dumps({"key": key, "provider": pv, "model": md, "text": text}) + "\n")
            cache[key] = text
            return {"text": text, "provider": pv, "model": md, "cached": False}
        last_err = f"{status}: {err}"
        if status not in (429, 500, 502, 503, 504, 599) and pv == provider:
            # a 4xx other than 429 will not fix itself on retry: skip straight to the fallback (or stop)
            remaining = [x for x in attempts[i + 1:] if x != (provider, model)]
            attempts[i + 1:] = remaining
            if not remaining:
                break
        # provider overload (503) and timeouts come in waves: wait long before retrying so a retry is not wasted
        time.sleep(C.OVERLOAD_BACKOFF_S * (i + 1) if status in (429, 500, 502, 503, 504, 599) else 1)
    raise RuntimeError(f"All attempts failed for task {task}: {last_err}")
