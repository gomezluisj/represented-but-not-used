# Phase 2, item 1: fit a lens of our own with 100 wikitext-103 prompts
# and comparison against the prefitted Neuronpedia one on the same test
# texts.
#
# Usage:
#   python -m src.fase2.fit_compare --model-id google/gemma-3-4b-it --loader image-text
#
# Requires the `datasets` package (uv pip install datasets).
#
# Criterion 1 of Gate 1 (stage 1 preregistration, section 7): the mean
# overlap of the top 10 words per layer, averaged over layers and texts,
# is 0.5 or more. Test texts: the first 24 from the wikitext-103
# validation split with at least 40 tokens, distinct from the 100 used
# for the fit (which come from the training split). The texts are trimmed
# to 128 tokens, the maximum the fit uses by default.
#
# Saves the result in runs/YYYY-MM-DD-HHMM-fase2-ajuste-<model>/ as
# resumen.md and resultados.json. The fit leaves a checkpoint in the same
# folder: if it is cut off, repeating the command with --out pointing to
# that folder resumes it.

import argparse
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

import torch

import jlens
from src.common.modelio import load_model, load_tokenizer

LENS_REPO = "neuronpedia/jacobian-lens"
LENS_FILE = "gemma-3-4b-it/jlens/Salesforce-wikitext/gemma-3-4b-it_jacobian_lens.pt"
TOPK = 10
UMBRAL_PUERTA1 = 0.5


def pick_texts(tokenizer, split, n, min_tokens, max_len):
    from datasets import load_dataset

    ds = load_dataset("Salesforce/wikitext", "wikitext-103-raw-v1", split=split)
    out = []
    for row in ds:
        text = row["text"].strip()
        if not text:
            continue
        ids = tokenizer(text, add_special_tokens=False)["input_ids"]
        if len(ids) < min_tokens:
            continue
        if len(ids) > max_len:
            text = tokenizer.decode(ids[:max_len])
        out.append(text)
        if len(out) == n:
            break
    if len(out) < n:
        raise RuntimeError(
            f"split {split}: solo {len(out)} textos con >= {min_tokens} tokens; "
            f"se necesitaban {n}")
    return out


def top_ids(logits_row):
    return set(int(i) for i in torch.topk(logits_row.float(), TOPK).indices)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--n-fit", type=int, default=100)
    ap.add_argument("--n-test", type=int, default=24)
    ap.add_argument("--min-tokens", type=int, default=40)
    ap.add_argument("--max-len", type=int, default=128)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase2-ajuste-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)

    fit_prompts = pick_texts(tokenizer, "train", args.n_fit, args.min_tokens, args.max_len)
    test_texts = pick_texts(tokenizer, "validation", args.n_test, args.min_tokens, args.max_len)
    print(f"ajuste: {len(fit_prompts)} prompts (train); prueba: {len(test_texts)} textos (validation)")

    t0 = time.time()
    own = jlens.fit(lens_model, fit_prompts,
                    checkpoint_path=str(out_dir / "fit_checkpoint.pt"))
    fit_seconds = time.time() - t0
    print(f"lens propia ajustada en {fit_seconds:.0f} s; n_prompts={own.n_prompts}")

    saved = None
    try:
        own.save(str(out_dir / "lens_propia.pt"))
        saved = "lens_propia.pt"
    except Exception as e:
        print(f"aviso: no se pudo guardar la lens propia ({e}); el ajuste es reproducible")
    pre = jlens.JacobianLens.from_pretrained(LENS_REPO, filename=LENS_FILE)
    print(f"lens prefitted: n_prompts={pre.n_prompts}")

    layers = sorted(set(own.source_layers) & set(pre.source_layers))
    print(f"capas comparadas: {layers}")

    per_layer = {layer: [] for layer in layers}
    per_text = []
    for text in test_texts:
        own_logits, _, _ = own.apply(lens_model, text, layers=layers, positions=[-1])
        pre_logits, _, _ = pre.apply(lens_model, text, layers=layers, positions=[-1])
        ovs = []
        for layer in layers:
            ov = len(top_ids(own_logits[layer][0]) & top_ids(pre_logits[layer][0])) / TOPK
            per_layer[layer].append(ov)
            ovs.append(ov)
        per_text.append(sum(ovs) / len(ovs))

    layer_means = {layer: sum(v) / len(v) for layer, v in per_layer.items()}
    overall = sum(per_text) / len(per_text)
    verdict = overall >= UMBRAL_PUERTA1
    print(f"solape medio top-{TOPK}: {overall:.3f} (umbral Puerta 1: {UMBRAL_PUERTA1}) -> "
          f"{'CUMPLE' if verdict else 'NO CUMPLE'} el criterio 1")

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "sin-git"
    results = {
        "model_id": args.model_id, "commit": commit,
        "n_fit_prompts": len(fit_prompts), "own_n_prompts": own.n_prompts,
        "prefitted_n_prompts": pre.n_prompts, "prefitted_file": LENS_FILE,
        "n_test_texts": len(test_texts), "min_tokens": args.min_tokens,
        "max_len": args.max_len, "topk": TOPK,
        "fit_seconds": round(fit_seconds, 1), "own_lens_saved": saved,
        "layers": layers,
        "layer_means": {str(k): round(v, 4) for k, v in layer_means.items()},
        "per_text_means": [round(v, 4) for v in per_text],
        "overall_overlap": round(overall, 4),
        "puerta1_criterio1_umbral": UMBRAL_PUERTA1,
        "puerta1_criterio1_cumple": verdict,
    }
    with open(out_dir / "resultados.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    lines = [f"# Fase 2, item 1: lens propia contra prefitted ({args.model_id})",
             f"Ajuste propio: {len(fit_prompts)} prompts de wikitext-103 (train), {fit_seconds:.0f} s. "
             f"Prefitted de Neuronpedia: {pre.n_prompts} prompts.",
             f"Comparacion: {len(test_texts)} textos held-out (validation, >= {args.min_tokens} tokens), "
             f"solape de las {TOPK} palabras principales por capa, ultima posicion.",
             "", "## Solape medio por capa",
             ", ".join(f"{layer}: {layer_means[layer]:.3f}" for layer in layers),
             "", f"## Resultado",
             f"Solape medio global: {overall:.3f}. Umbral del criterio 1 de la Puerta 1: {UMBRAL_PUERTA1}. "
             f"{'Cumple' if verdict else 'No cumple'} el criterio 1 (la Puerta 1 exige ademas los criterios 2 a 4)."]
    (out_dir / "resumen.md").write_text("\n".join(lines) + "\n")
    print(f"\nGuardado en {out_dir}/")


if __name__ == "__main__":
    main()
