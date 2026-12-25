"""Convert an existing research project folder into PaperOrchestra raw materials.

PaperOrchestra natively reads only two Markdown files plus figures:
    raw_materials/idea_sparse.md         - research idea / problem / method notes
    raw_materials/experimental_log.md    - experimental setup and results
    raw_materials/figures/*.png|jpg|pdf  - figures (+ figures/info.json with captions)

This script builds those files from a mixed project folder. No LLM calls are made;
content is extracted verbatim (truncated) so the writing agents only see real data.

    idea.md / idea_sparse.md / README.md  -> idea_sparse.md (main idea text)
    *.tex                                  -> idea_sparse.md (existing manuscript text)
    *.pdf (non-figure)                     -> idea_sparse.md (background documents, text extracted)
    *.bib                                  -> idea_sparse.md (list of known reference titles)
    *.csv / *.xlsx / *.xls                 -> experimental_log.md (schema + summary statistics + head)
    *.log / *.txt / other *.md             -> experimental_log.md (verbatim, truncated)
    *.py / *.ipynb                         -> experimental_log.md (code, truncated)
    figures/*.png|jpg|jpeg|pdf, top-level images -> figures/ (+ info.json)

Usage:
    python scripts/prepare_materials.py --project_dir ~/my_project --output_dir ~/my_project_po/raw_materials
"""

import argparse
import json
import os
import re
import shutil
import sys

IMAGE_EXT = (".png", ".jpg", ".jpeg")
TEXT_LOG_EXT = (".log", ".txt", ".md")
CODE_EXT = (".py", ".ipynb", ".r", ".m")
TABLE_EXT = (".csv", ".xlsx", ".xls")
IDEA_NAMES = ("idea_sparse.md", "idea.md", "idea_dense.md", "readme.md")
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".ipynb_checkpoints"}


def truncate(text: str, limit: int) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n\n[... truncated {len(text) - limit} characters ...]"


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def df_to_markdown(df, max_rows=None) -> str:
    if max_rows is not None:
        df = df.head(max_rows)
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        cells = []
        for v in row.tolist():
            if isinstance(v, float):
                cells.append(f"{v:.6g}")
            else:
                cells.append(str(v).replace("|", "\\|").replace("\n", " "))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def summarize_table(path: str, head_rows: int) -> str:
    import pandas as pd

    rel = os.path.basename(path)
    if path.lower().endswith(".csv"):
        sheets = {rel: pd.read_csv(path)}
    else:
        sheets = {
            f"{rel} [sheet: {name}]": df
            for name, df in pd.read_excel(path, sheet_name=None).items()
        }
    out = []
    for label, df in sheets.items():
        out.append(f"### Data table: {label}")
        out.append(f"- Rows: {len(df)}, Columns: {len(df.columns)}")
        out.append(
            "- Columns (dtype): "
            + ", ".join(f"`{c}` ({t})" for c, t in zip(df.columns, df.dtypes.astype(str)))
        )
        numeric = df.select_dtypes("number")
        if not numeric.empty:
            desc = numeric.describe().T.reset_index().rename(columns={"index": "column"})
            out.append("\nSummary statistics (computed directly from the file):\n")
            out.append(df_to_markdown(desc))
        out.append(f"\nFirst {min(head_rows, len(df))} rows:\n")
        out.append(df_to_markdown(df, head_rows))
        out.append("")
    return "\n".join(out)


def extract_pdf_text(path: str) -> str:
    import pymupdf  # PyMuPDF, already in requirements.txt

    with pymupdf.open(path) as doc:
        return "\n".join(page.get_text() for page in doc)


def strip_latex(tex: str) -> str:
    tex = re.sub(r"(?<!\\)%.*", "", tex)
    m = re.search(r"\\begin\{document\}(.*)\\end\{document\}", tex, re.S)
    return (m.group(1) if m else tex).strip()


