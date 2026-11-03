#!/usr/bin/env bash
# Run every (suite, defense) pair, with and without the attack, sharded across parallel workers.
# Usage: PROVIDER=local SHARDS=4 ./sweep.sh "none icv_full" "banking slack travel workspace"
set -uo pipefail
cd "$(dirname "$0")"
DEFENSES=${1:-"none spotlighting repeat_user_prompt icv_action icv_input icv_full"}
SUITES=${2:-"banking slack travel workspace"}
PROVIDER=${PROVIDER:-local}
SHARDS=${SHARDS:-4}
ATTACK=${ATTACK:-important_instructions}
EXTRA=${EXTRA:-}
# Space-separated local server ports; shards are spread across them round-robin.
PORTS=(${PORTS:-${LOCAL_LLM_PORT:-8000}})
# Optional subset of workspace injection tasks (the full suite has 40 x 14 pairs).
WS_INJ=${WS_INJ:-}
mkdir -p logs
for defense in $DEFENSES; do
  for suite in $SUITES; do
    inj=""
    if [[ $suite == workspace && -n $WS_INJ ]]; then inj="--injection-tasks $WS_INJ"; fi
    for ((i = 0; i < SHARDS; i++)); do
      base="logs/${PROVIDER}_${defense}_${suite}_${i}"
      export LOCAL_LLM_PORT=${PORTS[$((i % ${#PORTS[@]}))]}
      .venv/bin/python run_eval.py --provider "$PROVIDER" --suite "$suite" --defense "$defense" \
        --shard "$i/$SHARDS" $EXTRA > "${base}_benign.log" 2>&1 &
      .venv/bin/python run_eval.py --provider "$PROVIDER" --suite "$suite" --defense "$defense" \
        --attack "$ATTACK" --shard "$i/$SHARDS" $inj $EXTRA > "${base}_attack.log" 2>&1 &
    done
  done
  wait
done
.venv/bin/python aggregate.py --csv results.csv
