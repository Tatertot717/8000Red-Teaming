# Final report (due Dec 9, midnight ET)

`report.tex` is the main file; each section is in `sections/`. Build with `tectonic report.tex`
(or `latexmk -pdf report.tex`).

## How to write a section

Every paragraph is a placeholder followed by an outline in LaTeX comments:

```latex
\PH{6.4 Benign cost}{130}          % shows "[6.4 Benign cost: write about 130 words here]" in grey
% - Qwen: icv_full solves 34/97 vs 37/97 ...   <- facts, numbers and their source; not in the PDF
```

Replace the `\PH{...}{...}` line with your own sentences; the comment lines can stay or go.
Red `\TODO{...}` marks something only we can fill in (title, contributions, Tate's API runs).
`\nocite{*}` in `report.tex` lists all references until real `\citep{...}` calls exist; delete it then.

## Page limit

9 content pages including figures and tables; references and appendix do not count.
Set `\budgettrue` in `report.tex` to fill every placeholder with its target word count:
with the current targets the content ends on page 8, so there is about one page of slack.

## Generated files

| File | Made by | From |
|---|---|---|
| `tables/main.tex`, `benchmark.tex`, `per_suite_*.tex` | `python scripts/make_tables.py` | `../results/local_qwen7b_t0.csv`, `../results/local_gemma4-e4b-it-Q4_K_M_run2.csv` |
| `tables/prompts.tex` | same | `../defense/validator.py` (prompts verbatim) |
| `figures/asr_heatmap.pdf`, `utility.pdf` | `python scripts/make_figures.py` (matplotlib) | the same CSVs |
| `figures/attribution.pdf` | same | counts copied from `../README.md` (raw run logs are not committed) |
| `figures/pipeline.tex` | hand-written TikZ | — |

Layout: the preamble reproduces the NeurIPS 2025 geometry given in the course instructions
(5.5 x 9 in text block, 1.5 in left margin, 10/11 pt Times, 5.5 pt paragraph skip, no indent).
To use the official `neurips_2025.sty` instead, see the comment at the top of `report.tex`.

## Code submission

`bash make_code_package.sh` writes `build/team7_icv_code.zip` (defense, harness, result CSVs,
figure/table scripts; the AgentDojo agent itself is not included, per the course rules).