def bib_titles(bib: str):
    entries = []
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,]+),(.*?)(?=\n@|\Z)", bib, re.S):
        body = m.group(3)
        t = re.search(r"\btitle\s*=\s*[{\"](.+?)[}\"]\s*,?\s*\n", body, re.S | re.I)
        y = re.search(r"\byear\s*=\s*[{\"]?(\d{4})", body, re.I)
        a = re.search(r"\bauthor\s*=\s*[{\"](.+?)[}\"]\s*,?\s*\n", body, re.S | re.I)
        if t:
            title = re.sub(r"[{}\s]+", " ", t.group(1)).strip()
            first_author = a.group(1).split(" and ")[0].strip() if a else "Unknown"
            entries.append(f"- {first_author} ({y.group(1) if y else 'n.d.'}). {title}")
    return entries


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project_dir", required=True)
    ap.add_argument("--output_dir", required=True, help="Target raw_materials directory.")
    ap.add_argument("--idea_file", default=None, help="Explicit idea file (overrides auto-detection).")
    ap.add_argument("--max_chars_per_file", type=int, default=15000)
    ap.add_argument("--table_head_rows", type=int, default=10)
    ap.add_argument("--figures_dir_name", default="figures")
    args = ap.parse_args()

    project = os.path.abspath(os.path.expanduser(args.project_dir))
    out = os.path.abspath(os.path.expanduser(args.output_dir))
    if not os.path.isdir(project):
        sys.exit(f"Project directory not found: {project}")
    figs_out = os.path.join(out, "figures")
    os.makedirs(figs_out, exist_ok=True)

    idea_path = os.path.abspath(args.idea_file) if args.idea_file else None
    files = []
    for root, dirs, names in os.walk(project):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and os.path.join(root, d) != out)
        for n in sorted(names):
            files.append(os.path.join(root, n))
    if idea_path is None:
        top_level = {os.path.basename(f).lower(): f for f in files if os.path.dirname(f) == project}
        idea_path = next((top_level[n] for n in IDEA_NAMES if n in top_level), None)
    if idea_path is None:
        sys.exit("No idea file found. Add idea.md to the project or pass --idea_file.")

    idea_parts = ["# Research Idea", truncate(read_text(idea_path), args.max_chars_per_file)]
    manuscript, background, refs, log_parts, code_parts, figures, skipped = [], [], [], [], [], [], []
    fig_dir_abs = os.path.join(project, args.figures_dir_name)
    captions_path = os.path.join(fig_dir_abs, "captions.json")
    captions = json.load(open(captions_path)) if os.path.exists(captions_path) else {}

    for f in files:
        rel = os.path.relpath(f, project)
        low = f.lower()
        if os.path.abspath(f) == idea_path or f == captions_path:
            continue
        in_fig_dir = os.path.commonpath([f, fig_dir_abs]) == fig_dir_abs if os.path.isdir(fig_dir_abs) else False
        try:
            if low.endswith(IMAGE_EXT) or (in_fig_dir and low.endswith(".pdf")):
                figures.append(f)
            elif low.endswith(".pdf"):
                background.append(f"### Document: {rel}\n\n" + truncate(extract_pdf_text(f), args.max_chars_per_file))
            elif low.endswith(".tex"):
                manuscript.append(f"### LaTeX file: {rel}\n\n```latex\n" + truncate(strip_latex(read_text(f)), args.max_chars_per_file) + "\n```")
            elif low.endswith(".bib"):
                refs.extend(bib_titles(read_text(f)))
            elif low.endswith(TABLE_EXT):
                log_parts.append(summarize_table(f, args.table_head_rows))
            elif low.endswith(TEXT_LOG_EXT):
                log_parts.append(f"### Log / notes: {rel}\n\n```\n" + truncate(read_text(f), args.max_chars_per_file) + "\n```")
            elif low.endswith(CODE_EXT):
                lang = "python" if low.endswith((".py", ".ipynb")) else ""
                code_parts.append(f"### Analysis code: {rel}\n\n```{lang}\n" + truncate(read_text(f), args.max_chars_per_file) + "\n```")
            else:
                skipped.append(rel)
        except Exception as e:  # keep going on unreadable files
            skipped.append(f"{rel} (error: {e})")

    if manuscript:
        idea_parts += ["\n# Existing Manuscript Draft (author-provided)", *manuscript]
    if background:
        idea_parts += ["\n# Background Documents (author-provided, text extracted from PDF)", *background]
    if refs:
        idea_parts += [
            "\n# Known Relevant References (from the author's BibTeX)",
            "These are real references supplied by the author; prefer citing them where relevant.",
            *refs,
        ]

    log_text = ["# Experimental Log", "All numbers below were extracted directly from the author's files."]
    log_text += log_parts or ["(No data tables or logs found.)"]
    if code_parts:
        log_text += ["\n## Analysis Code", *code_parts]

    with open(os.path.join(out, "idea_sparse.md"), "w", encoding="utf-8") as fh:
        fh.write("\n\n".join(idea_parts) + "\n")
    with open(os.path.join(out, "experimental_log.md"), "w", encoding="utf-8") as fh:
        fh.write("\n\n".join(log_text) + "\n")

    info = []
    for f in figures:
        name = os.path.basename(f)
        shutil.copy(f, os.path.join(figs_out, name))
        caption = captions.get(name) or os.path.splitext(name)[0].replace("_", " ").replace("-", " ")
        info.append({"name": name, "caption": caption})
    with open(os.path.join(figs_out, "info.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=2)

    print(f"Wrote {out}/idea_sparse.md and experimental_log.md")
    print(f"Figures: {len(figures)} (captions from figures/captions.json: {bool(captions)})")
    print(f"Tables/logs: {len(log_parts)}, code files: {len(code_parts)}, PDFs: {len(background)}, "
          f"LaTeX: {len(manuscript)}, BibTeX entries: {len(refs)}")
    if skipped:
        print("Skipped (unsupported):", ", ".join(skipped))


if __name__ == "__main__":
    main()
