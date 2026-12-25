# Elsevier Journal Article Guidelines (Environmental Science & Engineering)

Instructions for writing a full-length research article for an Elsevier journal in environmental science, sustainability, civil and environmental engineering, hydrology and water resources, complex systems and cascading risk, AI for infrastructure, or life cycle assessment (e.g., *Science of the Total Environment*, *Water Research*, *Journal of Hydrology*, *Journal of Cleaner Production*, *Reliability Engineering & System Safety*, *Sustainable Cities and Society*, *Resources, Conservation & Recycling*). These guidelines override any default assumption that the paper targets a machine-learning conference.

## General Setup
* **Document Class:** `\documentclass[preprint,12pt,authoryear]{elsarticle}`
* **Required Packages:**
    ```latex
    \usepackage{amsmath,amssymb}
    \usepackage{graphicx}
    \usepackage{booktabs}
    \usepackage{multirow}
    \usepackage{siunitx}
    \usepackage{lineno}
    \usepackage{hyperref}
    \usepackage{url}
    ```
* Keep `\journal{...}`, the `frontmatter` block (title, author, affiliation, abstract, keywords) and `\linenumbers`.
* Do not add packages that are not installed in a standard TeX Live distribution.

## Review Model and Author Information
* Many target journals use single-anonymised review, but keep the placeholder author block unchanged in the generated draft:
    * Ambitious Researcher, Research Institute, 123 Science Avenue, Research City, Country, researcher@institute.edu
* Do not invent funding, acknowledgements, data-availability URLs, DOIs, or ethics approvals.

## Length and Structure
* **Main text:** typically 6,000-9,000 words (about 20-30 preprint pages), excluding references.
* **Abstract:** one paragraph, at most 250 words, no citations; state the problem, approach, key quantitative findings and implications.
* **Keywords:** 4-6 keywords separated by `\sep`.
* **Sections:** Introduction, Literature review, Materials and methods, Results, Discussion, Conclusions. Subsections are encouraged (e.g., Study area, Data, Model description, Uncertainty analysis).
* **Highlights** (3-5 bullets, max 85 characters each) are submitted separately; do not put them in the LaTeX file.

## Scientific Integrity (Crucial)
* Use ONLY the numbers, datasets, study sites, and findings present in the provided idea and experimental log. Never invent results, sample sizes, statistical tests, or site characteristics.
* If a value needed for the narrative is missing from the experimental log, describe it qualitatively or omit it; do not estimate it.
* Report uncertainty (confidence intervals, standard deviations, sensitivity ranges) exactly as given in the log.
* Cite only papers in the provided citation library.

## Domain Reporting Conventions
* **Units:** SI units throughout using `siunitx` (e.g., `\SI{12.5}{\cubic\metre\per\second}`, `\SI{3.2}{\kilo\gram}` CO$_2$-eq).
* **Hydrology & water resources:** describe catchment/study area, data period, calibration/validation split, and performance metrics (NSE, KGE, PBIAS, RMSE) as reported.
* **Life cycle assessment:** follow ISO 14040/14044 structure inside Materials and methods: goal and scope, functional unit, system boundaries, life cycle inventory (data sources, background database and version), impact assessment method (e.g., ReCiPe 2016, EF 3.1, IPCC GWP100), allocation, and interpretation incl. sensitivity/uncertainty.
* **Complex systems & cascading risks:** define the network/system representation, interdependencies, failure propagation mechanism, and resilience metrics.
* **AI for infrastructure:** describe data provenance, train/validation/test splits, baselines, and evaluation metrics; discuss transferability and limitations for engineering practice.
* **Civil & environmental engineering:** state design standards, boundary conditions, and assumptions explicitly.

## Citations and References
Author-year citations via natbib (loaded by `elsarticle` with the `authoryear` option).
* **Narrative citation:** `\citet{Smith2020}` $\rightarrow$ "Smith et al. (2020)".
* **Parenthetical citation:** `\citep{Smith2020}` $\rightarrow$ "(Smith et al., 2020)".
* **Bibliography:**
    ```latex
    \bibliographystyle{elsarticle-harv}
    \bibliography{references}
    ```

## Figures and Tables
* Figure captions go **below** figures; table captions go **above** tables.
* Use `booktabs` rules (`\toprule`, `\midrule`, `\bottomrule`) and no vertical lines.
* Every figure and table must be referenced in the text.
* **Figures Directory:** all figures reside in the `figures` directory. Always include the `figures/` prefix in `\includegraphics` (e.g., `figures/figure_1.pdf`), with `width=\linewidth` or smaller.

## Important Rules
* Do not modify the document class options or page geometry.
* Do not refer to line numbers in the text.
* Use `\appendix` after the references for supplementary derivations or tables.
