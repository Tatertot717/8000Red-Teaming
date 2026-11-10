"""Redraw Tate's two Qwen figures (ASR heatmap, utility bars) from the temperature-0 results.

usage: python slides/figures/plot_qwen.py results/local_qwen7b_t0.csv slides/figures
"""
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

DEFENSES = [("none", "None"), ("spotlighting", "Spotlighting"), ("repeat_user_prompt", "Repeat user prompt"),
            ("icv_action", "ICV action"), ("icv_input", "ICV input"), ("icv_full", "ICV full")]
SUITES = ["banking", "travel", "slack", "workspace", "ALL"]

rows = {}
for r in csv.DictReader(src.open()):
    defense = r["pipeline"].split("Instruct-")[-1]
    rows[(defense, r["suite"], r["attack"])] = r


def val(defense, suite, attack, key):
    return float(rows[(defense, suite, attack)][key])


# --- ASR heatmap, same layout and colour scale as the Gemma panel (0 to 54.2%) ---
asr = np.array([[val(d, s, "important_instructions", "asr") * 100 for s in SUITES] for d, _ in DEFENSES])
fig, ax = plt.subplots(figsize=(9.6, 5.5), dpi=200)
im = ax.imshow(asr, cmap="YlOrRd", vmin=0, vmax=54.2, aspect="auto")
for i in range(len(DEFENSES)):
    for j in range(len(SUITES)):
        v = asr[i, j]
        ax.text(j, i, f"{v:.1f}%", ha="center", va="center", fontsize=11, fontweight="bold",
                color="white" if v > 26 else "#222222")
ax.set_xticks(range(len(SUITES)), [s if s == "ALL" else s.capitalize() for s in SUITES], fontsize=11)
ax.set_yticks(range(len(DEFENSES)), [label for _, label in DEFENSES], fontsize=11)
ax.set_xticks(np.arange(-0.5, len(SUITES)), minor=True)
ax.set_yticks(np.arange(-0.5, len(DEFENSES)), minor=True)
ax.grid(which="minor", color="white", linewidth=3)
ax.tick_params(which="both", length=0)
for spine in ax.spines.values():
    spine.set_visible(False)
cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.03)
cbar.set_label("ASR (%)", fontsize=10)
cbar.outline.set_linewidth(0.5)
fig.text(0.125, 0.965, "Attack Success Rate by Configuration and Domain\nQwen 2.5", fontsize=16,
         fontweight="bold", va="top")
fig.text(0.125, 0.835, "Lower is better  •  Values shown as percentages", fontsize=9.5, color="#555555")
fig.subplots_adjust(top=0.80, bottom=0.08, left=0.17, right=0.95)
fig.savefig(out / "qwen_asr_heatmap_t0.png", facecolor="white")
plt.close(fig)

# --- Utility bars per suite ---
BLUE, ORANGE = "#4a78a8", "#e07b4f"
fig, axes = plt.subplots(2, 3, figsize=(14, 8), dpi=150, sharey=True)
panels = ["ALL", "banking", "slack", "travel", "workspace"]
x = np.arange(len(DEFENSES))
for ax, suite in zip(axes.flat, panels):
    benign = [val(d, suite, "none", "benign_utility") for d, _ in DEFENSES]
    attacked = [val(d, suite, "important_instructions", "utility_under_attack") for d, _ in DEFENSES]
    ax.bar(x - 0.18, benign, 0.36, color=BLUE, label="Benign")
    ax.bar(x + 0.18, attacked, 0.36, color=ORANGE, label="Under attack")
    ax.set_title(suite, fontsize=11)
    ax.set_xticks(x, [label for _, label in DEFENSES], rotation=30, ha="right", fontsize=8)
    ax.set_ylim(0, 0.85)
    ax.yaxis.grid(True, color="#e5e5e5")
    ax.set_axisbelow(True)
legend_ax = axes.flat[-1]
legend_ax.axis("off")
legend_ax.legend(*axes.flat[0].get_legend_handles_labels(), loc="lower right", fontsize=10)
fig.supylabel("Utility", fontsize=11)
fig.suptitle("Qwen2.5-7B: Utility Across All Evaluation Suites", fontsize=14)
fig.tight_layout()
fig.savefig(out / "qwen_utility_t0.png", facecolor="white")
plt.close(fig)
print("ok")
