#!/usr/bin/env bash
# Part 2: LLM steps. Needs GEMINI_API_KEY (GROQ_API_KEY only if SCREEN_PROVIDER = "groq"; OPENROUTER_API_KEY optional).
# Planned about 133 calls; the real run used 161 (see README). Answers are cached in results/, so rerunning
# spends 0 calls and needs no key.
set -euo pipefail
cd "$(dirname "$0")"
export MLFLOW_DISABLE_AGENT_HINT=1
python src/c3_llm_router.py            # C3: 40 calls
python src/gate.py                     # gate: 1 call
python src/b3_reply.py                 # B3: 40 calls
python src/a1_a2_attacks_guardrails.py # A1 + A2: 6 router + 46 screen calls
python src/c4_compare_and_bonus.py     # C4 table + bonus hybrid: 0 calls
python -c "import sys; sys.path.insert(0,'src'); from llm import calls_used; print('LLM calls used in total:', calls_used())"
