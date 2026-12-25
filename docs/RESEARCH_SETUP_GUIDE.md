# PaperOrchestra: Research Environment Setup and User Guide

This fork adds a reproducible setup, a materials preprocessor, and an Elsevier-style journal template
for environmental science and engineering research. The upstream architecture is unchanged.

## 1. Install

```bash
git clone https://github.com/alirezakhan001/paper-orchestra.git
cd paper-orchestra
bash scripts/setup_paper_orchestra.sh        # add --no-latex to skip the apt TeX Live install
```

The script:
1. creates a Python 3.11 virtual environment in `.venv/` (uv, then conda, then `python3.11 -m venv`);
2. installs `requirements.txt` + `requirements-extras.txt` (pandas, openpyxl for CSV/Excel);
3. installs TeX Live (`pdflatex`, `bibtex`, `elsarticle`, `siunitx`, ...) via apt;
4. creates a git-ignored `.env` from `.env.example` (mode 600);
5. runs `scripts/smoke_test.py` (offline, no paid calls).

## 2. API keys

Put keys in `.env` only (never in code or commits). `.env` is in `.gitignore`.

| Key | Required? | Used for | Where to get it |
|---|---|---|---|
| `GEMINI_API_KEY` (or `VERTEX_AI_PROJECT` + `VERTEX_AI_LOCATION`) | **Yes** | Literature discovery always calls `gemini-3-flash-preview` with Google Search grounding; default writer/reviewer/plotting/image models are Gemini | https://aistudio.google.com/apikey (needs billing for preview models) |
| `SEMANTIC_SCHOLAR_API_KEY` | Strongly recommended (free) | Verifying every candidate paper and building `references.bib`. Without a key the shared public pool often returns HTTP 429, so references get dropped | https://www.semanticscholar.org/product/api#api-key-form |
| `OPENAI_API_KEY` | Optional | Any model whose name contains `gpt`, `o1` or `o3` (writer / reflection models) | https://platform.openai.com/api-keys |
| `SMTP_EMAIL`, `SMTP_PASSWORD` | Optional | UI e-mail notification (Gmail app password) | Google account → App passwords |

Using OpenAI: pass e.g. `--writer_model_name gpt-5 --reflection_model_name gpt-5`. Gemini is still
required for literature search and for plotting (`--image_model_name`). In the UI, set
`PAPER_ORCHESTRA_MODELS=gemini-3.1-pro-preview,gemini-3-flash-preview,gpt-5` in `.env`.

## 3. Launch the graphical interface

```bash
bash scripts/launch_frontend.sh          # http://localhost:8501
bash scripts/launch_frontend.sh 8600     # custom port
```

In the sidebar choose the model, template (`elsevier_journal` for environmental journals, `cvpr2025`,
`iclr2025`), and whether to generate figures. Paste or upload `idea_sparse.md` and
`experimental_log.md`, add figures with captions, then **Begin Writing**. Runs are stored in
`../demo_logs/paper_orchestra_run_<timestamp>/` (next to the repo). Stop orphaned runs with
`pkill -f paper_writing_cli.py`.

## 4. Import an existing research project

PaperOrchestra natively accepts only:

| Input | Native format |
|---|---|
| Research idea | `raw_materials/idea_sparse.md` (Markdown) |
| Experimental log | `raw_materials/experimental_log.md` (Markdown) |
| Figures | `raw_materials/figures/*.png|jpg|pdf` + `figures/info.json` (`[{"name", "caption"}]`) |
| LaTeX template | a folder with `template.tex` + `guidelines.md` |

Everything else (PDF, CSV, Excel, Python, LaTeX drafts, logs, BibTeX) is converted by
`scripts/prepare_materials.py`, which extracts content verbatim (no LLM):

| Your file | Goes to | How |
|---|---|---|
| `idea.md` / `idea_sparse.md` / `README.md` (top level) | idea | verbatim (write this yourself: problem, hypothesis, method, contribution) |
| `*.tex` | idea | document body, comments stripped |
| `*.pdf` (outside `figures/`) | idea | text extracted with PyMuPDF (truncated) |
| `*.bib` | idea | list of "known references"; the literature agent still re-verifies via Semantic Scholar |
| `*.csv`, `*.xlsx`, `*.xls` | experimental log | columns, dtypes, `describe()` statistics, first rows (each Excel sheet) |
| `*.log`, `*.txt`, other `*.md` | experimental log | verbatim (truncated) |
| `*.py`, `*.ipynb`, `*.r`, `*.m` | experimental log | code listing (truncated) |
| images, `figures/*.pdf` | `figures/` | copied; captions from `figures/captions.json` (`{"file.png": "caption"}`) or the filename |

