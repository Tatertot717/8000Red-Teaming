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
