#!/usr/bin/env bash
# Reproducible setup for PaperOrchestra on Ubuntu/Debian (also works on macOS without the apt step).
# Usage: bash scripts/setup_paper_orchestra.sh [--no-latex]
set -euo pipefail
cd "$(dirname "$0")/.."

INSTALL_LATEX=1
[[ "${1:-}" == "--no-latex" ]] && INSTALL_LATEX=0

# 1. Python 3.11 virtual environment (.venv). Prefers uv, falls back to conda, then python3.11 -m venv.
if [[ ! -x .venv/bin/python ]]; then
  if command -v uv >/dev/null 2>&1 || [[ -x "$HOME/.local/bin/uv" ]]; then
    export PATH="$HOME/.local/bin:$PATH"
    uv venv --python 3.11 .venv
  elif command -v conda >/dev/null 2>&1; then
    conda create -y -p "$PWD/.venv" python=3.11
  elif command -v python3.11 >/dev/null 2>&1; then
    python3.11 -m venv .venv
  else
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
    uv venv --python 3.11 .venv
  fi
fi

# 2. Python dependencies
if command -v uv >/dev/null 2>&1; then
  uv pip install --python .venv/bin/python -r requirements.txt -r requirements-extras.txt
else
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt -r requirements-extras.txt
fi

# 3. LaTeX toolchain (pdflatex + bibtex + packages used by the templates)
if [[ $INSTALL_LATEX == 1 ]] && command -v apt-get >/dev/null 2>&1; then
  SUDO=""; [[ $(id -u) -ne 0 ]] && SUDO="sudo"
  $SUDO apt-get update -q
  DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y -q \
    texlive-latex-base texlive-latex-recommended texlive-latex-extra \
    texlive-fonts-recommended texlive-bibtex-extra texlive-science texlive-publishers latexmk
fi

# 4. Secrets file (never committed; see .gitignore)
if [[ ! -f .env ]]; then
  cp .env.example .env
  chmod 600 .env
  echo "Created .env from .env.example - add your API keys there."
fi

# 5. Offline smoke test (no paid API calls)
.venv/bin/python scripts/smoke_test.py
