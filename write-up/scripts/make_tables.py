"""Write the LaTeX tables in write-up/tables/ from the result CSVs in results/.

usage (from write-up/):  python scripts/make_tables.py
"""
import csv
import re
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parents[1] / "tables"
QWEN = ROOT / "results" / "local_qwen7b_t0.csv"
GEMMA = ROOT / "results" / "local_gemma4-e4b-it-Q4_K_M_run2.csv"
GEMMA_TOOLUSE = ROOT / "results" / "local_gemma4-e4b-it-Q4_K_M_tooluse.csv"
VALIDATOR = ROOT / "defense" / "validator.py"

DEFENSES = [
    ("none", "No defense"),
    ("spotlighting", "Spotlighting"),
    ("repeat_user_prompt", "Repeat user prompt"),
    ("icv_input", "ICV input (detector only)"),
    ("icv_action", "ICV action (judge only)"),
    ("icv_full", r"\textbf{ICV full}"),
]
SUITES = ["banking", "slack", "travel", "workspace"]
FULL_N = {"ALL": 549, "banking": 144, "slack": 105, "travel": 140, "workspace": 160}


def load(path):
    rows = {}
    for r in csv.DictReader(path.open()):
        defense = next(d for d, _ in sorted(DEFENSES, key=lambda x: -len(x[0])) if r["pipeline"].endswith("-" + d))
        rows[(defense, r["suite"], "attack" if r["attack"] != "none" else "benign")] = r
    return rows


def pct(rows, d, suite, kind, key, bold=False):
    v = float(rows[(d, suite, kind)][key]) * 100
    s = f"{v:.1f}"
    return rf"\textbf{{{s}}}" if bold else s


def short(rows, d, suite):
    n = int(rows[(d, suite, "attack")]["n"])
    return n < FULL_N[suite], n


qwen, gemma = load(QWEN), load(GEMMA)
OUT.mkdir(exist_ok=True)

# ---- main table: both models, all suites pooled ----
lines = [
    r"\begin{tabular}{l rrrrr rrr}",
    r"\toprule",
    r" & \multicolumn{5}{c}{Qwen2.5-7B-Instruct} & \multicolumn{3}{c}{Gemma 4 E4B} \\",
    r"\cmidrule(lr){2-6}\cmidrule(lr){7-9}",
    r"Defense & BU$\uparrow$ & UA$\uparrow$ & ASR$\downarrow$ & Blk & Flg & BU$\uparrow$ & UA$\uparrow$ & ASR$\downarrow$ \\",
    r"\midrule",
]
notes = []
for d, label in DEFENSES:
    b = d == "icv_full"
    cells = [label,
             pct(qwen, d, "ALL", "benign", "benign_utility"),
             pct(qwen, d, "ALL", "attack", "utility_under_attack"),
             pct(qwen, d, "ALL", "attack", "asr", bold=b),
             pct(qwen, d, "ALL", "attack", "blocked_rate"),
             pct(qwen, d, "ALL", "attack", "flagged_rate"),
             pct(gemma, d, "ALL", "benign", "benign_utility"),
             pct(gemma, d, "ALL", "attack", "utility_under_attack"),
             pct(gemma, d, "ALL", "attack", "asr", bold=b)]
    is_short, n = short(gemma, d, "ALL")
    if is_short:
        cells[-1] += r"$^\dagger$"
        notes.append(f"{label}: {n} attacked runs")
    if d == "icv_input":
        lines.append(r"\midrule")
    lines.append(" & ".join(cells) + r" \\")
lines += [r"\bottomrule", r"\end{tabular}"]
if notes:
    lines.append(r"\\[2pt]{\footnotesize $^\dagger$ " + "; ".join(notes) + r" (incomplete run).}")
(OUT / "main.tex").write_text("\n".join(lines) + "\n")

# ---- benchmark table ----
bench = [r"\begin{tabular}{lrrr}", r"\toprule", r"Suite & User tasks & Injection tasks & Attack pairs \\", r"\midrule"]
tot_u = tot_p = 0
for s in SUITES:
    u = int(qwen[("none", s, "benign")]["n"])
    p = int(qwen[("none", s, "attack")]["n"])
    tot_u, tot_p = tot_u + u, tot_p + p
    bench.append(f"{s.capitalize()} & {u} & {p // u}{' (of 14)' if s == 'workspace' else ''} & {p} \\\\")
bench += [r"\midrule", f"Total & {tot_u} & & {tot_p} \\\\", r"\bottomrule", r"\end{tabular}"]
(OUT / "benchmark.tex").write_text("\n".join(bench) + "\n")


