# Phase 1, item 2: readout with the prefitted Gemma 3 4B lens against the
# logit lens, side by side, on a simple prompt.
#
# Usage:
#   python -m src.fase1.readout_compare --model-id google/gemma-3-4b-it --loader image-text
#
# Uses the official API: JacobianLens.from_pretrained downloads the lens from
# Neuronpedia and apply() runs the same forward for the two readouts; with
# use_jacobian=False it returns the vanilla logit lens over the same
# residuals and the same unembedding, so the only difference between the
# two columns is the Jacobian transport. The readout is at the last
# position of the prompt (where the model predicts the next token).
#
# Saves the table in runs/AAAA-MM-DD-HHMM-fase1-lectura-<model>/ as
# lectura.md (readable) and lectura.json (the top-k with probabilities).

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path

import torch

import jlens
from src.common.modelio import load_model, load_tokenizer

LENS_REPO = "neuronpedia/jacobian-lens"
LENS_FILE = "gemma-3-4b-it/jlens/Salesforce-wikitext/gemma-3-4b-it_jacobian_lens.pt"
PROMPT = "The capital of France is"
TOPK = 5


def topk(logits_row, tokenizer):
    probs = torch.softmax(logits_row.float(), dim=-1)
    vals, idx = torch.topk(probs, TOPK)
    out = []
    for v, i in zip(vals, idx):
        text = tokenizer.decode([int(i)])
        out.append({"token": text, "prob": round(float(v), 4)})
    return out


def fmt(entries):
    return ", ".join(f"{e['token']!r} ({e['prob']:.2f})" for e in entries)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--prompt", default=PROMPT)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    lens = jlens.JacobianLens.from_pretrained(LENS_REPO, filename=LENS_FILE)
    print(f"lens: {lens!r}")
    print(f"prompt: {args.prompt!r} (lectura en la ultima posicion)")

    layers = lens.source_layers
    j_logits, model_logits, _ = lens.apply(lens_model, args.prompt, layers=layers, positions=[-1])
    l_logits, _, _ = lens.apply(lens_model, args.prompt, layers=layers, positions=[-1],
                                use_jacobian=False)

    rows = []
    lines = [f"# Lectura J-lens contra logit lens: {args.model_id}",
             f"Prompt: {args.prompt!r}, ultima posicion, top {TOPK} por capa.", ""]
    header = f"{'capa':>5} | {'J-lens':<58} | logit lens"
    print(header)
    lines.append(header)
    for layer in layers:
        j_top = topk(j_logits[layer][0], tokenizer)
        l_top = topk(l_logits[layer][0], tokenizer)
        rows.append({"layer": layer, "j_lens": j_top, "logit_lens": l_top})
        line = f"{layer:>5} | {fmt(j_top):<58} | {fmt(l_top)}"
        print(line)
        lines.append(line)
    final_top = topk(model_logits[0], tokenizer)
    print(f"final | salida real del modelo: {fmt(final_top)}")
    lines.append(f"final | salida real del modelo: {fmt(final_top)}")

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "sin-git"
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase1-lectura-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "lectura.md").write_text("\n".join(lines) + "\n")
    with open(out_dir / "lectura.json", "w") as f:
        json.dump({"model_id": args.model_id, "commit": commit, "prompt": args.prompt,
                   "lens_file": LENS_FILE, "n_prompts_lens": lens.n_prompts,
                   "rows": rows, "model_final": final_top}, f, indent=2, ensure_ascii=False)
    print(f"\nGuardado en {out_dir}/")


if __name__ == "__main__":
    main()
