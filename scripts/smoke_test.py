"""Offline installation check for PaperOrchestra. Makes NO paid LLM calls.

Checks: imports, CLI, LaTeX compilation of every template, Semantic Scholar
reachability (free endpoint), materials preprocessing on the synthetic demo,
and which API keys are configured (values are never printed).
"""

import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
results = []


def check(name, fn):
    try:
        detail = fn() or ""
        results.append((name, True, detail))
    except Exception as e:
        results.append((name, False, f"{type(e).__name__}: {e}"))


def imports():
    import methods.paper_writer  # noqa: F401
    import methods.paper_writer_with_plotting  # noqa: F401
    import utils.llm_backend_utils  # noqa: F401
    import streamlit

    return f"streamlit {streamlit.__version__}"


def cli():
    out = subprocess.run([sys.executable, "paper_writing_cli.py", "--help"], capture_output=True, text=True, check=True)
    assert "--raw_materials_dir" in out.stdout


def latex():
    from utils.pdf_utils import compile_latex

    ok = []
    for t in sorted(os.listdir("templates")):
        src = os.path.join("templates", t)
        if not os.path.isfile(os.path.join(src, "template.tex")):
            continue
        with tempfile.TemporaryDirectory() as d:
            work = os.path.join(d, t)
            shutil.copytree(src, work)
            pdf = os.path.join(d, "out.pdf")
            compile_latex(work, pdf, "template", timeout=120)
            assert os.path.exists(pdf), f"template {t} failed to compile"
            ok.append(t)
    return ", ".join(ok)


def semantic_scholar():
    from utils.scholar_utils import s2_title_search

    r = s2_title_search("Decomposition of the mean squared error and NSE performance criteria")
    if r is None:
        return "no match (likely unauthenticated rate limit; retry or set SEMANTIC_SCHOLAR_API_KEY)"
    return f"found: {r['title'][:60]} ({r.get('year')})"


def preprocess():
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "raw_materials")
        subprocess.run(
            [sys.executable, "scripts/prepare_materials.py", "--project_dir",
             "examples/synthetic_hydrology_demo", "--output_dir", out],
            check=True, capture_output=True, text=True,
        )
        for f in ("idea_sparse.md", "experimental_log.md", "figures/info.json"):
            assert os.path.exists(os.path.join(out, f)), f
    return "idea_sparse.md, experimental_log.md, figures/info.json"


def keys():
    from dotenv import load_dotenv

    load_dotenv(os.path.join(ROOT, ".env"))
    names = ["GEMINI_API_KEY", "VERTEX_AI_PROJECT", "OPENAI_API_KEY", "SEMANTIC_SCHOLAR_API_KEY"]
    return ", ".join(f"{n}={'set' if os.getenv(n) else 'missing'}" for n in names)


for name, fn in [("imports", imports), ("cli", cli), ("latex templates", latex),
                 ("semantic scholar", semantic_scholar), ("preprocessing", preprocess), ("api keys", keys)]:
    check(name, fn)

for name, ok, detail in results:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
sys.exit(0 if all(ok for _, ok, _ in results) else 1)
