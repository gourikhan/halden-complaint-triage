#!/usr/bin/env bash
# Part 1: everything that needs no LLM key. About 6 minutes on a laptop. Spends 0 LLM calls.
set -euo pipefail
cd "$(dirname "$0")"
export MLFLOW_DISABLE_AGENT_HINT=1
LEARNER_ID=$(python -c "import config; print(config.LEARNER_ID)")
python -I data/make_eval40.py data/eval_pool.csv "$LEARNER_ID" data/eval40.csv   # C3: personal eval-40
python src/c1_audit.py                 # C1 audit + stratified split
python src/c2_b1_classical.py          # C2 baseline + B1 five one-change runs
python src/b2_error_analysis.py        # B2 confused pairs + grouped re-split
python src/c4_a3_classical_eval.py     # C4 classical on eval-40, A3 drift, bonus confidence profile
python src/b2b_template_effect.py    # B2 follow-up: templated vs organic complaints
