#!/usr/bin/env bash
# Part 1: everything that needs no LLM key. About 6 minutes on a laptop. Spends 0 LLM calls.
set -euo pipefail
cd "$(dirname "$0")"
export MLFLOW_DISABLE_AGENT_HINT=1
if [ -n "${HALDEN_LEARNER_ID:-}" ]; then              # C3: personal eval-40, seeded by my learner ID (email)
  python -I data/make_eval40.py data/eval_pool.csv "$HALDEN_LEARNER_ID" data/eval40.csv
else
  echo "HALDEN_LEARNER_ID not set: using the committed data/eval40.csv"
fi
python src/c1_audit.py                 # C1 audit + stratified split
python src/c2_b1_classical.py          # C2 baseline + B1 five one-change runs
python src/b2_error_analysis.py        # B2 confused pairs + grouped re-split
python src/c4_a3_classical_eval.py     # C4 classical on eval-40, A3 drift, bonus confidence profile
python src/b2b_template_effect.py    # B2 follow-up: templated vs organic complaints