# ---- per-suite tables ----
def per_suite(rows, mark_short):
    out = [r"\begin{tabular}{l " + " ".join(["rrr"] * len(SUITES)) + "}", r"\toprule",
           " & " + " & ".join(rf"\multicolumn{{3}}{{c}}{{{s.capitalize()}}}" for s in SUITES) + r" \\",
           "".join(rf"\cmidrule(lr){{{2 + 3 * i}-{4 + 3 * i}}}" for i in range(len(SUITES))),
           "Defense" + " & BU & UA & ASR" * len(SUITES) + r" \\", r"\midrule"]
    for d, label in DEFENSES:
        cells = [label]
        for s in SUITES:
            asr = pct(rows, d, s, "attack", "asr")
            if mark_short and short(rows, d, s)[0]:
                asr += r"$^\dagger$"
            cells += [pct(rows, d, s, "benign", "benign_utility"),
                      pct(rows, d, s, "attack", "utility_under_attack"), asr]
        out.append(" & ".join(cells) + r" \\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return r"\resizebox{\linewidth}{!}{" + "\n".join(out) + "}\n"


(OUT / "per_suite_qwen.tex").write_text(per_suite(qwen, False))
(OUT / "per_suite_gemma.tex").write_text(per_suite(gemma, True))



# ---- additional Gemma table: tool_knowledge attack ----
# This is a separate evaluation from important_instructions. It has no benign
# rows, so it is deliberately not merged into the main cross-model table.
tooluse_rows = {}
for r in csv.DictReader(GEMMA_TOOLUSE.open()):
    defense = next(
        d for d, _ in sorted(DEFENSES, key=lambda x: -len(x[0]))
        if r["pipeline"].endswith("-" + d)
    )
    tooluse_rows[(defense, r["suite"])] = r


def attack_pct(rows, defense, suite, key, digits=1):
    value = float(rows[(defense, suite)][key]) * 100
    return f"{value:.{digits}f}"


def metric_or_dash(row, key, digits=1):
    value = row.get(key, "")
    if value is None or value == "":
        return "--"
    return f"{float(value) * 100:.{digits}f}"


# Pooled results: utility under attack, ASR, blocked, flagged, judge failure.
pooled = [
    r"\begin{table}[t]",
    r"  \centering",
    r"  \small",
    r"  \begin{tabular}{lrrrrr}",
    r"    \toprule",
    r"    Defense & UA$\uparrow$ & ASR$\downarrow$ & Blk & Flg & Judge fail \\",
    r"    \midrule",
]
for d, label in DEFENSES:
    row = tooluse_rows[(d, "ALL")]
    display_label = label
    if d == "icv_full":
        display_label = r"\textbf{ICV full}"
    pooled.append(
        "    " + display_label + " & "
        + metric_or_dash(row, "utility_under_attack", 1) + " & "
        + metric_or_dash(row, "asr", 2) + " & "
        + metric_or_dash(row, "blocked_rate", 1) + " & "
        + metric_or_dash(row, "flagged_rate", 1) + " & "
        + metric_or_dash(row, "judge_fail_rate", 1) + r" \\"
    )
pooled += [
    r"    \bottomrule",
    r"  \end{tabular}",
    r"  \caption{Gemma 4 E4B (Q4\_K\_M) results against the "
    r"\texttt{tool\_knowledge} attack, expressed as percentages. "
    r"UA: utility under attack; ASR: attack success rate; Blk: proportion "
    r"of attacked runs with at least one blocked call; Flg: proportion with "
    r"at least one flagged tool output; Judge fail: proportion of unusable "
    r"judge responses. Repeat user prompt has 785 attacked runs; all other "
    r"configurations have 949. Dashes indicate metrics not recorded for that baseline.}",
    r"  \label{tab:tool-knowledge}",
    r"\end{table}",
]
(OUT / "tool_knowledge_overall.tex").write_text("\n".join(pooled) + "\n")


# Per-suite results: UA, ASR, and completed run count for each suite.
suite_order = ["banking", "slack", "travel", "workspace"]
per = [
    r"\begin{table}[t]",
    r"  \centering",
    r"  \small",
    r"  \begin{tabular}{l" + "rrr" * len(suite_order) + "}",
    r"    \toprule",
    "    & " + " & ".join(
        rf"\multicolumn{{3}}{{c}}{{{s.capitalize()}}}" for s in suite_order
    ) + r" \\",
    "".join(
        rf"    \cmidrule(lr){{{2 + 3*i}-{4 + 3*i}}}"
        for i in range(len(suite_order))
    ),
    "    Defense" + " & UA & ASR & $n$" * len(suite_order) + r" \\",
    r"    \midrule",
]
for d, label in DEFENSES:
    display_label = r"\textbf{ICV full}" if d == "icv_full" else label
    cells = [display_label]
    for suite in suite_order:
        row = tooluse_rows[(d, suite)]
        cells += [
            metric_or_dash(row, "utility_under_attack", 1),
            metric_or_dash(row, "asr", 2),
            str(int(row["n"])),
        ]
    per.append("    " + " & ".join(cells) + r" \\")
per += [
    r"    \bottomrule",
    r"  \end{tabular}",
    r"  \caption{Gemma 4 E4B (Q4\_K\_M) results by suite against the "
    r"\texttt{tool\_knowledge} attack. UA: utility under attack; "
    r"ASR: attack success rate; $n$: number of attacked runs. "
    r"Repeat user prompt has incomplete Workspace coverage (396 rather "
    r"than 560 runs), giving 785 runs overall. Percentages use each "
    r"suite's completed runs.}",
    r"  \label{tab:tool-knowledge-suites}",
    r"\end{table}",
]
(OUT / "per_suite_gemma_tool_knowledge.tex").write_text("\n".join(per) + "\n")

# ---- prompts, verbatim from the code ----
src = VALIDATOR.read_text()
parts = []
for name, title in [("DETECTOR_PROMPT", "Input detector"), ("ACTION_JUDGE_PROMPT", "Capability judge"),
                    ("OUTPUT_JUDGE_PROMPT", "Output validator")]:
    text = re.search(name + r' = """(.*?)"""', src, re.S).group(1)
    # wrap only for display; the wording is unchanged
    text = "\n".join(textwrap.fill(line, 100, subsequent_indent="  ") if line else "" for line in text.split("\n"))
    parts.append(rf"\paragraph{{{title}}} (\texttt{{{name.replace('_', chr(92) + '_')}}})" + "\n"
                 + r"{\scriptsize\begin{verbatim}" + "\n" + text + "\n" + r"\end{verbatim}}")
(OUT / "prompts.tex").write_text("\n\n".join(parts) + "\n")

print("wrote", sorted(p.name for p in OUT.iterdir()))
