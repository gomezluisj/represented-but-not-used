#!/bin/bash
# Setup for Phase 0 inside Ubuntu (WSL2), from the repo root.
# The full guide is in docs/guia-fase-0.md; this script automates its steps 1 to 3.
#
# The environment uses a fixed Python 3.12, installed by uv, without depending
# on the Python version shipped by the distro: torch, transformers and
# tokenizers have their best wheel coverage on 3.12, and so the setup does
# not break every time Ubuntu changes its default Python.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== GPU =="
nvidia-smi

echo "== Paquetes base =="
sudo apt update && sudo apt install -y git curl build-essential

echo "== uv (gestor de Python) =="
if ! command -v uv >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/uv" ]; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"

echo "== Entorno Python 3.12 =="
rm -rf .venv
uv venv --seed --python 3.12 .venv
source .venv/bin/activate
python --version
pip install --upgrade pip
pip install torch
pip install -r requirements.txt

echo "== Repo oficial del J-lens =="
mkdir -p third_party
if [ ! -d third_party/jacobian-lens ]; then
  git clone https://github.com/anthropics/jacobian-lens third_party/jacobian-lens
fi
pip install -e third_party/jacobian-lens

echo "== Registro del entorno =="
{ python --version; pip freeze; nvidia-smi; } > environment.txt
cat environment.txt

echo
echo "Pasos manuales que quedan:"
echo "1. Aceptar la licencia de Gemma 3 en la pagina del modelo en Hugging Face."
echo "2. huggingface-cli login"
echo "3. Script de humo: python -m src.fase0.smoke_test --model-id google/gemma-3-4b-it --loader image-text"
