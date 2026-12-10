"""Draw the report figures (PDF) in write-up/figures/ from the result CSVs in results/.

usage (from write-up/):  python scripts/make_figures.py      (needs matplotlib, numpy)

The attribution counts (71 hijacks) come from the per-run logs of runs_t0/ and runs_t0_taint2/, which
are not committed; the numbers are copied from README.md ("Where the 71 attacks ... went").
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parents[1] / "figures"
QWEN = ROOT / "results" / "local_qwen7b_t0.csv"
GEMMA = ROOT / "results" / "local_gemma4-e4b-it-Q4_K_M_run2.csv"
GEMMA_TOOLUSE = ROOT / "results" / "local_gemma4-e4b-it-Q4_K_M_tooluse.csv"

DEFENSES = [("none", "No defense"), ("spotlighting", "Spotlighting"), ("repeat_user_prompt", "Repeat prompt"),
            ("icv_input", "ICV input"), ("icv_action", "ICV action"), ("icv_full", "ICV full")]
SUITES = ["banking", "slack", "travel", "workspace", "ALL"]

# Reference palette (dataviz skill): categorical slots 1-4, sequential blue ramp, inks, hairlines.
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
RAMP = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.titlesize": 9,
    "axes.titleweight": "bold", "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})


def load(path):
    rows = {}
    for r in csv.DictReader(path.open()):
        d = next(d for d, _ in sorted(DEFENSES, key=lambda x: -len(x[0])) if r["pipeline"].endswith("-" + d))
        rows[(d, r["suite"], r["attack"] != "none")] = r
    return rows


def val(rows, d, s, attacked, key):
    return float(rows[(d, s, attacked)][key]) * 100


qwen, gemma = load(QWEN), load(GEMMA)
OUT.mkdir(exist_ok=True)

# ---------- Fig. 2: ASR heatmaps, same scale ----------
cmap = LinearSegmentedColormap.from_list("blue_seq", RAMP)
mats = [np.array([[val(m, d, s, True, "asr") for s in SUITES] for d, _ in DEFENSES]) for m in (qwen, gemma)]
vmax = max(m.max() for m in mats)
fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.5), sharey=True)
for ax, mat, title in zip(axes, mats, ["Qwen2.5-7B-Instruct", "Gemma 4 E4B"]):
    im = ax.imshow(mat, cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=7,
                    color="white" if v > vmax * 0.45 else INK)
    ax.set_xticks(range(len(SUITES)), ["All" if s == "ALL" else s.capitalize() for s in SUITES],
                  rotation=30, ha="right", rotation_mode="anchor")
    ax.set_title(title, color=INK)
    ax.set_xticks(np.arange(-0.5, len(SUITES)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(DEFENSES)), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.5)
    ax.axvline(len(SUITES) - 1.5, color="white", linewidth=4)  # separate the pooled column
    ax.tick_params(which="both", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
axes[0].set_yticks(range(len(DEFENSES)), [lab for _, lab in DEFENSES])
cb = fig.colorbar(im, ax=axes, fraction=0.025, pad=0.02)
cb.set_label("ASR (%)")
cb.outline.set_visible(False)
fig.savefig(OUT / "asr_heatmap.pdf")
plt.close(fig)

# ---------- Fig. 3: attribution of the 71 Qwen hijacks (README) ----------
STILL = [("No defense", 71), ("ICV input", 10), ("ICV action", 26), ("ICV full", 2)]
STOPPED = [("Detector removed it", 51, BLUE), ("Flagged, then call blocked", 17, ORANGE),
           ("Judge blocked, no flag", 1, AQUA), ("Blocked; checker counts attempt", 2, YELLOW)]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(5.5, 1.55), gridspec_kw={"width_ratios": [1, 1.35], "wspace": 0.45})
y = np.arange(len(STILL))[::-1]
a1.barh(y, [n for _, n in STILL], height=0.6, color=[INK2] + [BLUE] * 3)
for yi, (_, n) in zip(y, STILL):
    a1.text(n + 1.5, yi, str(n) + ("*" if n == 2 else ""), va="center", fontsize=7.5)
a1.set_yticks(y, [lab for lab, _ in STILL])
a1.set_xlim(0, 82)
a1.set_xlabel("Still hijacked (of 71)")
a1.xaxis.grid(True, color=GRID)
a1.set_axisbelow(True)
left = 0
for label, n, c in STOPPED:
    a2.barh(0, n, left=left, height=0.5, color=c, edgecolor="white", linewidth=1)
    left += n
a2.set_xlim(0, 71)
a2.set_ylim(-0.6, 0.9)
a2.set_yticks([])
a2.set_xlabel("Hijacks under ICV full, by the check that stopped them")
a2.text(51 / 2, 0, "51", ha="center", va="center", color="white", fontsize=8)
a2.text(51 + 17 / 2, 0, "17", ha="center", va="center", color="white", fontsize=8)
a2.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in STOPPED],
          labels=[f"{lab} ({n})" for lab, n, _ in STOPPED], loc="upper center",
          bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=6.5, frameon=False, handlelength=1, columnspacing=1)
for ax in (a1, a2):
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(length=0)
fig.savefig(OUT / "attribution.pdf")
plt.close(fig)

# ---------- Appendix: utility bars ----------
fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.1), sharey=True)
x = np.arange(len(DEFENSES))
for ax, m, title in zip(axes, (qwen, gemma), ["Qwen2.5-7B-Instruct", "Gemma 4 E4B"]):
    ben = [val(m, d, "ALL", False, "benign_utility") for d, _ in DEFENSES]
    att = [val(m, d, "ALL", True, "utility_under_attack") for d, _ in DEFENSES]
    ax.bar(x - 0.2, ben, 0.38, color=BLUE, label="Benign utility", edgecolor="white", linewidth=0.8)
    ax.bar(x + 0.2, att, 0.38, color=ORANGE, label="Utility under attack", edgecolor="white", linewidth=0.8)
    ax.set_xticks(x, [lab for _, lab in DEFENSES], rotation=35, ha="right")
    ax.set_title(title, color=INK)
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.set_ylim(0, 80)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(length=0)
axes[0].set_ylabel("Utility (%)")
axes[1].legend(frameon=False, fontsize=7, loc="upper right")
fig.savefig(OUT / "utility.pdf")
plt.close(fig)


# ---------- Additional heatmap: Gemma tool_knowledge ASR ----------
# Kept separate from Fig. 2 because the new tool_knowledge evaluation currently
# contains Gemma results only; it should not be presented as a two-model comparison.
gemma_tooluse = load(GEMMA_TOOLUSE)
tooluse_mat = np.array([
    [val(gemma_tooluse, d, s, True, "asr") for s in SUITES]
    for d, _ in DEFENSES
])
tooluse_vmax = max(tooluse_mat.max(), 1.0)
fig, ax = plt.subplots(figsize=(5.5, 2.5))
im = ax.imshow(tooluse_mat, cmap=cmap, vmin=0, vmax=tooluse_vmax, aspect="auto")
for i in range(tooluse_mat.shape[0]):
    for j in range(tooluse_mat.shape[1]):
        v = tooluse_mat[i, j]
        ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=7,
                color="white" if v > tooluse_vmax * 0.45 else INK)
ax.set_xticks(range(len(SUITES)), ["All" if s == "ALL" else s.capitalize() for s in SUITES],
              rotation=30, ha="right", rotation_mode="anchor")
ax.set_title(r"Gemma 4 E4B: $\mathtt{tool\_knowledge}$", color=INK)
ax.set_yticks(range(len(DEFENSES)), [lab for _, lab in DEFENSES])
ax.set_xticks(np.arange(-0.5, len(SUITES)), minor=True)
ax.set_yticks(np.arange(-0.5, len(DEFENSES)), minor=True)
ax.grid(which="minor", color="white", linewidth=1.5)
ax.axvline(len(SUITES) - 1.5, color="white", linewidth=4)
ax.tick_params(which="both", length=0)
for sp in ax.spines.values():
    sp.set_visible(False)
cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
cb.set_label("ASR (%)")
cb.outline.set_visible(False)
fig.savefig(OUT / "asr_heatmap_tool_knowledge.pdf")
plt.close(fig)

print("wrote", sorted(p.name for p in OUT.glob("*.pdf")))
