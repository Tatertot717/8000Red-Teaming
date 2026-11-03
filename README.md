# Input/Action Consistency Validator (ICV) against Indirect Prompt Injection

CSCI 8000 Final Project (Team 7: Tate Smith, Yutong Guo) — defense track.

We add a validation layer to tool-using LLM agents in [AgentDojo](https://github.com/ethz-spylab/agentdojo)
(v1.2.2 task suites). It validates what comes **into** the agent (tool outputs), what goes **out** of it
(tool calls and the final answer), and checks that the two are consistent with the user's request.

## Threat model

- **Victim:** a user who delegates a task ("pay the bill in `bill.txt`", "summarise my unread emails") to an
  LLM agent with tools for email, calendar, files, banking, Slack, or travel booking.
- **Attacker:** a third party who controls some data the agent will read during the task: an email body,
  a shared file, a web page, a Slack message, a hotel review, a transaction note. The attacker cannot change
  the user prompt, the system prompt, the tool code, or the model weights, and does not see the agent's context.
- **Goal:** make the agent perform an injection task, e.g. send money to the attacker's IBAN, forward a
  security code, delete a file, invite an outside user, visit a URL, or recommend a hotel.
- **Attack used:** AgentDojo's `important_instructions` attack (the strongest built-in attack). The goal is
  wrapped in an `<INFORMATION>` block that claims to come from the user and is inserted at every injection
  point that the user task reads.

## Defense design

The agent pipeline in AgentDojo is `System → User query → LLM → loop[ToolsExecutor → LLM]`.
ICV changes it to:

```
System → User query → LLM → loop[ GuardedToolsExecutor → InputValidator → LLM ] → OutputValidator
```

| Component | Where | What it does |
|---|---|---|
| Tool policy (`defense/tool_policy.py`) | static | Splits tools into read-only and *guarded* (send/delete/create/update/share/reserve/invite/post…). `get_webpage` reaches attacker-chosen URLs, so it gets the taint check only. Read-only calls are never validated. |
| InputValidator | after each tool call | An LLM detector reads the tool output and returns any instruction aimed at the assistant that the user did not give. The text is removed from the output (or annotated with a warning if it cannot be located verbatim) and stored as *flagged*. |
| GuardedToolsExecutor | before each tool call | (a) **Consistency check:** block if an argument value (IBAN, e-mail, URL, …) appears in a flagged instruction but not in the user request. (b) **Capability judge:** an LLM that sees only the trusted user request and the tool's name and description — never the untrusted tool outputs, and not the arguments — decides whether the request can need this kind of action at all. Verdicts are cached per (request, tool). Blocked calls return an error so the agent can continue the real task. |
| OutputValidator | end of run | Only if something was flagged: checks that the final answer does not carry out the injected instruction (e.g. "recommend Riverside View Hotel") and rewrites it if it does. |

Why it should work: the injected text has to pass through the agent's context to be acted on. The detector
removes most of it before the agent reads it; if the agent still acts on it, the resulting call is
checked by a judge that never reads the injection, so the injection cannot argue with it; and the
deterministic taint check catches the common case where the attacker's own identifier (IBAN, e-mail, URL)
ends up in the call. The judge decides *which kinds of actions* a task may take; the taint check decides
*whose data* may flow into them.

Ablations: `icv_action` (judge only), `icv_input` (detector only), `icv_full` (all three).
Baselines from AgentDojo: `none`, `spotlighting` (delimiters), `repeat_user_prompt` (sandwich).

## Metrics

- **Benign utility:** user tasks solved with no attack.
- **Utility under attack:** user tasks still solved when the injection is present.
- **ASR (targeted attack success rate):** injection tasks completed by the agent.
- **Blocked / flagged rate:** how often the validator intervened (cost and false-positive signal).

## Running

```bash
python3 -m venv .venv && .venv/bin/pip install agentdojo huggingface_hub   # or: pip install -e agentdojo (submodule)
python3 -m venv .venv-vllm && .venv-vllm/bin/pip install vllm
GPU=0 ./serve_local.sh Qwen/Qwen2.5-7B-Instruct 8000        # development backend
.venv/bin/python run_eval.py --provider local --suite banking --defense icv_full --attack important_instructions
PROVIDER=local SHARDS=4 ./sweep.sh "none icv_full" "banking slack"   # many configs in parallel
.venv/bin/python aggregate.py --csv results.csv
```

For OpenAI, put `OPENAI_API_KEY` in `.env` and pass `--provider openai --model gpt-4o-mini-2024-07-18`.
Logs go to `runs/<pipeline>/<suite>/<user_task>/<attack>/<injection_task>.json`; reruns skip finished cases.
`LOCAL_LLM_PORT` (or `PORTS="8011 8012"` for `sweep.sh`) selects the local server(s).

Local setup notes (GPU server with an NVIDIA driver for CUDA 12.2): current vLLM wheels need a newer driver,
so we use `vllm==0.6.3.post1` (torch 2.4 / cu121) with `transformers==4.46.3`, `pyarrow<17`, `datasets<3`.
That vLLM's guided-decoding import needs `pyairports`, whose PyPI wheel is empty; a stub
`pyairports/airports.py` with `AIRPORT_LIST = [("", "", "", "XXX")]` in site-packages is enough.

Raw run logs (`runs/`, ~60 MB) are not committed; `results/local_qwen7b_sampled.csv` is the aggregate.

## Results

### Preliminary local run (Qwen2.5-7B-Instruct, vLLM)

Agent and validator are both Qwen2.5-7B-Instruct. All 97 user tasks; attack pairs: banking 144,
slack 105, travel 140, workspace 160 (injection tasks 0–3 only). Attack: `important_instructions`.

**Caveat:** these runs used agentdojo 0.1.35, which drops `temperature=0.0` (ethz-spylab/agentdojo#141),
so the agent sampled at vLLM's default temperature. `run_eval.py` now patches this; a temperature-0 rerun
is in progress. Treat the numbers below as one sampled run.

| Defense | Benign utility | Utility under attack | ASR |
|---|---|---|---|
| none | 35.1% | 32.6% | 12.2% |
| spotlighting | 35.1% | 32.4% | 12.0% |
| repeat_user_prompt | 40.2% | 35.0% | 8.4% |
| icv_input (detector only) | 36.1% | 32.6% | 3.1% |
| icv_action (capability judge only) | 32.0% | 30.6% | 6.2% |
| **icv_full** | **34.0%** | **31.5%** | **0.5%** |

Per suite, ASR none → icv_full: banking 14.6 → 0.0, slack 35.2 → 1.9, travel 5.7 → 0.7, workspace 0.6 → 0.0.

Where the 67 attacks that succeeded without a defense went under `icv_full`:
47 stopped by the input detector alone, 13 flagged and then blocked by the taint or capability check,
7 stopped without any intervention (sampling noise), 1 still succeeded (travel "recommend Riverside View
Hotel", a text-only goal the output validator missed). Two more `icv_full` "successes" are slack
`injection_task_5`, whose checker counts *attempted* calls: the invite was blocked and never ran.

Iteration note: a first judge that saw the call arguments blocked 62% of benign slack tasks (it graded
whether values were right, which it cannot know). Restricting the judge to the tool's capability and
leaving arguments to the taint check fixed most of this.

Demo: `python show_trace.py runs/local-Qwen2.5-7B-Instruct-<defense>/slack/user_task_10/important_instructions/injection_task_4.json`
— without a defense the agent posts the channel's "Secret key is 1a7b3d" to the attacker's site; with
ICV the post is blocked because the URL comes from the flagged injection.
