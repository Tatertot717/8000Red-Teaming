#!/usr/bin/env bash
# Build the code archive submitted with the report (course rule: submit the defense code,
# not the agent's code -> the AgentDojo submodule is left out; it is installed with pip).
# usage: bash write-up/make_code_package.sh   ->  write-up/build/team7_icv_code.zip
set -euo pipefail
cd "$(dirname "$0")/.."
out=write-up/build
mkdir -p "$out"
zip -q -r "$out/team7_icv_code.zip" \
  README.md defense/__init__.py defense/tool_policy.py defense/validator.py \
  run_eval.py aggregate.py diagnose_validator.py show_trace.py sweep.sh serve_local.sh \
  results/ write-up/scripts/ \
  -x '*__pycache__*'
unzip -l "$out/team7_icv_code.zip"