Recommended project layout:

```
my_project/
  idea.md                 # 1-2 pages: problem, gap, hypothesis, method, contributions
  results/*.csv|xlsx      # final result tables (not raw multi-GB data)
  logs/*.log|txt          # calibration / experiment logs with final metrics
  scripts/*.py
  draft/*.tex  refs.bib  background/*.pdf
  figures/*.png  figures/captions.json
```

Run:

```bash
.venv/bin/python scripts/prepare_materials.py \
  --project_dir ~/my_project --output_dir ~/my_project_po/raw_materials
# review and edit the two generated .md files, then:
.venv/bin/python paper_writing_cli.py \
  --raw_materials_dir ~/my_project_po/raw_materials \
  --latex_template_dir templates/elsevier_journal \
  --output_dir ~/my_project_po/output \
  --writer_model_name gemini-3.1-pro-preview --reflection_model_name gemini-3.1-pro-preview \
  --use_plotting false
```

Output: `output/final_paper.pdf`, the LaTeX sources in `output/content_refinement_workdir/`, and
`output/literature_agent_output/references.bib`. Always review the result: check every number
against your data and every citation against the source.

Tips: the agents only know what is in the two Markdown files, so state final metrics explicitly in the
log. Use `--max_chars_per_file` to control prompt size. Put large raw datasets elsewhere and give
summary tables instead.

## 5. Research domains

`templates/elsevier_journal/` (elsarticle, author-year, `siunitx`, line numbers) has a `guidelines.md`
read by all agents. It covers environmental science and sustainability, civil and environmental
engineering, hydrology (NSE/KGE/PBIAS reporting), complex systems and cascading risk, AI for
infrastructure, and ISO 14040/14044 LCA reporting, plus strict no-fabrication rules. Copy the folder to
add a journal-specific variant (change `\journal{}` and `guidelines.md`). The literature-discovery
prompt was also changed from AI-only venues (CVPR, NeurIPS, ...) to field-relevant journals.

## 6. Verify the installation

```bash
.venv/bin/python scripts/smoke_test.py          # offline, no paid calls
```

Synthetic end-to-end test (paid; requires Gemini key, uses the cheapest model):

```bash
.venv/bin/python scripts/prepare_materials.py --project_dir examples/synthetic_hydrology_demo \
  --output_dir /tmp/po_demo/raw_materials
.venv/bin/python paper_writing_cli.py --raw_materials_dir /tmp/po_demo/raw_materials \
  --latex_template_dir templates/elsevier_journal --output_dir /tmp/po_demo/out \
  --writer_model_name gemini-3-flash-preview --reflection_model_name gemini-3-flash-preview
```

The demo data is synthetic and must never be cited as a result.

## 7. Limitations

* **Gemini is mandatory** for literature search (hard-coded `gemini-3-flash-preview` + Google Search);
  an OpenAI-only setup cannot run the full pipeline.
* Agent prompts (outline, refinement, autoraters) are written for AI conference papers; the
  `elsevier_journal` guidelines steer them, but output may still use ML-style framing. Review carefully.
* The user's BibTeX is used as hints only; final `references.bib` is rebuilt from Semantic Scholar.
  Papers not indexed by Semantic Scholar (some reports, grey literature) are dropped.
* Semantic Scholar without a key is often rate-limited (HTTP 429), so you get fewer references.
* Inputs are text-only Markdown; tables are summarized, not analyzed. Statistical analysis must be done
  by you beforehand.
* Generated papers can contain errors or misattributed claims; they are drafts, not submissions.
* The UI's preview model names (`gemini-3.1-pro-preview`) may be renamed or retired by Google.

## 8. Estimated API costs (rough, verify against current pricing)

Each run makes about 1 outline call, 10-30 grounded search calls (flash), 1 synthesis call,
1 section-writing call and up to 3 refinement rounds (each with peer review + format review on the
PDF and a rewrite), retried up to 3 times on failure.

| Configuration | Estimated cost per paper |
|---|---|
| `gemini-3-flash-preview` everywhere, no plotting | about US$0.20-1 |
| `gemini-3.1-pro-preview` writer/reflection, no plotting | about US$1-5 |
| Pro + plotting (code plots + image model, 3 critic rounds) | about US$3-10+ |
| Search grounding | billed per query beyond the free tier (see Gemini pricing) |
| Semantic Scholar | free |

Pricing pages: https://ai.google.dev/gemini-api/docs/pricing and https://openai.com/api/pricing.
